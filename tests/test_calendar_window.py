from datetime import date
from zoneinfo import ZoneInfo

import pytest
from waste_collection_core.calendar import CalendarError
from waste_collection_core.calendar_window import parse_window

ZONE = ZoneInfo('Europe/Berlin')


def make(*events):
    return ('BEGIN:VCALENDAR\nVERSION:2.0\nPRODID:-//test//EN\n' + ''.join('BEGIN:VEVENT\n' + event + 'END:VEVENT\n' for event in events) + 'END:VCALENDAR\n').encode()


def event(uid, start, extra=''):
    return f'UID:{uid}\nDTSTAMP:20261201T000000Z\nSUMMARY:Bio\n{start}\n{extra}'


def test_single_and_series_are_windowed_and_identifiable():
    data = make(event('single', 'DTSTART;VALUE=DATE:20270103'), event('series', 'DTSTART;VALUE=DATE:20270101', 'RRULE:FREQ=WEEKLY\nEXDATE;VALUE=DATE:20270108\n'))
    result = parse_window(data, ZONE, date(2027, 1, 1), date(2027, 1, 16))
    assert [(e.uid, e.day, e.recurrence_id) for e in result] == [('series', date(2027, 1, 1), date(2027, 1, 1)), ('single', date(2027, 1, 3), None), ('series', date(2027, 1, 15), date(2027, 1, 15))]


def test_timed_single_local_day_and_empty_window():
    data = make(event('single', 'DTSTART:20270101T233000Z'))
    assert parse_window(data, ZONE, date(2027, 1, 1), date(2027, 1, 2)) == []
    assert parse_window(data, ZONE, date(2027, 1, 2), date(2027, 1, 3))[0].day == date(2027, 1, 2)


def test_canceled_skipped_and_overrides_rejected():
    data = make(event('single', 'DTSTART;VALUE=DATE:20270101', 'STATUS:CANCELLED\n'))
    assert not parse_window(data, ZONE, date(2027, 1, 1), date(2027, 2, 1))
    data = make(event('series', 'DTSTART;VALUE=DATE:20270101', 'RRULE:FREQ=WEEKLY\n'), event('series', 'DTSTART;VALUE=DATE:20270109', 'RECURRENCE-ID;VALUE=DATE:20270108\n'))
    with pytest.raises(CalendarError):
        parse_window(data, ZONE, date(2027, 1, 1), date(2027, 2, 1))


def test_duplicate_uid_and_bad_window_are_rejected():
    data = make(event('x', 'DTSTART;VALUE=DATE:20270101'), event('x', 'DTSTART;VALUE=DATE:20270102'))
    with pytest.raises(CalendarError):
        parse_window(data, ZONE, date(2027, 1, 1), date(2027, 2, 1))
    with pytest.raises(CalendarError):
        parse_window(data, ZONE, date(2027, 1, 1), date(2027, 1, 1))
