from datetime import date
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest
from waste_collection_core.calendar import CalendarError
from waste_collection_core.matching import Rule
from waste_collection_core.schedule import build_schedule
from waste_collection_core.storage import CalendarStore


def event(uid, day, title, rule=''):
    return f'BEGIN:VEVENT\nUID:{uid}\nDTSTAMP:20261201T000000Z\nDTSTART;VALUE=DATE:{day}\nSUMMARY:{title}\n{rule}END:VEVENT\n'


def store_with(tmp_path, *events):
    store = CalendarStore(tmp_path, ZoneInfo('Europe/Berlin'))
    data = 'BEGIN:VCALENDAR\nVERSION:2.0\nPRODID:-//test//EN\n' + ''.join(events) + 'END:VCALENDAR\n'
    (tmp_path / f'{uuid4()}.ics').write_text(data)
    return store


def test_rolling_snapshot_and_unknown_outside_window(tmp_path):
    store = store_with(tmp_path, event('bio', '20270101', 'Bio', 'RRULE:FREQ=WEEKLY\n'), event('paper', '20270201', 'Papier'))
    rules = [Rule('bio', 'exact', 'bio'), Rule('paper', 'exact', 'papier')]
    snapshot = build_schedule(store, date(2027,1,1), rules, days=14)
    assert snapshot.next_by_waste['bio'].day == date(2027,1,1)
    assert snapshot.next_by_waste['paper'] is None
    assert snapshot.end == date(2027,1,15)
    assert build_schedule(store, date(2027,1,2), rules, days=14).next_by_waste['bio'].day == date(2027,1,8)
    assert build_schedule(store, date(2027,1,20), rules, days=14).next_by_waste['paper'].day == date(2027,2,1)


def test_conflicts_and_unmatched_are_exposed_not_assigned(tmp_path):
    store = store_with(tmp_path, event('a','20270101','Bio'), event('b','20270102','Elektro'))
    rules = [Rule('one','exact','bio'), Rule('two','exact','BIO')]
    result = build_schedule(store,date(2027,1,1),rules,days=14)
    assert result.next_by_waste == {'one': None, 'two': None}
    assert [e.uid for e in result.conflicts] == ['a']
    assert [e.uid for e in result.unmatched] == ['b']


def test_missing_or_invalid_files_and_window_fail(tmp_path):
    store = CalendarStore(tmp_path, ZoneInfo('Europe/Berlin'))
    with pytest.raises(CalendarError):
        build_schedule(store,date(2027,1,1),[],days=10)
    (tmp_path / f'{uuid4()}.ics').write_text('invalid')
    with pytest.raises(CalendarError):
        build_schedule(store,date(2027,1,1),[],days=10)
    with pytest.raises(CalendarError):
        build_schedule(store,date(2027,1,1),[],days=0)


def test_conflicting_earlier_event_prevents_misleading_later_pickup(tmp_path):
    store = store_with(tmp_path, event('a','20270101','Bio'), event('b','20270102','Biotonne'))
    rules = [Rule('one','exact','bio'), Rule('two','exact','bio'), Rule('one','exact','biotonne')]
    result = build_schedule(store, date(2027,1,1), rules, days=14)
    assert result.next_by_waste['one'] is None
    assert result.next_by_waste['two'] is None
    assert [e.uid for e in result.conflicts] == ['a']
