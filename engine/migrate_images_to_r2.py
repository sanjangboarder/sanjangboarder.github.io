#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Cloudflare R2 WebP Image Migration Tool for sanjangboarder.com (github_blog).

Downloads Naver `pstatic.net` images referenced in Markdown posts (frontmatter
`thumbnail`, Markdown `![]()`, and raw HTML `<img src="...">`), converts them to
lightweight WebP (max width 1200px, quality 82, EXIF auto-rotated; animated GIFs
preserved), deduplicates & uploads to Cloudflare R2 (`sanjangboarder-img`), and
rewrites URLs to `https://img.sanjangboarder.com/posts/<h[:2]>/<h[:24]>.webp`.

Run with `/usr/bin/python3` (has boto3, Pillow, requests).
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import sys
import threading
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

import boto3
import requests
from botocore.config import Config
from botocore.exceptions import ClientError
from PIL import Image, ImageOps

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ENGINE_DIR = Path(__file__).resolve().parent
REPO_DIR = ENGINE_DIR.parent
POSTS_DIR = REPO_DIR / "src" / "content" / "posts"
ENV_PATH = ENGINE_DIR / ".env"
CACHE_PATH = ENGINE_DIR / "data" / "r2_image_map.json"

MAX_WIDTH = 1200
WEBP_QUALITY = 82
CACHE_CONTROL = "public, max-age=31536000, immutable"

URL_RE = re.compile(r'https?://[^\s)"\'<>\\]+', re.IGNORECASE)
FM_RE = re.compile(r"^---\r?\n(.*?)\r?\n---", re.DOTALL)

DOWNLOAD_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Referer": "https://m.blog.naver.com/",
}

_tls = threading.local()


def load_env(env_path: Path = ENV_PATH) -> None:
    """Load key=value pairs from engine/.env without overriding explicit OS env vars."""
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip()
        if len(v) >= 2 and ((v[0] == v[-1] == '"') or (v[0] == v[-1] == "'")):
            v = v[1:-1]
        if k and k not in os.environ:
            os.environ[k] = v


def get_r2_config() -> Dict[str, str]:
    load_env()
    required = {
        "endpoint_url": os.getenv("R2_ENDPOINT_URL", "").strip(),
        "bucket": os.getenv("R2_BUCKET", "").strip(),
        "public_base_url": os.getenv("R2_PUBLIC_BASE_URL", "").strip().rstrip("/"),
        "access_key_id": os.getenv("R2_ACCESS_KEY_ID", "").strip(),
        "secret_access_key": os.getenv("R2_SECRET_ACCESS_KEY", "").strip(),
    }
    missing = [k for k, v in required.items() if not v]
    if missing:
        raise RuntimeError(f"Missing R2 env setting(s): {', '.join(missing)}")
    return required


def is_pstatic_url(url: str) -> bool:
    try:
        host = (urllib.parse.urlsplit(url).hostname or "").lower()
    except ValueError:
        return False
    return host == "pstatic.net" or host.endswith(".pstatic.net")


def canonicalize_url(url: str) -> str:
    """Normalize Naver image URL by stripping only the `type` resize query parameter."""
    parts = urllib.parse.urlsplit(url)
    host = (parts.hostname or "").lower()
    netloc = host if parts.port is None else f"{host}:{parts.port}"
    q_pairs = [
        (k, v)
        for k, v in urllib.parse.parse_qsl(parts.query, keep_blank_values=True)
        if k.lower() != "type"
    ]
    q_pairs.sort()
    query = urllib.parse.urlencode(q_pairs)
    return urllib.parse.urlunsplit((parts.scheme.lower(), netloc, parts.path, query, ""))


def build_download_candidates(orig_url: str) -> List[str]:
    """Choose best valid Naver CDN download URLs with `?type=w800` fallback."""
    parts = urllib.parse.urlsplit(orig_url)
    host = (parts.hostname or "").lower()
    candidates: List[str] = []

    def _with_type(tval: str) -> str:
        q_pairs = [(k, v) for k, v in urllib.parse.parse_qsl(parts.query, keep_blank_values=True) if k.lower() != "type"]
        q_pairs.append(("type", tval))
        return urllib.parse.urlunsplit((parts.scheme, parts.netloc, parts.path, urllib.parse.urlencode(q_pairs), ""))

    if host in ("mblogthumb-phinf.pstatic.net", "postfiles.pstatic.net", "blogfiles.pstatic.net"):
        q_pairs = urllib.parse.parse_qsl(parts.query, keep_blank_values=True)
        type_vals = [v.lower() for k, v in q_pairs if k.lower() == "type"]
        if any(tv in ("w2", "w1", "w3") for tv in type_vals) or not type_vals:
            candidates.append(_with_type("w966"))
            candidates.append(_with_type("w800"))
            candidates.append(orig_url)
        else:
            candidates.append(orig_url)
            if "w800" not in type_vals:
                candidates.append(_with_type("w800"))
    else:
        candidates.append(orig_url)

    deduped: List[str] = []
    for c in candidates:
        if c not in deduped:
            deduped.append(c)
    return deduped


def _get_session() -> requests.Session:
    sess = getattr(_tls, "session", None)
    if sess is None:
        sess = requests.Session()
        sess.headers.update(DOWNLOAD_HEADERS)
        _tls.session = sess
    return sess


def download_image(orig_url: str) -> Tuple[bytes, str]:
    sess = _get_session()
    last_err: Optional[str] = None
    for cand in build_download_candidates(orig_url):
        for attempt in range(2):
            try:
                resp = sess.get(cand, timeout=15)
                if resp.status_code == 200 and resp.content:
                    ctype = (resp.headers.get("content-type") or "").lower()
                    if "text/html" in ctype:
                        last_err = f"HTML response ({resp.status_code}) for {cand}"
                        break
                    return resp.content, ctype
                last_err = f"HTTP {resp.status_code} for {cand}"
                if resp.status_code in (400, 403, 404, 410):
                    break
            except requests.RequestException as exc:
                last_err = f"{type(exc).__name__}: {exc}"
            if attempt == 0:
                time.sleep(0.4)
    raise RuntimeError(last_err or f"Download failed for {orig_url}")


def convert_to_webp_or_gif(raw_bytes: bytes) -> Tuple[bytes, str, str]:
    """Return (payload_bytes, extension, content_type)."""
    with Image.open(io.BytesIO(raw_bytes)) as im:
        fmt = (im.format or "").upper()
        if fmt == "GIF" and getattr(im, "n_frames", 1) > 1:
            return raw_bytes, "gif", "image/gif"

        im = ImageOps.exif_transpose(im)
        has_alpha = im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info)
        target_mode = "RGBA" if has_alpha else "RGB"
        if im.mode != target_mode:
            im = im.convert(target_mode)

        if im.width > MAX_WIDTH:
            new_h = max(1, round(im.height * (MAX_WIDTH / im.width)))
            im = im.resize((MAX_WIDTH, new_h), Image.Resampling.LANCZOS)

        out = io.BytesIO()
        im.save(out, format="WEBP", quality=WEBP_QUALITY, method=4)
        return out.getvalue(), "webp", "image/webp"


def make_object_key(canonical_url: str, ext: str) -> str:
    digest = hashlib.sha1(canonical_url.encode("utf-8")).hexdigest()
    return f"posts/{digest[:2]}/{digest[:24]}.{ext}"


def load_cache(cache_path: Path = CACHE_PATH) -> Dict[str, str]:
    if not cache_path.is_file():
        return {}
    try:
        data = json.loads(cache_path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def save_cache(cache: Dict[str, str], cache_path: Path = CACHE_PATH) -> None:
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = cache_path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(cache, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
    os.replace(tmp, cache_path)


def extract_pstatic_urls(text: str) -> List[str]:
    urls: List[str] = []
    for m in URL_RE.finditer(text):
        u = m.group(0).rstrip(",;")
        if is_pstatic_url(u):
            urls.append(u)
    return urls


def select_files_by_scope(scope: str, explicit_files: Optional[List[str]] = None) -> List[Path]:
    if explicit_files:
        paths: List[Path] = []
        for f in explicit_files:
            p = Path(f)
            if not p.is_absolute():
                p = (REPO_DIR / p).resolve()
            if p.is_file():
                paths.append(p)
        return sorted(paths)

    selected: List[Path] = []
    for p in sorted(POSTS_DIR.rglob("*.md")):
        if "Samples" in p.parts or ".deleted" in p.parts:
            continue
        if scope == "all":
            selected.append(p)
            continue
        head = p.read_text(encoding="utf-8", errors="ignore")[:2048]
        m = FM_RE.match(head)
        fm = m.group(1) if m else ""
        is_noindex = bool(re.search(r"^\s*noindex:\s*true\b", fm, re.M | re.I))
        is_rewritten = bool(re.search(r"^\s*rewritten:\s*true\b", fm, re.M | re.I))
        if scope == "indexed" and not is_noindex:
            selected.append(p)
        elif scope == "rewritten" and is_rewritten:
            selected.append(p)
        elif scope == "indexed-and-rewritten" and (not is_noindex or is_rewritten):
            selected.append(p)
    return selected


def _head_exists(s3, bucket: str, key: str) -> bool:
    try:
        s3.head_object(Bucket=bucket, Key=key)
        return True
    except ClientError as exc:
        code = str(exc.response.get("Error", {}).get("Code", ""))
        if code in ("404", "NoSuchKey", "NotFound"):
            return False
        raise


def migrate_markdown_files(
    files: Iterable[Path],
    *,
    workers: int = 10,
    dry_run: bool = False,
    limit: Optional[int] = None,
) -> Dict[str, object]:
    file_list = list(files)
    if limit is not None and limit > 0:
        file_list = file_list[:limit]

    file_texts: Dict[Path, str] = {}
    canonical_to_sample: Dict[str, str] = {}
    all_url_occurrences = 0

    for p in file_list:
        txt = p.read_text(encoding="utf-8")
        urls = extract_pstatic_urls(txt)
        if not urls:
            continue
        file_texts[p] = txt
        all_url_occurrences += len(urls)
        for u in urls:
            canon = canonicalize_url(u)
            prev = canonical_to_sample.get(canon)
            # Prefer non-thumbnail sample URL when choosing download source
            if prev is None or ("type=w2" in prev.lower() and "type=w2" not in u.lower()):
                canonical_to_sample[canon] = u

    if not canonical_to_sample:
        return {
            "files_scanned": len(file_list),
            "files_modified": 0,
            "unique_urls": 0,
            "cached": 0,
            "uploaded": 0,
            "existing_r2": 0,
            "failed": 0,
            "orig_bytes": 0,
            "out_bytes": 0,
            "failures": [],
        }

    cache_lock = threading.Lock()
    cache = load_cache()
    public_map: Dict[str, str] = {}
    to_process: List[Tuple[str, str]] = []
    cached_hits = 0

    for canon, sample_url in canonical_to_sample.items():
        if canon in cache:
            public_map[canon] = cache[canon]
            cached_hits += 1
        else:
            to_process.append((canon, sample_url))

    if dry_run:
        return {
            "dry_run": True,
            "files_scanned": len(file_list),
            "files_with_pstatic": len(file_texts),
            "url_occurrences": all_url_occurrences,
            "unique_urls": len(canonical_to_sample),
            "cached": cached_hits,
            "to_upload": len(to_process),
        }

    uploaded = 0
    existing_r2 = 0
    failed = 0
    orig_bytes_total = 0
    out_bytes_total = 0
    failures: List[Tuple[str, str]] = []
    new_cache_entries = 0

    if to_process:
        cfg = get_r2_config()
        s3 = boto3.client(
            "s3",
            endpoint_url=cfg["endpoint_url"],
            aws_access_key_id=cfg["access_key_id"],
            aws_secret_access_key=cfg["secret_access_key"],
            region_name="auto",
            config=Config(max_pool_connections=max(16, workers * 2), retries={"max_attempts": 3}),
        )
        bucket = cfg["bucket"]
        pub_base = cfg["public_base_url"]

        def _worker(canon: str, sample_url: str) -> Tuple[str, Optional[str], str, int, int, str]:
            # Check if deterministic .webp or .gif already exists on R2
            for ext in ("webp", "gif"):
                k = make_object_key(canon, ext)
                if _head_exists(s3, bucket, k):
                    return canon, f"{pub_base}/{k}", "existing", 0, 0, ""

            raw, _ctype = download_image(sample_url)
            payload, ext, content_type = convert_to_webp_or_gif(raw)
            key = make_object_key(canon, ext)
            s3.put_object(
                Bucket=bucket,
                Key=key,
                Body=payload,
                ContentType=content_type,
                CacheControl=CACHE_CONTROL,
            )
            return canon, f"{pub_base}/{key}", "uploaded", len(raw), len(payload), ""

        done = 0
        total_todo = len(to_process)
        with ThreadPoolExecutor(max_workers=max(1, workers)) as ex:
            future_map = {ex.submit(_worker, c, u): (c, u) for c, u in to_process}
            for fut in as_completed(future_map):
                canon, sample_url = future_map[fut]
                done += 1
                try:
                    c_out, pub_url, status, n_in, n_out, _ = fut.result()
                    if pub_url:
                        with cache_lock:
                            cache[c_out] = pub_url
                            public_map[c_out] = pub_url
                            new_cache_entries += 1
                            if new_cache_entries % 50 == 0:
                                save_cache(cache)
                        if status == "uploaded":
                            uploaded += 1
                            orig_bytes_total += n_in
                            out_bytes_total += n_out
                        else:
                            existing_r2 += 1
                except Exception as exc:
                    failed += 1
                    if len(failures) < 30:
                        failures.append((sample_url, str(exc)[:180]))
                if done % 100 == 0 or done == total_todo:
                    pct = (done / total_todo) * 100
                    print(
                        f"  [{done}/{total_todo} {pct:5.1f}%] uploaded={uploaded} existing={existing_r2} "
                        f"failed={failed} in={orig_bytes_total/1e6:.1f}MB out={out_bytes_total/1e6:.1f}MB",
                        flush=True,
                    )

        with cache_lock:
            save_cache(cache)

    # Rewrite markdown files atomically (only replacing successfully migrated URLs)
    files_modified = 0
    replaced_count = 0

    def _replace_match(m: re.Match) -> str:
        nonlocal replaced_count
        raw = m.group(0)
        suffix = ""
        core = raw
        while core and core[-1] in ",;":
            suffix = core[-1] + suffix
            core = core[:-1]
        if not is_pstatic_url(core):
            return raw
        canon = canonicalize_url(core)
        dest = public_map.get(canon)
        if not dest:
            return raw
        replaced_count += 1
        return dest + suffix

    for p, txt in file_texts.items():
        new_txt = URL_RE.sub(_replace_match, txt)
        if new_txt != txt:
            tmp = p.with_suffix(p.suffix + ".tmp")
            tmp.write_text(new_txt, encoding="utf-8")
            os.replace(tmp, p)
            files_modified += 1

    return {
        "files_scanned": len(file_list),
        "files_with_pstatic": len(file_texts),
        "files_modified": files_modified,
        "replaced_occurrences": replaced_count,
        "unique_urls": len(canonical_to_sample),
        "cached": cached_hits,
        "uploaded": uploaded,
        "existing_r2": existing_r2,
        "failed": failed,
        "orig_bytes": orig_bytes_total,
        "out_bytes": out_bytes_total,
        "failures": failures,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Migrate Naver pstatic.net images to Cloudflare R2 WebP CDN")
    parser.add_argument(
        "--scope",
        choices=["indexed", "rewritten", "indexed-and-rewritten", "all"],
        default="indexed-and-rewritten",
    )
    parser.add_argument("--files", nargs="+", help="Explicit markdown file path(s)")
    parser.add_argument("--limit", type=int, help="Limit number of markdown files scanned")
    parser.add_argument("--workers", type=int, default=10, help="Concurrent download/upload workers")
    parser.add_argument("--dry-run", action="store_true", help="Count images without downloading or uploading")
    args = parser.parse_args()

    files = select_files_by_scope(args.scope, args.files)
    t0 = time.monotonic()
    print(f"=== R2 Image Migration | scope={args.scope} | files={len(files)} | limit={args.limit} | workers={args.workers} | dry_run={args.dry_run} ===", flush=True)
    res = migrate_markdown_files(files, workers=args.workers, dry_run=args.dry_run, limit=args.limit)
    elapsed = time.monotonic() - t0
    print("\n=== Summary ===")
    for k, v in res.items():
        if k == "failures":
            continue
        print(f"  {k}: {v}")
    if not args.dry_run:
        in_mb = float(res["orig_bytes"]) / (1024 * 1024)
        out_mb = float(res["out_bytes"]) / (1024 * 1024)
        ratio = (1 - out_mb / in_mb) * 100 if in_mb > 0 else 0.0
        print(f"  size: {in_mb:.2f} MiB -> {out_mb:.2f} MiB ({ratio:.1f}% saved)")
    print(f"  elapsed_s: {elapsed:.1f}")
    failures = res.get("failures") or []
    if failures:
        print(f"\nSample failures ({len(failures)} recorded):")
        for url, err in failures[:15]:
            print(f"  - {url} :: {err}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
