"""아카이브 허브 backend.

Reads the topic folders of FLYLIKEB/FLYLIKEB.github.io/archive from GitHub
(API tree + raw markdown), keeps a 60 second cache, and falls back to the local
checkout under /workspace/work/FLYLIKEB.github.io/archive when GitHub is out of
reach. Only list metadata and one-line summaries go into /api/load; article
bodies are served one at a time by /api/article.

Categories are discovered, not hardcoded: every `archive/<folder>/<file>.md` in
the repository becomes a category, so a new folder shows up by itself. The five
folders we know get a Korean label, emoji and blurb; anything else is labelled
from its folder name. Old-address redirect documents (`meta refresh`) and
`index.md` are skipped, so a folder left with nothing but redirects disappears.
"""

import ipaddress
import json
import os
import re
import time
import urllib.error
import urllib.request
from urllib.parse import quote, urljoin, urlsplit

from flask import Flask, jsonify, request

app = Flask(__name__)
try:  # keep Korean text readable in the JSON answer (smaller payload)
    app.json.ensure_ascii = False
except Exception:
    pass

DATA_DIR = os.environ.get("DATA_DIR") or os.path.dirname(os.path.abspath(__file__))
CACHE_PATH = os.path.join(DATA_DIR, "archive-cache.json")
BODY_DIR = os.path.join(DATA_DIR, "bodies")

REPO = "FLYLIKEB/FLYLIKEB.github.io"
BRANCH = "main"
TREE_API = "https://api.github.com/repos/%s/git/trees/%s?recursive=1" % (REPO, BRANCH)
RAW = "https://raw.githubusercontent.com/%s/%s/" % (REPO, BRANCH)
SITE = "https://flylikeb.github.io/archive/"
LOCAL_ARCHIVE = "/workspace/work/FLYLIKEB.github.io/archive"
CACHE_SECONDS = 60      # how old a list may be before /api/load refetches
REFRESH_THROTTLE = 30   # /api/refresh without ?force=1 refetches at most this often

# Known folders: Korean label, emoji, blurb. Order here is the order on screen.
CATEGORY_META = {
    "agent-workflows": {
        "emoji": "🧭",
        "short": "워크플로",
        "label": "에이전트 워크플로 · 터미널 · 메모리",
        "blurb": "AI 에이전트를 실제로 굴리는 법 — 스킬·플러그인 생태계, 터미널·병렬 실행, 사내 코드·메신저 온보딩, 장기 기억 설계",
    },
    "review-security": {
        "emoji": "🛡️",
        "short": "리뷰·보안",
        "label": "코드 리뷰 · 보안 · 가드레일",
        "blurb": "리뷰를 어떻게 설계할지, AI 코딩을 어디서 멈추게 할지 — 리뷰 팀 운영, 가드레일, 보안 플러그인·버그헌터",
    },
    "qa-release": {
        "emoji": "🚦",
        "short": "QA·출시",
        "label": "QA · 테스트 · 앱 출시",
        "blurb": "출시 전에 걸러내는 쪽 — 앱스토어 심사 거절 패턴, 페이지 소스 점검, 모바일 에이전트 테스터",
    },
    "frontend-design": {
        "emoji": "🎨",
        "short": "프론트·디자인",
        "label": "프론트 · 디자인",
        "blurb": "UI/UX, 디자인 시스템, 레퍼런스 사이트와 디자인을 뽑아내는 스킬",
    },
    "3d-game": {
        "emoji": "🎮",
        "short": "3D·게임",
        "label": "3D · 게임",
        "blurb": "Three.js·셰이더, 로우폴리 제작 과정, 1인 게임용 에셋 생성 도구",
    },
    "devops-infra": {
        "emoji": "🛠️",
        "short": "DevOps·서버",
        "label": "DevOps · CI/CD · 서버",
        "blurb": "GitHub Actions, CI/CD 파이프라인, 원격 서버·SSH·보안 운영",
    },
}
CAT_ORDER = list(CATEGORY_META)
FALLBACK_EMOJI = "📁"
REDIRECT_MARK = 'http-equiv="refresh"'

LIQUID_MARKER_RE = re.compile(r"^[ \t]*\{%\s*(?:end)?raw\s*%\}[ \t]*\r?\n?", re.M)
LIQUID_MARKER_INLINE_RE = re.compile(r"\{%\s*(?:end)?raw\s*%\}")


def _strip_liquid_markers(text):
    """Jekyll 전용 {% raw %} 표시는 다른 렌더러에서 보이지 않게 지운다."""
    text = LIQUID_MARKER_RE.sub("", text)
    return LIQUID_MARKER_INLINE_RE.sub("", text)


ARTICLE_RE = re.compile(r"^([A-Za-z0-9._-]+)/([A-Za-z0-9._-]+)\.md$")


# ---------------------------------------------------------------- helpers

def _get(url, timeout=8):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "pickle-archive-hub",
            "Accept": "application/vnd.github+json",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def _is_redirect(text, meta=None):
    """Old-address documents (meta refresh) and folder indexes are not articles."""
    head = text[:2000]
    if REDIRECT_MARK in head or "location.replace(" in head:
        return True
    if meta is None:
        meta, _ = _front_matter(text)
    return meta.get("layout") in ("null", "none")


def _front_matter(text):
    """Return (meta dict, body) for a markdown file with optional YAML front matter."""
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            head = text[3:end].strip("\n")
            body = text[end + 4:]
            if body.startswith("\n"):
                body = body[1:]
            meta = {}
            for line in head.splitlines():
                if ":" not in line:
                    continue
                k, v = line.split(":", 1)
                k = k.strip()
                v = v.strip()
                if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                    v = v[1:-1].replace('\\"', '"')
                meta[k] = v
            return meta, body
    return {}, text


def _tags(meta, text):
    raw = meta.get("tags", "")
    if raw:
        raw = raw.strip()
        if raw.startswith("[") and raw.endswith("]"):
            raw = raw[1:-1]
        return [t.strip().strip("\"'") for t in raw.split(",") if t.strip()]
    found = re.findall(r"^태그\*\*:\s*(.+)$", text, re.M)
    if found:
        return [t.strip().lstrip("#") for t in re.split(r"[\s,]+", found[0]) if t.strip()][:6]
    return []


def _title(meta, body):
    if meta.get("title"):
        return meta["title"]
    m = re.search(r"^#\s+(.+)$", body, re.M)
    return m.group(1).strip() if m else "제목 없음"


def _summary(meta, body):
    if meta.get("summary"):
        return meta["summary"]
    text = re.sub(r"^---.*?---\s*", "", body, flags=re.S)
    text = re.sub(r"^#.*$", "", text, count=1, flags=re.M)
    for block in re.split(r"\n\s*\n", text):
        block = block.strip()
        if not block or block.startswith(("-", "|", ">", "!", "```")):
            continue
        clean = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", block)
        clean = re.sub(r"[*_`#]", "", clean)
        clean = re.sub(r"\s+", " ", clean).strip()
        if clean:
            return clean[:160] + ("…" if len(clean) > 160 else "")
    return ""


def _cover_url(source, path):
    source = source.strip()
    if not source or any(ord(char) < 32 for char in source) or "\\" in source:
        return ""
    if source.startswith("//"):
        source = "https:" + source
    elif source.startswith("/"):
        source = RAW + source.lstrip("/")
    else:
        source = urljoin(RAW + "archive/" + path, source)
    try:
        url = urlsplit(source)
        host = (url.hostname or "").lower().rstrip(".")
        if url.scheme != "https" or not host or url.username or url.password or url.port not in (None, 443):
            return ""
        if "." not in host or host.endswith((".localhost", ".local", ".internal")):
            return ""
        try:
            if not ipaddress.ip_address(host).is_global:
                return ""
        except ValueError:
            pass
        if host == "shields.io" or host.endswith(".shields.io") or re.search(
            r"/(?:badge[s]?|pixel|tracking|spacer)(?:[/._-]|$)|/badge\.svg$", url.path, re.I
        ):
            return ""
        return url._replace(path=quote(url.path, safe="/:@!$&'()*+,;=%-._~")).geturl()
    except ValueError:
        return ""


def _default_cover(path):
    category = path.split("/", 1)[0]
    return SITE + "assets/covers/" + (category if category in CATEGORY_META else "general") + ".webp"


def _article_image(meta, body, path):
    for key in ("image", "thumbnail", "cover", "og_image"):
        url = _cover_url(meta.get(key, ""), path)
        if url:
            return url
    # Documentation often demonstrates image syntax inside code blocks.
    prose = re.sub(r"(?ms)^ {0,3}(`{3,}|~{3,})[^\n]*\n.*?^ {0,3}\1[ \t]*$", "", body)
    for match in re.finditer(r"""!\[[^\]]*\]\(\s*(?:<([^>]+)>|([^\s)]+))|<img\b[^>]*>""", prose, re.I):
        source = match[1] or match[2]
        if source is None:
            tag = match[0]
            if re.search(r"""\b(?:width|height)\s*=\s*["']?(?:0|1)[ "']*(?:/?>|\s)""", tag, re.I):
                continue
            src = re.search(r"""\ssrc\s*=\s*(["'])(.*?)\1""", tag, re.I)
            source = src[2] if src else ""
        url = _cover_url(source, path)
        if url:
            return url
    return _default_cover(path)


def _parse(path, text):
    """path like 'agent-workflows/2026-12-06-foo.md' -> article dict."""
    folder, name = path.split("/", 1)
    meta, body = _front_matter(text)
    slug = name[:-3]
    date = meta.get("date") or (slug[:10] if re.match(r"^\d{4}-\d{2}-\d{2}", slug) else "")
    return {
        "path": path,
        "category": folder,
        "slug": slug,
        "title": _title(meta, body),
        "date": date,
        "summary": _summary(meta, body),
        "image": _article_image(meta, body, path),
        "tags": _tags(meta, text)[:6],
        "url": SITE + folder + "/" + slug + ".html",
    }


def _body_path(sha):
    return os.path.join(BODY_DIR, sha + ".md")


def _read_cache():
    try:
        with open(CACHE_PATH, encoding="utf-8") as f:
            cache = json.load(f)
        for article in cache.get("articles", []):
            if "image" in article:
                continue
            path = article["path"]
            sha = cache.get("shas", {}).get(path)
            original = _body_path(sha) if sha else os.path.join(LOCAL_ARCHIVE, path)
            try:
                with open(original, encoding="utf-8") as body_file:
                    meta, body = _front_matter(body_file.read())
                article["image"] = _article_image(meta, body, path)
            except OSError:
                article["image"] = _default_cover(path)
        return cache
    except Exception:
        return None


def _write_cache(data):
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        tmp = CACHE_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
        os.replace(tmp, CACHE_PATH)
    except Exception:
        pass


def _local_articles():
    """Build the article list from the local checkout (same shape as the API path)."""
    articles = []
    if not os.path.isdir(LOCAL_ARCHIVE):
        return articles
    for folder in sorted(os.listdir(LOCAL_ARCHIVE)):
        if folder.startswith((".", "_")):
            continue
        full = os.path.join(LOCAL_ARCHIVE, folder)
        if not os.path.isdir(full):
            continue
        for name in sorted(os.listdir(full)):
            if not name.endswith(".md") or name.lower() in ("index.md", "readme.md"):
                continue
            try:
                with open(os.path.join(full, name), encoding="utf-8") as f:
                    text = f.read()
            except Exception:
                continue
            if _is_redirect(text):
                continue
            articles.append(_parse(folder + "/" + name, text))
    return articles


def _github_articles():
    """Fetch the tree, download changed markdown, and return the article list."""
    tree = json.loads(_get(TREE_API))
    if tree.get("truncated"):
        raise RuntimeError("truncated tree")
    articles = []
    os.makedirs(BODY_DIR, exist_ok=True)
    wanted = []
    for blob in tree.get("tree", []):
        if blob.get("type") != "blob":
            continue
        path = blob.get("path", "")
        if not path.startswith("archive/"):
            continue
        rel = path[len("archive/"):]
        m = ARTICLE_RE.match(rel)
        if not m:
            continue
        if m.group(2).lower() in ("index", "readme"):
            continue
        wanted.append((blob, rel))
    if not wanted:
        raise RuntimeError("no archive files in tree")
    for blob, rel in wanted:
        sha = blob.get("sha", "")
        cached_body = _body_path(sha)
        try:
            if sha and os.path.exists(cached_body):
                with open(cached_body, encoding="utf-8") as f:
                    text = f.read()
            else:
                text = _get(RAW + blob["path"])
                if sha:
                    try:
                        with open(cached_body, "w", encoding="utf-8") as f:
                            f.write(text)
                    except Exception:
                        pass
        except Exception:
            continue  # one unreadable file must not hide the rest
        if _is_redirect(text):
            continue
        art = _parse(rel, text)
        art["sha"] = sha
        articles.append(art)
    return articles


def _sorted(articles):
    return sorted(articles, key=lambda a: (a.get("date") or "", a.get("title") or ""), reverse=True)


def _cache_payload(articles, mode):
    return {
        "fetched_at": int(time.time()),
        "mode": mode,
        "articles": [
            {k: v for k, v in a.items() if k != "sha"} for a in articles
        ],
        "shas": {a["path"]: a.get("sha", "") for a in articles},
    }


def _load_articles(force=False):
    cache = _read_cache()
    if not force and cache and time.time() - cache.get("fetched_at", 0) < CACHE_SECONDS:
        return cache
    try:
        articles = _github_articles()
        cache = _cache_payload(articles, "github")
        _write_cache(cache)
        return cache
    except Exception:
        local = _local_articles()
        if local:
            cache = _cache_payload(local, "local")
            _write_cache(cache)
            return cache
        if cache:
            cache["mode"] = "cache"
            return cache
        return {"fetched_at": 0, "mode": "empty", "articles": [], "shas": {}}


def _humanize(key):
    """Folder name -> a readable label for folders whose label we do not know."""
    label = key.replace("-", " ").replace("_", " ").strip()
    return label[:1].upper() + label[1:] if label[:1].isascii() else label


def _categories(articles):
    """Categories from the folders that actually hold at least one article."""
    counts = {}
    for a in articles:
        key = a.get("category")
        if key:
            counts[key] = counts.get(key, 0) + 1
    known = [k for k in CAT_ORDER if counts.get(k)]
    extra = sorted(k for k in counts if k not in CATEGORY_META)
    cats = []
    for key in known + extra:
        meta = CATEGORY_META.get(key)
        if meta:
            cats.append({
                "key": key,
                "emoji": meta["emoji"],
                "short": meta.get("short") or meta["label"],
                "label": meta["label"],
                "blurb": meta["blurb"],
                "count": counts[key],
            })
        else:
            cats.append({
                "key": key,
                "emoji": FALLBACK_EMOJI,
                "short": _humanize(key),
                "label": _humanize(key),
                "blurb": "새로 추가된 폴더 · %d편" % counts[key],
                "count": counts[key],
            })
    return cats


def _public(cache):
    articles = cache.get("articles", [])
    return {
        "categories": _categories(articles),
        "total": len(articles),
        "articles": _sorted(articles),
    }


# ---------------------------------------------------------------- routes

@app.get("/api/version")
def version():
    return jsonify(release=os.environ.get("ARCHIVE_RELEASE", "local"))


@app.get("/api/load")
def load():
    return jsonify(_public(_load_articles()))


@app.get("/api/refresh")
def refresh():
    force = (request.args.get("force") or "").lower() in ("1", "true", "yes", "on")
    if force:
        return jsonify(_public(_load_articles(force=True)))
    stale = time.time() - _read_cache_ts() > REFRESH_THROTTLE
    return jsonify(_public(_load_articles(force=stale)))


def _read_cache_ts():
    cache = _read_cache()
    return cache.get("fetched_at", 0) if cache else 0


@app.get("/api/article")
def article():
    path = (request.args.get("path") or "").strip()
    if not ARTICLE_RE.match(path):
        return jsonify(error="bad path"), 400
    if path.split("/", 1)[1].lower() in ("index.md", "readme.md"):
        return jsonify(error="bad path"), 400
    cache = _read_cache()
    if not cache:
        cache = _load_articles()
    sha = (cache.get("shas") or {}).get(path)
    text = None
    if sha and os.path.exists(_body_path(sha)):
        with open(_body_path(sha), encoding="utf-8") as f:
            text = f.read()
    if text is None:
        try:
            text = _get(RAW + "archive/" + path)
        except Exception:
            local_file = os.path.join(LOCAL_ARCHIVE, path)
            if os.path.exists(local_file):
                with open(local_file, encoding="utf-8") as f:
                    text = f.read()
    if text is None:
        return jsonify(error="not found"), 404
    meta, body = _front_matter(text)
    body = _strip_liquid_markers(body)
    if _is_redirect(text, meta):
        return jsonify(error="not found"), 404
    art = _parse(path, text)
    art["markdown"] = body
    return jsonify(art)


if __name__ == "__main__":
    app.run(port=5000)
