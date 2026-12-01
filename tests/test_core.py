from datetime import date
from zoneinfo import ZoneInfo

import pytest

from waste_collection_core.calendar import CalendarError, Pickup, parse_calendar
from waste_collection_core.matching import Rule, match_pickups, next_pickups

TZ = ZoneInfo("Europe/Berlin")


def calendar(*events):
    return ("BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//test//EN\r\n" + "".join("BEGIN:VEVENT\r\n" + e + "END:VEVENT\r\n" for e in events) + "END:VCALENDAR\r\n").encode()


def event(uid, summary, start, extra=""):
    return f"UID:{uid}\r\nSUMMARY:{summary}\r\n{start}\r\n{extra}"


def test_parse_sort_dates_timed_and_cancelled():
    data = calendar(event("2", "Problemstoffe ", "DTSTART;TZID=Europe/Berlin:20270617T113000"), event("1", "Bio ", "DTSTART;VALUE=DATE:20261202"), event("3", "Ausfall", "DTSTART;VALUE=DATE:20261201", "STATUS:CANCELLED\r\n"))
    assert [(p.title, p.day) for p in parse_calendar(data, TZ)] == [("Bio", date(2026, 12, 2)), ("Problemstoffe", date(2027, 6, 17))]


def test_timezone_and_floating():
    data = calendar(event("1", "A", "DTSTART:20270101T233000Z"), event("2", "B", "DTSTART:20270101T233000"))
    assert {p.title: p.day for p in parse_calendar(data, TZ)} == {"A": date(2027, 1, 2), "B": date(2027, 1, 1)}


@pytest.mark.parametrize("extra", ["RRULE:FREQ=WEEKLY\r\n", "RDATE;VALUE=DATE:20270102\r\n", "RECURRENCE-ID;VALUE=DATE:20270102\r\n"])
def test_recurrence_is_rejected(extra):
    with pytest.raises(CalendarError):
        parse_calendar(calendar(event("1", "Bio", "DTSTART;VALUE=DATE:20270101", extra)), TZ)


def test_duplicate_uid_and_bad_input():
    e = event("1", "Bio", "DTSTART;VALUE=DATE:20270101")
    with pytest.raises(CalendarError):
        parse_calendar(calendar(e, e), TZ)
    with pytest.raises(CalendarError):
        parse_calendar(b"not a calendar", TZ)


def test_exact_priority_conflicts_and_unmatched():
    pickups = [Pickup("1", " BIOtonne ", date(2027, 1, 1)), Pickup("2", "Papier", date(2027, 1, 2))]
    rules = [Rule("bio", "exact", "biotonne"), Rule("other", "contains", "bio")]
    matches = match_pickups(pickups, rules)
    assert matches[0].waste_ids == ("bio",)
    assert matches[1].waste_ids == ()
    assert match_pickups(pickups, rules + [Rule("other", "exact", "BIOTONNE")])[0].conflict


def test_today_remains_and_conflicts_are_excluded():
    pickups = [Pickup("1", "Bio", date(2027, 1, 1)), Pickup("2", "Bio", date(2027, 1, 2))]
    matches = match_pickups(pickups, [Rule("bio", "exact", "bio")])
    assert next_pickups(matches, date(2027, 1, 1))["bio"].uid == "1"
    assert next_pickups(matches, date(2027, 1, 2))["bio"].uid == "2"
    assert not next_pickups(match_pickups(pickups, [Rule("a", "exact", "bio"), Rule("b", "exact", "bio")]), date(2027, 1, 1))
