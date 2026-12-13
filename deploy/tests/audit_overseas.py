#!/usr/bin/env python3
"""Regression tests for overseas origin readiness detection (no network writes)."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_overseas import audit, CHECKS, PAGES


def run():
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        for path in PAGES:
            f = root / path
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(
                '<html><link rel="canonical" href="https://www.wafa.ltd/en/"></html>',
                encoding="utf-8")
        for path in CHECKS.values():
            f = root / path
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(
                'const production = ["https://www.wafa.ltd"].includes(location.origin);'
                'fetch(location.origin + "/catalog/api/products");',
                encoding="utf-8")
        first = audit(root)
        issues = [b["code"] for b in first["static_blockers"]]
        assert issues.count("OVERSEAS_ORIGIN_NOT_SUPPORTED") == 2, issues
        assert len(first["warnings"]) >= 1
        assert not first["ready_for_go_live"]

        for key in ["catalog-bridge", "stock-center"]:
            f = root / CHECKS[key]
            f.write_text(f.read_text() + ' // wafahomedecor.com', encoding="utf-8")
        second = audit(root)
        assert not second["static_blockers"]
        # Static checks alone cannot verify live overseas API and login.
        assert not second["ready_for_go_live"]
        assert any(x["code"] == "VERIFY_SITES_API_RUNTIME"
                   for x in second["manual_live_tests_remaining"])

        sample = root / PAGES[0]
        sample.write_text(sample.read_text() + "<script src='catalog-preview.js'></script>")
        last = audit(root)
        assert "LIVE_PAGE_INCLUDES_PREVIEW" in [b["code"]
                                                 for b in last["static_blockers"]]
    print("Overseas readiness audit smoke tests passed.")


if __name__ == "__main__":
    run()
