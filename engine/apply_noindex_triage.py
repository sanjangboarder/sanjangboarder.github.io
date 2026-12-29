# -*- coding: utf-8 -*-
"""
Apply noindex triage across Korean blog posts in `src/content/posts/`.
- Korean posts with `rewritten: true` -> ensure `noindex: false`.
- Other Korean posts -> ensure `noindex: true` (never creates duplicate YAML keys).
- English posts (`src/content/posts/en/`), `Samples/`, and `.deleted/` are untouched.
Idempotent.
"""
import re
import sys
from pathlib import Path

if sys.stdout.encoding != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE_DIR = Path(__file__).resolve().parent.parent / "src" / "content" / "posts"


def set_frontmatter_bool(fm_text: str, key: str, value: bool) -> str:
    val_str = "true" if value else "false"
    pattern = re.compile(rf"^(\s*{re.escape(key)}\s*:\s*).*$", re.MULTILINE)
    if pattern.search(fm_text):
        return pattern.sub(rf"\g<1>{val_str}", fm_text, count=1)
    return fm_text.rstrip() + f"\n{key}: {val_str}"


def main() -> None:
    ko_rewritten_indexed = 0
    ko_archive_noindexed = 0
    ko_updated = 0
    en_count = 0

    for fp in sorted(BASE_DIR.rglob("*.md")):
        rel_parts = fp.relative_to(BASE_DIR).parts
        if "Samples" in rel_parts or ".deleted" in rel_parts:
            continue
        if "en" in rel_parts:
            en_count += 1
            continue

        raw = fp.read_text(encoding="utf-8", errors="ignore")
        m = re.match(r"^(---\r?\n)([\s\S]*?)(\r?\n---\r?\n)([\s\S]*)$", raw)
        if not m:
            continue

        open_delim, fm_text, close_delim, body = m.group(1), m.group(2), m.group(3), m.group(4)
        is_rewritten = bool(re.search(r"^\s*rewritten:\s*true\b", fm_text, re.MULTILINE | re.IGNORECASE))

        if is_rewritten:
            new_fm = set_frontmatter_bool(fm_text, "noindex", False)
            ko_rewritten_indexed += 1
        else:
            new_fm = set_frontmatter_bool(fm_text, "noindex", True)
            ko_archive_noindexed += 1

        if new_fm != fm_text:
            fp.write_text(open_delim + new_fm + close_delim + body, encoding="utf-8")
            ko_updated += 1

    print(f"KO rewritten (noindex: false): {ko_rewritten_indexed}")
    print(f"KO archive  (noindex: true) : {ko_archive_noindexed}")
    print(f"KO files modified           : {ko_updated}")
    print(f"EN posts untouched (indexed): {en_count}")


if __name__ == "__main__":
    main()
