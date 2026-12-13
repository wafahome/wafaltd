#!/usr/bin/env python3
"""Send a GitHub repository_dispatch AFTER the authenticated Sites publisher
confirmed publication, exported the exact static build, and pushed that build
to wafahome/wafaltd:sites-published.

This script cannot publish a Site, export a Site, or authenticate the Sites
receipt independently. A user clicking 'Publish' in Sites alone will NOT run it.
By default no network write occurs. --send is an explicit publisher-only action.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

from check_dispatch import inspect_event, ACTION
from check_release import verify, PROJECT, require

REPO = "wafahome/wafaltd"
REMOTE = re.compile(r"^(?:https://github\.com/wafahome/wafaltd(?:\.git)?|"
                    r"git@github\.com:wafahome/wafaltd(?:\.git)?)$")

def run(*cmd):
    return subprocess.check_output(cmd, text=True).strip()

def emit(repo, send=False):
    repo = Path(repo).resolve()
    require(repo.is_dir(), "not a Git checkout")
    require(run("git", "-C", str(repo), "rev-parse", "--show-toplevel") == str(repo),
            "use repository root, not nested source directory")
    require(run("git", "-C", str(repo), "branch", "--show-current") == "sites-published",
            "use the dedicated sites-published branch")
    require(not run("git", "-C", str(repo), "status", "--porcelain"), "worktree not clean")
    require(REMOTE.fullmatch(run("git", "-C", str(repo),
                                    "remote", "get-url", "origin")) is not None,
            "wrong Git remote")
    release = repo / "published" / "current"
    verify(release)
    meta = json.loads((release / "release.json").read_text(encoding="utf-8"))
    site = meta["site"]
    commit = run("git", "-C", str(repo), "rev-parse", "HEAD")
    require(re.fullmatch(r"[0-9a-f]{40}", commit) is not None, "invalid Git commit")
    payload = {
        "event_type": ACTION,
        "client_payload": {
            "release_commit": commit,
            "project_id": PROJECT,
            "site_version": site["version_number"],
            "site_version_id": site["version_id"],
            "site_deployment_id": site["id"],
        },
    }
    # The event schema and release receipt must exactly agree.
    import tempfile
    with tempfile.TemporaryDirectory() as temp:
        event = Path(temp) / "event.json"
        event.write_text(json.dumps({"action": ACTION,
                                     "client_payload": payload["client_payload"]}),
                         encoding="utf-8")
        inspect_event(event, release)

    if not send:
        return {"mode": "dry-run", "release_commit": commit,
                "sites_version": site["version_number"], "ready_to_dispatch": True}

    # The remote must already contain the pinned commit. No implicit push,
    # no overwrite, and no secrets in logs.
    remote_head = run("git", "-C", str(repo), "ls-remote", "origin",
                      "refs/heads/sites-published").split()
    require(len(remote_head) == 2 and remote_head[0] == commit,
            "published branch is not pushed to GitHub at this exact commit")
    subprocess.run(
        ["gh", "api", "--method", "POST", f"repos/{REPO}/dispatches", "--input", "-"],
        input=json.dumps(payload), check=True, text=True, stdout=subprocess.DEVNULL
    )
    return {"mode": "dispatched", "release_commit": commit,
            "sites_version": site["version_number"]}

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", required=True, type=Path)
    ap.add_argument("--send", action="store_true", help="requires gh login and pushed commit")
    a = ap.parse_args()
    try:
        print(json.dumps(emit(a.repo, a.send), ensure_ascii=False))
    except (AssertionError, OSError, subprocess.CalledProcessError,
            json.JSONDecodeError, ValueError) as e:
        print("REJECTED:", e, file=sys.stderr)
        sys.exit(1)
