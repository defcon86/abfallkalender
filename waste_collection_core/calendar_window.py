"""Experimental window query; not yet used by the Home Assistant prototype."""

from dataclasses import dataclass
from datetime import date, datetime, tzinfo

from icalendar import Calendar

from .calendar import CalendarError, MAX_BYTES, MAX_EVENTS, parse_calendar
from .recurrence import MAX_WINDOW_DAYS, expand_all_day
from .recurrence_overrides import MAX_OVERRIDES, expand_with_overrides
from .timed_recurrence import expand_timed


MAX_RECURRING_EVENTS = 128


@dataclass(frozen=True)
class Occurrence:
    uid: str
    recurrence_id: date | datetime | None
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
    if sum(any(prop in e for prop in ("RRULE", "RDATE", "EXDATE")) for e in events) > MAX_RECURRING_EVENTS:
        raise CalendarError("Zu viele Serientermine")
    if sum("RECURRENCE-ID" in e for e in events) > MAX_OVERRIDES:
        raise CalendarError("Zu viele Serienausnahmen")
    grouped = {}
    for event in events:
        if event.errors or "EXRULE" in event:
            raise CalendarError("Wiederholungsausnahme nicht unterstützt")
        uid = str(event.get("UID", "")).strip()
        if not uid:
            raise CalendarError("Termin ohne eindeutige UID")
        grouped.setdefault(uid, []).append(event)
    result = []
    for uid, group in grouped.items():
        masters = [e for e in group if "RECURRENCE-ID" not in e]
        overrides = [e for e in group if "RECURRENCE-ID" in e]
        if len(masters) != 1:
            raise CalendarError("Serientermin fehlt oder UID ist doppelt")
        event = masters[0]
        if str(event.get("STATUS", "")).upper() == "CANCELLED":
            if overrides:
                raise CalendarError("Abgesagte Serie mit Ausnahmen nicht unterstützt")
            continue
        title = str(event.get("SUMMARY", "")).strip()
        if not title:
            raise CalendarError("Termin ohne Titel")
        recurring = any(prop in event for prop in ("RRULE", "RDATE", "EXDATE"))
        if overrides:
            if not recurring:
                raise CalendarError("Serienausnahme ohne Wiederholung")
            for occurrence in expand_with_overrides(event, overrides, start, end):
                result.append(Occurrence(uid, occurrence.recurrence_id, occurrence.title, occurrence.day))
        elif recurring:
            try:
                series_start = event.decoded("DTSTART")
            except (ValueError, KeyError, TypeError) as err:
                raise CalendarError("Ungültiger Terminbeginn") from err
            if isinstance(series_start, datetime):
                for instant in expand_timed(event, start, end, local_tz):
                    result.append(Occurrence(uid, instant, title, instant.astimezone(local_tz).date()))
            else:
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
