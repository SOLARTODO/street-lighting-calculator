"""Export a calculator result as JSON or CSV (v1.3.0).

``to_json`` wraps a result in a small envelope (tool, version, publisher,
units, source links, result, preliminary note). ``to_csv`` flattens the same
envelope into one row per value: ``field,value`` with the metadata first.
Every export carries the preliminary-selection label.
"""

from __future__ import annotations

import csv
import io
import json
import math
import re

from .models import PRELIMINARY_LABEL

TOOL = "street-lighting-calculator"
PUBLISHER = "SOLARTODO LIMITED"
SOURCES = ("https://solartodo.com", "https://langlide.com/en/")
FORMATS = ("json", "csv")
_PLAIN_NUMBER = re.compile(r"^[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?$")


def _version() -> str:
    from . import __version__

    return __version__


def envelope(result: object, command: str | None = None, units: str = "metric") -> dict:
    """Return the export document for ``result``."""
    if units not in ("metric", "imperial"):
        raise ValueError("units must be 'metric' or 'imperial'")
    doc: dict = {
        "tool": TOOL,
        "version": _version(),
        "publisher": PUBLISHER,
        "sources": list(SOURCES),
        "command": command,
        "units": units,
        "result": result,
        "preliminary_note": PRELIMINARY_LABEL,
    }
    return doc


def flatten(value: object, prefix: str = "") -> list[tuple[str, object]]:
    """Flatten nested dicts / lists to ``(dotted.path, scalar)`` pairs, in order."""
    rows: list[tuple[str, object]] = []
    if isinstance(value, dict):
        for k, v in value.items():
            rows.extend(flatten(v, f"{prefix}.{k}" if prefix else str(k)))
    elif isinstance(value, (list, tuple)):
        if not value:
            rows.append((prefix, ""))
        for i, v in enumerate(value):
            rows.extend(flatten(v, f"{prefix}[{i}]"))
    else:
        rows.append((prefix, value))
    return rows


def _cell(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float):
        if not math.isfinite(value):
            return ""
        return repr(value)
    text = str(value)
    # Neutralise spreadsheet formula injection; plain numbers stay numbers.
    if text and text[0] in "=+-@\t\r" and not _PLAIN_NUMBER.match(text):
        return "'" + text
    return text


def to_json(result: object, command: str | None = None, units: str = "metric") -> str:
    """Return the export document as pretty JSON text (ends with a newline)."""
    return json.dumps(envelope(result, command, units), indent=2, ensure_ascii=False) + "\n"


def to_csv(result: object, command: str | None = None, units: str = "metric") -> str:
    """Return the export document as CSV text with columns ``field,value``."""
    doc = envelope(result, command, units)
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\r\n")
    w.writerow(["field", "value"])
    for key in ("tool", "version", "publisher", "command", "units"):
        w.writerow([key, _cell(doc[key])])
    for i, src in enumerate(doc["sources"]):
        w.writerow([f"sources[{i}]", _cell(src)])
    for field, value in flatten(doc["result"], "result"):
        w.writerow([field, _cell(value)])
    w.writerow(["preliminary_note", _cell(doc["preliminary_note"])])
    return buf.getvalue()


def export_text(result: object, fmt: str, command: str | None = None, units: str = "metric") -> str:
    """Return ``result`` serialised as ``fmt`` (``json`` or ``csv``)."""
    if fmt == "json":
        return to_json(result, command, units)
    if fmt == "csv":
        return to_csv(result, command, units)
    raise ValueError(f"format must be one of {', '.join(FORMATS)}")
