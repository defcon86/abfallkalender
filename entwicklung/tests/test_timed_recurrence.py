from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

import pytest
from icalendar import Calendar
from waste_collection_core.calendar import CalendarError
from waste_collection_core.timed_recurrence import expand_timed

ZONE = ZoneInfo('Europe/Berlin')


def event(start, extra):
    data = f'BEGIN:VCALENDAR\nVERSION:2.0\nPRODID:-//test//EN\nBEGIN:VEVENT\nUID:1\nDTSTAMP:20261201T000000Z\nSUMMARY:Bio\n{start}\n{extra}END:VEVENT\nEND:VCALENDAR\n'
    return Calendar.from_ical(data).walk('VEVENT')[0]


def test_dstdst_weekly_across_spring_dst_time_keeps_local_clock():
    e=event('DTSTART;TZID=Europe/Berlin:20270321T113000','RRULE:FREQ=WEEKLY;COUNT=3\n')
    result=expand_timed(e,date(2027,3,20),date(2027,4,10),ZONE)
    assert result==[datetime(2027,3,21,10,30,tzinfo=timezone.utc),datetime(2027,3,28,9,30,tzinfo=timezone.utc),datetime(2027,4,4,9,30,tzinfo=timezone.utc)]


def test_rdate_exdate_and_timezone():
    e=event('DTSTART;TZID=Europe/Berlin:20270321T113000','RRULE:FREQ=WEEKLY;COUNT=3\nEXDATE;TZID=Europe/Berlin:20270328T113000\nRDATE;TZID=Europe/Berlin:20270330T113000\n')
    result=expand_timed(e,date(2027,3,20),date(2027,4,10),ZONE)
    assert [x.astimezone(ZONE).date() for x in result]==[date(2027,3,21),date(2027,3,30),date(2027,4,4)]


def test_floating_time_and_rdate_inclusion():
    e=event('DTSTART:20270101T120000','RDATE:20270102T120000\n')
    result=expand_timed(e,date(2027,1,1),date(2027,1,3),ZONE)
    assert result==[datetime(2027,1,1,11,tzinfo=timezone.utc),datetime(2027,1,2,11,0,tzinfo=timezone.utc)]


def test_nonexistent_time_and_unknown_zone_are_rejected():
    e=event('DTSTART;TZID=Europe/Berlin:20270321T023000','RRULE:FREQ=WEEKLY;COUNT=3\n')
    with pytest.raises(CalendarError,match='existierenden'):
        expand_timed(e,date(2027,3,20),date(2027,4,10),ZONE)
    e=event('DTSTART;TZID=Unknown/City:20270101T120000','RRULE:FREQ=WEEKLY;COUNT=2\n')
    with pytest.raises(CalendarError):
        expand_timed(e,date(2027,1,1),date(2027,2,1),ZONE)


def test_unsupported_override_and_rules_are_rejected():
    for e in (event('DTSTART;TZID=Europe/Berlin:20270101T113000','RRULE:FREQ=MINUTELY\n'),event('DTSTART;TZID=Europe/Berlin:20270101T113000','RECURRENCE-ID:20270101T103000Z\nRRULE:FREQ=WEEKLY\n')):
        with pytest.raises(CalendarError):
            expand_timed(e,date(2027,1,1),date(2027,2,1),ZONE)


def test_invalid_local_zone_and_override():
    e=event('DTSTART:20270101T120000Z','RRULE:FREQ=WEEKLY\n')
    with pytest.raises(CalendarError):
        expand_timed(e,date(2027,1,1),date(2027,2,1),None)
    e=event('DTSTART:20270101T120000Z','RECURRENCE-ID:20270101T120000Z\nRRULE:FREQ=WEEKLY\n')
    with pytest.raises(CalendarError):
        expand_timed(e,date(2027,1,1),date(2027,2,1),ZONE)


def test_autumn_ambiguous_time_uses_first_occurrence():
    e=event('DTSTART;TZID=Europe/Berlin:20271024T023000','RRULE:FREQ=WEEKLY;COUNT=3\n')
    result=expand_timed(e,date(2027,10,23),date(2027,11,10),ZONE)
    assert result==[datetime(2027,10,24,0,30,tzinfo=timezone.utc),datetime(2027,10,31,0,30,tzinfo=timezone.utc),datetime(2027,11,7,1,30,tzinfo=timezone.utc)]


def test_until_utc_bounds_and_exclusive_window_end():
    e=event('DTSTART;TZID=Europe/Berlin:20270101T120000','RRULE:FREQ=WEEKLY;UNTIL=20270115T110000Z\n')
    result=expand_timed(e,date(2027,1,8),date(2027,1,15),ZONE)
    assert result==[datetime(2027,1,8,11,0,tzinfo=timezone.utc)]
