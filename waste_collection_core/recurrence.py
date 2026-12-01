"""Experimental, bounded expansion of a restricted all-day recurrence set.

This module is not connected to the active parser or Home Assistant integration.
"""

from datetime import date, datetime, time
from itertools import islice

from dateutil.rrule import rrulestr

from .calendar import CalendarError

MAX_OCCURRENCES = 1000
MAX_WINDOW_DAYS = 366 * 5
MAX_SERIES_AGE_DAYS = 366 * 50
_ALLOWED_RULE_KEYS = {"FREQ", "COUNT", "UNTIL", "INTERVAL", "BYDAY", "BYMONTH", "BYMONTHDAY", "BYSETPOS", "WKST"}
_ALLOWED_FREQUENCIES = {"DAILY", "WEEKLY", "MONTHLY", "YEARLY"}


def _date_list(event, property_name):
    values = event.get(property_name, [])
    if not isinstance(values, list):
        values = [values]
    result = []
    for value in values:
        for item in value.dts:
            day = item.dt
            if isinstance(day, datetime) or not isinstance(day, date):
                raise CalendarError("Nur ganztägige Wiederholungen werden unterstützt")
            result.append(day)
    return result


def expand_all_day(event, start: date, end: date) -> list[date]:
    """Expand [start, end); reject unsupported forms and excessive results.

    This is an experimental subset, not a general RFC 5545 implementation.
    Caller must not interpret an empty result as evidence outside the window.
    """
    if not isinstance(start, date) or isinstance(start, datetime) or not isinstance(end, date) or isinstance(end, datetime) or end <= start or (end - start).days > MAX_WINDOW_DAYS:
        raise CalendarError("Ungültiger Suchzeitraum")
    if event.errors or "RECURRENCE-ID" in event or "EXRULE" in event:
        raise CalendarError("Wiederholungsausnahme nicht unterstützt")
    try:
        first = event.decoded("DTSTART")
    except (ValueError, KeyError, TypeError) as err:
        raise CalendarError("Ungültiger Terminbeginn") from err
    if isinstance(first, datetime) or not isinstance(first, date):
        raise CalendarError("Nur ganztägige Wiederholungen werden unterstützt")
    rdates = _date_list(event, "RDATE")
    exdates = set(_date_list(event, "EXDATE"))
    if len(rdates) > MAX_OCCURRENCES or len(exdates) > MAX_OCCURRENCES:
        raise CalendarError("Zu viele Ausnahmetermine")
    raw_rule = event.get("RRULE")
    if isinstance(raw_rule, list):
        raise CalendarError("Mehrere Wiederholungsregeln nicht unterstützt")
    if raw_rule is None and not rdates:
        raise CalendarError("Keine Wiederholungsregel vorhanden")
    if (start - first).days > MAX_SERIES_AGE_DAYS:
        raise CalendarError("Serienbeginn liegt zu weit zurück")
    result = {first, *rdates}
    if raw_rule is not None:
        keys = set(raw_rule.keys())
        if not keys <= _ALLOWED_RULE_KEYS or "FREQ" not in keys or ("COUNT" in keys and "UNTIL" in keys):
            raise CalendarError("Wiederholungsregel nicht unterstützt")
        freq = raw_rule.get("FREQ", [])
        if len(freq) != 1 or str(freq[0]).upper() not in _ALLOWED_FREQUENCIES:
            raise CalendarError("Häufigkeit nicht unterstützt")
        try:
            rule = rrulestr(raw_rule.to_ical().decode("ascii"), dtstart=datetime.combine(first, time.min))
            initial = next(iter(rule), None)
            if initial is None or initial.date() != first:
                raise CalendarError("Serienbeginn entspricht nicht der Regel")
            after = datetime.combine(start, time.min)
            # Include start, stop before end; cap even unbounded rules.
            for occurrence in islice(rule.xafter(after, inc=True), MAX_OCCURRENCES + 1):
                day = occurrence.date()
                if day >= end:
                    break
                result.add(day)
                if len(result) > MAX_OCCURRENCES:
                    raise CalendarError("Zu viele Wiederholungstermine")
        except (ValueError, OverflowError, TypeError, UnicodeError) as err:
            if isinstance(err, CalendarError):
                raise
            raise CalendarError("Ungültige Wiederholungsregel") from err
    result.difference_update(exdates)
    visible = sorted(day for day in result if start <= day < end)
    if len(visible) > MAX_OCCURRENCES:
        raise CalendarError("Zu viele Wiederholungstermine")
    return visible
