#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Idempotent converter migrating all .map-card blocks in src/content/posts/
from Naver Maps links to canonical Google Maps search URLs.

- Never modifies YAML frontmatter.
- Excludes Samples/ and .deleted/ directories.
- Uses balanced <div> / </div> scanning.
- Fixes broken target="\\_blank", missing rel="noopener noreferrer", and empty queries.
"""
import re
import urllib.parse
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent / "src" / "content" / "posts"

CARD_OPEN_RE = re.compile(
    r'<div\b[^>]*class=["\'][^"\']*\bmap-card\b[^"\']*["\'][^>]*>',
    re.IGNORECASE,
)
DIV_TOKEN_RE = re.compile(r'<div\b|</div>', re.IGNORECASE)
NAME_RE = re.compile(r'<div\b[^>]*class=["\']map-name["\'][^>]*>([\s\S]*?)</div>', re.IGNORECASE)
ADDR_RE = re.compile(r'<div\b[^>]*class=["\']map-addr["\'][^>]*>([\s\S]*?)</div>', re.IGNORECASE)
BTN_RE = re.compile(r'<a\b[^>]*class=["\'][^"\']*\bmap-btn\b[^"\']*["\'][^>]*>[\s\S]*?</a>', re.IGNORECASE)


def split_frontmatter(text: str):
    m = re.match(r'^(---\r?\n[\s\S]*?\r?\n---\r?\n?)([\s\S]*)$', text)
    if m:
        return m.group(1), m.group(2)
    return "", text


def strip_tags(s: str) -> str:
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', s)).strip()


def convert_cards(body: str, is_en: bool):
    updated = 0
    skipped = 0
    out = []
    pos = 0
    label = "View on Google Maps" if is_en else "구글 지도로 보기"

    while True:
        m = CARD_OPEN_RE.search(body, pos)
        if not m:
            out.append(body[pos:])
            break

        start = m.start()
        depth = 0
        end = None
        for tok in DIV_TOKEN_RE.finditer(body, start):
            if tok.group(0).lower().startswith("</"):
                depth -= 1
                if depth == 0:
                    end = tok.end()
                    break
            else:
                depth += 1

        if end is None:
            out.append(body[pos:m.end()])
            pos = m.end()
            skipped += 1
            continue

        block = body[start:end]
        nm = NAME_RE.search(block)
        ad = ADDR_RE.search(block)
        name = strip_tags(nm.group(1)) if nm else ""
        addr = strip_tags(ad.group(1)) if ad else ""

        if not name and not addr:
            out.append(body[pos:end])
            pos = end
            skipped += 1
            continue

        if addr and name.lower() not in addr.lower():
            query = f"{name} {addr}".strip()
        else:
            query = addr or name

        gmap_url = f"https://www.google.com/maps/search/?api=1&amp;query={urllib.parse.quote_plus(query)}"
        new_anchor = f'<a href="{gmap_url}" target="_blank" rel="noopener noreferrer" class="map-btn">{label}</a>'

        new_block, count = BTN_RE.subn(new_anchor, block, count=1)
        if count == 0:
            out.append(body[pos:end])
            pos = end
            skipped += 1
            continue

        out.append(body[pos:start])
        out.append(new_block)
        if new_block != block:
            updated += 1
        pos = end

    return "".join(out), updated, skipped


def main():
    modified_files = 0
    en_cards = 0
    ko_cards = 0
    total_skipped = 0

    for path in sorted(BASE_DIR.rglob("*.md")):
        rel_parts = path.relative_to(BASE_DIR).parts
        if "Samples" in rel_parts or ".deleted" in rel_parts:
            continue
        is_en = "en" in rel_parts

        original = path.read_text(encoding="utf-8", errors="ignore")
        if "map-card" not in original:
            continue

        fm, body = split_frontmatter(original)
        new_body, updated, skipped = convert_cards(body, is_en)
        total_skipped += skipped

        if updated > 0 and (fm + new_body) != original:
            path.write_text(fm + new_body, encoding="utf-8")
            modified_files += 1
            if is_en:
                en_cards += updated
            else:
                ko_cards += updated

    print(f"Modified files: {modified_files}")
    print(f"Cards updated : {en_cards + ko_cards} (EN={en_cards}, KO={ko_cards})")
    print(f"Cards skipped : {total_skipped}")


if __name__ == "__main__":
    main()
