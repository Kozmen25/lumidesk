"""Kalıcı ayar yönetimi (%APPDATA%\\LumiDesk\\config.json)."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path


def get_app_data_dir() -> Path:
    base = os.environ.get("APPDATA") or str(Path.home())
    app_dir = Path(base) / "LumiDesk"
    app_dir.mkdir(parents=True, exist_ok=True)
    return app_dir


def get_config_path() -> Path:
    return get_app_data_dir() / "config.json"


@dataclass
class AppConfig:
    # Arayüz dili: tr, en, de, es, fr
    language: str = "tr"

    # Lisans & İlk Kurulum (Onboarding) durumu
    onboarding_completed: bool = False
    license_key: str = ""
    license_plan: str = ""  # "1pc" veya "5pc"
    shopier_url_1pc: str = "https://www.shopier.com/54304576"
    shopier_url_5pc: str = "https://www.shopier.com/54304646"
    license_api_url: str = ""

    # Aktif efekt: snow, rain, leaves, sakura, stars, fireflies, none
    effect: str = "snow"
    secondary_effect: str = "none"
    paused: bool = False

    # Fizik & yoğunluk ayarları
    intensity: int = 70        # 10 - 100
    speed: int = 55            # 20 - 100
    wind: int = 18             # -100 - 100

    # Etkileşim ayarları
    window_interaction: bool = True
    maximized_tab_ledge: bool = True   # Büyütülmüş pencerelerde sekme şeridinde kar birikimi
    mouse_interaction: bool = True     # Fare ile kar süpürme, yaprak savurma, ateş böceği
    snow_accumulation: bool = True

    # Yılbaşı / şirin masaüstü karakterleri
    show_snowplow: bool = True
    show_snowmen: bool = True
    show_yeti: bool = False
    show_train: bool = False
    show_christmas_tree: bool = False

    # Performans & sistem
    pause_on_fullscreen: bool = True
    battery_saver: bool = True
    autostart: bool = False

    # Dinamik duvar kâğıdı ayarları
    wallpaper_theme: str = "snowy_cabin"
    wallpaper_auto_sync: bool = False
    wallpaper_time_hour: float = 20.2

    def save(self) -> None:
        path = get_config_path()
        try:
            with path.open("w", encoding="utf-8") as f:
                json.dump(asdict(self), f, indent=2, ensure_ascii=False)
        except OSError:
            pass

    @classmethod
    def load(cls) -> "AppConfig":
        path = get_config_path()
        if not path.exists():
            cfg = cls()
            cfg.save()
            return cfg
        try:
            with path.open("r", encoding="utf-8") as f:
                data = json.load(f)
            valid_keys = {k for k in cls.__dataclass_fields__}
            filtered = {k: v for k, v in data.items() if k in valid_keys}
            return cls(**filtered)
        except (OSError, json.JSONDecodeError, TypeError):
            return cls()
