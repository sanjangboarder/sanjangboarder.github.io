#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Repair broken/corrupted Naver `pstatic.net` image URLs in English posts
(`src/content/posts/en/**/*.md`) using their paired Korean (`ko`) posts'
migrated Cloudflare R2 WebP URLs (`https://img.sanjangboarder.com/posts/...`).

Matching priority for each broken EN body image URL occurrence:
1. High-similarity fuzzy match (`difflib.SequenceMatcher >= 0.72`) against the
   paired KO post's original `pstatic.net` URLs (reverse-mapped via
   `engine/data/r2_image_map.json`).
2. Exact 1:1 positional match when EN and KO body image counts are equal.
3. Evenly-spaced non-duplicate KO R2 fallback for pure LLM placeholder URLs
   (e.g. `a1b2c3d4e5.JPEG`).

Frontmatter `thumbnail:` `pstatic.net` URLs are replaced with the paired KO
frontmatter `thumbnail:` R2 URL (or the first R2 URL in the KO body).
"""

from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ENGINE_DIR = Path(__file__).resolve().parent
REPO_DIR = ENGINE_DIR.parent
POSTS_DIR = REPO_DIR / "src" / "content" / "posts"
CACHE_PATH = ENGINE_DIR / "data" / "r2_image_map.json"

LOGNO_RE = re.compile(r"_(\d{10,13})_")
FM_SPLIT_RE = re.compile(r"^(---\r?\n.*?\r?\n---\r?\n)(.*)$", re.DOTALL)
PSTATIC_RE = re.compile(r'https?://[^\s)"\'<>\\]*pstatic\.net[^\s)"\'<>\\]*', re.IGNORECASE)
ANY_IMG_RE = re.compile(
    r'https?://(?:img\.sanjangboarder\.com|[^\s)"\'<>\\]*pstatic\.net)[^\s)"\'<>\\]*',
    re.IGNORECASE,
)
THUMB_LINE_RE = re.compile(r'^(\s*thumbnail:\s*["\']?)([^"\'\r\n]+)(["\']?\s*)$', re.MULTILINE)


def _strip_trailing_punct(url: str) -> Tuple[str, str]:
    suffix = ""
    core = url
    while core and core[-1] in ",;":
        suffix = core[-1] + suffix
        core = core[:-1]
    return core, suffix


def _split_frontmatter(text: str) -> Tuple[str, str]:
    m = FM_SPLIT_RE.match(text)
    if not m:
        return "", text
    return m.group(1), m.group(2)


def _is_r2(url: str) -> bool:
    return url.startswith("https://img.sanjangboarder.com/")


def _is_pstatic(url: str) -> bool:
    return "pstatic.net" in url.lower()


def _load_reverse_map(cache_path: Path = CACHE_PATH) -> Dict[str, str]:
    if not cache_path.is_file():
        return {}
    data = json.loads(cache_path.read_text(encoding="utf-8"))
    rev: Dict[str, str] = {}
    if isinstance(data, dict):
        for orig_canon, r2_url in data.items():
            if isinstance(r2_url, str) and _is_r2(r2_url):
                rev[r2_url] = str(orig_canon)
    return rev


def _pick_ko_thumbnail_r2(kfm: str, k_imgs: List[str]) -> Optional[str]:
    m = THUMB_LINE_RE.search(kfm)
    if m:
        cand = m.group(2).strip()
        if _is_r2(cand):
            return cand
    return k_imgs[0] if k_imgs else None


def _fuzzy_match(broken_url: str, k_imgs: List[str], r2_to_orig: Dict[str, str], threshold: float = 0.72) -> Tuple[Optional[str], float]:
    target = broken_url.split("?")[0]
    best_url: Optional[str] = None
    best_ratio = 0.0
    for ku in k_imgs:
        orig_k = r2_to_orig.get(ku, ku).split("?")[0]
        r = difflib.SequenceMatcher(None, target, orig_k).ratio()
        if r > best_ratio:
            best_ratio = r
            best_url = ku
    if best_ratio >= threshold and best_url:
        return best_url, best_ratio
    return None, best_ratio


def _evenly_spaced_fallback(
    idx: int,
    e_total: int,
    k_imgs: List[str],
    used_r2: set,
) -> str:
    target = round(idx * (len(k_imgs) - 1) / max(1, e_total - 1)) if len(k_imgs) > 1 else 0
    target = max(0, min(len(k_imgs) - 1, target))
    if k_imgs[target] not in used_r2:
        return k_imgs[target]
    # Search outward from target for an unused KO R2 image
    for dist in range(1, len(k_imgs)):
        for cand_i in (target - dist, target + dist):
            if 0 <= cand_i < len(k_imgs) and k_imgs[cand_i] not in used_r2:
                return k_imgs[cand_i]
    return k_imgs[target]


def repair_en_images(dry_run: bool = False) -> Dict[str, object]:
    r2_to_orig = _load_reverse_map()

    ko_by_log: Dict[str, Path] = {}
    en_targets: List[Tuple[str, Path]] = []

    for p in sorted(POSTS_DIR.rglob("*.md")):
        if "Samples" in p.parts or ".deleted" in p.parts:
            continue
        m = LOGNO_RE.search(p.name)
        log_no = m.group(1) if m else ""
        if "/en/" not in p.as_posix():
            if log_no:
                ko_by_log[log_no] = p
        else:
            txt = p.read_text(encoding="utf-8", errors="ignore")
            if PSTATIC_RE.search(txt):
                en_targets.append((log_no, p))

    stats = {
        "dry_run": dry_run,
        "en_files_scanned": len(en_targets),
        "files_repaired": 0,
        "fm_thumb": 0,
        "fuzzy_high": 0,
        "exact_pos": 0,
        "positional_fallback": 0,
        "unresolved": 0,
    }
    unresolved_samples: List[Tuple[str, str]] = []

    for log_no, ep in en_targets:
        kp = ko_by_log.get(log_no)
        if not kp:
            cnt = len(PSTATIC_RE.findall(ep.read_text(encoding="utf-8", errors="ignore")))
            stats["unresolved"] += cnt
            if len(unresolved_samples) < 15:
                unresolved_samples.append((ep.name, "no_ko_pair"))
            continue

        etxt = ep.read_text(encoding="utf-8")
        ktxt = kp.read_text(encoding="utf-8")
        efm, ebody = _split_frontmatter(etxt)
        kfm, kbody = _split_frontmatter(ktxt)

        k_body_r2 = [
            _strip_trailing_punct(u)[0]
            for u in ANY_IMG_RE.findall(kbody)
            if _is_r2(_strip_trailing_punct(u)[0])
        ]

        changed = False
        new_efm = efm
        if PSTATIC_RE.search(efm):
            ko_thumb = _pick_ko_thumbnail_r2(kfm, k_body_r2)
            if ko_thumb:
                def _sub_thumb(mm: re.Match) -> str:
                    val = mm.group(2).strip()
                    if _is_pstatic(val):
                        stats["fm_thumb"] += 1
                        return f"{mm.group(1)}{ko_thumb}{mm.group(3)}"
                    return mm.group(0)

                new_efm = THUMB_LINE_RE.sub(_sub_thumb, efm)
                if new_efm != efm:
                    changed = True
                # Handle any rare non-thumbnail pstatic URL inside frontmatter
                if PSTATIC_RE.search(new_efm):
                    new_efm = PSTATIC_RE.sub(lambda _m: ko_thumb, new_efm)
                    stats["fm_thumb"] += 1
                    changed = True
            else:
                cnt = len(PSTATIC_RE.findall(efm))
                stats["unresolved"] += cnt
                if len(unresolved_samples) < 15:
                    unresolved_samples.append((ep.name, "fm_no_ko_r2_thumb"))

        e_raw_matches = list(ANY_IMG_RE.finditer(ebody))
        e_cores = [_strip_trailing_punct(m.group(0))[0] for m in e_raw_matches]
        used_r2 = {u for u in e_cores if _is_r2(u)}

        replacements: Dict[int, str] = {}
        for idx, core in enumerate(e_cores):
            if not _is_pstatic(core):
                continue
            if not k_body_r2:
                stats["unresolved"] += 1
                if len(unresolved_samples) < 15:
                    unresolved_samples.append((ep.name, f"body_no_ko_r2:{core[:60]}"))
                continue

            # 1. High-similarity fuzzy match against paired KO original URLs
            chosen, _ratio = _fuzzy_match(core, k_body_r2, r2_to_orig, threshold=0.72)
            if chosen:
                stats["fuzzy_high"] += 1
            # 2. Exact 1:1 positional match when counts are identical
            elif len(e_cores) == len(k_body_r2) and idx < len(k_body_r2):
                chosen = k_body_r2[idx]
                stats["exact_pos"] += 1
            # 3. Evenly-spaced non-duplicate KO R2 fallback (pure LLM placeholders)
            else:
                chosen = _evenly_spaced_fallback(idx, len(e_cores), k_body_r2, used_r2)
                stats["positional_fallback"] += 1

            used_r2.add(chosen)
            replacements[idx] = chosen

        if replacements:
            counter = {"i": 0}

            def _sub_body(mm: re.Match) -> str:
                cur = counter["i"]
                counter["i"] += 1
                raw = mm.group(0)
                _core, suffix = _strip_trailing_punct(raw)
                rep = replacements.get(cur)
                if rep is None:
                    return raw
                return rep + suffix

            new_ebody = ANY_IMG_RE.sub(_sub_body, ebody)
            if new_ebody != ebody:
                changed = True
        else:
            new_ebody = ebody

        if changed:
            stats["files_repaired"] += 1
            if not dry_run:
                tmp = ep.with_suffix(ep.suffix + ".tmp")
                tmp.write_text(new_efm + new_ebody, encoding="utf-8")
                os.replace(tmp, ep)

    stats["unresolved_samples"] = unresolved_samples
    return stats


def main() -> int:
    parser = argparse.ArgumentParser(description="Repair broken EN post pstatic.net image URLs using paired KO R2 WebP URLs")
    parser.add_argument("--dry-run", action="store_true", help="Preview repair statistics without modifying files")
    args = parser.parse_args()

    res = repair_en_images(dry_run=args.dry_run)
    print("=== EN Broken Image Repair Summary ===")
    for k, v in res.items():
        if k == "unresolved_samples":
            continue
        print(f"  {k}: {v}")
    samples = res.get("unresolved_samples") or []
    if samples:
        print(f"\nUnresolved samples ({len(samples)}):")
        for fn, reason in samples:
            print(f"  - {fn}: {reason}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
