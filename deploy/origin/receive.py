#!/usr/bin/python3
"""Forced SSH command installed by the server operator, run as archive-hub-ci."""
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import zipfile

ROOT = Path("/opt/archive-hub/runtime")
CURRENT = ROOT / "current"
FILES = {"app.py", "index.html", "requirements.txt"}
LIMIT = 4 * 1024 * 1024
ENDPOINTS = ("https://coop.gosanun.chamung.com/archive-hub", "https://archive.zenleaf.cc")


def activate(target):
    link = ROOT / "next"
    link.unlink(missing_ok=True)
    link.symlink_to(target)
    link.replace(CURRENT)
    subprocess.run(["sudo", "-n", "/usr/bin/systemctl", "restart", "archive-hub.service"], check=True)


def read_url(base, path):
    request = Request(base + path, headers={"User-Agent": "ArchiveHub-Deployment/1.0"})
    with urlopen(request, timeout=20) as response:
        return response.read()


def check(base, revision, release):
    for attempt in range(10):
        try:
            if json.loads(read_url(base, "/api/version"))["release"] == revision:
                break
        except OSError as error:
            print(f"Waiting for {base}: {error}", file=sys.stderr)
        time.sleep(1)
    else:
        raise RuntimeError("API did not start with the expected revision")
    page = read_url(base, "/")
    if base == "https://archive.zenleaf.cc":
        # The edge can inject its analytics script on a separate line.
        page = re.sub(rb'^<script [^>]*src="https://static\.cloudflareinsights\.com/beacon\.min\.js/[^"]+"[^>]*></script>\r?\n',
                      b"", page, flags=re.MULTILINE)
    if page != (release / "index.html").read_bytes():
        raise RuntimeError(f"{base} served different application HTML")
    listing = json.loads(read_url(base, "/api/load"))
    if not listing["articles"] or listing["total"] != len(listing["articles"]):
        raise RuntimeError("Article list is unavailable")
    query = urlencode({"path": listing["articles"][0]["path"]})
    if not json.loads(read_url(base, "/api/article?" + query))["markdown"].strip():
        raise RuntimeError("Article reader is unavailable")


def main():
    match = re.fullmatch(r"deploy ([a-f0-9]{40})", os.environ.get("SSH_ORIGINAL_COMMAND", ""))
    if not match:
        raise ValueError("Expected deploy and a full commit SHA")
    revision = match.group(1)
    payload = sys.stdin.buffer.read(LIMIT + 1)
    if len(payload) > LIMIT:
        raise ValueError("Release is too large")
    previous = CURRENT.resolve(strict=True)
    release = Path(tempfile.mkdtemp(prefix=revision + "-", dir=ROOT / "releases"))
    try:
        release.chmod(0o755)
        with zipfile.ZipFile(io.BytesIO(payload)) as package:
            entries = package.infolist()
            if len(entries) != len(FILES) or {e.filename for e in entries} != FILES:
                raise ValueError("Unexpected release contents")
            if any(e.compress_type != zipfile.ZIP_STORED for e in entries):
                raise ValueError("Only stored entries are accepted")
            for entry in entries:
                (release / entry.filename).write_bytes(package.read(entry))

        # Rebuild dependencies only on requirements changes. The prior release
        # retains its environment so restoring the symlink also restores packages.
        requirements = release / "requirements.txt"
        env = ROOT / "envs" / hashlib.sha256(requirements.read_bytes()).hexdigest()
        if not (env / ".ready").exists():
            if env.exists():
                shutil.rmtree(env)
            subprocess.run(["python3", "-m", "venv", str(env)], check=True)
            subprocess.run([str(env / "bin/pip"), "install", "--only-binary=:all:",
                            "-r", str(requirements), "gunicorn"], check=True)
            (env / ".ready").touch()
        (release / "venv").symlink_to(env)
        (release / "release.env").write_text("ARCHIVE_RELEASE=" + revision + "\n")
        subprocess.run([str(env / "bin/python"), "-c", "from app import app"], cwd=release, check=True)
        activate(release)
        for endpoint in ENDPOINTS:
            check(endpoint, revision, release)
    except BaseException:
        if CURRENT.resolve() == release:
            activate(previous)
            print("Restored previous release", previous.name, file=sys.stderr)
        shutil.rmtree(release)
        raise
    for old in (ROOT / "releases").iterdir():
        if old.is_dir() and old not in (previous, release):
            shutil.rmtree(old)
    print("Deployed and verified", revision)


if __name__ == "__main__":
    main()
