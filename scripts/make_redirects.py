# -*- coding: utf-8 -*-
"""5개 분류 세분화 후 옛 주소(archive/<slug>, archive/skills-plugins/<slug>) 리다이렉트 생성."""
import os
import re

ARCHIVE = "/workspace/work/FLYLIKEB.github.io/archive"
SITE = "https://flylikeb.github.io/archive/"
OLD = "skills-plugins"

MOVE = {
    "agent-workflows": [
        "2026-12-06-mac-claude-codex-terminal-setup",
        "2026-12-06-claude-codex-skills-and-omc-review",
        "2026-12-05-company-code-messenger-onboarding-tools",
        "2026-11-29-meow2149-agent-memory-subsystem-design",
    ],
    "review-security": [
        "2026-10-26-addyosmani-claude-code-code-review",
        "2026-11-25-tyay2015-cursor-lauren-ai-coding-guardrails",
        "2026-12-01-ClaudeCode_love-claude-security-plugin-github-actions",
        "2026-12-02-s21walker-claude-bughunter-681-reports",
    ],
    "qa-release": [
        "2026-11-26-lucian__03-app-store-compliance-skill",
        "2026-11-29-leehyoyoul-page-source-check-skill",
        "2026-12-03-aibrary_ai-mobile-agent-testers",
    ],
}

TEMPLATE = """---
layout: null
sitemap: false
---

<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="refresh" content="0; url={url}">
<link rel="canonical" href="{url}">
<title>이 글이 옮겨졌습니다 — {title}</title>
<style>
body{{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;background:#142419;color:#edefe6;font-family:'Pretendard',system-ui,sans-serif;padding:24px}}
a{{color:#a8d5b5}}
.box{{max-width:34rem;line-height:1.7}}
.k{{font-size:13px;letter-spacing:.14em;text-transform:uppercase;color:#8fae96}}
</style>
</head>
<body>
<div class="box">
<p class="k">아카이브 · 이동됨</p>
<p>이 글은 주제별 폴더로 옮겨졌습니다. 잠시 후 새 주소로 이동합니다.</p>
<p><a href="{url}">{url}</a></p>
<p><a href="https://flylikeb.github.io/archive/">전체 목록 보기 →</a></p>
</div>
<script>location.replace("{url}");</script>
</body>
</html>
"""


def title_of(path):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    m = re.match(r"^---\n(.*?)\n---", text, re.S)
    if m:
        t = re.search(r'^title:\s*"(.*)"\s*$', m.group(1), re.M)
        if t:
            return t.group(1).replace('\\"', '"')
    h = re.search(r"^#\s+(.+)$", text, re.M)
    return h.group(1).strip() if h else "아카이브 글"


os.makedirs(os.path.join(ARCHIVE, OLD), exist_ok=True)
written = []
for folder, slugs in MOVE.items():
    for slug in slugs:
        src = os.path.join(ARCHIVE, folder, slug + ".md")
        assert os.path.exists(src), src
        url = SITE + folder + "/" + slug + ".html"
        html = TEMPLATE.format(url=url, title=title_of(src))
        for target in (os.path.join(ARCHIVE, slug + ".md"),
                       os.path.join(ARCHIVE, OLD, slug + ".md")):
            with open(target, "w", encoding="utf-8") as f:
                f.write(html)
            written.append(target)

print("written", len(written))
for w in written:
    print(os.path.relpath(w, ARCHIVE))
