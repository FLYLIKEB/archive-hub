# -*- coding: utf-8 -*-
"""아카이브 전체 목차와 프론트 · 디자인 폴더 목차를 생성한다."""
from html import escape
from urllib.parse import quote
import os
import re

ARCHIVE = os.environ.get("ARCHIVE_DIR", "/workspace/work/FLYLIKEB.github.io/archive")

FOLDER_LINK = {"frontend-design": "프론트 · 디자인", "devops-infra": "DevOps · 서버"}

CATS = [
    ("agent-workflows", "🧭", "에이전트 워크플로 · 터미널 · 메모리",
     "AI 에이전트를 실제로 굴리는 법 — 스킬·플러그인 생태계, 터미널·병렬 실행 세팅, 사내 코드·메신저 온보딩, 장기 기억 설계."),
    ("review-security", "🛡️", "코드 리뷰 · 보안 · 가드레일",
     "리뷰를 어떻게 설계할지, AI 코딩을 어디서 멈추게 할지 — Claude Code 리뷰 팀, Cursor 가드레일, 보안 플러그인·버그헌터."),
    ("qa-release", "🚦", "QA · 테스트 · 앱 출시",
     "출시 전에 걸러내는 쪽 — 앱스토어 심사 거절 패턴, 페이지 소스 점검, 모바일 에이전트 테스터."),
    ("frontend-design", "🎨", "프론트 · 디자인",
     "UI/UX, 디자인 시스템, 레퍼런스 사이트와 디자인 결과물을 뽑아내는 스킬."),
    ("3d-game", "🎮", "3D · 게임",
     "Three.js·셰이더, 로우폴리 제작 과정, 1인 게임용 에셋 생성 도구."),
    ("devops-infra", "🛠️", "DevOps · CI/CD · 서버",
     "GitHub Actions, CI/CD 파이프라인, 원격 서버·SSH·보안 운영."),
]


def read_meta(path):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    m = re.match(r"^---\n(.*?)\n---", text, re.S)
    meta = {}
    body = text
    if m:
        body = text[m.end():]
        for line in m.group(1).splitlines():
            if ":" not in line:
                continue
            k, v = line.split(":", 1)
            v = v.strip()
            if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                v = v[1:-1].replace('\\"', '"')
            meta[k.strip()] = v
    title = meta.get("title")
    if not title:
        h = re.search(r"^#\s+(.+)$", body, re.M)
        title = h.group(1).strip() if h else "제목 없음"
    return meta, title


def short_date(d):
    p = d.split("-")
    return p[1] + "." + p[2] if len(p) == 3 else d


style = """
* {box-sizing:border-box}
body {margin:0; background:#f8f5ee; color:#29251f; font:1rem/1.65 system-ui,sans-serif; word-break:keep-all; overflow-wrap:anywhere}
main {max-width:64rem; margin:auto; padding:clamp(1.25rem,5vw,4.5rem)}
header {border-top:4px solid #832f34; padding-top:1.25rem}
h1,h2,li a {font-family:Georgia,'AppleMyungjo','Batang',serif}
h1 {font-size:clamp(3rem,8vw,6rem); line-height:1.15; margin:.25em 0}
h2 {font-size:clamp(1.6rem,4vw,2.4rem); line-height:1.35; margin:0}
small,time {color:#80343b; font:500 .85rem/1.5 system-ui,sans-serif; white-space:nowrap}
nav {display:flex; flex-wrap:wrap; gap:.3rem 1.4rem; border-block:1px solid #bbb1a3; padding:.7rem 0}
a {color:inherit; text-underline-offset:.25em}
nav a {padding:.35rem 0; font-size:.9rem}
a:hover,a:focus-visible {color:#832f34}
section {margin:3rem 0; scroll-margin-top:1rem}
section>p,li p,aside {color:#635b50}
ul {list-style:none; padding:0}
li {display:grid; grid-template-columns:3.2rem 1fr; gap:.5rem; padding:1rem 0; border-top:1px solid #d6cec0}
li a {font-size:1.22rem; font-weight:bold}
li p {margin:.3rem 0 0}
aside {font-size:.875rem; margin:1rem 0}
"""


def write_page(path, title, content):
    out = [
        "---", "layout: none", f'title: "{title} — 선립"', "---", "{::nomarkdown}",
        '<!doctype html><html lang="ko"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        f'<title>{title} — 선립</title><style>{style}</style></head><body><main>',
        *content,
        '</main></body></html>', '{:/nomarkdown}', '',
    ]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out))


def article_rows(rows, prefix=""):
    for date, title, summary, slug in rows:
        yield (
            f'<li><time>{escape(short_date(date))}</time><div>'
            f'<a href="{prefix}{quote(slug)}.html">{escape(title)}</a>'
            f'<p>{escape(summary)}</p></div></li>'
        )


sections = []
navigation = []
total = 0
for key, emoji, label, blurb in CATS:
    folder = os.path.join(ARCHIVE, key)
    rows = []
    for name in sorted(os.listdir(folder)):
        if name == "index.md" or not name.endswith(".md"):
            continue
        meta, title = read_meta(os.path.join(folder, name))
        slug = name[:-3]
        date = meta.get("date") or slug[:10]
        summary = meta.get("summary", "")
        rows.append((date, title, summary, slug))
    rows.sort(key=lambda r: r[0], reverse=True)
    total += len(rows)
    navigation.append(f'<a href="#{key}">{label} <small>{len(rows)}</small></a>')
    sections.append(f'<section id="{key}"><h2>{label} <small>{len(rows)}편</small></h2><p>{blurb}</p><ul>')
    sections.extend(article_rows(rows, key + "/"))
    sections.append('</ul>')
    if key in ("frontend-design", "devops-infra"):
        write_page(os.path.join(folder, "index.md"), label, [
            f'<nav aria-label="상위 폴더"><a href="../#{key}">← 전체 아카이브</a></nav>',
            f'<header><h1>{label}</h1><p>{blurb}</p><p>{len(rows)}편</p></header>',
            '<ul>', *article_rows(rows), '</ul>',
        ])
        sections.append(f'<a href="{key}/">{FOLDER_LINK.get(key, key)} 폴더 열기 →</a>')
    sections.append('</section>')

write_page(os.path.join(ARCHIVE, "index.md"), "아카이브", [
    f'<header><h1>아카이브</h1><p>공유받은 링크와 자료를 주제별로 정리해 둔 곳입니다. {len(CATS)}개 폴더, {total}편.</p></header>',
    '<nav aria-label="주제별 폴더">', *navigation, '</nav>',
    *sections,
    '<aside>예전 주소로 들어와도 새 주소로 자동 이동합니다.</aside>',
])
print("index.md written, total", total)
