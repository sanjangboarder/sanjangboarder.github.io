# -*- coding: utf-8 -*-
"""
네이버 블로그 동기화 도구 (최신 레이아웃 호환)
- 이미 존재하는 포스트는 건너뛰고 새 포스트만 가져옵니다.
- 지도, 영상, 이미지 그리드 등 최신 프리미엄 레이아웃을 적용합니다.
"""
import os
import re
import time
import json
import struct
import requests
import sys
from bs4 import BeautifulSoup
import markdownify
from pathlib import Path
from datetime import datetime, timezone

if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

BLOG_ID   = "sanjangboarder"
BASE_DIR  = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src", "content", "posts"))
HEADERS   = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://m.blog.naver.com/",
}

CATEGORIES = [
    (26, "바다낚시 팁_정보"), (3, "수도권 조행기"), (17, "전국구 조행기"),
    (48, "해루질 이야기"), (34, "낚시용품 리뷰"), (32, "알리제품 리뷰"),
    (35, "맛집_식당 리뷰"), (57, "여행정보"), (33, "IT기기 리뷰"), (25, "이벤트_체험단"),
    (36, "운동_레져정보"), (50, "오토모티브"),
    (27, "AI, SW개발"), (55, "경제관련공부")
]

def ts_to_date(ms_timestamp):
    try:
        return datetime.fromtimestamp(ms_timestamp / 1000, tz=timezone.utc).strftime("%Y-%m-%d")
    except:
        return "unknown"

def safe_dirname(name):
    return re.sub(r'[\\/:*?"<>|]', '_', str(name)).strip()

def safe_filename(text, max_len=60):
    return "".join(c for c in text if c.isalnum() or c in (' ', '-', '_')).strip()[:max_len]

def sanitize_yaml(v):
    if v is None: return ""
    return str(v).replace('\\', '\\\\').replace('\n', ' ').replace('\r', '').replace('"', "'").strip()

def get_existing_log_nos():
    """이미 존재하는 포스트의 logNo 집합 반환"""
    log_nos = set()
    posts_path = Path(BASE_DIR)
    if not posts_path.exists(): return log_nos
    for fp in posts_path.rglob("*.md"):
        if ".deleted" in str(fp): continue
        match = re.search(r'_(\d{10,13})_', fp.name)
        if match:
            log_nos.add(str(match.group(1)))
    return log_nos

def _parse_image_size(data: bytes):
    """Parse (width, height) from PNG/GIF/WebP/JPEG header bytes without extra deps."""
    if len(data) < 24:
        return None
    if data[:8] == b'\x89PNG\r\n\x1a\n':
        return struct.unpack('>II', data[16:24])
    if data[:6] in (b'GIF87a', b'GIF89a'):
        return struct.unpack('<HH', data[6:10])
    if data[:4] == b'RIFF' and data[8:12] == b'WEBP':
        chunk = data[12:16]
        if chunk == b'VP8X' and len(data) >= 30:
            w = 1 + int.from_bytes(data[24:27], 'little')
            h = 1 + int.from_bytes(data[27:30], 'little')
            return w, h
        if chunk == b'VP8 ' and len(data) >= 30:
            w, h = struct.unpack('<HH', data[26:30])
            return w & 0x3fff, h & 0x3fff
        if chunk == b'VP8L' and len(data) >= 25:
            b0, b1, b2, b3 = data[21:25]
            w = 1 + (((b1 & 0x3F) << 8) | b0)
            h = 1 + (((b3 & 0x0F) << 10) | (b2 << 2) | ((b1 & 0xC0) >> 6))
            return w, h
        return None
    if data[:2] == b'\xff\xd8':
        i = 2
        while i < len(data) - 9:
            if data[i] != 0xff:
                i += 1
                continue
            marker = data[i + 1]
            if marker in (0xC0, 0xC1, 0xC2, 0xC3):
                h, w = struct.unpack('>HH', data[i + 5:i + 9])
                return w, h
            if marker in (0xD8, 0xD9, 0x01) or (0xD0 <= marker <= 0xD7):
                i += 2
                continue
            seg_len = struct.unpack('>H', data[i + 2:i + 4])[0]
            if seg_len < 2:
                break
            i += 2 + seg_len
    return None

def _probe_image_ratio(url: str):
    """Fetch up to 64KB of an image header and return height/width ratio or None."""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=5, stream=True)
        if resp.status_code != 200:
            resp.close()
            return None
        buf = bytearray()
        for chunk in resp.iter_content(chunk_size=16384):
            buf.extend(chunk)
            if len(buf) >= 65536:
                break
        resp.close()
        size = _parse_image_size(bytes(buf))
        if not size or size[0] <= 0 or size[1] <= 0:
            return None
        return size[1] / size[0]
    except Exception:
        return None

def get_post_content(blog_id, log_no):
    url = f"https://m.blog.naver.com/{blog_id}/{log_no}"
    try:
        resp = requests.get(url, headers=HEADERS, timeout=10)
        html_text = resp.text
        soup = BeautifulSoup(html_text, 'html.parser')
        content_div = (soup.select_one('div.se-main-container') or soup.select_one('div#postViewArea'))
        if not content_div: return None

        # 1. 지도 처리 (네이버 맵 카드 생성)
        for map_div in content_div.select('.se-module-placesMap, .se-placesMap'):
            name = map_div.select_one('strong')
            address = map_div.select_one('p')
            if name:
                name_txt = name.get_text(strip=True)
                addr_txt = address.get_text(strip=True) if address else ""
                map_link = f"https://map.naver.com/p/search/{name_txt.replace(' ', '+')}"
                map_html = f'\n\n<div class="map-card glass"><div class="map-info"><span class="map-icon">📍</span><div class="map-text"><div class="map-name">{name_txt}</div><div class="map-addr">{addr_txt}</div></div></div><a href="{map_link}" target="_blank" class="map-btn">지도 보기</a></div>\n\n'
                map_div.replace_with(soup.new_string(map_html))

        # 2. 동영상 처리 (영상 링크 카드 형태로 변경)
        for video_div in content_div.select('.se-module-video, .se-video, .se-component-video'):
            video_data_tag = video_div.select_one('script.__se_video_data')
            title_txt = "네이버 블로그 원본 영상"
            if video_data_tag:
                try:
                    data = json.loads(video_data_tag.string)
                    title_txt = data.get('title', title_txt)
                except: pass
            
            video_link = f"https://blog.naver.com/{blog_id}/{log_no}"
            video_html = f'''
<div class="video-link-card glass">
    <div class="v-link-info">
        <span class="v-link-icon">🎬</span>
        <div class="v-link-text">
            <div class="v-link-title">{title_txt}</div>
            <div class="v-link-desc">네이버 블로그 앱/웹에서 고화질로 시청 가능합니다.</div>
        </div>
    </div>
    <a href="{video_link}" target="_blank" class="v-link-btn">영상 확인하기</a>
</div>
'''
            video_div.replace_with(soup.new_string(video_html))

        # 3. 링크 카드 처리
        for og in content_div.select('.se-oglink, .se-module-oglink'):
            a = og.find('a')
            if a and a.get('href'):
                href = a['href']
                title = og.select_one('.se-oglink-title, .se-module-oglink-title')
                title_txt = title.get_text(strip=True) if title else "상세보기"
                link_markdown = f'\n\n🔗 [{title_txt}]({href})\n\n'
                og.replace_with(soup.new_string(link_markdown))

        # 4. 이미지 처리
        for a in content_div.select('a'):
            href = a.get('href', '')
            if not href or href.startswith('#') or 'postView' in href: a.unwrap()
        for img in content_div.select('img'):
            src = img.get('src', '')
            if src: img['src'] = re.sub(r'\?type=\w+', '?type=w800', src)

        # 불필요 요소 제거
        for tag in content_div.select('.se-sticker'): tag.decompose()
            
        # 마크다운 변환
        md = markdownify.markdownify(str(content_div), heading_style="ATX")

        # 5. 이미지 그리드 처리 (3장 1줄 유지 / 2장 세로 비율 4배 이상 시 2줄 단독 분리)
        def replace_images(match):
            text = match.group(0).strip()
            urls = re.findall(r'!\[.*?\]\((.*?)\)', text)
            if not urls: return text
            if len(urls) == 2:
                r1 = _probe_image_ratio(urls[0])
                r2 = _probe_image_ratio(urls[1])
                if r1 and r2 and (max(r1, r2) / min(r1, r2)) >= 4.0:
                    return (
                        f'\n<div class="single-image">\n<img src="{urls[0]}" />\n</div>\n\n'
                        f'<div class="single-image">\n<img src="{urls[1]}" />\n</div>\n\n'
                    )
            if len(urls) >= 2:
                img_tags = "\n".join([f'<img src="{url}" />' for url in urls])
                return f'\n<div class="image-grid">\n{img_tags}\n</div>\n\n'
            else:
                return f'\n<div class="single-image">\n<img src="{urls[0]}" />\n</div>\n\n'

        img_pattern = r'(?:!\[.*?\]\([^\)]+\)\s*)+'
        md = re.sub(img_pattern, replace_images, md)
        
        # 제목 추출
        title_tag = soup.select_one('div.se-title-text, h3.se_textarea, .pcol1')
        title = title_tag.get_text(strip=True) if title_tag else f"post_{log_no}"
        
        return {"title": title, "md": md.strip()}
    except Exception as e:
        print(f"    [오류] {e}")
        return None

def sync_new_posts():
    print(f"[{BLOG_ID}] 새 포스트 동기화 시작 (최신 레이아웃 적용)...")
    existing_log_nos = get_existing_log_nos()
    print(f"  기존 포스트 수: {len(existing_log_nos)}개")

    # 카테고리 목록 동적 조회 (신규 카테고리 자동 감지)
    scan_categories = list(CATEGORIES)
    try:
        cat_url = f"https://m.blog.naver.com/api/blogs/{BLOG_ID}/category-list"
        c_resp = requests.get(cat_url, headers=HEADERS, timeout=10)
        c_data = c_resp.json().get("result", {}).get("mylogCategoryList", [])
        if c_data:
            dynamic_cats = [
                (c["categoryNo"], c["categoryName"].replace("/", "_"))
                for c in c_data
                if not c.get("divisionLine") and c.get("categoryNo")
            ]
            if dynamic_cats:
                scan_categories = dynamic_cats
    except Exception as e:
        print(f"  [카테고리 목록 조회 실패, 기본 목록 사용]: {e}")

    new_posts = []
    # 카테고리별로 최신 글 2페이지만 스캔
    for c_no, c_name in scan_categories:
        for page in range(1, 3):
            api_url = f"https://m.blog.naver.com/api/blogs/{BLOG_ID}/post-list?page={page}&pageSize=20&categoryNo={c_no}&sortType=recentpost"
            try:
                resp = requests.get(api_url, headers=HEADERS, timeout=10)
                items = resp.json().get("result", {}).get("items", [])
                if not items: break

                found_new = False
                for item in items:
                    log_no = str(item.get("logNo"))
                    if log_no in existing_log_nos: continue
                    found_new = True
                    new_posts.append((c_no, c_name, item))

                if not found_new and page > 1:
                    break
            except Exception as e:
                print(f"  [카테고리 오류] {c_name}: {e}")
                break

    if not new_posts:
        print("\n[완료] 새로 추가된 포스트가 없습니다.")
        return

    print(f"\n새로 추가된 포스트: {len(new_posts)}개")
    print("-" * 60)

    saved = 0
    for c_no, c_name, item in new_posts:
        log_no = str(item.get("logNo"))
        date_str = ts_to_date(item.get("addDate", 0))

        print(f"  [{saved+1}/{len(new_posts)}] {date_str} | logNo: {log_no}")

        result = get_post_content(BLOG_ID, log_no)
        if not result:
            print(f"    [건너뜀] 본문을 가져올 수 없습니다.")
            continue

        title = result["title"]
        content = result["md"]

        cat_dir = os.path.join(BASE_DIR, safe_dirname(c_name))
        os.makedirs(cat_dir, exist_ok=True)
        fpath = os.path.join(cat_dir, f"{date_str}_{log_no}_{safe_filename(title)}.md")

        frontmatter = f"""---
title: "{sanitize_yaml(title)}"
date: {date_str}
category: "{sanitize_yaml(c_name)}"
categoryNo: {c_no}
logNo: {log_no}
source: "https://m.blog.naver.com/{BLOG_ID}/{log_no}"
thumbnail: "{item.get('thumbnailUrl', '')}"
description: "{sanitize_yaml(item.get('briefContents', ''))}"
---

{content}"""

        with open(fpath, "w", encoding="utf-8") as f:
            f.write(frontmatter)

        print(f"    [저장완료] {os.path.basename(fpath)}")
        saved += 1
        time.sleep(1.0)

    print(f"\n{'='*60}")
    print(f"[완료] 동기화: {saved}개 포스트 추가됨")
    print(f"{'='*60}")

if __name__ == "__main__":
    sync_new_posts()
