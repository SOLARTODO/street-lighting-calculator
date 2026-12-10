#!/usr/bin/env python3
"""Single-source version: VERSION is the only place to edit.

python tools/sync_version.py          write VERSION into every listed file
python tools/sync_version.py --check  exit 1 if any listed file disagrees with VERSION
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
V = (ROOT / "VERSION").read_text(encoding="utf8").strip()
assert re.fullmatch(r"\d+\.\d+\.\d+", V), "VERSION must be MAJOR.MINOR.PATCH"

# (file, regex with exactly two groups around the version text)
TARGETS = [
    ("pyproject.toml", r'^(version = ")[^"]+(")'),
    ("CITATION.cff", r"^(version: )[0-9.]+()$"),
    ("street_lighting_calculator/__init__.py", r'^(__version__ = ")[^"]+(")'),
    ("docs/calc.js", r'(var VERSION = ")[^"]+(")'),
    ("docs/index.html", r'("softwareVersion": ")[^"]+(")'),
    ("docs/index.html", r"(<p>Version )[0-9.]+( · )"),
    ("docs/index.html", r'(<span id="app-version">v)[0-9.]+(</span>)'),
    ("docs/schema/dimming-energy.schema.json", r"(command, version )[0-9.]+(\. )"),
    ("README.md", r"(badge/version-)[0-9.]+(-blue)"),
    ("hf_space/README.md", r"^(title: Street Lighting Calculator v)[0-9.]+()$"),
    ("hf_space/README.md", r"(\*\*Version )[0-9.]+(\*\*)"),
    ("tests/test_export.py", r'(__version__ == ")[^"]+(")'),
    ("tests/test_export.py", r'(doc\["version"\] == ")[^"]+(")'),
    ("tests/js/test_export.js", r'(d\.version, ")[^"]+(")'),
]


def main(check):
    bad = []
    for rel, pat in TARGETS:
        p = ROOT / rel
        text = p.read_text(encoding="utf8")
        rx = re.compile(pat, re.M)
        hits = list(rx.finditer(text))
        if not hits:
            bad.append(f"{rel}: pattern not found: {pat}")
            continue
        found = {text[m.end(1):m.start(2)] for m in hits}
        if check:
            if found != {V}:
                bad.append(f"{rel}: {sorted(found)} != {V}")
        else:
            new = rx.sub(lambda m: m.group(1) + V + m.group(2), text)
            if new != text:
                p.write_text(new, encoding="utf8")
    if bad:
        print("version check FAILED:\n  " + "\n  ".join(bad))
        return 1
    print(("version check OK: " if check else "version synced: ") + V + f" ({len(TARGETS)} places)")
    return 0


if __name__ == "__main__":
    sys.exit(main("--check" in sys.argv[1:]))
