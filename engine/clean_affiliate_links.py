# -*- coding: utf-8 -*-
"""
Clean all affiliate links (Naver Shopping Connect / BrandConnect, Coupang Partners,
and AliExpress affiliate links) and obsolete affiliate-commission disclosures
from `src/content/posts/**/*.md` (excluding `Samples/` and `.deleted/`).
Idempotent and preserves non-affiliate content and FTC free-sample notices.
"""
import re
import sys
from pathlib import Path

if sys.stdout.encoding != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE_DIR = Path(__file__).resolve().parent.parent / "src" / "content" / "posts"

AFFILIATE_HOST_PATTERN = r"(?:brandconnect\.naver\.com|link\.coupang\.com|coupa\.ng|s\.click\.aliexpress\.com|a\.aliexpress\.com)"
AFFILIATE_HOST_RE = re.compile(AFFILIATE_HOST_PATTERN, re.IGNORECASE)

# URL regex tolerating escaped underscores `\_` inside markdown URLs
AFFILIATE_URL_RE = re.compile(
    rf"https?://(?:www\.)?{AFFILIATE_HOST_PATTERN}(?:[^\s)\]>]|\\_)*",
    re.IGNORECASE,
)

# Markdown link pointing to an affiliate URL: [label](affiliate_url)
# Handles nested bold/brackets minimally without spanning across blank lines
AFFILIATE_MD_LINK_RE = re.compile(
    rf"\[((?:[^\[\]\n]|\*\*[^*\n]*\*\*)*?)\]\(\s*https?://(?:www\.)?{AFFILIATE_HOST_PATTERN}(?:[^\s)\n]|\\_)*\s*\)",
    re.IGNORECASE,
)

# Standalone markdown link or angle-bracket URL or bare URL line (with optional label/emoji/bold)
STANDALONE_PREFIX_RE = re.compile(
    r"^[ \t]*(?:[-*•👉🔗🛒▶📌✅🔥💡]+\s*|\*\*\s*)?(?:(?:바로\s*가기|구매\s*링크|제품\s*링크|할인\s*링크|기획전\s*바로\s*가기|구입처|링크|구매처|상품\s*보기|최저가\s*보기|연말\s*브랜드\s*기획전\s*바로\s*가기|할인코드\s*적용\s*링크)\s*[:：\-]?\s*)?(?:\*\*\s*)?$",
    re.IGNORECASE,
)

# Obsolete affiliate-commission disclosure patterns (NOT FTC free-sample notices)
DISCLOSURE_RE = re.compile(
    r"(?:"
    r"네이버\s*쇼핑\s*커넥트\s*활동|"
    r"쿠팡\s*파트너스\s*활동|"
    r"알리\s*익스프레스\s*어필리에이트|"
    r"어필리에이트\s*활동(?:의\s*일환으로|을\s*통해)|"
    r"수수료를\s*제공\s*받(?:을\s*수\s*있)?습니다"
    r")",
    re.IGNORECASE,
)


def _strip_bc_multiline_blocks(body: str) -> tuple[str, int]:
    """Remove broken multi-line BrandConnect cards cleanly line-by-line."""
    lines = body.splitlines()
    out: list[str] = []
    removed = 0
    i = 0
    while i < len(lines):
        line = lines[i]
        if "brandconnect.naver.com" in line.lower() and "naver.me]" in line.lower():
            # Walk backward inside `out` to find opening `[` within last 15 lines
            open_idx = None
            for back in range(1, min(len(out) + 1, 16)):
                cand = out[-back].strip()
                if cand.startswith("[") and (
                    cand == "["
                    or cand.startswith("[![")
                    or cand.startswith("[<img")
                    or ("shop-phinf.pstatic.net" in cand)
                ):
                    open_idx = len(out) - back
                    break
                # Stop if we hit a normal prose paragraph that clearly belongs to article text
                if cand == "---":
                    break
            if open_idx is not None:
                block_text = "\n".join(out[open_idx:] + [line])
                if (
                    "shop-phinf" in block_text
                    or "## " in block_text
                    or "naver.me]" in block_text
                    or "<img" in block_text
                ):
                    del out[open_idx:]
                    removed += 1
                    i += 1
                    continue
        out.append(line)
        i += 1
    return "\n".join(out), removed


def _clean_description(desc: str, cleaned_body: str) -> tuple[str, bool]:
    """Clean raw affiliate URLs and obsolete commission disclosures from description."""
    orig = desc
    d = desc

    # Strip obsolete commission disclosure sentences/quotes inside description
    if DISCLOSURE_RE.search(d):
        # Remove quoted sentence containing disclosure (e.g. &quot;...수수료를 제공받을 수 있습니다.&quot; or "...")
        d = re.sub(
            r'(?:&quot;|"|\')[^"\']{0,220}?(?:네이버\s*쇼핑\s*커넥트\s*활동|쿠팡\s*파트너스\s*활동|알리\s*익스프레스\s*어필리에이트|어필리에이트\s*활동|수수료를\s*제공\s*받)[^"\']{0,140}?(?:&quot;|"|\')\s*',
            " ",
            d,
            flags=re.IGNORECASE,
        )
        # Also remove unquoted sentence containing disclosure
        d = re.sub(
            r'[^.!?。\n]{0,200}?(?:네이버\s*쇼핑\s*커넥트\s*활동|쿠팡\s*파트너스\s*활동|알리\s*익스프레스\s*어필리에이트|어필리에이트\s*활동|수수료를\s*제공\s*받)[^.!?。\n]{0,100}[.!?。]?\s*',
            " ",
            d,
            flags=re.IGNORECASE,
        )

    # Remove any affiliate URLs inside description
    if AFFILIATE_HOST_RE.search(d):
        d = AFFILIATE_URL_RE.sub("", d)
        d = re.sub(r"<>\s*", "", d)

    d = re.sub(r"\s+", " ", d).strip()

    # Check if we need to rebuild a short description
    if d != orig and len(d) < 55:
        plain = re.sub(r"<[^>]+>", " ", cleaned_body)
        plain = re.sub(r"!\[[^\]]*\]\([^\)]+\)", " ", plain)
        plain = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", plain)
        plain = re.sub(r"https?://\S+", " ", plain)
        plain = re.sub(r"[#*`_~>|]+", " ", plain)
        plain = re.sub(r"\s+", " ", plain).strip()
        if len(plain) >= 55:
            snippet = plain[:150].rsplit(" ", 1)[0].strip() if len(plain) > 150 else plain
            d = snippet
        elif len(plain) > len(d):
            d = plain

    # Ensure YAML safety inside double quotes
    d = d.replace("\\", "\\\\").replace("\n", " ").replace("\r", "").replace('"', "'").strip()
    return d, (d != orig)


def _clean_body(body: str) -> tuple[str, dict]:
    stats = {"bc_blocks": 0, "aff_lines": 0, "aff_inline": 0, "disclosures": 0}

    # 1. Remove multi-line broken BrandConnect cards
    body, bc_cnt = _strip_bc_multiline_blocks(body)
    stats["bc_blocks"] += bc_cnt

    # 2. Line-by-line cleanup for remaining affiliate links & commission disclosures
    new_lines: list[str] = []
    for raw_line in body.splitlines():
        line = raw_line
        stripped = line.strip()

        # Skip empty lines for matching, keep them for spacing
        if not stripped:
            new_lines.append("")
            continue

        # Check standalone obsolete commission disclosure lines
        if DISCLOSURE_RE.search(stripped) and "무상" not in stripped and "free of charge" not in stripped.lower():
            # If line is short disclosure quote/sentence, remove it
            if len(stripped) <= 220 or stripped.startswith((">", '"', "'", "※", "*")):
                stats["disclosures"] += 1
                continue
            # Otherwise strip just the disclosure clause
            line = re.sub(
                r'["\']?[^"\'.\n]{0,160}(?:네이버\s*쇼핑\s*커넥트\s*활동|쿠팡\s*파트너스\s*활동|알리\s*익스프레스\s*어필리에이트|어필리에이트\s*활동|수수료를\s*제공\s*받)[^"\'.\n]{0,100}[.!?]?"\s*',
                "",
                line,
                flags=re.IGNORECASE,
            ).strip()
            stats["disclosures"] += 1
            if not line:
                continue

        if not AFFILIATE_HOST_RE.search(line):
            new_lines.append(line)
            continue

        # Case 2a: Line with affiliate markdown link(s)
        # First check if stripping affiliate links/bare URLs/wrapping markdown leaves only prefix/punctuation/emojis
        temp = AFFILIATE_MD_LINK_RE.sub("", line)
        temp = re.sub(r"<\s*" + AFFILIATE_URL_RE.pattern + r"\s*>", "", temp, flags=re.IGNORECASE)
        temp = AFFILIATE_URL_RE.sub("", temp)
        # Clean empty bold/brackets left behind after stripping
        temp_check = re.sub(r"[\*_\[\]<>()|:/\\`'\"]+", " ", temp)
        temp_check = re.sub(r"\s+", " ", temp_check).strip()

        is_pure_link_line = (
            not temp_check
            or bool(STANDALONE_PREFIX_RE.match(temp))
            or len(temp_check) <= 28 and bool(
                re.search(
                    r"(?:바로\s*가기|구매|링크|구입|기획전|상품|할인|최저가|link|buy|shop|order|check\s*price|deal|naver\.me)",
                    temp_check,
                    re.IGNORECASE,
                )
            )
        )
        if is_pure_link_line:
            stats["aff_lines"] += 1
            continue

        # Case 2b: Inline affiliate link inside substantive prose
        def _replace_inline_md(m: re.Match) -> str:
            label = m.group(1).strip()
            clean_label = re.sub(r"^\*\*|\*\*$", "", label).strip()
            if (
                not clean_label
                or clean_label.lower().startswith(("http://", "https://", "link:"))
                or "naver.me" in clean_label.lower()
                or AFFILIATE_HOST_RE.search(clean_label)
            ):
                return ""
            return label

        updated = AFFILIATE_MD_LINK_RE.sub(_replace_inline_md, line)
        updated = re.sub(r"<\s*" + AFFILIATE_URL_RE.pattern + r"\s*>", "", updated, flags=re.IGNORECASE)
        updated = AFFILIATE_URL_RE.sub("", updated)
        # Clean leftover empty `[]()` or double spaces or orphaned bold
        updated = re.sub(r"\[\s*\]\(\s*\)", "", updated)
        updated = re.sub(r"\*\*\s*\*\*", "", updated)
        updated = re.sub(r"\s{2,}", " ", updated).strip()
        stats["aff_inline"] += 1
        if updated:
            new_lines.append(updated)

    cleaned = "\n".join(new_lines)
    # Remove any orphaned empty markdown link remnants if a line became just `**` or `[Link: ...]`
    cleaned = re.sub(r"(?m)^[ \t]*\*\*[ \t]*$", "", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip() + "\n"
    return cleaned, stats


def process_file(fp: Path) -> dict | None:
    raw = fp.read_text(encoding="utf-8", errors="ignore")
    m = re.match(r"^(---\r?\n)([\s\S]*?)(\r?\n---\r?\n)([\s\S]*)$", raw)
    if not m:
        return None

    open_delim, fm_text, close_delim, body = m.group(1), m.group(2), m.group(3), m.group(4)

    # Quick skip if file contains none of the target strings
    low = raw.lower()
    has_target = (
        AFFILIATE_HOST_RE.search(low) is not None
        or DISCLOSURE_RE.search(raw) is not None
    )
    if not has_target:
        return None

    cleaned_body, stats = _clean_body(body)
    desc_changed = False

    # Clean description field in frontmatter if needed
    def _fix_desc_line(dm: re.Match) -> str:
        nonlocal desc_changed
        quote = dm.group(2)
        val = dm.group(3)
        new_val, changed = _clean_description(val, cleaned_body)
        if changed:
            desc_changed = True
            return f'{dm.group(1)}"{new_val}"'
        return dm.group(0)

    new_fm = re.sub(
        r'^(description:\s*)(")([\s\S]*?)"[ \t]*$',
        _fix_desc_line,
        fm_text,
        count=1,
        flags=re.MULTILINE,
    )

    if cleaned_body != body or new_fm != fm_text:
        new_raw = open_delim + new_fm + close_delim + "\n" + cleaned_body.lstrip("\n")
        # Normalize single blank line between frontmatter and body
        fp.write_text(new_raw, encoding="utf-8")
        stats["desc_changed"] = desc_changed
        return stats
    return None


def main() -> None:
    files_changed = 0
    totals = {"bc_blocks": 0, "aff_lines": 0, "aff_inline": 0, "disclosures": 0, "desc_changed": 0}
    still_matched = []

    for fp in sorted(BASE_DIR.rglob("*.md")):
        rel_parts = fp.relative_to(BASE_DIR).parts
        if "Samples" in rel_parts or ".deleted" in rel_parts:
            continue
        res = process_file(fp)
        if res is not None:
            files_changed += 1
            for k in totals:
                totals[k] += int(res.get(k, 0))
        # Verify nothing remains
        txt_low = fp.read_text(encoding="utf-8", errors="ignore").lower()
        if AFFILIATE_HOST_RE.search(txt_low):
            still_matched.append(str(fp.relative_to(BASE_DIR)))

    print(f"Modified files: {files_changed}")
    for k, v in totals.items():
        print(f"  {k}: {v}")
    print(f"Remaining files with affiliate hosts: {len(still_matched)}")
    for s in still_matched[:20]:
        print(f"  LEFT: {s}")


if __name__ == "__main__":
    main()
