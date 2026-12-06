---
title: "🌅 아침 트렌드 스킬·기능 3선 아카이빙"
kind: scheduled-action
schedule:
  - repeat: daily
    at: "08:15"
flexible: true
---

매일 아침 최근 24~48시간 사이 X(Twitter)와 GitHub·개발자 커뮤니티에서 새로 뜨고 있는 트렌디한 플러그인, AI 코딩 스킬(Claude Code / Codex), 프론트엔드·개발 생산성 기능 중 사용자(백엔드·프론트·3D/게임·1인 개발)에게 실제로 쓸 만한 **3가지**를 찾아 아카이빙하고 소개한다.

## 실행 절차

1. **중복 방지 확인**:
   - `work/FLYLIKEB.github.io/archive/` 하위 폴더(`agent-workflows/`, `review-security/`, `qa-release/`, `frontend-design/`, `3d-game/` 등)의 기존 파일 목록을 먼저 확인해 이미 아카이빙한 도구·저장소는 제외한다.

2. **트렌드 탐색 및 1차 검증**:
   - `xsearch`와 `web_search`로 최근 24~48시간 내 화제가 된 Claude Code / Codex 스킬, 플러그인, MCP, 프론트엔드/터미널/개발 도구를 찾는다.
   - 후보 3개를 추린 뒤 반드시 `gh api` 또는 `web_fetch`로 **실제 GitHub 저장소 URL, 라이선스, 스타 수, 최근 커밋, 설치/사용법, 주의점(보안·토큰 비용·제약)**을 직접 검증한다. 확인되지 않은 수치나 추측은 적지 않는다.

3. **GitHub 아카이브 추가 (`work/FLYLIKEB.github.io`)**:
   - `work/FLYLIKEB.github.io`에서 `git pull --rebase` 후, 3가지를 묶은 오늘의 트렌드 아카이브 문서를 주제에 맞는 폴더(주로 `archive/agent-workflows/YYYY-MM-DD-daily-trending-tools.md`, 보안·리뷰 위주면 `review-security/`, QA·테스트면 `qa-release/`, 프론트/디자인이면 `frontend-design/`, 3D/게임이면 `3d-game/`)에 작성한다.
   - 새 글을 처음 저장할 때 원문에서 글의 주제를 보여 주는 제품 화면이나 사진 한 장을 골라 Markdown 머리말에 `image: "이미지의 공개 HTTPS 절대 주소"`를 적는다. 주소를 로그인 없이 열어 실제 이미지와 내용을 확인한다. 원문에 쓸 만한 이미지가 없으면 이번 글에서 소개하는 도구 화면을 직접 캡처해 사이트에 함께 저장하고 그 공개 주소를 넣는다. 공개 전에 캡처에서 개인정보·토큰이 보이는지 확인한다.
   - 공개 저장소이므로 회사명·입사일·개인정보는 절대 넣지 않는다.
   - `archive/index.md` 목록도 함께 최신화하고 커밋·푸시한 뒤 라이브 `.html` URL이 HTTP 200으로 뜨는지 확인한다.
   - `mini-app call ca2e4ccb-c8fd-45c0-84f6-d53fa2bed69c GET "api/refresh?force=1"`을 호출해 `아카이브 허브` 미니앱에도 새 글이 즉시 들어가도록 갱신한다.
   - `python3 work/pickle-office/log_activity.py done "아침 트렌드 3선 아카이빙" --note "..."`로 비서실 활동 로그를 남긴다.

4. **사용자 소개**:
   - 오늘 고른 3가지의 핵심 기능·장점·주의점 한 줄씩과 방금 올라간 아카이브 라이브 링크, 그리고 `아카이브 허브` 미니앱 링크를 짧고 읽기 쉽게 전달한다.
   - 마땅한 신규 3건을 찾지 못했거나 장애가 나면 억지로 채우지 말고 확인된 범위만 알린다.
