"""Calendar-wide summaries, preserving unknown and incomplete states."""

from dataclasses import dataclass
from datetime import date, timedelta

from .schedule import Schedule


@dataclass(frozen=True)
class DaySummary:
    """Whether a collection is known and the types involved."""

    has_pickup: bool | None
    waste_types: tuple[str, ...] = ()


def _uncertain_days(schedule: Schedule) -> set[date]:
    return {event.day for event in (*schedule.conflicts, *schedule.unmatched)}


def pickup_on(schedule: Schedule, day: date) -> DaySummary:
    """Return a conservative result for one day in the evaluated interval."""
    if not schedule.start <= day < schedule.end:
        return DaySummary(None)
    uncertain = _uncertain_days(schedule)
    if day in uncertain:
        return DaySummary(None)
    if day in schedule.day_wastes:
        return DaySummary(True, schedule.day_wastes[day])
    # An exhausted calendar does not establish that the next day is covered.
    later_days = set(schedule.day_wastes) | uncertain
    if any(other > day and other.year == day.year for other in later_days):
        return DaySummary(False)
    return DaySummary(None)


def next_pickup(schedule: Schedule) -> tuple[date | None, tuple[str, ...]]:
    """Return the earliest known date only when no earlier result is ambiguous."""
    all_days = set(schedule.day_wastes) | _uncertain_days(schedule)
    if not all_days:
        return None, ()
    day = min(all_days)
    if day in _uncertain_days(schedule):
        return None, ()
    # A future-year-only file does not establish that the current year is covered.
    if day.year != schedule.start.year:
        return None, ()
    return day, schedule.day_wastes[day]


def pickup_preview(schedule: Schedule) -> dict[date, DaySummary]:
    """Include seven local dates and the first reliable pickup after today."""
    today = schedule.start
    week = {}
    for offset in range(7):
        day = today + timedelta(days=offset)
        week[day] = pickup_on(schedule, day)

    # Never skip a conflict or infer coverage across a missing calendar year.
    tomorrow = today + timedelta(days=1)
    candidates = set(schedule.day_wastes) | _uncertain_days(schedule)
    following = min((day for day in candidates if day >= tomorrow), default=None)
    if following and following not in week and following.year == tomorrow.year:
        summary = pickup_on(schedule, following)
        if summary.has_pickup:
            week[following] = summary
    return week
