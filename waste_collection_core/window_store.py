"""Experimental multi-file window query; no Home Assistant integration yet."""

from datetime import date

from icalendar import Calendar

from .calendar import CalendarError, MAX_BYTES, MAX_EVENTS
from .calendar_window import MAX_RECURRING_EVENTS, parse_window
from .recurrence_overrides import MAX_OVERRIDES
from .storage import CalendarStore

MAX_FILES = 32


def load_window(store: CalendarStore, start: date, end: date):
    """Merge bounded results from files; reject conflicting or excessive inputs.

    This reports only the requested window and does not establish that no events
    exist beyond it. Each file must contain complete series and exceptions.
    """
    identifiers = store.files()
    if not identifiers:
        raise CalendarError("Keine Kalenderdateien vorhanden")
    if len(identifiers) > MAX_FILES:
        raise CalendarError("Zu viele Kalenderdateien")
    candidates = []
    definitions = {}
    recurring_count = 0
    override_count = 0
    for identifier in identifiers:
        path = store.directory / f"{identifier}.ics"
        with path.open("rb") as file:
            data = file.read(MAX_BYTES + 1)
        if not data or len(data) > MAX_BYTES:
            raise CalendarError("Datei leer oder zu groß")
        try:
            calendar = Calendar.from_ical(data)
        except (ValueError, UnicodeError, TypeError) as err:
            raise CalendarError("Ungültige Kalenderdatei") from err
        if calendar.name != "VCALENDAR" or calendar.errors:
            raise CalendarError("Ungültiger Kalender")
        file_definitions = {}
        for event in calendar.walk("VEVENT"):
            recurring_count += any(prop in event for prop in ("RRULE", "RDATE", "EXDATE"))
            override_count += "RECURRENCE-ID" in event
            if recurring_count > MAX_RECURRING_EVENTS or override_count > MAX_OVERRIDES:
                raise CalendarError("Zu viele Serien oder Serienausnahmen")
            uid = str(event.get("UID", "")).strip()
            if uid:
                file_definitions.setdefault(uid, []).append(event.to_ical())
        # Different definitions for one UID may remove or move instances, so
        # comparing only visible occurrences would silently retain stale events.
        for uid, components in file_definitions.items():
            definition = tuple(sorted(components))
            if uid in definitions and definitions[uid] != definition:
                raise CalendarError("Widersprüchliche UID-Definition in mehreren Dateien")
            definitions[uid] = definition
        candidates.append(data)
    merged = {}
    kinds = {}
    for data in candidates:
        for occurrence in parse_window(data, store.local_tz, start, end):
            recurring = occurrence.recurrence_id is not None
            previous_kind = kinds.setdefault(occurrence.uid, recurring)
            if previous_kind != recurring:
                raise CalendarError("UID wird für Einzeltermin und Serie verwendet")
            key = (occurrence.uid, occurrence.recurrence_id)
            previous = merged.get(key)
            if previous is not None and previous != occurrence:
                raise CalendarError("Widersprüchliche Serieninstanz in mehreren Dateien")
            merged[key] = occurrence
            if len(merged) > MAX_EVENTS:
                raise CalendarError("Zu viele Termine")
    return sorted(merged.values(), key=lambda event: (event.day, event.title.casefold(), event.uid, event.recurrence_id or date.min))
