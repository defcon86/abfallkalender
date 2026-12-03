from datetime import date

import pytest
from icalendar import Calendar
from waste_collection_core.calendar import CalendarError
from waste_collection_core.recurrence_overrides import expand_with_overrides


def component(fields):
    data = f'BEGIN:VCALENDAR\nVERSION:2.0\nPRODID:-//test//EN\nBEGIN:VEVENT\nUID:1\nDTSTAMP:20261201T000000Z\n{fields}END:VEVENT\nEND:VCALENDAR\n'
    return Calendar.from_ical(data).walk('VEVENT')[0]


def master():
    return component('DTSTART;VALUE=DATE:20270101\nSUMMARY:Bio\nRRULE:FREQ=WEEKLY;COUNT=4\n')


def expand(*exceptions, start=date(2027, 1, 1), end=date(2027, 2, 1)):
    return expand_with_overrides(master(), list(exceptions), start, end)


def test_moved_and_cancelled_instances():
    moved = component('RECURRENCE-ID;VALUE=DATE:20270108\nDTSTART;VALUE=DATE:20270109\nSUMMARY:Bio geändert\n')
    cancelled = component('RECURRENCE-ID;VALUE=DATE:20270115\nSTATUS:CANCELLED\n')
    result = expand(moved, cancelled)
    assert [(x.recurrence_id, x.day, x.title) for x in result] == [(date(2027,1,1), date(2027,1,1), 'Bio'), (date(2027,1,8), date(2027,1,9), 'Bio geändert'), (date(2027,1,22), date(2027,1,22), 'Bio')]


def test_moved_into_and_out_of_window():
    incoming = component('RECURRENCE-ID;VALUE=DATE:20270101\nDTSTART;VALUE=DATE:20270110\n')
    outgoing = component('RECURRENCE-ID;VALUE=DATE:20270108\nDTSTART;VALUE=DATE:20270201\n')
    result = expand(incoming, outgoing, start=date(2027,1,8), end=date(2027,1,15))
    assert [(x.recurrence_id,x.day) for x in result] == [(date(2027,1,1), date(2027,1,10))]


def test_orphan_range_and_duplicates_are_rejected():
    orphan = component('RECURRENCE-ID;VALUE=DATE:20270103\nDTSTART;VALUE=DATE:20270104\n')
    ranged = component('RECURRENCE-ID;VALUE=DATE;RANGE=THISANDFUTURE:20270108\nDTSTART;VALUE=DATE:20270109\n')
    moved = component('RECURRENCE-ID;VALUE=DATE:20270108\nDTSTART;VALUE=DATE:20270109\n')
    for args in ((orphan,), (ranged,), (moved,moved)):
        with pytest.raises(CalendarError):
            expand(*args)


def test_timed_exception_rejected():
    timed = component('RECURRENCE-ID;VALUE=DATE:20270108\nDTSTART:20270109T120000Z\n')
    with pytest.raises(CalendarError):
        expand(timed)


def test_override_of_instance_excluded_by_master():
    series = component('DTSTART;VALUE=DATE:20270101\nSUMMARY:Bio\nRRULE:FREQ=WEEKLY;COUNT=3\nEXDATE;VALUE=DATE:20270108\n')
    moved = component('RECURRENCE-ID;VALUE=DATE:20270108\nDTSTART;VALUE=DATE:20270109\nSUMMARY:Bio\n')
    result = expand_with_overrides(series, [moved], date(2027, 1, 1), date(2027, 2, 1))
    assert [item.day for item in result] == [date(2027, 1, 1), date(2027, 1, 9), date(2027, 1, 15)]


def test_override_with_its_own_rule_is_rejected():
    nested = component('RECURRENCE-ID;VALUE=DATE:20270108\nDTSTART;VALUE=DATE:20270109\nRRULE:FREQ=DAILY;COUNT=2\n')
    with pytest.raises(CalendarError):
        expand(nested)
