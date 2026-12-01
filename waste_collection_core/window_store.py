"""Experimental multi-file window query; no Home Assistant integration yet."""

from datetime import date

from icalendar import Calendar

from .calendar import CalendarError, MAX_BYTES, MAX_EVENTS
from .calendar_window import parse_window
from .storage import CalendarStore


def load_window(store: CalendarStore, start: date, end: date):
    """Merge windowed results from stored files, rejecting conflicting identities.

    This reports only the requested window and does not establish that no events
    exist beyond it. Each file must contain complete series and exceptions.
    """
    identifiers = store.files()
    if not identifiers:
        raise CalendarError("Keine Kalenderdateien vorhanden")
    merged = {}
    kinds = {}
    definitions = {}
    for identifier in identifiers:
        path = store.directory / f"{identifier}.ics"
        with path.open("rb") as file:
            data = file.read(MAX_BYTES + 1)
        if not data or len(data) > MAX_BYTES:
            raise CalendarError("Datei leer oder zu groß")
        # Different definitions for one UID may remove or move instances, so
        # comparing only visible occurrences would silently retain stale events.
        try:
            calendar = Calendar.from_ical(data)
        except (ValueError, UnicodeError, TypeError) as err:
            raise CalendarError("Ungültige Kalenderdatei") from err
        file_definitions = {}
        for event in calendar.walk("VEVENT"):
            uid = str(event.get("UID", "")).strip()
            if uid:
                file_definitions.setdefault(uid, []).append(event.to_ical())
        for uid, components in file_definitions.items():
            definition = tuple(sorted(components))
            if uid in definitions and definitions[uid] != definition:
                raise CalendarError("Widersprüchliche UID-Definition in mehreren Dateien")
            definitions[uid] = definition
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
