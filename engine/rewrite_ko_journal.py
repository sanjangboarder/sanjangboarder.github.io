#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Antigravity CLI (agy) + Gemini Helium batch Web Journal Edition rewriter
for Korean posts in src/content/posts/.

Design principles:
- Deterministic media/map placeholder tokenization (byte-identical restoration).
- Sequential execution (1 post at a time) to stay OOM-safe on low-RAM hosts.
- Option B default: sets rewritten: true while keeping noindex: true untouched.
- 7 automated safety gates; atomic write ONLY after all gates pass.
- Resumable checkpoint saved in engine/data/rewrite_progress.json (gitignored).
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REPO_ROOT = Path(__file__).resolve().parent.parent
POSTS_DIR = REPO_ROOT / "src" / "content" / "posts"
PROGRESS_PATH = REPO_ROOT / "engine" / "data" / "rewrite_progress.json"
AGY_BIN = os.environ.get("AGY_BIN") or shutil.which("agy") or "/home/ubuntu/.local/bin/agy"
AUTO_WAVE_ORDER = ("en-paired", "2025-2026", "2022-2024")

SCHEMA_JSON = json.dumps(
    {
        "type": "object",
        "properties": {
            "description": {"type": "string"},
            "body": {"type": "string"},
        },
        "required": ["description", "body"],
    },
    ensure_ascii=False,
)

MEDIA_DIV_OPEN_RE = re.compile(
    r'<div\b[^>]*class=["\'][^"\']*\b(?:image-grid|single-image|map-card)\b[^"\']*["\'][^>]*>',
    re.IGNORECASE,
)
DIV_TOKEN_RE = re.compile(r'<div\b|</div>', re.IGNORECASE)
PLAIN_MD_IMG_RUN_RE = re.compile(
    r'(?:^[ \t]*!\[[^\]]*\]\([^\)]+\)[ \t]*(?:\r?\n|$))+',
    re.MULTILINE,
)
PLACEHOLDER_RE = re.compile(r'\[\[MEDIA_\d{3}\]\]')

AFFILIATE_HOSTS = (
    "brandconnect.naver.com",
    "link.coupang.com",
    "coupa.ng",
    "s.click.aliexpress.com",
    "a.aliexpress.com",
)
FTC_SRC_KEYWORDS = ("무상 제공", "제공받아", "협찬", "원고료", "체험단", "지원받아")
FTC_DST_KEYWORDS = ("제공받아", "무상 제공", "협찬", "지원받아", "체험단")
SLANG_TOKENS = ("ㅎㅎ", "ㅋㅋ", "ㄷㄷ", "하더라구요", "보심 됩니다")
FORBIDDEN_BODY_TOKENS = (
    *AFFILIATE_HOSTS,
    "video-link-card",
    "map.naver.com",
    "[📸",
    "[📷",
    "안녕하세요 산장보더입니다",
)


def split_frontmatter(text: str) -> Tuple[str, str]:
    m = re.match(r'^(---\r?\n[\s\S]*?\r?\n---\r?\n?)([\s\S]*)$', text)
    if m:
        return m.group(1), m.group(2)
    return "", text


def parse_frontmatter_flags(fm: str) -> Dict[str, str]:
    title_m = re.search(r'^\s*title:\s*"?(.*?)"?\s*$', fm, re.MULTILINE)
    cat_m = re.search(r'^\s*category:\s*"?(.*?)"?\s*$', fm, re.MULTILINE)
    date_m = re.search(r'^\s*date:\s*([0-9-]+)', fm, re.MULTILINE)
    return {
        "title": title_m.group(1) if title_m else "",
        "category": cat_m.group(1) if cat_m else "",
        "date": date_m.group(1) if date_m else "",
        "rewritten": "true" if re.search(r'^\s*rewritten:\s*true\b', fm, re.M | re.I) else "false",
        "noindex": "true" if re.search(r'^\s*noindex:\s*true\b', fm, re.M | re.I) else "false",
    }


def clean_prose_length(text: str) -> int:
    s = re.sub(r'<[^>]+>', ' ', text)
    s = re.sub(r'!\[[^\]]*\]\([^\)]+\)', ' ', s)
    s = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', s)
    s = re.sub(r'\[\[MEDIA_\d{3}\]\]', ' ', s)
    s = re.sub(r'[#*`>_~|\-]+', ' ', s)
    s = re.sub(r'\s+', ' ', s).strip()
    return len(s)


def extract_image_urls(text: str) -> List[str]:
    urls = re.findall(r'<img\b[^>]*\bsrc=["\']([^"\']+)["\']', text, re.IGNORECASE)
    urls += re.findall(r'!\[[^\]]*\]\(([^\)\s]+)(?:\s+"[^"]*")?\)', text)
    return urls


def tokenize_media(body: str) -> Tuple[str, Dict[str, str]]:
    """Replace balanced image-grid/single-image/map-card divs and plain md image runs with [[MEDIA_NNN]]."""
    tokens: Dict[str, str] = {}
    counter = 0

    def next_token(raw_block: str) -> str:
        nonlocal counter
        counter += 1
        key = f"[[MEDIA_{counter:03d}]]"
        tokens[key] = raw_block.strip("\r\n")
        return f"\n\n{key}\n\n"

    # Pass 1: balanced div blocks (image-grid, single-image, map-card)
    out_parts: List[str] = []
    pos = 0
    while True:
        m = MEDIA_DIV_OPEN_RE.search(body, pos)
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
            out_parts.append(body[pos:m.end()])
            pos = m.end()
            continue
        out_parts.append(body[pos:start])
        out_parts.append(next_token(body[start:end]))
        pos = end
    stage1 = "".join(out_parts)

    # Pass 2: consecutive standalone plain markdown image lines
    # Note: placeholders are [[MEDIA_NNN]], so numbering stays globally unique.
    stage2 = PLAIN_MD_IMG_RUN_RE.sub(lambda m: next_token(m.group(0)), stage1)
    # Collapse excessive blank lines while keeping token positions crisp
    stage2 = re.sub(r'\n{3,}', '\n\n', stage2).strip()
    return stage2, tokens


def restore_media(body: str, tokens: Dict[str, str]) -> str:
    restored = body
    for key, raw in tokens.items():
        restored = restored.replace(key, f"\n\n{raw}\n\n")
    restored = re.sub(r'\n{3,}', '\n\n', restored).strip()
    return restored + "\n"


def normalize_description(desc: str) -> str:
    s = re.sub(r'[\r\n\t]+', ' ', desc or '')
    s = re.sub(r'\s+', ' ', s).strip().strip('"').strip("'")
    if 160 < len(s) <= 190:
        cut = s[:157].rsplit(' ', 1)[0].rstrip(',.;:· ')
        s = (cut if len(cut) >= 120 else s[:157].rstrip()) + "..."
    return s


def sanitize_yaml_double_quoted(val: str) -> str:
    return val.replace("\\", "\\\\").replace('"', '\\"').replace("\r", " ").replace("\n", " ").strip()


def update_frontmatter(fm: str, new_desc: str, keep_noindex: bool) -> str:
    lines = fm.splitlines()
    # Find opening and closing ---
    if not lines or lines[0].strip() != "---":
        return fm
    close_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            close_idx = i
            break
    if close_idx is None:
        return fm

    escaped_desc = sanitize_yaml_double_quoted(new_desc)
    target_noindex = "true" if keep_noindex else "false"
    found_desc = False
    found_rw = False
    found_ni = False

    new_lines = [lines[0]]
    for line in lines[1:close_idx]:
        if re.match(r'^\s*description\s*:', line):
            new_lines.append(f'description: "{escaped_desc}"')
            found_desc = True
        elif re.match(r'^\s*rewritten\s*:', line):
            new_lines.append("rewritten: true")
            found_rw = True
        elif re.match(r'^\s*noindex\s*:', line):
            new_lines.append(f"noindex: {target_noindex}")
            found_ni = True
        else:
            new_lines.append(line)

    if not found_desc:
        new_lines.append(f'description: "{escaped_desc}"')
    if not found_rw:
        new_lines.append("rewritten: true")
    if not found_ni:
        new_lines.append(f"noindex: {target_noindex}")
    new_lines.append("---")
    return "\n".join(new_lines) + "\n\n"


def validate_rewrite(
    orig_body: str,
    candidate_body: str,
    candidate_desc: str,
    token_map: Dict[str, str],
) -> Tuple[bool, List[str], str, str]:
    errors: List[str] = []
    desc = normalize_description(candidate_desc)

    # Gate 1: Placeholder & Image URL 100% invariance
    found_placeholders = PLACEHOLDER_RE.findall(candidate_body)
    expected_keys = list(token_map.keys())
    unknown = sorted(set(found_placeholders) - set(expected_keys))
    if unknown:
        errors.append(f"알 수 없는 플레이스홀더 포함: {unknown}")
    missing = [k for k in expected_keys if found_placeholders.count(k) == 0]
    dups = [k for k in expected_keys if found_placeholders.count(k) > 1]
    if missing:
        errors.append(f"누락된 플레이스홀더: {missing[:10]} (총 {len(missing)}개)")
    if dups:
        errors.append(f"중복된 플레이스홀더: {dups[:10]} (총 {len(dups)}개)")

    restored_body = restore_media(candidate_body, token_map)
    orig_imgs = extract_image_urls(orig_body)
    restored_imgs = extract_image_urls(restored_body)
    if len(orig_imgs) != len(restored_imgs) or sorted(orig_imgs) != sorted(restored_imgs):
        errors.append(f"이미지 URL 불일치 (원문 {len(orig_imgs)}개 vs 결과 {len(restored_imgs)}개)")

    # Gate 2: .map-card & FTC disclosure preservation
    orig_maps = orig_body.count("map-card")
    new_maps = restored_body.count("map-card")
    if orig_maps != new_maps:
        errors.append(f".map-card 개수 불일치 (원문 {orig_maps}개 vs 결과 {new_maps}개)")
    if any(k in orig_body for k in FTC_SRC_KEYWORDS):
        if not any(k in restored_body for k in FTC_DST_KEYWORDS):
            errors.append("원문에 있는 협찬/무상 제공/체험단 고지 문구가 누락됨")

    # Gate 3: Zero forbidden artifacts & balanced HTML divs
    low_body = restored_body.lower()
    for tok in FORBIDDEN_BODY_TOKENS:
        if tok.lower() in low_body:
            errors.append(f"금지 요소 포함: {tok}")
    open_divs = len(re.findall(r'<div\b', restored_body, re.IGNORECASE))
    close_divs = len(re.findall(r'</div>', restored_body, re.IGNORECASE))
    if open_divs != close_divs:
        errors.append(f"<div> 태그 불균형 (open={open_divs}, close={close_divs})")

    # Gate 4: Length retention (prevent lazy summarization / bloat)
    orig_len = clean_prose_length(orig_body)
    new_len = clean_prose_length(restored_body)
    if orig_len >= 800:
        if new_len < int(orig_len * 0.58):
            errors.append(f"임의 요약 의심: 원문 {orig_len}자 -> 결과 {new_len}자 (최소 {int(orig_len*0.58)}자 필요)")
        elif new_len > int(orig_len * 1.75):
            errors.append(f"과도한 분량 팽창: 원문 {orig_len}자 -> 결과 {new_len}자 (최대 {int(orig_len*1.75)}자)")
    elif orig_len >= 500:
        if new_len < int(orig_len * 0.55):
            errors.append(f"분량 과도 축소: 원문 {orig_len}자 -> 결과 {new_len}자")

    # Gate 5: Web Journal structure & polite tone
    if "핵심 요약" not in restored_body and "TL;DR" not in restored_body:
        errors.append("상단 `> **핵심 요약 (TL;DR)**` 인용구 블록 누락")
    h2_count = len(re.findall(r'^##\s+', restored_body, re.MULTILINE))
    if h2_count < 2:
        errors.append(f"본문 `## ` 소제목 부족 ({h2_count}개, 최소 2개 필요)")
    if re.match(r'^\s*#\s+', restored_body):
        errors.append("본문이 `# ` H1 제목으로 시작함 (사용 금지)")
    found_slang = [s for s in SLANG_TOKENS if s in restored_body]
    if found_slang:
        errors.append(f"네이버식 구어체/속어 잔존: {found_slang}")

    # Gate 6: SEO description safety
    if "\n" in desc or "\r" in desc:
        errors.append("description에 줄바꿈 포함")
    if len(desc) < 70 or len(desc) > 160:
        errors.append(f"description 길이 범위 벗어남 ({len(desc)}자, 권장 125~155자 / 허용 70~160자)")

    return len(errors) == 0, errors, restored_body, desc


def build_prompt(
    title: str,
    category: str,
    date_str: str,
    tokenized_body: str,
    token_list: List[str],
    has_ftc: bool,
    retry_errors: Optional[List[str]] = None,
) -> str:
    ftc_rule = (
        "- 원문에 협찬/무상 제공/체험단/지원 관련 고지가 있으므로, 본문 최상단(핵심 요약 위)에 `> **안내**: 본 리뷰는 ...` 형식으로 공정위 고지를 반드시 보존하세요."
        if has_ftc
        else "- 원문에 협찬/무상 제공 고지가 없으므로 억지로 협찬 고지를 추가하지 마세요."
    )
    retry_section = ""
    if retry_errors:
        joined = "\n".join(f"  - {e}" for e in retry_errors)
        retry_section = (
            f"\n\n[이전 시도 실패 사유 — 이번 응답에서 반드시 모두 해결하세요]\n{joined}\n"
        )

    token_hint = (
        f"총 {len(token_list)}개 ({', '.join(token_list[:8])}{' ... ' + token_list[-1] if len(token_list) > 8 else ''})"
        if token_list
        else "0개"
    )

    return f"""어떠한 도구(tool)도 호출하지 말고, 파일 읽기/쓰기를 하지 말고, 즉시 요청한 JSON 스키마(`description`, `body`)로만 응답하세요.

당신은 전문 웹 저널 에디터입니다. 아래 네이버 블로그 국문 원고를 `sanjangboarder.github.io`에 게시할 고품질 **웹 저널 에디션(Web Journal Edition)** 국문 아티클로 리라이팅하세요.

[메타 정보]
- 제목: {title}
- 카테고리: {category}
- 작성일: {date_str}
- 보존할 미디어 플레이스홀더: {token_hint}

[필수 집필 규칙]
1. **문체**: 네이버 구어체(`안녕하세요 산장보더입니다.`, `감사합니다.`, `ㅎㅎ`, `ㅋㅋ`, `ㄷㄷ`, `~하더라구요`, `~보심 됩니다`, `..` 말줄임표 남발)를 모두 제거하고, 신뢰감 있는 **정중한 합쇼체(`~입니다 / ~합니다`)**로 작성합니다. 1인칭 실사용 경험과 담백한 판단은 그대로 살리세요.
2. **팩트·수치·분량 100% 보존 (임의 요약/창작 절대 금지)**: 원문의 모든 에피소드, 장소, 날짜, 실측 수치(g, mm, cm, 가격, 수온, 마릿수, 모델명, 장단점 등)를 빠짐없이 유지하세요. 원문에 없는 사실이나 수치를 지어내지 마세요.
3. **웹 저널 구조**:
{ftc_rule}
   - 최상단에 `> **핵심 요약 (TL;DR)**` 인용구 블록(핵심 불릿 3~4개)을 배치합니다.
   - 본문은 논리적인 `## ` 소제목 2~5개로 구성합니다(`# ` H1 제목 금지).
   - 제원, 가격, 단계, 장단점, 비교 수치가 있으면 깔끔한 마크다운 표(`| 항목 | 내용 |`)를 적극 활용하세요.
4. **미디어 플레이스홀더 엄격 보존**:
   - 본문의 `[[MEDIA_001]]` 등 모든 플레이스홀더를 **정확히 1번씩**, 빠짐없이, 순서대로 관련 설명 문단 바로 아래(빈 줄 구분)에 독립 줄로 배치하세요.
   - 백틱, 따옴표, 볼드로 감싸거나 임의로 새 플레이스홀더를 만들지 마세요.
   - `[📸 ...]`, `[📷 ...]` 초안 마커나 사라진 영상 유도 문구("아래 영상 참고" 등), 제휴/구매 유도 문구는 제거하세요.
5. **SEO `description` 작성**:
   - 줄바꿈 없는 한 줄의 고유한 국문 요약 문장, **125~155자**(절대 70자 미만 또는 160자 초과 금지). 장소/제품명, 핵심 수치·특징, 결론을 구체적으로 담으세요.{retry_section}

[원고 본문]
{tokenized_body}
"""


def parse_agy_json(stdout: str) -> Dict:
    stdout = stdout.strip()
    if not stdout:
        raise ValueError("empty stdout from agy")
    try:
        data = json.loads(stdout)
        if isinstance(data, dict):
            return data
    except json.JSONDecodeError:
        pass
    for line in reversed(stdout.splitlines()):
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            data = json.loads(line)
            if isinstance(data, dict) and "status" in data:
                return data
        except json.JSONDecodeError:
            continue
    raise ValueError(f"failed to parse agy JSON output: {stdout[:300]}")


def check_gemini_quota(
    min_weekly: int,
    min_5h: int,
    timeout: int = 20,
) -> Tuple[bool, Optional[int], Optional[int], str]:
    """Query `agy usage` and enforce remaining Gemini quota floors."""
    try:
        proc = subprocess.run(
            [AGY_BIN, "usage"],
            cwd="/tmp",
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        raw = (proc.stdout or "") + "\n" + (proc.stderr or "")
        cleaned = re.sub(r'\x1b\[[0-9;]*[A-Za-z]', '', raw)
        weekly_m = re.search(r'Gemini Models\s+Weekly Limit Remaining\s+(\d+)%', cleaned, re.IGNORECASE)
        h5_m = re.search(r'Gemini Models\s+Five Hour Limit Remaining\s+(\d+)%', cleaned, re.IGNORECASE)
        weekly_pct = int(weekly_m.group(1)) if weekly_m else None
        h5_pct = int(h5_m.group(1)) if h5_m else None
        if weekly_pct is None and h5_pct is None:
            print("  ⚠️ [QUOTA] agy usage 파싱 실패 — 연속 오류 서킷 브레이커로 보호합니다.", flush=True)
            return True, None, None, "usage_unavailable"
        if min_weekly > 0 and weekly_pct is not None and weekly_pct <= min_weekly:
            return False, weekly_pct, h5_pct, f"Gemini 주간 잔여량 {weekly_pct}% <= 기준 {min_weekly}%"
        if min_5h > 0 and h5_pct is not None and h5_pct <= min_5h:
            return False, weekly_pct, h5_pct, f"Gemini 5시간 잔여량 {h5_pct}% <= 기준 {min_5h}%"
        return True, weekly_pct, h5_pct, "ok"
    except Exception as e:
        print(f"  ⚠️ [QUOTA] agy usage 호출 실패 ({e}) — 연속 오류 서킷 브레이커로 보호합니다.", flush=True)
        return True, None, None, "usage_unavailable"


def call_helium(prompt: str, model: str, timeout: int) -> Tuple[str, str, Dict, float]:
    cmd = [
        AGY_BIN,
        "--model", model,
        "--output-format", "json",
        "--json-schema", SCHEMA_JSON,
        "--disable-slash-commands",
        "--print-timeout", f"{timeout}s",
        "--print", prompt,
    ]
    t0 = time.time()
    proc = subprocess.run(
        cmd,
        cwd="/tmp",
        capture_output=True,
        text=True,
        timeout=timeout + 30,
    )
    elapsed = time.time() - t0
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "").strip()[:500]
        raise RuntimeError(f"agy exited {proc.returncode}: {err}")

    payload = parse_agy_json(proc.stdout)
    if payload.get("status") != "SUCCESS":
        raise RuntimeError(f"agy status={payload.get('status')}: {payload.get('error', '')}")

    so = payload.get("structured_output")
    if not isinstance(so, dict) or "description" not in so or "body" not in so:
        resp_text = payload.get("response", "")
        raise RuntimeError(f"missing structured_output fields (response head: {str(resp_text)[:200]})")

    return str(so["description"]), str(so["body"]), payload.get("usage") or {}, elapsed


def load_progress() -> Dict:
    if PROGRESS_PATH.exists():
        try:
            return json.loads(PROGRESS_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"items": {}}


def save_progress(progress: Dict) -> None:
    PROGRESS_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = PROGRESS_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(progress, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, PROGRESS_PATH)


def atomic_write(path: Path, content: str) -> None:
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=".rw_", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(content)
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def get_en_lognos() -> set:
    lognos = set()
    en_dir = POSTS_DIR / "en"
    if en_dir.exists():
        for p in en_dir.rglob("*.md"):
            m = re.search(r'_(\d{10,13})_', p.name)
            if m:
                lognos.add(m.group(1))
    return lognos


def matches_wave(rel_parts: Tuple[str, ...], fname: str, wave: str, en_lognos: set) -> bool:
    year_m = re.match(r'^(\d{4})-', fname)
    year = int(year_m.group(1)) if year_m else 0
    log_m = re.search(r'_(\d{10,13})_', fname)
    has_en = bool(log_m and log_m.group(1) in en_lognos)

    if wave == "en-paired":
        return has_en
    if wave == "2025-2026":
        return (not has_en) and (year in (2025, 2026))
    if wave == "2022-2024":
        return (not has_en) and (2022 <= year <= 2024)
    if wave == "2016-2021":
        return (not has_en) and (2016 <= year <= 2021)
    if wave == "all":
        return True
    raise ValueError(f"Unknown wave: {wave}")


def collect_candidates(args) -> Tuple[List[Path], List[Tuple[str, int]]]:
    en_lognos = get_en_lognos()
    progress = load_progress().get("items", {})
    eligible: List[Path] = []
    skipped_short: List[Tuple[str, int]] = []

    if args.files:
        for f in args.files:
            p = Path(f)
            if not p.is_absolute():
                p = (REPO_ROOT / p).resolve()
            if p.exists():
                eligible.append(p)
        return eligible, skipped_short

    wave = "en-paired" if args.pilot else args.wave
    all_ko = []
    for p in sorted(POSTS_DIR.rglob("*.md"), reverse=True):
        rel_parts = p.relative_to(POSTS_DIR).parts
        if "en" in rel_parts or "Samples" in rel_parts or ".deleted" in rel_parts:
            continue
        all_ko.append((p, rel_parts))

    # Sort newest by filename date descending
    all_ko.sort(key=lambda x: x[0].name, reverse=True)

    target_waves = AUTO_WAVE_ORDER if wave == "auto" else (wave,)
    seen_files = set()
    for target_wave in target_waves:
        for p, rel_parts in all_ko:
            if p in seen_files:
                continue
            if not matches_wave(rel_parts, p.name, target_wave, en_lognos):
                continue
            seen_files.add(p)
            text = p.read_text(encoding="utf-8", errors="ignore")
            fm, body = split_frontmatter(text)
            flags = parse_frontmatter_flags(fm)
            if flags["rewritten"] == "true":
                continue
            rel_str = str(p.relative_to(POSTS_DIR))
            prev = progress.get(rel_str, {})
            if not args.force and (prev.get("status") == "ok" or int(prev.get("gate_fail_count", 0) or 0) >= 3):
                continue
            prose_len = clean_prose_length(body)
            if prose_len < args.min_chars:
                skipped_short.append((rel_str, prose_len))
                continue
            eligible.append(p)

    if args.pilot:
        return select_pilot_posts(eligible), skipped_short

    if args.limit is not None and args.limit >= 0:
        eligible = eligible[: args.limit]
    return eligible, skipped_short


def count_remaining_waves(min_chars: int) -> Tuple[Dict[str, int], int]:
    en_lognos = get_en_lognos()
    progress = load_progress().get("items", {})
    counts = {w: 0 for w in AUTO_WAVE_ORDER}
    rewritten_total = 0

    for p in POSTS_DIR.rglob("*.md"):
        rel_parts = p.relative_to(POSTS_DIR).parts
        if "en" in rel_parts or "Samples" in rel_parts or ".deleted" in rel_parts:
            continue
        text = p.read_text(encoding="utf-8", errors="ignore")
        fm, body = split_frontmatter(text)
        flags = parse_frontmatter_flags(fm)
        if flags["rewritten"] == "true":
            rewritten_total += 1
            continue
        rel_str = str(p.relative_to(POSTS_DIR))
        prev = progress.get(rel_str, {})
        if prev.get("status") == "ok" or int(prev.get("gate_fail_count", 0) or 0) >= 3:
            continue
        if clean_prose_length(body) < min_chars:
            continue
        for w in AUTO_WAVE_ORDER:
            if matches_wave(rel_parts, p.name, w, en_lognos):
                counts[w] += 1
                break
    return counts, rewritten_total


def select_pilot_posts(eligible: List[Path]) -> List[Path]:
    """Select 5 diverse newest categories from en-paired, ensuring >=1 map-card and >=1 FTC or boat report."""
    preferred_cats = [
        "장소_맛집 리뷰",
        "자동차_오토모티브",
        "수도권 조행기",
        "전국구 조행기",
        "AI, SW개발, DevOps",
        "낚시용품 리뷰",
        "이벤트_체험단",
        "바다낚시 팁_정보",
        "IT기기_SW_드론 리뷰",
    ]
    by_cat: Dict[str, List[Path]] = {}
    for p in eligible:
        cat = p.relative_to(POSTS_DIR).parts[0]
        by_cat.setdefault(cat, []).append(p)

    picked: List[Path] = []
    used_cats = set()

    def try_pick(predicate):
        for cat in preferred_cats + list(by_cat.keys()):
            if cat in used_cats or cat not in by_cat:
                continue
            for p in by_cat[cat]:
                body = split_frontmatter(p.read_text(encoding="utf-8", errors="ignore"))[1]
                if predicate(cat, body):
                    picked.append(p)
                    used_cats.add(cat)
                    return True
        return False

    # 1) Guaranteed post with .map-card (e.g. restaurant or Tesla store)
    try_pick(lambda cat, body: "map-card" in body)
    # 2) Guaranteed FTC/review post or fishing gear/event review
    if not try_pick(lambda cat, body: any(k in body for k in FTC_SRC_KEYWORDS)):
        try_pick(lambda cat, body: cat in ("낚시용품 리뷰", "이벤트_체험단"))
    # 3) Guaranteed boat/shore fishing report
    try_pick(lambda cat, body: cat in ("수도권 조행기", "전국구 조행기"))
    # 4) Tech / AI / Automotive diversity
    try_pick(lambda cat, body: cat in ("AI, SW개발, DevOps", "IT기기_SW_드론 리뷰", "자동차_오토모티브"))
    # 5) Fill up to 5 with remaining preferred categories
    while len(picked) < 5:
        if not try_pick(lambda cat, body: True):
            break

    return picked[:5]


def process_one(
    path: Path,
    model: str,
    timeout: int,
    retries: int,
    keep_noindex: bool,
    prev_gate_fails: int = 0,
) -> Dict:
    rel_str = str(path.relative_to(POSTS_DIR))
    original = path.read_text(encoding="utf-8")
    fm, orig_body = split_frontmatter(original)
    flags = parse_frontmatter_flags(fm)
    tokenized_body, token_map = tokenize_media(orig_body)
    has_ftc = any(k in orig_body for k in FTC_SRC_KEYWORDS)

    orig_len = clean_prose_length(orig_body)
    orig_imgs = len(extract_image_urls(orig_body))
    orig_maps = orig_body.count("map-card")

    retry_errors: Optional[List[str]] = None
    total_tokens = 0
    total_elapsed = 0.0
    last_errors: List[str] = []
    last_was_cli_error = False

    for attempt in range(1, retries + 2):
        prompt = build_prompt(
            title=flags["title"],
            category=flags["category"],
            date_str=flags["date"],
            tokenized_body=tokenized_body,
            token_list=list(token_map.keys()),
            has_ftc=has_ftc,
            retry_errors=retry_errors,
        )
        try:
            cand_desc, cand_body, usage, elapsed = call_helium(prompt, model, timeout)
            total_elapsed += elapsed
            total_tokens += int(usage.get("total_tokens", 0) or 0)
        except Exception as e:
            last_was_cli_error = True
            last_errors = [f"CLI 호출 실패 (attempt {attempt}): {e}"]
            retry_errors = last_errors
            print(f"    [재시도 {attempt}/{retries+1}] {last_errors[0]}", flush=True)
            continue

        last_was_cli_error = False
        ok, errors, restored_body, final_desc = validate_rewrite(
            orig_body=orig_body,
            candidate_body=cand_body,
            candidate_desc=cand_desc,
            token_map=token_map,
        )
        if ok:
            new_fm = update_frontmatter(fm, final_desc, keep_noindex=keep_noindex)
            new_content = new_fm + restored_body
            atomic_write(path, new_content)
            try:
                r2_script = Path(__file__).resolve().parent / "migrate_images_to_r2.py"
                if r2_script.is_file():
                    py_bin = "/usr/bin/python3" if os.path.isfile("/usr/bin/python3") else sys.executable
                    r2_res = subprocess.run(
                        [py_bin, str(r2_script), "--files", str(path), "--workers", "4"],
                        capture_output=True,
                        text=True,
                        timeout=120,
                    )
                    if r2_res.returncode != 0:
                        print(f"    [R2 경고] rc={r2_res.returncode}: {(r2_res.stderr or r2_res.stdout).strip()[:160]}", flush=True)
            except Exception as exc:
                print(f"    [R2 경고] 자동 이관 건너뜀: {exc}", flush=True)
            new_len = clean_prose_length(restored_body)
            return {
                "file": rel_str,
                "status": "ok",
                "is_cli_error": False,
                "gate_fail_count": 0,
                "attempts": attempt,
                "model": model,
                "elapsed_s": round(total_elapsed, 2),
                "total_tokens": total_tokens,
                "orig_chars": orig_len,
                "new_chars": new_len,
                "desc_len": len(final_desc),
                "images": orig_imgs,
                "map_cards": orig_maps,
                "keep_noindex": keep_noindex,
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }

        last_errors = errors
        retry_errors = errors
        print(f"    [게이트 실패 {attempt}/{retries+1}] {'; '.join(errors)}", flush=True)

    next_gate_fails = prev_gate_fails if last_was_cli_error else (prev_gate_fails + 1)
    return {
        "file": rel_str,
        "status": "failed",
        "is_cli_error": last_was_cli_error,
        "gate_fail_count": next_gate_fails,
        "attempts": retries + 1,
        "model": model,
        "elapsed_s": round(total_elapsed, 2),
        "total_tokens": total_tokens,
        "orig_chars": orig_len,
        "errors": last_errors,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }


def main():
    parser = argparse.ArgumentParser(description="Rewrite Korean posts into Web Journal Edition via agy + Gemini Helium")
    parser.add_argument("--wave", choices=["auto", "en-paired", "2025-2026", "2022-2024", "2016-2021", "all"], default="en-paired")
    parser.add_argument("--pilot", action="store_true", help="Select 5 diverse en-paired posts")
    parser.add_argument("--files", nargs="+", help="Explicit markdown file path(s)")
    parser.add_argument("--limit", type=int, help="Max number of posts to process")
    parser.add_argument("--model", default="gemini-helium-medium", help="agy model ID (default: gemini-helium-medium)")
    parser.add_argument("--min-chars", type=int, default=700, help="Skip posts shorter than this clean prose length")
    noindex_group = parser.add_mutually_exclusive_group()
    noindex_group.add_argument("--keep-noindex", dest="keep_noindex", action="store_true", default=True)
    noindex_group.add_argument("--index-rewritten", dest="keep_noindex", action="store_false")
    parser.add_argument("--timeout", type=int, default=180, help="Per-call timeout seconds for agy")
    parser.add_argument("--retries", type=int, default=2, help="Max retries after failure")
    parser.add_argument("--min-weekly-quota", type=int, default=50, help="Stop batch if Gemini weekly remaining <= this %% (0 disables)")
    parser.add_argument("--min-5h-quota", type=int, default=20, help="Stop batch if Gemini 5h remaining <= this %% (0 disables)")
    parser.add_argument("--dry-run", action="store_true", help="Preview eligible posts without calling agy")
    parser.add_argument("--force", action="store_true", help="Ignore prior ok entries in progress checkpoint")
    args = parser.parse_args()

    eligible, skipped_short = collect_candidates(args)
    wave_label = "pilot (5 from en-paired)" if args.pilot else ("explicit files" if args.files else args.wave)
    print(f"=== Web Journal Rewriter | wave={wave_label} | model={args.model} | keep_noindex={args.keep_noindex} ===", flush=True)
    print(f"Eligible: {len(eligible)} | Skipped (<{args.min_chars} chars): {len(skipped_short)}", flush=True)

    if args.dry_run:
        for idx, p in enumerate(eligible[:25], 1):
            body = split_frontmatter(p.read_text(encoding="utf-8", errors="ignore"))[1]
            print(f"  [{idx:02d}] {p.relative_to(POSTS_DIR)} (chars={clean_prose_length(body)}, imgs={len(extract_image_urls(body))}, maps={body.count('map-card')})")
        if len(eligible) > 25:
            print(f"  ... +{len(eligible) - 25} more")
        if skipped_short:
            print("  Short skipped samples:", skipped_short[:5])
        return

    progress = load_progress()
    for rel_str, prose_len in skipped_short:
        progress["items"][rel_str] = {
            "file": rel_str,
            "status": "skipped_short",
            "orig_chars": prose_len,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
    if skipped_short:
        save_progress(progress)

    ok_cnt = 0
    fail_cnt = 0
    sum_tokens = 0
    sum_elapsed = 0.0
    consecutive_cli_errors = 0

    for idx, path in enumerate(eligible, 1):
        if args.min_weekly_quota > 0 or args.min_5h_quota > 0:
            allowed, weekly_pct, h5_pct, reason = check_gemini_quota(args.min_weekly_quota, args.min_5h_quota)
            if idx == 1 or not allowed:
                print(f"[QUOTA] Gemini weekly={weekly_pct}%, 5h={h5_pct}%", flush=True)
            if not allowed:
                print(
                    f"⏸️ [QUOTA_GUARD] {reason} — 토큰 보호를 위해 이번 배치를 중단하고 리셋 후 다음 스케줄에서 재개합니다.",
                    flush=True,
                )
                break

        rel_str = str(path.relative_to(POSTS_DIR))
        prev_gate_fails = int(progress["items"].get(rel_str, {}).get("gate_fail_count", 0) or 0)
        print(f"\n[{idx}/{len(eligible)}] Processing: {rel_str}", flush=True)
        result = process_one(
            path=path,
            model=args.model,
            timeout=args.timeout,
            retries=args.retries,
            keep_noindex=args.keep_noindex,
            prev_gate_fails=prev_gate_fails,
        )
        progress["items"][rel_str] = result
        save_progress(progress)
        sum_tokens += result.get("total_tokens", 0)
        sum_elapsed += result.get("elapsed_s", 0.0)

        if result["status"] == "ok":
            ok_cnt += 1
            consecutive_cli_errors = 0
            print(
                f"  ✅ OK | attempts={result['attempts']} | {result['elapsed_s']}s | "
                f"tokens={result['total_tokens']} | chars={result['orig_chars']}->{result['new_chars']} | "
                f"desc={result['desc_len']} | imgs={result['images']} | maps={result['map_cards']}",
                flush=True,
            )
        else:
            fail_cnt += 1
            if result.get("is_cli_error"):
                consecutive_cli_errors += 1
            else:
                consecutive_cli_errors = 0
            print(
                f"  ❌ FAILED | cli_err={result.get('is_cli_error')} | "
                f"gate_fail_count={result.get('gate_fail_count')} | errors={result.get('errors')}",
                flush=True,
            )
            if consecutive_cli_errors >= 2:
                print(
                    "  🛑 연속 CLI/할당량 오류 2회 — 이번 시간 배치를 중단하고 다음 스케줄에서 재개합니다.",
                    flush=True,
                )
                break

    rem_counts, rewritten_total = count_remaining_waves(args.min_chars)
    print("\n" + "=" * 60, flush=True)
    print(f"Done: OK={ok_cnt}, FAILED={fail_cnt}, SKIPPED_SHORT={len(skipped_short)}", flush=True)
    print(f"Total elapsed: {sum_elapsed:.1f}s | Total tokens: {sum_tokens}", flush=True)
    print(
        f"Progress: rewritten_ko={rewritten_total} | remaining "
        f"en-paired={rem_counts['en-paired']}, 2025-2026={rem_counts['2025-2026']}, "
        f"2022-2024={rem_counts['2022-2024']}",
        flush=True,
    )
    print("=" * 60, flush=True)


if __name__ == "__main__":
    main()
