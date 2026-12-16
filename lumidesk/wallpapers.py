"""Yüksek çözünürlüklü el boyaması illüstrasyon duvar kâğıtları ve 24 saatlik atmosferik ışık motoru."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageChops, ImageEnhance
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QImage,
    QLinearGradient,
    QPainter,
    QRadialGradient,
)

from .config import get_app_data_dir
from .paths import get_assets_dir

ASSETS_DIR = get_assets_dir() / "wallpapers"

# 8 günün saati ön ayarı
TIME_PRESETS: list[tuple[str, float]] = [
    ("Şafak", 5.2),
    ("Gün Doğumu", 6.8),
    ("Sabah", 9.5),
    ("Öğle", 13.0),
    ("Altın Saat", 17.3),
    ("Gün Batımı", 19.0),
    ("Alacakaranlık", 20.5),
    ("Gece", 23.2),
]

# (key, başlık, açıklama, varsayılan eşleşen efekt, görselin doğal baz saati)
WALLPAPER_THEMES: list[tuple[str, str, str, str, float]] = [
    ("snowy_cabin", "Karlı Kulübe", "Kuzey ışıkları altında sıcak ışıklı ahşap dağ kulübesi", "snow", 20.2),
    ("christmas_village", "Yılbaşı Köyü", "Işıklı çam ağacı ve karlı taş köprülü masalsı kış köyü", "snow", 20.5),
    ("rainy_window", "Yağmurlu Pencere", "Sıcak pencere kenarında kara kedi, çay kupası ve yağmur", "rain", 20.0),
    ("autumn_valley", "Sonbahar Vadisi", "Kızıl akçaağaçlar, nehir ve altın saatin sıcak ışığı", "leaves", 17.3),
    ("sakura_hill", "Sakura Tepesi", "Kiraz çiçeği dalları, Torii kapısı ve gün batımı gölü", "sakura", 18.6),
    ("firefly_lake", "Ateş Böceği Gölü", "Fenerli ahşap iskele ve parlayan ateş böcekleri", "fireflies", 21.0),
]

THEME_BY_KEY = {item[0]: item for item in WALLPAPER_THEMES}

# Hızlı önizleme ve tam ekran çizim için önbellek
_PIL_CACHE: dict[tuple[str, int, int], Image.Image] = {}


@dataclass
class LightingGrade:
    brightness: float         # 0.55 .. 1.18
    saturation: float         # 0.80 .. 1.15
    contrast: float           # 0.92 .. 1.12
    tint_rgb: tuple[int, int, int]
    tint_strength: float      # 0.0 .. 0.45
    sky_grad_top: tuple[int, int, int, int]
    sky_grad_mid: tuple[int, int, int, int]
    sun_alpha: float          # 0.0 .. 1.0
    star_alpha: float         # 0.0 .. 1.0


# 24 saatlik yumuşak atmosferik ışık anahtarları
_LIGHT_KEYS: list[tuple[float, float, float, float, tuple[int, int, int], float, tuple[int, int, int, int], tuple[int, int, int, int], float, float]] = [
    # hour, bright, sat, cont, tint_rgb,        tint_s, sky_top,                sky_mid,                sun,  stars
    (0.0,   0.64,   0.92, 1.08, (22, 42, 92),    0.34,  (8, 16, 42, 110),       (18, 32, 68, 35),       0.0,  0.85),
    (4.8,   0.74,   0.96, 1.04, (68, 56, 108),   0.26,  (24, 24, 66, 85),       (120, 76, 118, 35),     0.05, 0.45),
    (6.8,   1.02,   1.08, 1.02, (255, 178, 118), 0.22,  (255, 172, 108, 65),    (255, 206, 148, 25),    0.65, 0.0),
    (9.5,   1.12,   1.04, 1.00, (190, 224, 255), 0.14,  (125, 195, 255, 52),    (220, 240, 255, 18),    0.75, 0.0),
    (13.0,  1.15,   1.05, 1.02, (210, 232, 255), 0.12,  (135, 202, 255, 44),    (230, 244, 255, 14),    0.65, 0.0),
    (17.3,  1.04,   1.12, 1.03, (255, 184, 102), 0.24,  (255, 178, 92, 62),     (255, 210, 130, 28),    0.80, 0.0),
    (19.0,  0.94,   1.08, 1.04, (238, 122, 106), 0.22,  (164, 68, 112, 68),     (252, 140, 92, 34),     0.35, 0.15),
    (20.5,  0.86,   1.00, 1.04, (48, 68, 128),   0.18,  (18, 28, 68, 72),       (56, 52, 104, 25),      0.0,  0.55),
    (23.0,  0.66,   0.92, 1.08, (22, 42, 92),    0.34,  (8, 16, 42, 110),       (18, 32, 68, 35),       0.0,  0.85),
    (24.0,  0.64,   0.92, 1.08, (22, 42, 92),    0.34,  (8, 16, 42, 110),       (18, 32, 68, 35),       0.0,  0.85),
]


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _lerp_tuple(t1: tuple[int, ...], t2: tuple[int, ...], t: float) -> tuple[int, ...]:
    return tuple(int(_lerp(a, b, t)) for a, b in zip(t1, t2))


def _get_lighting_grade(hour: float, native_hour: float) -> LightingGrade:
    h = hour % 24.0
    g = None
    for i in range(len(_LIGHT_KEYS) - 1):
        k0 = _LIGHT_KEYS[i]
        k1 = _LIGHT_KEYS[i + 1]
        if k0[0] <= h <= k1[0]:
            t = (h - k0[0]) / max(0.0001, k1[0] - k0[0])
            g = LightingGrade(
                brightness=_lerp(k0[1], k1[1], t),
                saturation=_lerp(k0[2], k1[2], t),
                contrast=_lerp(k0[3], k1[3], t),
                tint_rgb=_lerp_tuple(k0[4], k1[4], t),  # type: ignore[arg-type]
                tint_strength=_lerp(k0[5], k1[5], t),
                sky_grad_top=_lerp_tuple(k0[6], k1[6], t),  # type: ignore[arg-type]
                sky_grad_mid=_lerp_tuple(k0[7], k1[7], t),  # type: ignore[arg-type]
                sun_alpha=_lerp(k0[8], k1[8], t),
                star_alpha=_lerp(k0[9], k1[9], t),
            )
            break
    if g is None:
        k = _LIGHT_KEYS[0]
        g = LightingGrade(k[1], k[2], k[3], k[4], k[5], k[6], k[7], k[8], k[9])

    # Görsel kendi doğal saatine çok yakınsa orijinal illüstrasyon renklerini olabildiğince saf tut!
    dist = min(abs(h - native_hour), 24.0 - abs(h - native_hour))
    if dist < 2.2:
        blend = dist / 2.2  # 0.0 -> tamamen orijinal, 1.0 -> tam filtre
        g.brightness = _lerp(1.0, g.brightness, blend)
        g.saturation = _lerp(1.0, g.saturation, blend)
        g.contrast = _lerp(1.0, g.contrast, blend)
        g.tint_strength *= blend
        g.sky_grad_top = (g.sky_grad_top[0], g.sky_grad_top[1], g.sky_grad_top[2], int(g.sky_grad_top[3] * blend))
        g.sky_grad_mid = (g.sky_grad_mid[0], g.sky_grad_mid[1], g.sky_grad_mid[2], int(g.sky_grad_mid[3] * blend))
        g.sun_alpha *= blend
        g.star_alpha *= blend
    return g


def format_hour_label(hour: float) -> str:
    h = int(hour % 24)
    m = int((hour - int(hour)) * 60)
    return f"{h:02d}:{m:02d}"


def _load_base_pil(theme: str, width: int, height: int) -> Image.Image:
    cache_key = (theme, width, height)
    cached = _PIL_CACHE.get(cache_key)
    if cached is not None:
        return cached

    img_path = ASSETS_DIR / f"{theme}.jpg"
    if not img_path.exists():
        img_path = ASSETS_DIR / "snowy_cabin.jpg"

    with Image.open(img_path) as raw:
        rgb = raw.convert("RGB")
        # 16:9 / ekran oranına kırpmadan-bozmadan merkezden kaplayarak (cover) ölçekle
        src_w, src_h = rgb.size
        scale = max(width / src_w, height / src_h)
        new_w = max(width, int(round(src_w * scale)))
        new_h = max(height, int(round(src_h * scale)))
        resized = rgb.resize((new_w, new_h), Image.Resampling.LANCZOS)
        left = (new_w - width) // 2
        top = (new_h - height) // 2
        cropped = resized.crop((left, top, left + width, top + height))

    if len(_PIL_CACHE) > 24:
        _PIL_CACHE.clear()
    _PIL_CACHE[cache_key] = cropped
    return cropped


def _pil_to_qimage(img: Image.Image) -> QImage:
    rgba = img.convert("RGBA")
    data = rgba.tobytes("raw", "RGBA")
    qimg = QImage(data, rgba.width, rgba.height, rgba.width * 4, QImage.Format.Format_RGBA8888)
    return qimg.copy()


def render_wallpaper_image(theme: str, hour: float, width: int = 1920, height: int = 1080) -> QImage:
    """Seçili el boyaması duvar kâğıdını günün saatine göre ışıklandırıp QImage döner."""
    theme_meta = THEME_BY_KEY.get(theme, WALLPAPER_THEMES[0])
    native_hour = theme_meta[4]
    grade = _get_lighting_grade(hour, native_hour)

    base = _load_base_pil(theme_meta[0], width, height)
    img = base

    # 1. Parlaklık, doygunluk ve kontrast ayarı
    if abs(grade.brightness - 1.0) > 0.01:
        img = ImageEnhance.Brightness(img).enhance(grade.brightness)
    if abs(grade.saturation - 1.0) > 0.01:
        img = ImageEnhance.Color(img).enhance(grade.saturation)
    if abs(grade.contrast - 1.0) > 0.01:
        img = ImageEnhance.Contrast(img).enhance(grade.contrast)

    # 2. Sıcak ışıkları koruyan atmosferik renk tonlaması (luma-protected tint)
    if grade.tint_strength > 0.01:
        tint_layer = Image.new("RGB", (width, height), grade.tint_rgb)
        # Gece/akşam koyulaşırken parlak pencere ve fener ışıkları canlı kalsın:
        # Multiply + Screen karışımı yerine yumuşak blend + parlaklık maskesi
        if grade.brightness < 0.92:
            # Sıcak parlak alanları (pencereler/fenerler) maskele ki gece parlamaya devam etsin
            luma = base.convert("L")
            # Parlak piksel maskesi: karanlık yerlere tam ton, parlak ışıklara çok az ton
            mask = luma.point(lambda v: int(grade.tint_strength * 255 * (1.0 - max(0.0, (v - 155) / 100.0) * 0.88)))
            blended_dark = ImageChops.multiply(img, tint_layer)
            img = Image.composite(blended_dark, img, mask)
        else:
            img = Image.blend(img, tint_layer, grade.tint_strength * 0.65)

    qimg = _pil_to_qimage(img)

    # 3. Üst gökyüzü atmosferik ışık, güneş halesi ve gece yıldız parıltıları (QPainter)
    painter = QPainter(qimg)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    w, h = float(width), float(height)

    if grade.sky_grad_top[3] > 2 or grade.sky_grad_mid[3] > 2:
        sg = QLinearGradient(0, 0, 0, h * 0.62)
        sg.setColorAt(0.0, QColor(*grade.sky_grad_top))
        sg.setColorAt(0.55, QColor(*grade.sky_grad_mid))
        sg.setColorAt(1.0, QColor(0, 0, 0, 0))
        painter.fillRect(QRectF(0, 0, w, h * 0.62), sg)

    # Gündüz / altın saatte yumuşak güneş ışığı süzmesi
    if grade.sun_alpha > 0.05 and theme != "rainy_window":
        hr = hour % 24.0
        t = max(0.0, min(1.0, (hr - 5.5) / 13.8))
        sx = w * (0.16 + 0.68 * t)
        sy = h * (0.36 - math.sin(t * math.pi) * 0.24)
        rad = w * 0.34
        sun_g = QRadialGradient(sx, sy, rad)
        sun_g.setColorAt(0.0, QColor(255, 240, 195, int(92 * grade.sun_alpha)))
        sun_g.setColorAt(0.45, QColor(255, 206, 132, int(36 * grade.sun_alpha)))
        sun_g.setColorAt(1.0, QColor(255, 200, 120, 0))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(sun_g)
        painter.drawEllipse(QPointF(sx, sy), rad, rad * 0.72)

    # Gece saatlerinde üst gökyüzünde zarif parlayan yıldızlar
    if grade.star_alpha > 0.08 and theme != "rainy_window":
        rng = random.Random(777)
        painter.setPen(Qt.PenStyle.NoPen)
        for _ in range(70):
            px = rng.uniform(0, w)
            py = rng.uniform(0, h * 0.36)
            pr = rng.uniform(0.8, 2.0) * (w / 1920.0 + 0.3)
            al = int(rng.uniform(80, 225) * grade.star_alpha * (1.0 - py / (h * 0.4)))
            if al > 10:
                painter.setBrush(QColor(242, 248, 255, al))
                painter.drawEllipse(QPointF(px, py), pr, pr)

    painter.end()
    return qimg


def generate_and_save_wallpaper(theme: str, hour: float, width: int = 1920, height: int = 1080) -> Path:
    """Duvar kâğıdını üretir ve %APPDATA%\\LumiDesk\\current_wallpaper.png olarak kaydeder."""
    img = render_wallpaper_image(theme, hour, width=width, height=height)
    out_path = get_app_data_dir() / "current_wallpaper.png"
    img.save(str(out_path), "PNG")
    return out_path
