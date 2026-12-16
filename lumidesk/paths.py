"""Kaynak dosyaları (ikon ve duvar kâğıtları) için hem geliştirme hem PyInstaller .exe uyumlu yol çözücü."""

from __future__ import annotations

import sys
from pathlib import Path


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def get_assets_dir() -> Path:
    if is_frozen() and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS) / "lumidesk" / "assets"  # type: ignore[attr-defined]
    return Path(__file__).resolve().parent / "assets"
