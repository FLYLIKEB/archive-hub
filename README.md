# 아카이브 허브 · 매일 아침 트렌드 아카이빙 자동화

`FLYLIKEB.github.io/archive/`에 쌓이는 아카이브 글을 읽어 보여 주는 **미니앱(아카이브 허브)** 의 코드와, 매일 아침 08:15에 트렌드 3건을 찾아 아카이빙하는 **자동화 프롬프트**, 그리고 아카이브 운영에 쓰는 **정리 스크립트**를 모아 둔 비공개 저장소입니다.

- 라이브 아카이브: <https://flylikeb.github.io/archive/>
- 미니앱: 피클 앱의 `아카이브 허브` (이 저장소의 `mini-app/` 코드로 동작)

## 구조

```
archive-hub/
├── mini-app/
│   ├── index.html                 # 화면 한 장 — 목록·검색·카테고리 칩·본문 시트
│   └── app.py                     # Flask 백엔드 — GitHub의 archive 폴더를 읽어 JSON으로 제공
├── automation/
│   └── daily-trend-briefing.md    # 매일 08:15 자동화의 원본 프롬프트·실행 규칙
├── scripts/
│   ├── make_index.py              # 전체 목차와 frontend-design 폴더 목차 생성
│   └── make_redirects.py          # 옛 주소(/archive/<slug>, /archive/skills-plugins/<slug>) → 새 주소 리다이렉트 문서 생성
└── README.md
```

캐시(`bodies/`, `archive-cache.json`), `__pycache__`, 임시 JSON·백업은 저장소에 넣지 않습니다(`.gitignore`).

## 6개 카테고리

`FLYLIKEB.github.io` 저장소의 `archive/<폴더>/<파일>.md`에서 폴더 하나가 곧 카테고리 하나입니다.

| 폴더 | 라벨 | 내용 |
|---|---|---|
| `agent-workflows` | 🧭 에이전트 워크플로 · 터미널 · 메모리 | 스킬·플러그인 생태계, 터미널·병렬 실행, 사내 코드·메신저 온보딩, 장기 기억 설계 |
| `review-security` | 🛡️ 코드 리뷰 · 보안 · 가드레일 | 리뷰 팀 운영, Cursor 가드레일, 보안 플러그인·버그헌터 |
| `qa-release` | 🚦 QA · 테스트 · 앱 출시 | 앱스토어 심사 거절 패턴, 페이지 소스 점검, 모바일 에이전트 테스터 |
| `frontend-design` | 🎨 프론트 · 디자인 | UI/UX, 디자인 시스템, 레퍼런스 사이트·디자인 추출 스킬 |
| `3d-game` | 🎮 3D · 게임 | Three.js·셰이더, 로우폴리 제작 과정, 1인 게임용 에셋 생성 도구 |
| `devops-infra` | 🛠️ DevOps · CI/CD · 서버 | GitHub Actions 보안·속도, 무중단 배포(Kamal·Coolify·Dokploy), 원격 서버·SSH·모니터링 |

카테고리는 **하드코딩이 아니라 발견**됩니다. 위 6개 폴더는 한국어 라벨·이모지·설명이 붙어 있고, 새 폴더를 만들면 폴더 이름을 그대로 라벨로 달아 자동으로 화면에 나타납니다. 글이 하나도 남지 않은 폴더(리다이렉트 문서만 있는 경우 등)는 목록에서 사라집니다.

## 미니앱 동작 방식

`mini-app/app.py`가 GitHub의 `FLYLIKEB/FLYLIKEB.github.io` 저장소 `main` 브랜치를 직접 읽습니다.

1. **목록** — `git/trees/main?recursive=1`로 트리를 받아 `archive/<폴더>/<파일>.md`만 추립니다. 파일은 blob SHA 기준으로 `bodies/<sha>.md`에 캐시하므로, 바뀐 글만 `raw.githubusercontent.com`에서 내려받습니다.
2. **카테고리** — 실제로 글이 있는 폴더만 집계해 칩으로 만듭니다.
3. **본문** — 목록에는 제목·날짜·한 줄 요약·태그만 담고, 글을 누를 때 `/api/article?path=...`로 본문 마크다운을 하나씩 가져옵니다.
4. **캐시·갱신** — `/api/load`는 60초 캐시, `/api/refresh`는 30초 스로틀, `?force=1`은 즉시 재수집입니다. 새 글을 올리고 ↻를 누르면 바로 보입니다.
5. **폴백** — GitHub API가 막히면 로컬 체크아웃(`/workspace/work/FLYLIKEB.github.io/archive`) → 마지막 캐시 순서로 떨어집니다.

리다이렉트 문서(`meta refresh`)와 `index.md`·`README.md`는 글로 세지 않습니다.

### 로컬 실행

```bash
cd mini-app
pip install flask
python3 app.py          # http://localhost:5000
```

`DATA_DIR` 환경변수로 캐시 위치를 바꿀 수 있습니다(기본은 `app.py`가 있는 폴더).

## 매일 08:15 자동화 흐름

`automation/daily-trend-briefing.md`가 원본 프롬프트입니다. 피클 워크스페이스에서 매일 08:15에 실행되며, 하는 일은 이렇습니다.

1. `work/FLYLIKEB.github.io/archive/`의 기존 파일을 훑어 **이미 아카이빙한 도구는 제외**.
2. X(Twitter)와 웹 검색으로 최근 24~48시간 화제가 된 Claude Code / Codex 스킬·플러그인·MCP·개발 도구를 찾음.
3. 후보 3건을 `gh api`·`web_fetch`로 **저장소 URL·라이선스·스타·최근 커밋·사용법·주의점**까지 직접 검증 — 확인 안 된 수치는 쓰지 않음.
4. `work/FLYLIKEB.github.io`에서 `git pull --rebase` 후 주제에 맞는 폴더에 `YYYY-MM-DD-daily-trending-tools.md` 작성, `archive/index.md` 목차 갱신, 커밋·푸시, 라이브 `.html`이 HTTP 200인지 확인.
5. 미니앱에 `api/refresh?force=1`을 호출해 새 글을 즉시 반영하고, 비서실 활동 로그를 남김.
6. 고른 3건의 핵심·장점·주의점 한 줄씩과 라이브 링크, 미니앱 링크를 전달. 마땅한 신규 3건이 없거나 장애가 있으면 억지로 채우지 않음.

## FLYLIKEB.github.io/archive와의 관계

| | 역할 |
|---|---|
| `FLYLIKEB.github.io/archive/` | **원본.** 마크다운 글이 사는 곳이자 공개 사이트(`flylikeb.github.io/archive/`) |
| 이 저장소 | **도구.** 그 원본을 읽어 보여 주는 미니앱 코드, 자동화 프롬프트, 목차·리다이렉트 생성 스크립트 |

글은 `FLYLIKEB.github.io`에만 쌓이고, 이 저장소는 글을 복제하지 않습니다. 목차는 사이트 쪽 파일입니다. `ARCHIVE_DIR=/사이트/체크아웃/archive python3 scripts/make_index.py`로 전체 목차와 프론트·디자인 목차를 갱신합니다. 편수는 원본 글에서 계산합니다.

## 보안

비공개 저장소입니다. 토큰·비밀번호·개인정보는 담지 않고, 공개 저장소(`FLYLIKEB.github.io`)에 올리는 아카이브 글에도 회사명·입사일 등 개인정보를 넣지 않는 규칙을 자동화 프롬프트에 두고 있습니다.
