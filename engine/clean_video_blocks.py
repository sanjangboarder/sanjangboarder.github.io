#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Idempotent cleaner for Naver Blog video-link cards and standalone Korean
missing-video lead-in lines in src/content/posts/.

- Never modifies YAML frontmatter.
- Excludes Samples/ and .deleted/ directories.
- Removes balanced <div class="video-link-card ...">...</div> blocks.
- Removes only strict, short, single-sentence standalone Korean lead-in lines
  pointing to an absent embedded video clip (prints every removed line).
"""
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent / "src" / "content" / "posts"

CARD_OPEN_RE = re.compile(
    r'<div\b[^>]*class=["\'][^"\']*\bvideo-link-card\b[^"\']*["\'][^>]*>',
    re.IGNORECASE,
)
DIV_TOKEN_RE = re.compile(r'<div\b|</div>', re.IGNORECASE)

SKIP_KO_WORDS = (
    "유튜브",
    "youtube",
    "영상의 기온",
    "영상 기온",
    "영상 편집",
    "영상 통화",
    "영상 시청",
    "블랙박스",
    "4k",
)

KO_LEADIN_RE = re.compile(
    r'^(?:자\s*)?(?:간단히\s*)?(?:아래\s*)?(?:[^\n.!?]{0,40})?'
    r'(?:동?영상으로(?:도)?|아래\s*동?영상을?|동?영상을\s*통해서?)\s*'
    r'[^\n.!?]{0,55}'
    r'(?:담았|담아봤|담아놨|찍었|찍어봤|찍어놨|확인|참고|보시|보세요|보실|남겼|올려|준비)'
    r'[^\n]{0,20}$'
)


def split_frontmatter(text: str):
    m = re.match(r'^(---\r?\n[\s\S]*?\r?\n---\r?\n?)([\s\S]*)$', text)
    if m:
        return m.group(1), m.group(2)
    return "", text


def is_blank_or_zwsp(line: str) -> bool:
    return line.replace("\u200b", "").strip() == ""


def remove_video_cards(body: str):
    removed = 0
    out_parts = []
    pos = 0

    while True:
        m = CARD_OPEN_RE.search(body, pos)
        if not m:
            out_parts.append(body[pos:])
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
            # Unbalanced div — do not cut blindly
            out_parts.append(body[pos:m.end()])
            pos = m.end()
            continue

        # Expand to consume full line(s) and directly adjacent zwsp-only lines
        prefix = body[pos:start]
        # Strip trailing spaces on the line before card open
        prefix_lines = prefix.splitlines(keepends=True)
        while prefix_lines and is_blank_or_zwsp(prefix_lines[-1]) and "\u200b" in prefix_lines[-1]:
            prefix_lines.pop()
        if prefix_lines and prefix_lines[-1].strip() == "":
            # keep at most one blank line separator later
            pass
        out_parts.append("".join(prefix_lines))

        suffix_start = end
        # Consume rest of closing line
        nl = body.find("\n", suffix_start)
        if nl != -1 and body[suffix_start:nl].strip() == "":
            suffix_start = nl + 1
        # Consume immediately following zwsp-only lines
        while True:
            nl2 = body.find("\n", suffix_start)
            if nl2 == -1:
                if suffix_start < len(body) and "\u200b" in body[suffix_start:] and is_blank_or_zwsp(body[suffix_start:]):
                    suffix_start = len(body)
                break
            seg = body[suffix_start:nl2]
            if "\u200b" in seg and is_blank_or_zwsp(seg):
                suffix_start = nl2 + 1
            elif seg.strip() == "":
                # Peek ahead: only drop blank line if followed by a zwsp-only line
                nl3 = body.find("\n", nl2 + 1)
                nxt = body[nl2 + 1:nl3] if nl3 != -1 else body[nl2 + 1:]
                if "\u200b" in nxt and is_blank_or_zwsp(nxt):
                    suffix_start = nl2 + 1
                    continue
                break
            else:
                break

        pos = suffix_start
        removed += 1

    return "".join(out_parts), removed


def remove_ko_leadin_lines(body: str):
    lines = body.splitlines(keepends=True)
    kept = []
    removed_lines = []

    for line in lines:
        s = line.replace("\u200b", "").strip()
        low = s.lower()
        should_remove = False
        if (
            s
            and len(s) <= 85
            and not any(w in low for w in SKIP_KO_WORDS)
            # Single sentence check (ignore ellipsis '..' / '...')
            and not re.search(r'(?<!\.)[.!?](?!\.)\s+\S', s)
            and KO_LEADIN_RE.match(s)
        ):
            should_remove = True

        if should_remove:
            removed_lines.append(s)
            continue
        kept.append(line)

    return "".join(kept), removed_lines


def main():
    modified_files = 0
    total_cards = 0
    total_ko_lines = 0
    removed_ko_samples = []

    for path in sorted(BASE_DIR.rglob("*.md")):
        rel_parts = path.relative_to(BASE_DIR).parts
        if "Samples" in rel_parts or ".deleted" in rel_parts:
            continue
        is_en = "en" in rel_parts

        original = path.read_text(encoding="utf-8", errors="ignore")
        fm, body = split_frontmatter(original)

        new_body, cards_removed = remove_video_cards(body)
        ko_removed = []
        if not is_en:
            new_body, ko_removed = remove_ko_leadin_lines(new_body)

        if cards_removed > 0 or ko_removed:
            new_body = re.sub(r'\n{3,}', '\n\n', new_body)
            new_text = fm + new_body
            if new_text != original:
                path.write_text(new_text, encoding="utf-8")
                modified_files += 1
                total_cards += cards_removed
                total_ko_lines += len(ko_removed)
                for l in ko_removed:
                    removed_ko_samples.append((str(path.relative_to(BASE_DIR)), l))

    print(f"Modified files: {modified_files}")
    print(f"Video cards removed: {total_cards}")
    print(f"KO standalone video lead-in lines removed: {total_ko_lines}")
    for rel, line in removed_ko_samples:
        print(f"  - [{rel[:55]}] {line}")


if __name__ == "__main__":
    main()
