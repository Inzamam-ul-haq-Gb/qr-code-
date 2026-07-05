from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass
class HistoryEntry:
    data: str
    path: str
    timestamp: str
    format: str
    version: int
    size: tuple[int, int]


class HistoryManager:
    def __init__(self, path: str | None = None) -> None:
        self.path = Path(path or Path(__file__).resolve().parent / "history" / "history.json")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.entries: list[HistoryEntry] = self._load()

    def _load(self) -> list[HistoryEntry]:
        if not self.path.exists():
            return []
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            return [HistoryEntry(**entry) for entry in raw[-100:]]
        except Exception:
            return []

    def save(self) -> None:
        self.path.write_text(json.dumps([asdict(entry) for entry in self.entries[-100:]], indent=2), encoding="utf-8")

    def add(self, entry: HistoryEntry) -> None:
        self.entries.append(entry)
        self.entries = self.entries[-100:]
        self.save()

    def remove(self, index: int) -> None:
        if 0 <= index < len(self.entries):
            del self.entries[index]
            self.save()

    def clear(self) -> None:
        self.entries.clear()
        self.save()

    def list(self) -> list[HistoryEntry]:
        return list(self.entries)
