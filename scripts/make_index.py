# -*- coding: utf-8 -*-
"""archive/index.md — 5개 카테고리 목차 자동 생성."""
import os
import re

ARCHIVE = "/workspace/work/FLYLIKEB.github.io/archive"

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


out = [
    "---",
    'title: "아카이브 — 선립"',
    "---",
    "",
    "# 아카이브",
    "",
    "공유받은 링크와 자료를 주제별로 정리해 둔 곳입니다. 5개 폴더, 20편.",
    "",
]
for key, emoji, label, _blurb in CATS:
    out.append("- %s [%s](#%s)" % (emoji, label, key))
out.append("")
out.append("> 예전 주소(`/archive/<파일>.html`, `/archive/skills-plugins/<파일>.html`)로 들어와도 새 주소로 자동 이동합니다.")
out.append("")

total = 0
for key, emoji, label, blurb in CATS:
    folder = os.path.join(ARCHIVE, key)
    rows = []
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".md"):
            continue
        meta, title = read_meta(os.path.join(folder, name))
        slug = name[:-3]
        date = meta.get("date") or slug[:10]
        summary = meta.get("summary", "")
        rows.append((date, title, summary, slug))
    rows.sort(key=lambda r: r[0], reverse=True)
    total += len(rows)
    out.append("")
    out.append('<a id="%s"></a>' % key)
    out.append("")
    out.append("## %s %s · %d편" % (emoji, label, len(rows)))
    out.append("")
    out.append(blurb)
    out.append("")
    out.append("| 날짜 | 글 | 기능 |")
    out.append("|---|---|---|")
    for date, title, summary, slug in rows:
        out.append("| %s | [%s](%s/%s.html) | %s |" % (short_date(date), title, key, slug, summary))
    out.append("")

out.append("")

assert total == 20, total
with open(os.path.join(ARCHIVE, "index.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(out))
print("index.md written, total", total)
