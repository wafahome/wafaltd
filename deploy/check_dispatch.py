#!/usr/bin/env python3
"""Validate the repository_dispatch envelope for one pinned Sites release.

NOTE: The deployment receipt is an assertion supplied by the trusted publisher.
Neither this script nor GitHub independently checks an OpenAI Sites API.
Do not dispatch unless a connected Sites publishing tool confirmed success.
"""
import json
import re
import sys
from pathlib import Path

PROJECT = "appgprj_6b1d6071ebf0819192a17f13fd8ae480"
ACTION = "wafahome_sites_published"

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def inspect_event(event_file, release_dir=None):
    event = json.loads(Path(event_file).read_text(encoding="utf-8"))
    require(event.get("action") == ACTION, "not a Sites publication event")
    p = event.get("client_payload")
    require(isinstance(p, dict), "missing publication payload")
    require(set(p) == {"release_commit", "project_id", "site_version",
                       "site_version_id", "site_deployment_id"},
            "unexpected or missing publication fields")
    require(re.fullmatch(r"[a-f0-9]{40}", str(p["release_commit"])) is not None,
            "invalid pinned Git commit")
    require(p["project_id"] == PROJECT, "wrong Site project")
    require(type(p["site_version"]) is int and p["site_version"] > 5,
            "refuse demonstration and earlier versions")
    require(re.fullmatch(re.escape(PROJECT) + r"~appgver_[a-f0-9]{10,64}",
                         str(p["site_version_id"])) is not None,
            "invalid Site version id")
    require(re.fullmatch(r"appgdep_[a-f0-9]{10,64}",
                         str(p["site_deployment_id"])) is not None,
            "invalid Sites deployment id")
    if release_dir is not None:
        meta = json.loads((Path(release_dir) / "release.json").read_text(encoding="utf-8"))
        site = meta.get("site") or {}
        require(site.get("project_id") == p["project_id"] and
                site.get("id") == p["site_deployment_id"] and
                site.get("version_id") == p["site_version_id"] and
                site.get("version_number") == p["site_version"] and
                site.get("status") == "succeeded" and
                meta.get("mode") == "static-production-candidate",
                "dispatch does not match static production release receipt")
    return p["release_commit"]

if __name__ == "__main__":
    try:
        print(inspect_event(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
    except (KeyError, IndexError, OSError, TypeError, ValueError) as exc:
        print("REJECTED:", exc, file=sys.stderr)
        sys.exit(1)
