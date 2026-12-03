"""Experimental bounded timed recurrence expansion; not connected to imports."""

from datetime import date, datetime, time, timedelta, timezone, tzinfo
from itertools import islice

from dateutil.rrule import rrulestr

from .calendar import CalendarError
from .recurrence import MAX_OCCURRENCES, MAX_SERIES_AGE_DAYS, MAX_WINDOW_DAYS

_ALLOWED_KEYS = {'FREQ', 'COUNT', 'UNTIL', 'INTERVAL', 'BYDAY', 'BYMONTH', 'BYMONTHDAY', 'BYSETPOS', 'WKST'}
_ALLOWED_FREQ = {'DAILY', 'WEEKLY', 'MONTHLY', 'YEARLY'}


def _valid(value, local_tz):
    if not isinstance(value, datetime):
        raise CalendarError('Nur zeitgebundene Wiederholungen unterstützt')
    if value.tzinfo is None:
        value = value.replace(tzinfo=local_tz)
    utc = value.astimezone(timezone.utc)
    if utc.astimezone(value.tzinfo).replace(tzinfo=None) != value.replace(tzinfo=None):
        raise CalendarError('Termin liegt in einer nicht existierenden Ortszeit')
    return value


def _dates(event, property_name, local_tz):
    values = event.get(property_name, [])
    if not isinstance(values, list):
        values = [values]
    result = []
    for value in values:
        for item in value.dts:
            if isinstance(item.dt, datetime) and item.dt.tzinfo is None and (item.params.get('TZID') or value.params.get('TZID')):
                raise CalendarError('Unbekannte Zeitzone')
            result.append(_valid(item.dt, local_tz))
    if len(result) > MAX_OCCURRENCES:
        raise CalendarError('Zu viele Ausnahmetermine')
    return result


def expand_timed(event, start: date, end: date, local_tz) -> list[datetime]:
    """Return UTC occurrences; interval is local [start, end)."""
    if not isinstance(local_tz, tzinfo):
        raise CalendarError('Ungültige lokale Zeitzone')
    if not isinstance(start, date) or isinstance(start, datetime) or not isinstance(end, date) or isinstance(end, datetime) or end <= start or (end-start).days > MAX_WINDOW_DAYS:
        raise CalendarError('Ungültiger Suchzeitraum')
    if event.errors or 'RECURRENCE-ID' in event or 'EXRULE' in event:
        raise CalendarError('Wiederholungsausnahme nicht unterstützt')
    try:
        raw_start = event.decoded('DTSTART')
        if isinstance(raw_start, datetime) and raw_start.tzinfo is None and event['DTSTART'].params.get('TZID'):
            raise CalendarError('Unbekannte Zeitzone')
        first = _valid(raw_start, local_tz)
    except (ValueError, KeyError, TypeError) as err:
        if isinstance(err, CalendarError):
            raise
        raise CalendarError('Ungültiger Terminbeginn') from err
    if (start - first.astimezone(local_tz).date()).days > MAX_SERIES_AGE_DAYS:
        raise CalendarError('Serienbeginn liegt zu weit zurück')
    rdates = _dates(event, 'RDATE', local_tz)
    exdates = {item.astimezone(timezone.utc) for item in _dates(event, 'EXDATE', local_tz)}
    rule_value = event.get('RRULE')
    if isinstance(rule_value, list):
        raise CalendarError('Mehrere Wiederholungsregeln nicht unterstützt')
    if rule_value is None and not rdates:
        raise CalendarError('Keine Wiederholungsregel vorhanden')
    output = {item.astimezone(timezone.utc) for item in [first, *rdates]}
    if rule_value is not None:
        keys = set(rule_value.keys())
        frequency = rule_value.get('FREQ', [])
        if not keys <= _ALLOWED_KEYS or len(frequency) != 1 or str(frequency[0]).upper() not in _ALLOWED_FREQ or ('COUNT' in keys and 'UNTIL' in keys):
            raise CalendarError('Wiederholungsregel nicht unterstützt')
        try:
            rule = rrulestr(rule_value.to_ical().decode('ascii'), dtstart=first)
            initial = next(iter(rule), None)
            if initial is None or initial.astimezone(timezone.utc) != first.astimezone(timezone.utc):
                raise CalendarError('Serienbeginn entspricht nicht der Regel')
            begin = datetime.combine(start, time.min, tzinfo=local_tz)
            for occurrence in islice(rule.xafter(begin, inc=True), MAX_OCCURRENCES + 1):
                occurrence = _valid(occurrence, local_tz)
                if occurrence.astimezone(local_tz).date() >= end:
                    break
                output.add(occurrence.astimezone(timezone.utc))
                if len(output) > MAX_OCCURRENCES:
                    raise CalendarError('Zu viele Wiederholungstermine')
        except (ValueError, OverflowError, TypeError, UnicodeError) as err:
            if isinstance(err, CalendarError):
                raise
            raise CalendarError('Ungültige Wiederholungsregel') from err
    output.difference_update(exdates)
    visible = sorted(item for item in output if start <= item.astimezone(local_tz).date() < end)
    if len(visible) > MAX_OCCURRENCES:
        raise CalendarError('Zu viele Wiederholungstermine')
    return visible
