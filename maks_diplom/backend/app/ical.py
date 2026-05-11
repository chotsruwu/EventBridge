"""Генерация iCalendar (.ics) для событий."""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

from app.models import Event


def _ics_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("\n", "\\n").replace(",", "\\,").replace(";", "\\;")


def _ics_fold_line(line: str, max_len: int = 75) -> list[str]:
    if len(line) <= max_len:
        return [line]
    out: list[str] = []
    rest = line
    first = True
    while rest:
        take = max_len if first else max_len - 1
        chunk = rest[:take]
        rest = rest[take:]
        out.append(chunk if first else " " + chunk)
        first = False
    return out


def _utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def build_event_ics(event: Event, *, event_url: str) -> str:
    """Собрать содержимое .ics для одного события."""
    uid = re.sub(r"[^a-zA-Z0-9@.-]", "-", f"{event.slug}@eventbridge")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    start = _utc(event.start_at).strftime("%Y%m%dT%H%M%SZ")
    if event.end_at:
        end = _utc(event.end_at).strftime("%Y%m%dT%H%M%SZ")
    else:
        end = (_utc(event.start_at) + timedelta(hours=1)).strftime("%Y%m%dT%H%M%SZ")

    desc_parts = [event.description or ""]
    if event.details:
        desc_parts.append(event.details)
    if event.venue_info:
        desc_parts.append(event.venue_info)
    description = _ics_escape("\n\n".join(desc_parts))[:4000]

    raw_lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//EventBridge//RU//RU",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "BEGIN:VEVENT",
        f"UID:{uid}",
        f"DTSTAMP:{stamp}",
        f"DTSTART:{start}",
        f"DTEND:{end}",
        f"SUMMARY:{_ics_escape(event.title)[:500]}",
        f"DESCRIPTION:{description}",
        f"LOCATION:{_ics_escape(event.location or '')[:500]}",
        f"URL:{_ics_escape(event_url)[:800]}",
        "END:VEVENT",
        "END:VCALENDAR",
    ]

    folded: list[str] = []
    for line in raw_lines:
        folded.extend(_ics_fold_line(line))
    return "\r\n".join(folded) + "\r\n"
