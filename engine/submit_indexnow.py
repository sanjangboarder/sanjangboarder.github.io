import sys
import os
import re
import json
import urllib.request
import urllib.parse
from pathlib import Path

if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

HOST = os.getenv("BLOG_HOST", "sanjangboarder.github.io")
KEY = "b0d7426bd0eb4753914b62c418457275"
KEY_LOCATION = f"https://{HOST}/{KEY}.txt"
INDEXNOW_ENDPOINT = "https://api.indexnow.org/indexnow"
BING_ENDPOINT = "https://www.bing.com/indexnow"

def _is_noindex_file(md_file: Path) -> bool:
    try:
        with md_file.open("r", encoding="utf-8", errors="ignore") as f:
            head = f.read(2048)
    except OSError:
        return False
    m = re.match(r'^---\r?\n(.*?)\r?\n---', head, re.DOTALL)
    if not m:
        return False
    return bool(re.search(r'^\s*noindex:\s*true\b', m.group(1), re.MULTILINE | re.IGNORECASE))

def get_sitemap_urls():
    """Fetch exact canonical percent-encoded URLs from the live sitemap."""
    headers = {"User-Agent": "Mozilla/5.0 (compatible; IndexNowSubmitter/1.0)", "Cache-Control": "no-cache"}
    def _fetch(url: str) -> str:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.read().decode("utf-8", errors="replace")

    index_url = f"https://{HOST}/sitemap-index.xml"
    index_xml = _fetch(index_url)
    child_sitemaps = re.findall(r"<loc>(.*?)</loc>", index_xml) or [f"https://{HOST}/sitemap-0.xml"]

    urls = []
    seen = set()
    for sm_url in child_sitemaps:
        sm_xml = _fetch(sm_url.strip())
        for loc in re.findall(r"<loc>(.*?)</loc>", sm_xml):
            u = loc.strip()
            if u and u not in seen:
                seen.add(u)
                urls.append(u)
    return urls

def get_all_urls():
    try:
        sitemap_urls = get_sitemap_urls()
        if sitemap_urls:
            print(f"🗺️ 라이브 사이트맵에서 정확한 Canonical URL {len(sitemap_urls)}개를 가져왔습니다.")
            return sitemap_urls
    except Exception as e:
        print(f"⚠️ 라이브 사이트맵 조회 실패 ({e}) — 로컬 마크다운 fallback을 사용합니다.")

    urls = [f"https://{HOST}/"]
    posts_dir = Path(__file__).parent.parent / "src" / "content" / "posts"

    for md_file in posts_dir.rglob("*.md"):
        rel_parts = md_file.relative_to(posts_dir).parts
        if "Samples" in rel_parts or ".deleted" in rel_parts:
            continue
        if _is_noindex_file(md_file):
            continue
        slug_parts = []
        for part in rel_parts:
            if part.endswith('.md'):
                part = part[:-3]
            part_slug = urllib.parse.quote(part.lower().replace(' ', '-'), safe='-_.~')
            slug_parts.append(part_slug)

        url = f"https://{HOST}/posts/" + "/".join(slug_parts) + "/"
        urls.append(url)

    return urls

def submit_single_url(target_url):
    """Option 3-1: Send one URL via HTTP GET request"""
    params = urllib.parse.urlencode({
        "url": target_url,
        "key": KEY,
        "keyLocation": KEY_LOCATION
    })
    req_url = f"{BING_ENDPOINT}?{params}"
    print(f"🔗 [GET 단일 제출] {target_url}")
    try:
        req = urllib.request.Request(req_url)
        with urllib.request.urlopen(req) as response:
            print(f"  ✅ 성공! HTTP 상태 코드: {response.getcode()}")
    except urllib.error.HTTPError as e:
        print(f"  ⚠️ HTTP Error {e.code}: {e.read().decode('utf-8')}")
    except Exception as e:
        print(f"  ⚠️ Error: {e}")

def submit_bulk_urls(urls):
    """Option 3-2: Submit bulk URLs via HTTP POST request"""
    print(f"🔑 Bing API Key: {KEY}")
    print(f"📍 Key Location: {KEY_LOCATION}")
    print(f"🚀 IndexNow API에 총 {len(urls)}개 Bulk URL 제출을 시작합니다...\n")
    
    chunk_size = 1000
    endpoints = [INDEXNOW_ENDPOINT, BING_ENDPOINT]
    
    for endpoint in endpoints:
        print(f"👉 Endpoint: {endpoint}")
        for i in range(0, len(urls), chunk_size):
            chunk = urls[i:i + chunk_size]
            payload = {
                "host": HOST,
                "key": KEY,
                "keyLocation": KEY_LOCATION,
                "urlList": chunk
            }
            
            json_data = json.dumps(payload).encode('utf-8')
            req = urllib.request.Request(
                endpoint,
                data=json_data,
                headers={'Content-Type': 'application/json; charset=utf-8'}
            )
            
            try:
                with urllib.request.urlopen(req) as response:
                    status = response.getcode()
                    print(f"  ✅ [Chunk {i//chunk_size + 1}] 제출 성공! HTTP 상태 코드: {status}")
            except urllib.error.HTTPError as e:
                err_msg = e.read().decode('utf-8')
                print(f"  ⚠️ [Chunk {i//chunk_size + 1}] HTTP Error {e.code}: {err_msg}")
            except Exception as e:
                print(f"  ⚠️ [Chunk {i//chunk_size + 1}] 오류 발생: {e}")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        # If single URL passed via CLI
        single_target = sys.argv[1]
        submit_single_url(single_target)
    else:
        # Default: Bulk submit all URLs
        url_list = get_all_urls()
        submit_bulk_urls(url_list)
