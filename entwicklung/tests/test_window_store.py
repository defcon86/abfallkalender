from datetime import date
from pathlib import Path
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest
from waste_collection_core.calendar import CalendarError
from waste_collection_core.storage import CalendarStore
from waste_collection_core.window_store import load_window

ZONE = ZoneInfo('Europe/Berlin')
START = date(2027, 1, 1)
END = date(2027, 2, 1)


def ics(uid, start, extra=''):
    return f'BEGIN:VCALENDAR\nVERSION:2.0\nPRODID:-//test//EN\nBEGIN:VEVENT\nUID:{uid}\nDTSTAMP:20261201T000000Z\nSUMMARY:Bio\nDTSTART;VALUE=DATE:{start}\n{extra}END:VEVENT\nEND:VCALENDAR\n'.encode()


def put(store, data):
    store.directory.mkdir(parents=True, exist_ok=True)
    (store.directory / f'{uuid4()}.ics').write_bytes(data)


def test_merges_and_deduplicates_series_across_files(tmp_path):
    store = CalendarStore(tmp_path, ZONE)
    series = ics('series', '20270101', 'RRULE:FREQ=WEEKLY;COUNT=3\n')
    put(store, series)
    put(store, series)
    put(store, ics('single', '20270105'))
    result = load_window(store, START, END)
    assert [(e.uid, e.day) for e in result] == [('series', date(2027,1,1)), ('single', date(2027,1,5)), ('series', date(2027,1,8)), ('series', date(2027,1,15))]


def test_rolling_window_finds_later_occurrences(tmp_path):
    store = CalendarStore(tmp_path, ZONE)
    put(store, ics('series', '20270101', 'RRULE:FREQ=WEEKLY\n'))
    assert [e.day for e in load_window(store, date(2027,2,1), date(2027,2,15))] == [date(2027,2,5), date(2027,2,12)]


def test_conflicting_occurrence_is_rejected(tmp_path):
    store = CalendarStore(tmp_path, ZONE)
    first = ics('series', '20270101', 'RRULE:FREQ=WEEKLY;COUNT=2\n')
    second = first.replace(b'SUMMARY:Bio', b'SUMMARY:Papier')
    put(store, first); put(store, second)
    with pytest.raises(CalendarError):
        load_window(store, START, END)


def test_single_series_same_uid_is_rejected(tmp_path):
    store = CalendarStore(tmp_path, ZONE)
    put(store, ics('same', '20270101'))
    put(store, ics('same', '20270101', 'RRULE:FREQ=WEEKLY;COUNT=2\n'))
    with pytest.raises(CalendarError):
        load_window(store, START, END)


def test_removed_occurrence_in_overlapping_export_is_conflict(tmp_path):
    store = CalendarStore(tmp_path, ZONE)
    original = ics('series', '20270101', 'RRULE:FREQ=WEEKLY;COUNT=3\n')
    changed = ics('series', '20270101', 'RRULE:FREQ=WEEKLY;COUNT=3\nEXDATE;VALUE=DATE:20270108\n')
    put(store, original)
    put(store, changed)
    with pytest.raises(CalendarError):
        load_window(store, START, END)


def test_missing_store_is_an_error(tmp_path):
    with pytest.raises(CalendarError, match='Keine Kalenderdateien'):
        load_window(CalendarStore(tmp_path, ZONE), START, END)


def test_aggregate_limits_checked_before_expansion(tmp_path):
    from waste_collection_core.calendar_window import MAX_RECURRING_EVENTS
    store = CalendarStore(tmp_path, ZONE)
    for block in range(2):
        events = ''.join(f'BEGIN:VEVENT\nUID:{block}-{i}\nDTSTAMP:20261201T000000Z\nSUMMARY:Bio\nDTSTART;VALUE=DATE:20270101\nRRULE:FREQ=DAILY\nEND:VEVENT\n' for i in range(MAX_RECURRING_EVENTS // 2 + 1))
        put(store, ('BEGIN:VCALENDAR\nVERSION:2.0\nPRODID:-//test//EN\n' + events + 'END:VCALENDAR\n').encode())
    with pytest.raises(CalendarError, match='Zu viele Serien'):
        load_window(store, START, END)


def test_file_count_limit(tmp_path):
    from waste_collection_core.window_store import MAX_FILES
    store = CalendarStore(tmp_path, ZONE)
    for i in range(MAX_FILES + 1):
        put(store, ics(str(i), '20270101'))
    with pytest.raises(CalendarError, match='Zu viele Kalenderdateien'):
        load_window(store, START, END)
