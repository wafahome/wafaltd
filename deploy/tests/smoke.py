#!/usr/bin/env python3
"""Negative smoke tests: unsafe releases must fail closed."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

checker = Path(__file__).resolve().parents[1] / "check_release.py"
project = "appgprj_6b1d6071ebf0819192a17f13fd8ae480"

def rejected(root):
    p = subprocess.run([sys.executable, str(checker), str(root)], capture_output=True, text=True)
    assert p.returncode != 0, "unsafe release accepted"

def run():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "public").mkdir()
        (root / "public/index.html").write_text('<body data-wafa-mode="production"></body>')
        (root / "SHA256SUMS").write_text("")
        (root / "paths.caddy.example").write_text("method GET HEAD")
        meta = {"site": {
            "id": "appgdep_test123",
            "project_id": project,
            "status": "succeeded",
            "version_id": project + "~appgver_12345678",
            "version_number": 5,
            "commit": "a" * 40,
        }, "mode": "v5-rebuild-staging-only", "sha256": "bad", "files": 1, "main_pages": 1}
        (root / "release.json").write_text(json.dumps(meta))
        rejected(root) # v5 demo must not go live
        meta["site"]["version_number"] = 6
        (root / "release.json").write_text(json.dumps(meta))
        rejected(root) # staging-only mode must not go live
        meta["mode"] = "static-production-candidate"
        (root / "release.json").write_text(json.dumps(meta))
        rejected(root) # missing required assets + invalid hashes
        (root / "public/stolen-token").symlink_to("index.html")
        rejected(root) # symlink must not be published
    print("Negative safety checks passed.")

if __name__ == "__main__":
    run()
