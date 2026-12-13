#!/usr/bin/env python3
"""Synthetic unit tests. Passing these does NOT prove an actual Sites deployment."""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from check_dispatch import ACTION, inspect_event
from check_release import PROJECT, REQUIRED, sha, verify

def must_reject(fn):
    try:
        fn()
    except (ValueError, KeyError, OSError):
        return
    raise AssertionError("unsafe payload was unexpectedly accepted")

def run():
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        public = base / "public"
        public.mkdir()
        for name in REQUIRED:
            file = public / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text("data-wafa-mode=\"production\" /catalog/api/", encoding="utf-8")
        for idx in range(86):
            file = public / "en" / "guides" / f"item-{idx}" / "index.html"
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text("<html><body data-wafa-mode=\"production\">fixture</body></html>")
        for idx in range(36):
            file = public / "assets" / "wafa" / "gallery" / f"test-{idx}.svg"
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text("<svg xmlns=\"http://www.w3.org/2000/svg\"></svg>")
        hashes = {}
        for p in sorted(public.rglob("*")):
            if p.is_file():
                hashes[p.relative_to(public).as_posix()] = sha(p.read_bytes())
        sums = "".join(f"{h}  {name}\n" for name, h in hashes.items())
        (base / "SHA256SUMS").write_text(sums, encoding="utf-8")
        (base / "paths.caddy.example").write_text("method GET HEAD", encoding="utf-8")
        site = {
            "id": "appgdep_" + "a" * 32,
            "project_id": PROJECT,
            "status": "succeeded",
            "version_id": PROJECT + "~appgver_" + "c" * 32,
            "version_number": 6,
            "commit": "b" * 40,
        }
        release = {
            "site": site, "mode": "static-production-candidate",
            "sha256": sha(sums.encode()), "files": len(hashes),
            "main_pages": sum(k.endswith("index.html") for k in hashes) - 1,
        }
        (base / "release.json").write_text(json.dumps(release), encoding="utf-8")
        event = {
            "action": ACTION, "client_payload": {
                "release_commit": "d" * 40,
                "project_id": PROJECT,
                "site_version": 6,
                "site_version_id": site["version_id"],
                "site_deployment_id": site["id"],
            },
        }
        event_file = base.parent / ("published-test-" + base.name + ".json")
        try:
            event_file.write_text(json.dumps(event), encoding="utf-8")
            assert verify(base)["version"] == 6
            assert inspect_event(event_file, base) == "d" * 40

            event["client_payload"]["site_version"] = 7
            event_file.write_text(json.dumps(event))
            must_reject(lambda: inspect_event(event_file, base))
            event["client_payload"]["site_version"] = 6
            event_file.write_text(json.dumps(event))

            (public / "index.html").write_text("changed without updating checksum")
            must_reject(lambda: verify(base))

            # A symlink and a preview-only source both fail closed.
            (public / "index.html").write_text(
                'data-wafa-mode="production" /catalog/api/', encoding="utf-8")
            (public / "assets" / "wafa" / "gallery" / "new.svg").symlink_to(
                "test-0.svg")
            must_reject(lambda: verify(base))
        finally:
            event_file.unlink(missing_ok=True)
    print("Publication envelope and static-release tests passed.")

if __name__ == "__main__":
    run()
