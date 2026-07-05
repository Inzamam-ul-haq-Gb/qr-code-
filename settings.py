from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass
class AppSettings:
    theme_mode: str = "dark"
    accent_color: str = "#4f8cff"
    remember_last_settings: bool = True
    auto_save: bool = True
    last_data_type: str = "url"
    last_data: str = ""
    last_version: int = 4
    last_error_correction: str = "M"
    last_box_size: int = 10
    last_border_size: int = 4
    last_fg_color: str = "#111111"
    last_bg_color: str = "#ffffff"
    last_transparent_bg: bool = False
    last_style: str = "square"
    last_gradient_mode: str = "none"
    last_gradient_start: str = "#4f8cff"
    last_gradient_end: str = "#ff4d8d"
    last_output_dir: str = ""
    last_export_format: str = "PNG"
    last_logo_path: str = ""


class SettingsManager:
    def __init__(self, path: str | None = None) -> None:
        self.path = Path(path or Path(__file__).resolve().parent / "history" / "settings.json")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.settings = self._load()

    def _load(self) -> AppSettings:
        if not self.path.exists():
            return AppSettings()
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            return AppSettings(**data)
        except Exception:
            return AppSettings()

    def save(self) -> None:
        self.path.write_text(json.dumps(asdict(self.settings), indent=2), encoding="utf-8")

    def update(self, **kwargs: Any) -> None:
        for key, value in kwargs.items():
            if hasattr(self.settings, key):
                setattr(self.settings, key, value)
        if self.settings.remember_last_settings or self.settings.auto_save:
            self.save()

    def get(self) -> AppSettings:
        return self.settings
