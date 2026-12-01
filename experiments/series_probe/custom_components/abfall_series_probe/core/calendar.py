"""Read the supported subset of iCalendar without exposing private metadata."""

from dataclasses import dataclass
from datetime import date, datetime, tzinfo

from icalendar import Calendar

MAX_BYTES = 2 * 1024 * 1024
MAX_EVENTS = 10_000


class CalendarError(ValueError):
    """The input cannot be safely interpreted as a supported calendar."""


@dataclass(frozen=True)
class Pickup:
    uid: str
    title: str
    day: date


def parse_calendar(data: bytes, local_tz: tzinfo) -> list[Pickup]:
    """Read individual events. Recurrence is rejected until properly supported."""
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
    pickups = []
    seen = set()
    for event in events:
        if event.errors:
            raise CalendarError("Fehlerhafte Termineigenschaft")
        if any(prop in event for prop in ("RRULE", "RDATE", "EXDATE", "RECURRENCE-ID", "EXRULE")):
            raise CalendarError("Wiederkehrende Termine werden noch nicht unterstützt")
        if str(event.get("STATUS", "")).upper() == "CANCELLED":
            continue
        uid = str(event.get("UID", "")).strip()
        title = str(event.get("SUMMARY", "")).strip()
        if not uid or not title or "DTSTART" not in event or uid in seen:
            raise CalendarError("Termin ohne eindeutige UID, Titel oder Beginn")
        seen.add(uid)
        try:
            start = event.decoded("DTSTART")
        except (ValueError, TypeError, KeyError) as err:
            raise CalendarError("Ungültiger Terminbeginn") from err
        if isinstance(start, datetime):
            if start.tzinfo is None:
                if event["DTSTART"].params.get("TZID"):
                    raise CalendarError("Unbekannte Zeitzone")
                start = start.replace(tzinfo=local_tz)
            day = start.astimezone(local_tz).date()
        elif isinstance(start, date):
            day = start
        else:
            raise CalendarError("Ungültiger Terminbeginn")
        pickups.append(Pickup(uid=uid, title=title, day=day))
    return sorted(pickups, key=lambda item: (item.day, item.title.casefold(), item.uid))
