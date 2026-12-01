from datetime import date
from uuid import uuid4
from zoneinfo import ZoneInfo

from waste_collection_core.matching import Rule
from waste_collection_core.schedule import build_schedule
from waste_collection_core.storage import CalendarStore
from waste_collection_core.summary import next_pickup, pickup_on


def event(uid, day, title):
    return f'BEGIN:VEVENT\nUID:{uid}\nDTSTAMP:20261201T000000Z\nDTSTART;VALUE=DATE:{day}\nSUMMARY:{title}\nEND:VEVENT\n'


def snapshot(tmp_path, events, rules):
    data = 'BEGIN:VCALENDAR\nVERSION:2.0\nPRODID:-//test//EN\n' + ''.join(events) + 'END:VCALENDAR\n'
    (tmp_path / f'{uuid4()}.ics').write_text(data)
    store = CalendarStore(tmp_path, ZoneInfo('Europe/Berlin'))
    return build_schedule(store, date(2027,1,1), rules, days=30)


def test_multiple_types_same_day_and_tomorrow(tmp_path):
    rules = [Rule('bio','exact','Bio'), Rule('paper','exact','Papier')]
    data = snapshot(tmp_path, [event('1','20270102','Bio'),event('2','20270102','Papier')], rules)
    assert next_pickup(data) == (date(2027,1,2), ('Bio','Papier'))
    assert pickup_on(data,date(2027,1,1)).has_pickup is False
    assert pickup_on(data,date(2027,1,2)).waste_types == ('Bio','Papier')
    assert pickup_on(data,date(2027,1,3)).has_pickup is None


def test_same_type_twice_is_deduplicated(tmp_path):
    data = snapshot(tmp_path, [event('1','20270101','Bio'),event('2','20270101','Bio')], [Rule('bio','exact','Bio')])
    assert pickup_on(data,date(2027,1,1)).waste_types == ('Bio',)
    assert pickup_on(data,date(2027,1,2)).has_pickup is None


def test_conflicting_day_does_not_assert_false_or_next(tmp_path):
    rules = [Rule('one','exact','Bio'),Rule('two','exact','Bio'),Rule('paper','exact','Papier')]
    data = snapshot(tmp_path, [event('1','20270102','Bio'),event('2','20270103','Papier')], rules)
    assert pickup_on(data,date(2027,1,2)).has_pickup is None
    assert next_pickup(data) == (None, ())
    assert pickup_on(data,date(2027,1,3)).has_pickup is True


def test_empty_or_outside_window_is_unknown(tmp_path):
    data = snapshot(tmp_path, [event('1','20270215','Bio')], [Rule('bio','exact','Bio')])
    assert next_pickup(data) == (None, ())
    assert pickup_on(data,date(2027,1,1)).has_pickup is None
    assert pickup_on(data,date(2027,2,1)).has_pickup is None


def test_future_year_only_does_not_assert_current_year_is_empty(tmp_path):
    store = CalendarStore(tmp_path, ZoneInfo('Europe/Berlin'))
    data = 'BEGIN:VCALENDAR\nVERSION:2.0\nPRODID:-//test//EN\n' + event('1','20270102','Papier') + 'END:VCALENDAR\n'
    (tmp_path / f'{uuid4()}.ics').write_text(data)
    result = build_schedule(store, date(2026,12,31), [Rule('paper','exact','Papier')], days=10)
    assert next_pickup(result) == (None, ())
    assert pickup_on(result, date(2026,12,31)).has_pickup is None
    assert pickup_on(result, date(2027,1,1)).has_pickup is False
    assert pickup_on(result, date(2027,1,2)).has_pickup is True
