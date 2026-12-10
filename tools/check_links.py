#!/usr/bin/env python3
"""HTTP-check every https link shipped in the repository (expects 200).

Usage: python tools/check_links.py   (exit code 1 when any link is not 200)
Links that are only placeholders for namespaces (schema $id patterns, w3.org
XML namespaces, localhost) are skipped.
"""
from __future__ import annotations

import re
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = ["README.md", "CHANGELOG.md", "ROADMAP.md", "CITATION.cff", "pyproject.toml", "hf_space/README.md",
         "docs/index.html", "docs/calc.js", "docs/schema/product-categories.schema.json",
         "docs/schema/dimming-energy.schema.json",
         "street_lighting_calculator/products.py", "street_lighting_calculator/export.py"]
SKIP = ("http://", "https://json-schema.org", "https://opensource.org", "https://keepachangelog.com",
        "https://semver.org")
URL_RE = re.compile(r"https://[A-Za-z0-9._~:/?#@!$&*+,;=%-]+")


def clean(u: str) -> str:
    return u.rstrip(".,;:)'\"\\")


def check(url: str) -> tuple[str, int]:
    code = 0
    for method in ("HEAD", "GET"):
        req = urllib.request.Request(url, method=method, headers={"User-Agent": "SOLARTODO-link-check"})
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                return url, r.status
        except urllib.error.HTTPError as e:
            code = e.code
        except Exception:
            code = 0
    return url, code


def main() -> int:
    urls: set[str] = set()
    for f in FILES:
        p = ROOT / f
        if p.exists():
            urls.update(clean(u) for u in URL_RE.findall(p.read_text(encoding="utf-8")))
    urls = {u for u in urls if not u.startswith(SKIP) and "<" not in u and "{" not in u and len(u) > 12
            and "." in u.split("/")[2]}  # skip regex fragments such as schema url patterns
    with ThreadPoolExecutor(8) as ex:
        results = sorted(ex.map(check, sorted(urls)))
    bad = [(u, c) for u, c in results if c != 200]
    for u, c in bad:
        print(c, u)
    print(f"{len(results)} links checked, {len(bad)} not 200")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
