from __future__ import annotations

import os
import re
import secrets
import string
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

import pyperclip


def ensure_folder(path: str | os.PathLike[str]) -> Path:
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def sanitize_filename(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("._")
    return cleaned or "qr_code"


def generate_filename(prefix: str = "qr", extension: str = "png") -> str:
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    token = secrets.token_hex(2)
    return f"{prefix}_{stamp}_{token}.{extension.lower()}"


def validate_url(value: str) -> bool:
    try:
        parsed = urlparse(value.strip())
        return bool(parsed.scheme in {"http", "https"} and parsed.netloc)
    except Exception:
        return False


def copy_text(value: str) -> None:
    pyperclip.copy(value)


def estimate_scan_quality(version: int, box_size: int, border_size: int) -> str:
    score = (version * 3) + (box_size * 2) + (border_size * 2)
    if score >= 120:
        return "Excellent"
    if score >= 90:
        return "Good"
    return "Standard"


def calculate_best_version(data_length: int) -> int:
    if data_length <= 20:
        return 1
    if data_length <= 40:
        return 2
    if data_length <= 80:
        return 3
    if data_length <= 120:
        return 4
    if data_length <= 200:
        return 5
    if data_length <= 300:
        return 6
    return 8


def format_bytes(size: int) -> str:
    for unit in ["B", "KB", "MB", "GB"]:
        if size < 1024 or unit == "GB":
            return f"{size:.1f} {unit}" if unit != "B" else f"{size} {unit}"
        size /= 1024
    return f"{size:.1f} GB"


def generate_password(length: int = 16) -> str:
    alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
    return "".join(secrets.choice(alphabet) for _ in range(length))
