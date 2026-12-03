from datetime import date
from zoneinfo import ZoneInfo

import pytest

from waste_collection_core.calendar import CalendarError
from waste_collection_core.storage import CalendarStore, preview

TZ = ZoneInfo("Europe/Berlin")


def ics(uid, day, title="Bio"):
    return f"BEGIN:VCALENDAR\nVERSION:2.0\nPRODID:-//test//EN\nBEGIN:VEVENT\nUID:{uid}\nDTSTART;VALUE=DATE:{day}\nSUMMARY:{title}\nEND:VEVENT\nEND:VCALENDAR\n".encode()


def test_years_and_confirmed_replacement(tmp_path):
    store = CalendarStore(tmp_path, TZ)
    first = store.save(preview(ics("1", "20261230"), TZ))
    second = store.save(preview(ics("2", "20270102"), TZ))
    unconfirmed = preview(ics("3", "20270103"), TZ)
    assert [p.day for p in store.all_pickups()] == [date(2026, 12, 30), date(2027, 1, 2)]
    store.save(unconfirmed, second)
    assert {p.uid for p in store.all_pickups()} == {"1", "3"}
    assert store.read(first).pickups[0].uid == "1"


def test_duplicates_and_conflicts_do_not_replace(tmp_path):
    store = CalendarStore(tmp_path, TZ)
    first = store.save(preview(ics("same", "20270101"), TZ))
    store.save(preview(ics("same", "20270101"), TZ))
    assert len(store.all_pickups()) == 1
    with pytest.raises(CalendarError):
        store.save(preview(ics("same", "20270102"), TZ), first)
    assert store.read(first).pickups[0].day == date(2027, 1, 1)


def test_invalid_or_failed_write_preserves_file(tmp_path, monkeypatch):
    store = CalendarStore(tmp_path, TZ)
    identifier = store.save(preview(ics("1", "20270101"), TZ))
    with pytest.raises(CalendarError):
        preview(b"invalid", TZ)
    def fail(*args):
        raise OSError("simulated failure")
    monkeypatch.setattr("waste_collection_core.storage.os.replace", fail)
    with pytest.raises(OSError):
        store.save(preview(ics("2", "20270102"), TZ), identifier)
    assert store.read(identifier).pickups[0].uid == "1"
    assert not list(tmp_path.glob(".upload-*"))


def test_identifier_cannot_escape_directory(tmp_path):
    store = CalendarStore(tmp_path, TZ)
    with pytest.raises(ValueError):
        store.read("../other")
    with pytest.raises(ValueError):
        store.save(preview(ics("1", "20270101"), TZ), "../other")
