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
    result = parse_window(data, ZONE, date(2027, 1, 1), date(2027, 2, 1))
    assert [(e.recurrence_id, e.day) for e in result[:2]] == [(date(2027, 1, 1), date(2027, 1, 1)), (date(2027, 1, 8), date(2027, 1, 9))]


def test_duplicate_uid_and_bad_window_are_rejected():
    data = make(event('x', 'DTSTART;VALUE=DATE:20270101'), event('x', 'DTSTART;VALUE=DATE:20270102'))
    with pytest.raises(CalendarError):
        parse_window(data, ZONE, date(2027, 1, 1), date(2027, 2, 1))
    with pytest.raises(CalendarError):
        parse_window(data, ZONE, date(2027, 1, 1), date(2027, 1, 1))


def test_cancelled_override_and_moved_in_from_outside_window():
    master = event('series', 'DTSTART;VALUE=DATE:20270101', 'RRULE:FREQ=WEEKLY;COUNT=4\n')
    cancelled = event('series', 'DTSTART;VALUE=DATE:20270108', 'RECURRENCE-ID;VALUE=DATE:20270108\nSTATUS:CANCELLED\n')
    moved = event('series', 'DTSTART;VALUE=DATE:20270112', 'RECURRENCE-ID;VALUE=DATE:20270115\n')
    result = parse_window(make(master, cancelled, moved), ZONE, date(2027, 1, 8), date(2027, 1, 14))
    assert [(e.recurrence_id, e.day) for e in result] == [(date(2027, 1, 15), date(2027, 1, 12))]


def test_orphan_override_and_thisandfuture_are_rejected():
    master = event('series', 'DTSTART;VALUE=DATE:20270101', 'RRULE:FREQ=WEEKLY;COUNT=4\n')
    orphan = event('series', 'DTSTART;VALUE=DATE:20270109', 'RECURRENCE-ID;VALUE=DATE:20270108\n')
    ranged = event('series', 'DTSTART;VALUE=DATE:20270109', 'RECURRENCE-ID;VALUE=DATE;RANGE=THISANDFUTURE:20270108\n')
    with pytest.raises(CalendarError):
        parse_window(make(orphan), ZONE, date(2027, 1, 1), date(2027, 2, 1))
    with pytest.raises(CalendarError):
        parse_window(make(master, ranged), ZONE, date(2027, 1, 1), date(2027, 2, 1))


def test_calendar_recurrence_limits_limitvents_budget_before_expansion():
    from waste_collection_core.calendar_window import MAX_RECURRING_EVENTS
    events = [event(str(i), 'DTSTART;VALUE=DATE:20270101', 'RRULE:FREQ=DAILY\n') for i in range(MAX_RECURRING_EVENTS + 1)]
    with pytest.raises(CalendarError, match='Serientermine'):
        parse_window(make(*events), ZONE, date(2027, 1, 1), date(2027, 2, 1))


def test_override_budget_before_expansion():
    from waste_collection_core.recurrence_overrides import MAX_OVERRIDES
    master = event('series', 'DTSTART;VALUE=DATE:20270101', 'RRULE:FREQ=DAILY\n')
    overrides = [event('series', 'DTSTART;VALUE=DATE:20270101', 'RECURRENCE-ID;VALUE=DATE:20270101\n') for _ in range(MAX_OVERRIDES + 1)]
    with pytest.raises(CalendarError, match='Serienausnahmen'):
        parse_window(make(master, *overrides), ZONE, date(2027, 1, 1), date(2027, 2, 1))


def test_timed_recurrence_window_across_spring_dst():
    from datetime import datetime, timezone
    data=make(event('series','DTSTART;TZID=Europe/Berlin:20270321T113000','RRULE:FREQ=WEEKLY;COUNT=3\n'))
    result=parse_window(data, ZONE, date(2027,3,20),date(2027,4,10))
    assert [e.day for e in result] == [date(2027,3,21),date(2027,3,28),date(2027,4,4)]
    assert [e.recurrence_id for e in result] == [datetime(2027,3,21,10,30,tzinfo=timezone.utc),datetime(2027,3,28,9,30,tzinfo=timezone.utc),datetime(2027,4,4,9,30,tzinfo=timezone.utc)]
