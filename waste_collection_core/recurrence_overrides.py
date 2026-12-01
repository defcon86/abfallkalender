"""Experimental all-day recurring-instance overrides; not connected to imports."""

from copy import deepcopy
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from .calendar import CalendarError
from .recurrence import expand_all_day

MAX_OVERRIDES = 100


@dataclass(frozen=True)
class SeriesOccurrence:
    recurrence_id: date
    day: date
    title: str


def expand_with_overrides(master, overrides, start: date, end: date) -> list[SeriesOccurrence]:
    """Expand a restricted series, replacing or cancelling individual instances.

    This is an experimental all-day subset. Range overrides, timed dates and
    orphaned or duplicate exceptions are rejected; nothing is inferred outside
    the requested window.
    """
    if len(overrides) > MAX_OVERRIDES:
        raise CalendarError("Zu viele Serienausnahmen")
    uid = str(master.get("UID", "")).strip()
    # Some exporters exclude an edited original instance in the master and
    # provide its replacement separately; validate against the base rule.
    validation_master = deepcopy(master)
    if "EXDATE" in validation_master:
        del validation_master["EXDATE"]
    title = str(master.get("SUMMARY", "")).strip()
    if not uid or not title or master.errors or "RECURRENCE-ID" in master:
        raise CalendarError("Ungültiger Serientermin")
    if str(master.get("STATUS", "")).upper() == "CANCELLED":
        raise CalendarError("Abgesagte Serie wird nicht unterstützt")
    days = expand_all_day(master, start, end)
    results = {day: SeriesOccurrence(day, day, title) for day in days}
    seen = set()
    for exception in overrides:
        if exception.errors or str(exception.get("UID", "")).strip() != uid or any(key in exception for key in ("RRULE", "RDATE", "EXDATE", "EXRULE")):
            raise CalendarError("Ungültige Serienausnahme")
        rid_property = exception.get("RECURRENCE-ID")
        if rid_property is None or isinstance(rid_property, list) or rid_property.params.get("RANGE"):
            raise CalendarError("Serienausnahme nicht unterstützt")
        try:
            recurrence_id = exception.decoded("RECURRENCE-ID")
        except (ValueError, KeyError, TypeError) as err:
            raise CalendarError("Ungültige Serieninstanz") from err
        if isinstance(recurrence_id, datetime) or not isinstance(recurrence_id, date) or recurrence_id == date.max:
            raise CalendarError("Nur ganztägige Serieninstanzen unterstützt")
        if recurrence_id in seen:
            raise CalendarError("Doppelte Serienausnahme")
        seen.add(recurrence_id)
        if expand_all_day(validation_master, recurrence_id, recurrence_id + timedelta(days=1)) != [recurrence_id]:
            raise CalendarError("Serieninstanz nicht vorhanden")
        results.pop(recurrence_id, None)
        if str(exception.get("STATUS", "")).upper() == "CANCELLED":
            continue
        try:
            moved = exception.decoded("DTSTART")
        except (ValueError, KeyError, TypeError) as err:
            raise CalendarError("Ungültiger Terminbeginn") from err
        if isinstance(moved, datetime) or not isinstance(moved, date):
            raise CalendarError("Nur ganztägige Serieninstanzen unterstützt")
        moved_title = str(exception.get("SUMMARY", title)).strip()
        if not moved_title:
            raise CalendarError("Leerer Titel")
        if start <= moved < end:
            results[recurrence_id] = SeriesOccurrence(recurrence_id, moved, moved_title)
    return sorted(results.values(), key=lambda item: (item.day, item.recurrence_id))
