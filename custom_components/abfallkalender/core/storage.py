"""Experimental local calendar storage; call blocking methods outside the event loop."""

from dataclasses import dataclass
from datetime import tzinfo
import os
from pathlib import Path
import tempfile
from uuid import UUID, uuid4

from .calendar import CalendarError, Pickup, parse_calendar


@dataclass(frozen=True)
class Preview:
    """Validated data retained in memory until the user confirms or discards it."""

    content: bytes
    pickups: tuple[Pickup, ...]


def preview(content: bytes, local_tz: tzinfo) -> Preview:
    pickups = parse_calendar(content, local_tz)
    if not pickups:
        raise CalendarError("Keine auswertbaren Termine")
    return Preview(content, tuple(pickups))


def _identifier(value: str) -> str:
    try:
        result = str(UUID(value))
    except (ValueError, AttributeError) as err:
        raise ValueError("Ungültige Kalender-ID") from err
    if result != value:
        raise ValueError("Ungültige Kalender-ID")
    return result


class CalendarStore:
    """One directory per integration entry; names are generated, never from uploads."""

    def __init__(self, directory: Path, local_tz: tzinfo):
        self.directory = directory
        self.local_tz = local_tz

    def files(self) -> list[str]:
        if not self.directory.exists():
            return []
        result = []
        for path in self.directory.glob("*.ics"):
            try:
                result.append(_identifier(path.stem))
            except ValueError:
                continue
        return sorted(result)

    def read(self, identifier: str) -> Preview:
        path = self.directory / f"{_identifier(identifier)}.ics"
        with path.open("rb") as file:
            from .calendar import MAX_BYTES

            return preview(file.read(MAX_BYTES + 1), self.local_tz)

    def all_pickups(self) -> list[Pickup]:
        """Combine files, coalescing identical UIDs and rejecting inconsistent ones."""
        by_uid: dict[str, Pickup] = {}
        for identifier in self.files():
            for pickup in self.read(identifier).pickups:
                existing = by_uid.get(pickup.uid)
                if existing is not None and existing != pickup:
                    raise CalendarError("Widersprüchliche UID in mehreren Dateien")
                by_uid[pickup.uid] = pickup
        return sorted(by_uid.values(), key=lambda p: (p.day, p.title.casefold(), p.uid))

    def save(self, candidate: Preview, identifier: str | None = None) -> str:
        """Revalidate and atomically add or replace a file after confirmation."""
        checked = preview(candidate.content, self.local_tz)
        if checked != candidate:
            raise ValueError("Vorschau stimmt nicht mit Datei überein")
        if identifier is None:
            identifier = str(uuid4())
        else:
            identifier = _identifier(identifier)
            if not (self.directory / f"{identifier}.ics").is_file():
                raise FileNotFoundError("Kalenderdatei nicht gefunden")
        # Reject conflicts before replacing any existing content.
        existing = {}
        for other in self.files():
            if other != identifier:
                for pickup in self.read(other).pickups:
                    previous = existing.get(pickup.uid)
                    if previous is not None and previous != pickup:
                        raise CalendarError("Widersprüchliche UID in mehreren Dateien")
                    existing[pickup.uid] = pickup
        for pickup in checked.pickups:
            if pickup.uid in existing and existing[pickup.uid] != pickup:
                raise CalendarError("Widersprüchliche UID in mehreren Dateien")
        self.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        temp_name = None
        try:
            with tempfile.NamedTemporaryFile(dir=self.directory, prefix=".upload-", delete=False) as file:
                temp_name = file.name
                file.write(checked.content)
                file.flush()
                os.fsync(file.fileno())
            os.replace(temp_name, self.directory / f"{identifier}.ics")
            temp_name = None
        finally:
            if temp_name is not None:
                Path(temp_name).unlink(missing_ok=True)
        return identifier
