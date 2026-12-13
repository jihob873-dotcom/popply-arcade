#!/usr/bin/env python3
"""Deploy site/ to the Popply Vercel project without the Vercel CLI.

The CLI is not installed in this environment, so this talks to the public
deployment API with the team token kept in ../horti-team-room/credentials.json.
The token is never printed.

    python3 tools/deploy_vercel.py --dry-run
    python3 tools/deploy_vercel.py

Exit code 0 when the production deployment reports READY.
"""
from __future__ import annotations

import base64
import json
import pathlib
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
CRED = ROOT.parent / "horti-team-room" / "credentials.json"
# project ids written by `vercel link`; the token belongs to the same team
PROJECT_FILE = SITE / ".vercel" / "project.json"
API = "https://api.vercel.com"

SKIP_DIRS = {".vercel", "__pycache__", "node_modules", ".git"}
SKIP_FILES = {".env.local", ".env", ".DS_Store", ".gitignore"}


def project_info() -> dict:
    raw = PROJECT_FILE.read_text(encoding="utf-8")
    raw = raw.replace("projectId:", '"projectId":').replace("orgId:", '"orgId":')
    raw = raw.replace(",projectName:", ',"projectName":')
    # the file is JSON with unquoted keys; normalise it
    import re
    pairs = dict(re.findall(r'"?(\w+)"?\s*:\s*"([^"]+)"', raw))
    return pairs


def token() -> str:
    data = json.loads(CRED.read_text(encoding="utf-8"))
    return data["vercel"]["access_token"]


def files() -> list[tuple[str, bytes]]:
    out = []
    for path in sorted(SITE.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(SITE)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        if rel.name in SKIP_FILES:
            continue
        out.append((rel.as_posix(), path.read_bytes()))
    return out


def request(method: str, url: str, tok: str, body: dict | None = None) -> dict:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", "Bearer " + tok)
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        payload = exc.read().decode("utf-8", "replace")
        raise SystemExit(f"Vercel API {exc.code}: {payload[:500]}")


def main() -> int:
    dry = "--dry-run" in sys.argv
    info = project_info()
    team = info["orgId"]
    project = info["projectId"]
    name = info["projectName"]
    bundle = files()
    total = sum(len(b) for _, b in bundle)
    print(f"{len(bundle)} files · {total/1024:.1f} KB → {name} ({project}, team {team})")
    for rel, raw in bundle:
        print(f"  {rel:44} {len(raw)/1024:8.1f} KB")
    if dry:
        return 0
    tok = token()
    body = {
        "name": name,
        "project": project,
        "target": "production",
        # A plain file deployment does not get the /_vercel/insights/* routes that
        # Web Analytics needs; running the static builder does, so keep "builds".
        "version": 2,
        "builds": [{"src": "**/*", "use": "@vercel/static"}],
        "files": [
            {"file": rel, "data": base64.b64encode(raw).decode("ascii"), "encoding": "base64"}
            for rel, raw in bundle
        ],
        "meta": {"source": "popply-v3"},
    }
    url = f"{API}/v13/deployments?" + urllib.parse.urlencode({"teamId": team, "forceNew": "1"})
    created = request("POST", url, tok, body)
    dep_id = created.get("id")
    dep_url = created.get("url")
    print("created deployment", dep_id, dep_url)
    deadline = time.time() + 240
    state = None
    while time.time() < deadline:
        got = request("GET", f"{API}/v13/deployments/{dep_id}?" + urllib.parse.urlencode({"teamId": team}), tok)
        state = got.get("readyState") or got.get("state")
        print("  state:", state)
        if state in ("READY", "ERROR", "CANCELED"):
            break
        time.sleep(5)
    if state != "READY":
        print("deployment did not reach READY")
        return 1
    print("production:", "https://" + (dep_url or ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
