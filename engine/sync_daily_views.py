#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sync rolling 7-day daily blog views to Cloudflare R2 (`stats/daily_views.js` & `.json`).

Sources:
- Historical daily blog views (read-only): /home/ubuntu/PlatformK/data/portal_visits.json
- Live cumulative delta for https://sanjangboarder.com/: Vercount read-only GET API

Run with `/usr/bin/python3` (has boto3 and requests).
"""

from __future__ import annotations

import json
import os
import sqlite3
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import boto3
import requests
from botocore.config import Config

REPO_ROOT = Path(__file__).resolve().parent.parent
ENV_PATH = REPO_ROOT / "engine" / ".env"
DATA_DIR = REPO_ROOT / "engine" / "data"
STATE_PATH = DATA_DIR / "daily_views_state.json"
PORTAL_VISITS_PATH = Path("/home/ubuntu/PlatformK/data/portal_visits.json")
SNS_DB_PATH = Path("/home/ubuntu/sns_dashboard/data/sns_dashboard.db")
VERCOUNT_COM_URL = "https://events.vercount.one/api/v2/log?url=https://sanjangboarder.com/"

KST = timezone(timedelta(hours=9))
KEEP_DAYS = 35
DISPLAY_DAYS = 14
LEGACY_OVERLAP_CUTOFF_DATE = "2026-12-31"


def load_env(path: Path) -> None:
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v


def load_json(path: Path) -> dict:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_json_atomic(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def fetch_vercount_com_pv() -> int | None:
    try:
        resp = requests.get(
            VERCOUNT_COM_URL,
            headers={"Accept": "application/json", "User-Agent": "Sanjangboarder-StatsSync/1.0"},
            timeout=10,
        )
        if resp.status_code != 200:
            return None
        payload = resp.json()
        if not isinstance(payload, dict):
            return None
        data = payload.get("data") if isinstance(payload.get("data"), dict) else payload
        raw_pv = data.get("site_pv")
        if raw_pv is None or isinstance(raw_pv, bool):
            return None
        pv = int(raw_pv)
        return pv if pv > 0 else None
    except Exception as exc:
        print(f"[WARN] Vercount GET failed: {exc}", file=sys.stderr)
        return None


def prune_date_map(d: dict, cutoff_date: str) -> dict:
    return {k: int(v or 0) for k, v in sorted(d.items()) if isinstance(k, str) and len(k) == 10 and k >= cutoff_date}


def make_r2_client():
    endpoint = os.environ.get("R2_ENDPOINT_URL", "").strip()
    access_key = os.environ.get("R2_ACCESS_KEY_ID", "").strip()
    secret_key = os.environ.get("R2_SECRET_ACCESS_KEY", "").strip()
    if not (endpoint and access_key and secret_key):
        raise RuntimeError("Missing R2 credentials in engine/.env")
    return boto3.client(
        "s3",
        endpoint_url=endpoint,
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        config=Config(signature_version="s3v4", retries={"max_attempts": 3}),
        region_name="auto",
    )


def main() -> int:
    load_env(ENV_PATH)
    bucket = os.environ.get("R2_BUCKET", "").strip()
    if not bucket:
        raise RuntimeError("Missing R2_BUCKET in engine/.env")

    now_kst = datetime.now(KST)
    today_str = now_kst.strftime("%Y-%m-%d")
    cutoff_str = (now_kst - timedelta(days=KEEP_DAYS)).strftime("%Y-%m-%d")

    state = load_json(STATE_PATH)
    com_last_pv = state.get("com_last_pv")
    com_daily = state.get("com_daily") if isinstance(state.get("com_daily"), dict) else {}
    history = state.get("history") if isinstance(state.get("history"), dict) else {}

    # Read historical daily blog views from PlatformK (read-only)
    portal_data = load_json(PORTAL_VISITS_PATH)
    portal_daily = portal_data.get("daily") if isinstance(portal_data.get("daily"), dict) else {}

    # Fallback daily history from sns_dashboard SQLite (read-only)
    sns_daily: dict[str, int] = {}
    if SNS_DB_PATH.is_file():
        try:
            conn = sqlite3.connect(f"file:{SNS_DB_PATH}?mode=ro", uri=True)
            rows = conn.execute(
                "SELECT metric_date, visits_daily FROM daily_service_metrics WHERE service_id = 'github_blog'"
            ).fetchall()
            conn.close()
            for m_date, v_daily in rows:
                if isinstance(m_date, str) and len(m_date) == 10:
                    sns_daily[m_date] = max(0, int(v_daily or 0))
        except Exception as exc:
            print(f"[WARN] sns_dashboard DB read failed: {exc}", file=sys.stderr)

    # Update live sanjangboarder.com cumulative delta (first run initializes baseline only)
    live_com_pv = fetch_vercount_com_pv()
    if live_com_pv is not None:
        if com_last_pv is None or not isinstance(com_last_pv, int):
            com_last_pv = live_com_pv
        elif live_com_pv > com_last_pv:
            delta = live_com_pv - com_last_pv
            com_daily[today_str] = int(com_daily.get(today_str, 0) or 0) + delta
            com_last_pv = live_com_pv

    # Merge rolling 14-day series
    days_out = []
    for offset in range(DISPLAY_DAYS - 1, -1, -1):
        d = (now_kst - timedelta(days=offset)).strftime("%Y-%m-%d")
        portal_bucket = portal_daily.get(d) if isinstance(portal_daily.get(d), dict) else {}
        portal_val = int(portal_bucket.get("github_blog", 0) or 0)
        sns_val = int(sns_daily.get(d, 0) or 0)
        com_val = int(com_daily.get(d, 0) or 0)
        # Through 2026-12-31, portal_visits tracked legacy github.io while com_daily tracked sanjangboarder.com (disjoint -> sum).
        # From 2027-01-01 onward, both sources track sanjangboarder.com (same source -> max, avoiding double-count).
        if d <= LEGACY_OVERLAP_CUTOFF_DATE:
            candidate = portal_val + com_val
        else:
            candidate = max(portal_val, com_val)
        merged = max(int(history.get(d, 0) or 0), sns_val, candidate)
        history[d] = merged
        days_out.append({
            "date": d,
            "label": d[5:].replace("-", "/"),
            "day": str(int(d[8:10])),
            "views": merged,
        })

    state = {
        "updated_at": now_kst.isoformat(timespec="seconds"),
        "com_last_pv": com_last_pv,
        "com_daily": prune_date_map(com_daily, cutoff_str),
        "history": prune_date_map(history, cutoff_str),
    }
    save_json_atomic(STATE_PATH, state)

    payload = {
        "updated_at": now_kst.isoformat(timespec="seconds"),
        "days": days_out,
    }
    payload_json = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    js_body = (
        f"window.__sjDailyViews={payload_json};"
        'if(typeof window.__sjRenderDailyViews==="function"){window.__sjRenderDailyViews(window.__sjDailyViews);}'
    )

    s3 = make_r2_client()
    s3.put_object(
        Bucket=bucket,
        Key="stats/daily_views.json",
        Body=payload_json.encode("utf-8"),
        ContentType="application/json; charset=utf-8",
        CacheControl="public, max-age=60, must-revalidate",
    )
    s3.put_object(
        Bucket=bucket,
        Key="stats/daily_views.js",
        Body=js_body.encode("utf-8"),
        ContentType="application/javascript; charset=utf-8",
        CacheControl="public, max-age=60, must-revalidate",
    )

    print(f"[{state['updated_at']}] Synced {DISPLAY_DAYS}-day daily views to R2: {[(x['label'], x['views']) for x in days_out]} (com_last_pv={com_last_pv})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
