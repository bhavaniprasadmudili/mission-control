"""Tiny iCalendar (.ics) reader for VEVENT / VTODO -> tasks. Stdlib only."""
import re
from datetime import date


def _unfold(text: str) -> list[str]:
    lines: list[str] = []
    for raw in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if raw[:1] in (" ", "\t") and lines:
            lines[-1] += raw[1:]
        else:
            lines.append(raw)
    return lines


def _unescape(s: str) -> str:
    return s.replace("\\n", "\n").replace("\\N", "\n").replace("\\,", ",").replace("\\;", ";").replace("\\\\", "\\")


def _parse_date(value: str) -> date | None:
    m = re.match(r"(\d{4})(\d{2})(\d{2})", value.strip())
    if not m:
        return None
    try:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def parse_ics(text: str) -> list[dict]:
    items: list[dict] = []
    cur: dict | None = None
    for line in _unfold(text):
        if line.startswith("BEGIN:VEVENT") or line.startswith("BEGIN:VTODO"):
            cur = {}
        elif line.startswith("END:VEVENT") or line.startswith("END:VTODO"):
            if cur and cur.get("title"):
                items.append({"title": cur["title"][:300], "due_date": cur.get("due"), "notes": cur.get("notes")})
            cur = None
        elif cur is not None and ":" in line:
            key, _, val = line.partition(":")
            name = key.split(";")[0].upper()
            if name == "SUMMARY":
                cur["title"] = _unescape(val).strip()
            elif name == "DESCRIPTION":
                cur["notes"] = _unescape(val).strip()[:2000] or None
            elif name == "DUE":
                cur["due"] = _parse_date(val)
            elif name == "DTSTART":
                cur.setdefault("due", _parse_date(val))
    return items
