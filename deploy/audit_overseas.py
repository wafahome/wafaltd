#!/usr/bin/env python3
"""Audit a WafaHome static source tree for readiness on wafahomedecor.com.

This is a static audit, not a network test. In particular, the existence of
/catalog/api/ strings does NOT prove a functioning API on a ChatGPT Site.
Fail closed on known v5 blockers, report manual backend tests separately.
"""
import argparse
import json
import re
from pathlib import Path

OVERSEAS = "https://wafahomedecor.com"
ASSETS = "assets/wafa/wholesale/"
CHECKS = {
    "catalog-bridge": ASSETS + "catalog-bridge.js",
    "stock-center": ASSETS + "stock-center.js",
    "products-center": ASSETS + "products-center.js",
}
PAGES = ["index.html", "en/wholesale/index.html",
         "en/wholesale/catalog/index.html",
         "en/wholesale/stock/index.html",
         "en/wholesale/quote-list/index.html"]

def audit(root: Path):
    root = root.resolve()
    blockers, warnings, required_live_tests = [], [], []
    if not root.is_dir():
        raise ValueError("not a source directory")
    sources = {}
    for key, path in CHECKS.items():
        file = root / path
        if not file.is_file():
            blockers.append({"code": "MISSING_SCRIPT", "file": path})
            continue
        sources[key] = file.read_text(encoding="utf-8")
    for path in PAGES:
        if not (root / path).is_file():
            blockers.append({"code": "MISSING_PAGE", "file": path})
    for key in ["catalog-bridge", "stock-center"]:
        data = sources.get(key, "")
        if data and "wafahomedecor.com" not in data:
            blockers.append({
                "code": "OVERSEAS_ORIGIN_NOT_SUPPORTED", "file": CHECKS[key],
                "reason": "Production logic currently enables only wafa.ltd origins.",
            })
    for key, data in sources.items():
        if re.search(r"catalog-preview\.js|\bWAFA_DEMO\b", data):
            blockers.append({
                "code": "DEMO_DEPENDENCY", "file": CHECKS[key],
            })
    for path in PAGES:
        file = root / path
        if not file.is_file():
            continue
        body = file.read_text(encoding="utf-8")
        if "catalog-preview.js" in body:
            blockers.append({"code": "LIVE_PAGE_INCLUDES_PREVIEW", "file": path})
        canonical = re.findall(
            r'<link\b[^>]*\brel=["\']canonical["\'][^>]*\bhref=["\']([^"\']+)',
            body, re.I)
        if canonical and any(OVERSEAS not in link for link in canonical):
            warnings.append({"code": "SEO_CANONICAL_OTHER_HOST", "file": path,
                             "links": canonical[:2]})
    # Browser code may use same-origin paths, but a static Sites build does
    # not by itself implement them. This must be verified in the deployed
    # runtime, with network requests and authenticated test users.
    if ("/catalog/api/" in sources.get("catalog-bridge", "")
            or "/catalog/api/" in sources.get("stock-center", "")):
        required_live_tests.append({
            "code": "VERIFY_SITES_API_RUNTIME",
            "detail": "Confirm /catalog/api/ responds on wafahomedecor.com using a supported "
                      "server-side proxy, or implement an explicit transfer to wafa.ltd.",
        })
    required_live_tests.extend([
        {"code": "VERIFY_PUBLIC_BROWSING", "detail": "Check listing, SKU, product images, "
         "and stock freshness using anonymous overseas access."},
        {"code": "VERIFY_ACCOUNT_AND_QUOTE", "detail": "Check log-in, quote list, "
         "inquiry acknowledgement and deduplication with test accounts only."},
        {"code": "VERIFY_DOMAIN_HTTPS", "detail": "Check DNS and certificate from external "
         "networks; static audit cannot confirm successful binding."},
        {"code": "VERIFY_SEO", "detail": "Verify overseas canonical/hreflang and "
         "preserve the original wafa.ltd routing."},
    ])
    return {
        "overseas_domain": "wafahomedecor.com",
        "ready_for_go_live": len(blockers) == 0 and len(required_live_tests) == 0,
        "static_blockers": blockers,
        "warnings": warnings,
        "manual_live_tests_remaining": required_live_tests,
        "note": "Manual live tests cannot be automatically signed off by this script.",
    }

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("public_root", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        result = audit(args.public_root)
    except (OSError, ValueError) as e:
        parser.exit(3, "AUDIT ERROR: " + str(e) + "\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(0 if not result["static_blockers"] else 2)
