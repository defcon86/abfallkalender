"""Experimental window query; not yet used by the Home Assistant prototype."""

from dataclasses import dataclass
from datetime import date, datetime, tzinfo

from icalendar import Calendar

from .calendar import CalendarError, MAX_BYTES, MAX_EVENTS, parse_calendar
from .recurrence import MAX_WINDOW_DAYS, expand_all_day


@dataclass(frozen=True)
class Occurrence:
    uid: str
    recurrence_id: date | None
    title: str
    day: date


def parse_window(data: bytes, local_tz: tzinfo, start: date, end: date) -> list[Occurrence]:
    """Return supported events starting in [start, end), rejecting ambiguity."""
    if not isinstance(start, date) or isinstance(start, datetime) or not isinstance(end, date) or isinstance(end, datetime) or end <= start or (end - start).days > MAX_WINDOW_DAYS:
        raise CalendarError("Ungültiger Suchzeitraum")
    if not data or len(data) > MAX_BYTES:
        raise CalendarError("Datei leer oder zu groß")
    try:
        calendar = Calendar.from_ical(data)
    except (ValueError, UnicodeError, TypeError) as err:
        raise CalendarError("Ungültige Kalenderdatei") from err
    if calendar.name != "VCALENDAR" or calendar.errors:
        raise CalendarError("Ungültiger Kalender")
    events = list(calendar.walk("VEVENT"))
    if len(events) > MAX_EVENTS:
        raise CalendarError("Zu viele Termine")
    result = []
    seen = set()
    for event in events:
        if event.errors or "RECURRENCE-ID" in event or "EXRULE" in event:
            raise CalendarError("Wiederholungsausnahme nicht unterstützt")
        if str(event.get("STATUS", "")).upper() == "CANCELLED":
            continue
        uid = str(event.get("UID", "")).strip()
        title = str(event.get("SUMMARY", "")).strip()
        if not uid or not title or uid in seen:
            raise CalendarError("Termin ohne eindeutige UID oder Titel")
        seen.add(uid)
        if any(prop in event for prop in ("RRULE", "RDATE", "EXDATE")):
            for day in expand_all_day(event, start, end):
                result.append(Occurrence(uid, day, title, day))
        else:
            single = Calendar()
            single.add("version", "2.0")
            single.add_component(event)
            for pickup in parse_calendar(single.to_ical(), local_tz):
                if start <= pickup.day < end:
                    result.append(Occurrence(uid, None, title, pickup.day))
        if len(result) > MAX_EVENTS:
            raise CalendarError("Zu viele Termine")
    return sorted(result, key=lambda e: (e.day, e.title.casefold(), e.uid))
