from datetime import date

import pytest
from icalendar import Calendar

from waste_collection_core.calendar import CalendarError, parse_calendar
from waste_collection_core.recurrence import expand_all_day


def event(extra, start="20270101"):
    data = f'BEGIN:VCALENDAR\nVERSION:2.0\nPRODID:-//test//EN\nBEGIN:VEVENT\nUID:1\nDTSTAMP:20261201T000000Z\nDTSTART;VALUE=DATE:{start}\nSUMMARY:Bio\n{extra}END:VEVENT\nEND:VCALENDAR\n'
    return Calendar.from_ical(data).walk('VEVENT')[0]


def test_weekly_exdate_and_rdate():
    item = event('RRULE:FREQ=WEEKLY;COUNT=4\nEXDATE;VALUE=DATE:20270108\nRDATE;VALUE=DATE:20270109\n')
    assert expand_all_day(item, date(2027, 1, 1), date(2027, 2, 1)) == [date(2027, 1, d) for d in (1, 9, 15, 22)]


def test_rdate_includes_start_unless_excluded():
    item = event('RDATE;VALUE=DATE:20270105,20270101\nEXDATE;VALUE=DATE:20270101\n')
    assert expand_all_day(item, date(2027, 1, 1), date(2027, 2, 1)) == [date(2027, 1, 5)]


def test_unbounded_recurrence_is_windowed():
    item = event('RRULE:FREQ=WEEKLY\n')
    assert expand_all_day(item, date(2027, 1, 8), date(2027, 1, 23)) == [date(2027, 1, d) for d in (8, 15, 22)]


def test_unsupported_override_or_time_component():
    for item in (event('RECURRENCE-ID;VALUE=DATE:20270101\nRRULE:FREQ=WEEKLY\n'), event('RRULE:FREQ=MINUTELY\n'), event('RRULE:FREQ=DAILY;BYHOUR=10\n')):
        with pytest.raises(CalendarError):
            expand_all_day(item, date(2027, 1, 1), date(2027, 2, 1))


def test_limits_and_mismatch():
    item = event('RRULE:FREQ=DAILY\n')
    with pytest.raises(CalendarError, match='Zu viele'):
        expand_all_day(item, date(2027, 1, 1), date(2031, 1, 1))
    with pytest.raises(CalendarError):
        expand_all_day(item, date(2027, 1, 1), date(2033, 1, 1))
    with pytest.raises(CalendarError, match='entspricht'):
        expand_all_day(event('RRULE:FREQ=WEEKLY;BYDAY=MO;COUNT=2\n'), date(2027, 1, 1), date(2027, 2, 1))


def test_original_parser_still_rejects_recurrence():
    from zoneinfo import ZoneInfo
    calendar = Calendar(); calendar.add('version', '2.0'); calendar.add_component(event('RRULE:FREQ=WEEKLY\n'))
    with pytest.raises(CalendarError):
        parse_calendar(calendar.to_ical(), ZoneInfo('Europe/Berlin'))


def test_monthly_rule_and_exclusive_window_end():
    item = event('RRULE:FREQ=MONTHLY;COUNT=4\n')
    assert expand_all_day(item, date(2027, 2, 1), date(2027, 4, 1)) == [date(2027, 2, 1), date(2027, 3, 1)]


def test_old_series_and_unsupported_rules_are_rejected():
    with pytest.raises(CalendarError, match='zurück'):
        expand_all_day(event('RRULE:FREQ=YEARLY\n', start='19000101'), date(2027, 1, 1), date(2027, 2, 1))
    for rule in ('FREQ=HOURLY', 'FREQ=DAILY;BYHOUR=10', 'FREQ=WEEKLY;COUNT=3;UNTIL=20280101'):
        with pytest.raises(CalendarError):
            expand_all_day(event(f'RRULE:{rule}\n'), date(2027, 1, 1), date(2027, 2, 1))


def test_timed_recurrence_and_changed_instance_are_rejected():
    timed = Calendar.from_ical('BEGIN:VCALENDAR\nVERSION:2.0\nPRODID:-//test//EN\nBEGIN:VEVENT\nUID:1\nDTSTAMP:20261201T000000Z\nDTSTART:20270101T120000Z\nSUMMARY:Bio\nRRULE:FREQ=WEEKLY\nEND:VEVENT\nEND:VCALENDAR\n').walk('VEVENT')[0]
    with pytest.raises(CalendarError):
        expand_all_day(timed, date(2027, 1, 1), date(2027, 2, 1))
    changed = event('RECURRENCE-ID;VALUE=DATE:20270101\nRRULE:FREQ=WEEKLY\n')
    with pytest.raises(CalendarError):
        expand_all_day(changed, date(2027, 1, 1), date(2027, 2, 1))


def test_invalid_window_and_period_rdate_rejected():
    item = event('RRULE:FREQ=WEEKLY\n')
    with pytest.raises(CalendarError):
        expand_all_day(item, None, date(2027, 2, 1))
    period = Calendar.from_ical('BEGIN:VCALENDAR\nVERSION:2.0\nPRODID:-//test//EN\nBEGIN:VEVENT\nUID:1\nDTSTAMP:20261201T000000Z\nDTSTART;VALUE=DATE:20270101\nSUMMARY:Bio\nRDATE;VALUE=PERIOD:20270105T120000Z/20270105T130000Z\nEND:VEVENT\nEND:VCALENDAR\n').walk('VEVENT')[0]
    with pytest.raises(CalendarError):
        expand_all_day(period, date(2027, 1, 1), date(2027, 2, 1))


def test_weekly_rules_across_boundaries_match_direct_date_arithmetic():
    from datetime import timedelta
    for year in (2024, 2025, 2026, 2027, 2028):
        for month in (1, 2, 3, 10, 12):
            first = date(year, month, 1)
            item = event('RRULE:FREQ=WEEKLY;INTERVAL=2;COUNT=8\n', first.strftime('%Y%m%d'))
            window_start = first + timedelta(days=9)
            window_end = first + timedelta(days=95)
            expected = [first + timedelta(days=14*i) for i in range(8) if window_start <= first + timedelta(days=14*i) < window_end]
            assert expand_all_day(item, window_start, window_end) == expected
