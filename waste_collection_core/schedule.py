"""Experimental rolling-window schedule for explicit matching rules."""

from dataclasses import dataclass
from datetime import date, datetime, timedelta

from .calendar import CalendarError
from .calendar_window import Occurrence
from .matching import Rule, match_pickups
from .recurrence import MAX_WINDOW_DAYS
from .storage import CalendarStore
from .window_store import load_window


@dataclass(frozen=True)
class Schedule:
    start: date
    end: date  # exclusive: an empty result is not proof beyond this date
    next_by_waste: dict[str, Occurrence | None]
    conflicts: tuple[Occurrence, ...]
    unmatched: tuple[Occurrence, ...]
    day_wastes: dict[date, tuple[str, ...]]


def build_schedule(store: CalendarStore, today: date, rules: list[Rule], days: int = 730) -> Schedule:
    """Calculate an explicit, bounded snapshot; do not cache or suppress errors."""
    if not isinstance(today, date) or isinstance(today, datetime) or not isinstance(days, int) or isinstance(days, bool) or not 1 <= days <= MAX_WINDOW_DAYS:
        raise CalendarError("Ungültiger Suchzeitraum")
    try:
        end = today + timedelta(days=days)
    except OverflowError as err:
        raise CalendarError("Ungültiger Suchzeitraum") from err
    occurrences = load_window(store, today, end)
    matches = match_pickups(occurrences, rules)
    next_by_waste = {rule.waste_id: None for rule in rules}
    conflicts = []
    conflicted_waste = set()
    unmatched = []
    labels_by_day = {}
    for match in matches:
        if match.conflict:
            conflicts.append(match.pickup)
            conflicted_waste.update(match.waste_ids)
        elif not match.waste_ids:
            unmatched.append(match.pickup)
        else:
            waste_id = match.waste_ids[0]
            labels_by_day.setdefault(match.pickup.day, {}).setdefault(waste_id, match.pickup.title)
            if next_by_waste[waste_id] is None:
                next_by_waste[waste_id] = match.pickup
    for waste_id in conflicted_waste:
        next_by_waste[waste_id] = None
    day_wastes = {day: tuple(sorted(labels.values(), key=str.casefold)) for day, labels in labels_by_day.items()}
    return Schedule(today, end, next_by_waste, tuple(conflicts), tuple(unmatched), day_wastes)
