"""Deterministic matching and conflict reporting for collection titles."""

from dataclasses import dataclass
from datetime import date
from typing import Literal
from unicodedata import normalize

from .calendar import Pickup


def normalize_title(value: str) -> str:
    return normalize("NFC", value.strip()).casefold()


@dataclass(frozen=True)
class Rule:
    waste_id: str
    kind: Literal["exact", "contains"]
    value: str

    def __post_init__(self) -> None:
        if not self.waste_id.strip() or self.kind not in ("exact", "contains") or not normalize_title(self.value):
            raise ValueError("Invalid matching rule")


@dataclass(frozen=True)
class Match:
    pickup: Pickup
    waste_ids: tuple[str, ...]

    @property
    def conflict(self) -> bool:
        return len(self.waste_ids) > 1


def match_pickups(pickups: list[Pickup], rules: list[Rule]) -> list[Match]:
    result = []
    for pickup in pickups:
        title = normalize_title(pickup.title)
        exact = {r.waste_id for r in rules if r.kind == "exact" and normalize_title(r.value) == title}
        contains = {r.waste_id for r in rules if r.kind == "contains" and normalize_title(r.value) in title}
        result.append(Match(pickup, tuple(sorted(exact or contains))))
    return result


def next_pickups(matches: list[Match], today: date) -> dict[str, Pickup]:
    result: dict[str, Pickup] = {}
    for match in sorted(matches, key=lambda m: (m.pickup.day, m.pickup.title.casefold(), m.pickup.uid)):
        if match.pickup.day >= today and len(match.waste_ids) == 1:
            result.setdefault(match.waste_ids[0], match.pickup)
    return result
