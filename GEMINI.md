# Antigravity Rules & Directives (github_blog)

This repository contains the GitHub Pages blog (`https://sanjangboarder.com`, hosted via Cloudflare Pages from repository `sanjangboarder/sanjangboarder.github.io`).
Whenever working on content updates, translations, bug fixes, or feature additions in this repository, strictly adhere to the following rules:

---

## 1. 🚨 Content Translation Directives (영문 포스트 집필 철칙)
1. **임의 요약 및 축약 절대 금지 (Full 1:1 Content Translation)**:
   - 영문 포스트를 작성할 때 "핵심 요약"이나 "축약본" 형태로 분량을 줄이는 행위를 **절대 금지**합니다.
   - 국문 원문의 모든 문단, 사진/캡션, 세부 에피소드, 상세 스펙/수치, 실전 사용 팁, 결론까지 빠짐없이 **1:1 풀 텍스트(Full-Text) 정성 직접 번역**으로 집필해야 합니다.
2. **기계적 편의주의 스크립트 금지**:
   - `re.sub` 단순 치환이나 단어 번역기로 때우지 않고, 문맥과 뉘앙스를 살린 고품질 영문 아티클로 완성합니다.

---

## 2. 🔍 SEO & Meta Description Rules (Bing / Google 웹마스터 도구 준수)
1. **모든 포스트 `description` 필수 작성**:
   - 신규 포스트 추가 또는 기존 포스트 업데이트 시 frontmatter에 반드시 `description:` 필드를 포함해야 합니다.
2. **적정 길이 및 품질 (150~160자 권장, 최소 50자 이상)**:
   - 검색엔진(Bing, Google) 검색 결과 스니펫에 가장 적합한 **150~160자 내외**로 작성합니다.
   - 사이트 기본 문구나 카테고리명만 단순 나열하는 중복 문구 작성을 절대 금지하며, 해당 글만의 핵심 내용(장소, 대상어종, 장비 스펙, 결론 등)을 담은 고유한 요약이어야 합니다.
3. **영문 포스트 디스크립션**:
   - 150~160자의 자연스러운 영문 문장으로 작성하며 한국어 문자가 포함되지 않아야 합니다.
4. **포맷 안전성**:
   - YAML 파싱 에러를 방지하기 위해 줄바꿈 없는 한 줄 문자열로 작성하고 큰따옴표 내의 따옴표는 적절히 이스케이프합니다.

---

## 3. ✅ Mandatory Verification & Deployment Flow
1. **포스트 무결성 검증**:
   - 포스트 수정 또는 추가 후 반드시 `python engine/validate_posts.py`를 실행하여 에러(Errors)와 경고(Warnings)가 0건인지 확인합니다.
2. **Git Commit & Push**:
   - 원격 저장소(`main` 브랜치)에 커밋 및 푸시하여 GitHub Actions 배포를 완료합니다.
3. **IndexNow 즉시 색인 제출**:
   - 새 글 배포 후 `python engine/submit_indexnow.py`를 실행하여 Bing 및 IndexNow 검색엔진에 즉각 갱신을 알립니다.

---

## 4. ✍️ Korean Post Drafting & Unified Writing Skill
- 신규 국문 포스트 초안 작성, 조행기/장비·IT·맛집 리뷰 집필, 또는 원고 리라이팅 요청 시 전역 통합 스킬 **`sanjangboarder-blog-writer`** (`~/.gemini/config/skills/sanjangboarder-blog-writer/SKILL.md`)를 활성화하여 산장보더 고유의 구어체 문체 DNA 및 카테고리별 템플릿을 준수합니다.
- 집필 후 GitHub 블로그 배포 시에는 위 1~3번의 1:1 영문 번역, SEO `description`, 검증(`validate_posts.py`), IndexNow 제출 절차를 이어서 준수합니다.

---

## 5. 🖼️ Image Layout & Grid Rules (사진 배치 및 그리드 규격)
1. **문단 사이 사진 3장 → 1줄 3열 배치**:
   - 문단과 문단 사이에 사진이 3장 연속되는 경우 2+1(2줄)로 나누지 않고 반드시 1줄에 3장이 나란히 표시되도록 `<div class="image-grid">` 1개 블록 또는 빈 줄 없는 연속 마크다운 이미지로 작성합니다. (`astro.config.mjs`의 `rehypeImageLayout` 플러그인이 빌드 시 `data-img-count="3" data-cols="3"`으로 자동 정규화합니다.)
2. **1줄 2장 세로 길이 차이 4배 이상 → 2줄 단독 배치**:
   - 한 줄에 사진 2장을 나란히 배치할 때 동일 폭 기준 세로 비율(`naturalHeight / naturalWidth`) 차이가 **4배 이상**이면 나란히 묶지 않고 2줄로 1장씩 단독 배치합니다. (`<div class="single-image">` 2개로 분리 권장; 기존·동기화 포스트는 `src/pages/posts/[...slug].astro` 런타임 스크립트가 이미지 로드 시 자동 감지하여 `image-grid--stacked` 1열 레이아웃으로 전환합니다.)
3. **2장·3장 한 줄 배치 시 동일 세로 높이 정렬 (비율 기반 가로 폭 자동 조정)**:
   - 한 줄에 2장(세로 차이 4배 미만) 또는 3장이 나란히 표시될 때는 모든 사진의 세로 길이를 동일하게 맞추고, 각 사진의 가로 폭은 원본 종횡비(`naturalWidth / naturalHeight`)에 비례하여 `minmax(0, <w/h>fr)`로 자동 조정합니다(`src/pages/posts/[...slug].astro` `image-grid--justified`, 크롭·왜곡 없음).
4. **네이버 영상 링크 카드 및 영상 유도 문구 제외**:
   - GitHub 블로그 포스트에는 네이버 블로그로 이동하는 `.video-link-card`를 포함하지 않으며, 본문 내 "아래 영상 참고"·"영상으로 확인" 등 영상 유도 문구도 함께 제거합니다(`engine/sync_naver.py`, `engine/incremental_update.py`에서 `.se-module-video` 원천 제거; 추후 독립 재생 가능한 유튜브 임베드만 필요 시 예외 허용).
5. **지도 카드 구글 지도(Google Maps) 단일 통일**:
   - GitHub 블로그 포스트의 `.map-card`는 네이버 지도(`map.naver.com`) 대신 구글 지도 공식 검색 URL(`https://www.google.com/maps/search/?api=1&query=<장소명+주소>`, `target="_blank" rel="noopener noreferrer"`, 국문 `구글 지도로 보기` / 영문 `View on Google Maps`)을 사용합니다(`engine/sync_naver.py` 자동 생성).
