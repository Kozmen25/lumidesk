"""Etkileşimli 6 hava durumu efekti, pencere/görev çubuğu kar birikmesi ve yılbaşı ekstraları."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)

from .config import AppConfig
from .win32_bridge import WindowRect


# ---------------------------------------------------------------------------
# Yardımcı veri yapıları
# ---------------------------------------------------------------------------

@dataclass
class SnowSurface:
    """Bir pencerenin veya görev çubuğunun üst kenarındaki kar birikintisi."""
    key: int  # hwnd veya -1 (görev çubuğu)
    left: float
    top: float
    right: float
    bin_size: float = 10.0
    heights: list[float] = field(default_factory=list)
    max_height: float = 16.0
    last_left: float = 0.0
    last_top: float = 0.0
    bounce: float = 0.0  # Kardan adam zıplama efekti için

    def ensure_bins(self) -> None:
        width = max(20.0, self.right - self.left)
        count = max(4, int(math.ceil(width / self.bin_size)))
        if len(self.heights) != count:
            if not self.heights:
                self.heights = [0.0] * count
            else:
                # Mevcut kar profilini yeni genişliğe yumuşakça ölçekle
                old = self.heights
                old_n = len(old)
                self.heights = [
                    old[min(old_n - 1, int(i * old_n / count))] for i in range(count)
                ]

    def add_snow(self, x: float, amount: float) -> None:
        self.ensure_bins()
        idx = int((x - self.left) / self.bin_size)
        n = len(self.heights)
        if 0 <= idx < n:
            self.heights[idx] = min(self.max_height, self.heights[idx] + amount)
            # Doğal yığın yumuşatması (komşulara yayılma)
            if idx > 0:
                self.heights[idx - 1] = min(
                    self.max_height, self.heights[idx - 1] + amount * 0.45
                )
            if idx + 1 < n:
                self.heights[idx + 1] = min(
                    self.max_height, self.heights[idx + 1] + amount * 0.45
                )

    def clear_range(self, x1: float, x2: float) -> float:
        """Kar küreme aracı geçerken karı tamamen temizler ve toplanan kar miktarını döner."""
        self.ensure_bins()
        removed = 0.0
        n = len(self.heights)
        i1 = max(0, int((x1 - self.left) / self.bin_size))
        i2 = min(n - 1, int((x2 - self.left) / self.bin_size))
        for i in range(i1, i2 + 1):
            if self.heights[i] > 0.05:
                removed += self.heights[i]
                self.heights[i] = 0.0
        return removed

    def melt(self, rate: float) -> None:
        for i in range(len(self.heights)):
            if self.heights[i] > 0.0:
                self.heights[i] = max(0.0, self.heights[i] - rate)

    def relax(self) -> None:
        """Yığın tepelerini hafifçe pürüzsüzleştirir."""
        n = len(self.heights)
        if n < 3:
            return
        for i in range(1, n - 1):
            avg = (self.heights[i - 1] + self.heights[i] * 2.0 + self.heights[i + 1]) * 0.25
            self.heights[i] = self.heights[i] * 0.85 + avg * 0.15


@dataclass
class Particle:
    kind: str  # snow, rain, leaves, sakura, stars, fireflies
    x: float
    y: float
    vx: float
    vy: float
    size: float
    depth: float       # 0.3 .. 1.0
    angle: float = 0.0
    v_angle: float = 0.0
    phase: float = 0.0
    phase_speed: float = 2.0
    color: QColor = field(default_factory=lambda: QColor(255, 255, 255))
    alpha: float = 220.0
    life: float = 1.0
    max_life: float = 1.0
    crystal: bool = False


@dataclass
class MicroEffect:
    """Su sıçraması, yıldız kıvılcımı veya dökülen kar parçacığı."""
    kind: str  # splash, spark, snow_chunk
    x: float
    y: float
    vx: float
    vy: float
    size: float
    life: float
    max_life: float
    color: QColor


@dataclass
class SettledItem:
    """Pencere veya görev çubuğunda geçici olarak konan yaprak / sakura."""
    kind: str  # leaves, sakura
    surface_key: int
    rel_x: float  # yüzeyin solundan uzaklık
    size: float
    angle: float
    color: QColor
    life: float
    max_life: float


@dataclass
class SnowplowState:
    x: float = 120.0
    direction: int = 1  # 1 sağa, -1 sola
    speed: float = 54.0
    wheel_angle: float = 0.0
    beacon_phase: float = 0.0
    pushed_snow: float = 0.0  # Bıçağın önünde biriken gerçek kar yığını!


@dataclass
class YetiState:
    x: float = 420.0
    direction: int = -1
    speed: float = 36.0
    step_phase: float = 0.0


@dataclass
class TrainState:
    x: float = -160.0
    direction: int = 1
    speed: float = 48.0
    smoke_timer: float = 0.0


@dataclass
class SnowballObj:
    """Pencere veya görev çubuğunda sürüklenip üst üste koyulabilen kartopu."""
    uid: int
    x: float
    y: float
    radius: float = 13.0
    vx: float = 0.0
    vy: float = 0.0
    surface_key: int | None = None
    rel_x: float = 0.0
    dragging: bool = False
    age: float = 3.0


@dataclass
class SnowmanObj:
    """Giydirilebilen, taşınabilen ve pencere kapanınca yerçekimiyle düşen etkileşimli kardan adam."""
    uid: int
    x: float
    y: float
    vx: float = 0.0
    vy: float = 0.0
    surface_key: int | None = None
    rel_x: float = 0.0
    hat: str = "santa"
    scarf_hex: str = "#D63031"
    candy_cane: bool = False
    sunglasses: bool = False
    bowtie: bool = False
    bounce: float = 0.0
    dragging: bool = False


LEAF_COLORS = [
    QColor(232, 93, 4),
    QColor(244, 140, 6),
    QColor(220, 47, 2),
    QColor(250, 163, 7),
    QColor(186, 45, 11),
    QColor(217, 119, 6),
]

SAKURA_COLORS = [
    QColor(255, 183, 197),
    QColor(255, 209, 220),
    QColor(255, 232, 240),
    QColor(244, 143, 177),
]

STAR_COLORS = [
    QColor(255, 242, 178),
    QColor(178, 235, 255),
    QColor(255, 215, 245),
    QColor(255, 255, 255),
]

FIREFLY_COLORS = [
    QColor(218, 255, 96),
    QColor(255, 238, 117),
    QColor(174, 255, 128),
]

SCARF_COLORS = [
    QColor(214, 48, 49),
    QColor(39, 174, 96),
    QColor(41, 128, 185),
]


# ---------------------------------------------------------------------------
# Ana Efekt & Fizik Motoru
# ---------------------------------------------------------------------------

class WeatherEngine:
    def __init__(self, width: float, height: float, work_bottom: float) -> None:
        self.width = max(320.0, width)
        self.height = max(240.0, height)
        self.work_bottom = work_bottom

        self.particles: list[Particle] = []
        self.micros: list[MicroEffect] = []
        self.settled: list[SettledItem] = []

        self.surfaces: dict[int, SnowSurface] = {}
        self.windows: list[WindowRect] = []
        self.snowplow = SnowplowState(x=width * 0.25)
        self.tab_plow = SnowplowState(x=120.0, direction=1, speed=62.0)
        self.yeti = YetiState(x=width * 0.68)
        self.train = TrainState(x=-140.0)

        # Etkileşimli kartopları ve giydirilebilen kardan adamlar
        self._uid_seq = 1
        self.snowballs: list[SnowballObj] = [
            SnowballObj(uid=self._next_uid(), x=width * 0.34, y=work_bottom, radius=15.0, surface_key=-1, rel_x=width * 0.34),
            SnowballObj(uid=self._next_uid(), x=width * 0.40, y=work_bottom, radius=12.0, surface_key=-1, rel_x=width * 0.40),
        ]
        self.snowmen: list[SnowmanObj] = [
            SnowmanObj(
                uid=self._next_uid(),
                x=115.0,
                y=work_bottom,
                surface_key=-1,
                rel_x=115.0,
                hat="santa",
                scarf_hex="#D63031",
                candy_cane=True,
            )
        ]

        self.prev_cursor_x = -9999.0
        self.prev_cursor_y = -9999.0
        self.cursor_x = -9999.0
        self.cursor_y = -9999.0
        self.cursor_vx = 0.0
        self.cursor_vy = 0.0
        self.cursor_idle_time = 0.0
        self.left_mouse_down = False

        self.time_elapsed = 0.0
        self.lightning_alpha = 0.0
        self.next_lightning = random.uniform(7.0, 16.0)
        self._relax_accum = 0.0
        self._sweep_snow_accum = 0.0

        # Görev çubuğu kar yüzeyi (-1) — başlangıçta küreme aracının hemen küreyebileceği taze kar örtüsü!
        tb = SnowSurface(
            key=-1,
            left=0.0,
            top=work_bottom,
            right=width,
            bin_size=12.0,
            max_height=24.0,
        )
        tb.ensure_bins()
        tb.heights = [random.uniform(7.0, 12.5) for _ in range(len(tb.heights))]
        self.surfaces[-1] = tb

    def _next_uid(self) -> int:
        val = self._uid_seq
        self._uid_seq += 1
        return val

    def spawn_snowball_pair(self) -> None:
        """Açık bir pencerenin veya görev çubuğunun üstüne 2 yeni sürüklenebilir kartopu ekler."""
        target_surf = None
        for w in self.windows:
            if not w.is_maximized and w.width >= 260 and w.top >= 60:
                target_surf = self.surfaces.get(w.hwnd)
                break
        if target_surf is None:
            target_surf = self.surfaces.get(-1)
        if target_surf is None:
            return
        cx = (target_surf.left + target_surf.right) * 0.5 + random.uniform(-60, 60)
        cx = max(target_surf.left + 40, min(target_surf.right - 80, cx))
        self.snowballs.append(
            SnowballObj(
                uid=self._next_uid(),
                x=cx,
                y=target_surf.top,
                radius=15.5,
                surface_key=target_surf.key,
                rel_x=cx - target_surf.left,
            )
        )
        self.snowballs.append(
            SnowballObj(
                uid=self._next_uid(),
                x=cx + 46,
                y=target_surf.top,
                radius=12.5,
                surface_key=target_surf.key,
                rel_x=(cx + 46) - target_surf.left,
            )
        )
        if len(self.snowballs) > 8:
            self.snowballs = self.snowballs[-8:]

    def remove_snowman(self, uid: int) -> None:
        self.snowmen = [s for s in self.snowmen if s.uid != uid]

    def hit_test_interactive(self, x: float, y: float, cfg: AppConfig) -> tuple[str, int] | None:
        """İmleç bir kardan adamın veya kartopunun üzerindeyse ('snowman'|'snowball', uid) döner."""
        if cfg.show_snowmen:
            for sm in reversed(self.snowmen):
                if abs(x - sm.x) <= 22.0 and (sm.y - 58.0) <= y <= (sm.y + 6.0):
                    return ("snowman", sm.uid)
        if cfg.show_snowmen or cfg.effect == "snow":
            for sb in reversed(self.snowballs):
                if math.hypot(x - sb.x, y - (sb.y - sb.radius)) <= sb.radius + 7.0:
                    return ("snowball", sb.uid)
        return None

    def get_snowman(self, uid: int) -> SnowmanObj | None:
        return next((s for s in self.snowmen if s.uid == uid), None)

    def get_snowball(self, uid: int) -> SnowballObj | None:
        return next((s for s in self.snowballs if s.uid == uid), None)

    def drop_interactive(self, kind: str, uid: int) -> SnowmanObj | None:
        """Sürüklenen kartopu başka bir kartopunun üstüne bırakılırsa 3 katlı Kardan Adam oluşturur!"""
        if kind == "snowball":
            sb = self.get_snowball(uid)
            if sb is None:
                return None
            sb.dragging = False
            for other in list(self.snowballs):
                if other.uid != sb.uid and math.hypot(sb.x - other.x, sb.y - other.y) < 38.0:
                    nx, ny = other.x, other.y
                    skey, rx = other.surface_key, other.rel_x
                    self.snowballs = [b for b in self.snowballs if b.uid not in (sb.uid, other.uid)]
                    sm = SnowmanObj(
                        uid=self._next_uid(),
                        x=nx,
                        y=ny,
                        surface_key=skey,
                        rel_x=rx,
                        hat="santa",
                        scarf_hex=random.choice(["#D63031", "#27AE60", "#2980B9", "#F39C12"]),
                        bounce=1.0,
                    )
                    self.snowmen.append(sm)
                    for _ in range(18):
                        self.micros.append(
                            MicroEffect(
                                kind="spark",
                                x=nx,
                                y=ny - 22,
                                vx=random.uniform(-140, 140),
                                vy=random.uniform(-180, -30),
                                size=random.uniform(2.2, 4.4),
                                life=0.75,
                                max_life=0.75,
                                color=random.choice([QColor(255, 255, 255), QColor(255, 224, 102), QColor(125, 211, 252)]),
                            )
                        )
                    return sm
            sb.surface_key = None
            sb.vy = 20.0
            return None

        if kind == "snowman":
            sm = self.get_snowman(uid)
            if sm is not None:
                sm.dragging = False
                sm.surface_key = None
                sm.vy = 20.0
        return None

    def trigger_blizzard(self, cfg: AppConfig) -> None:
        """Ekrana anlık coşkulu bir kar fırtınası dalgası gönderir."""
        for _ in range(70):
            p = self._spawn_particle("snow", cfg, random_y=False)
            p.y = random.uniform(-20, self.height * 0.35)
            p.vx += random.uniform(80, 180) * (1 if cfg.wind >= 0 else -1)
            p.vy *= 1.35
            self.particles.append(p)

    def resize(self, width: float, height: float, work_bottom: float) -> None:
        self.width = max(320.0, width)
        self.height = max(240.0, height)
        self.work_bottom = work_bottom
        tb = self.surfaces.get(-1)
        if tb:
            tb.right = self.width
            tb.top = work_bottom
            tb.ensure_bins()

    def clear_all_accumulation(self) -> None:
        for s in self.surfaces.values():
            s.heights = [0.0] * len(s.heights)
        self.settled.clear()

    def update_windows(self, windows: list[WindowRect], cfg: AppConfig) -> None:
        """Açık pencerelerin ve büyütülmüş sekme şeritlerinin konumunu günceller."""
        self.windows = windows
        active_keys = {-1}
        has_max_ledge = False

        for w in windows:
            if w.is_maximized:
                if not cfg.maximized_tab_ledge or has_max_ledge:
                    continue
                has_max_ledge = True
                # Büyütülmüş tarayıcı/uygulama sekme şeridi kenarı (sağ üst — □ × düğmelerini kapatmaz)
                ledge_left = w.left + 8.0
                ledge_right = max(ledge_left + 120.0, w.right - 148.0)
                ledge_top = 38.0
                eff_max_h = 11.5
            else:
                ledge_left = w.left
                ledge_right = w.right
                ledge_top = w.top
                eff_max_h = 20.0

            active_keys.add(w.hwnd)
            if w.hwnd not in self.surfaces:
                s = SnowSurface(
                    key=w.hwnd,
                    left=ledge_left,
                    top=ledge_top,
                    right=ledge_right,
                    bin_size=10.0,
                    max_height=eff_max_h,
                    last_left=ledge_left,
                    last_top=ledge_top,
                )
                s.ensure_bins()
                # Kar aktifken yeni açılan pencere/sekme üzerinde hafif taze kar tabakası başlat
                if cfg.effect == "snow" and cfg.snow_accumulation:
                    s.heights = [random.uniform(1.8, 4.2) for _ in range(len(s.heights))]
                self.surfaces[w.hwnd] = s
            else:
                s = self.surfaces[w.hwnd]
                dx = ledge_left - s.last_left
                dy = ledge_top - s.last_top
                move_mag = math.hypot(dx, dy)

                if move_mag > 2.5:
                    s.bounce = min(1.0, s.bounce + min(0.85, move_mag / 40.0))
                    shed_ratio = min(0.85, move_mag / 55.0)
                    self._shed_snow_from_surface(s, dx, dy, shed_ratio)
                    self._scatter_settled_from_surface(w.hwnd, dx, dy)

                s.left = ledge_left
                s.top = ledge_top
                s.right = ledge_right
                s.max_height = eff_max_h
                s.last_left = ledge_left
                s.last_top = ledge_top
                s.ensure_bins()

        # Kapanan pencerelerin karlarını serbest bırak ve üstündeki kardan adam/kartoplarını DÜŞÜR!
        stale_keys = [k for k in self.surfaces if k not in active_keys]
        for k in stale_keys:
            s = self.surfaces.pop(k)
            self._shed_snow_from_surface(s, 0.0, 0.0, 1.0)
            self._scatter_settled_from_surface(k, 0.0, 0.0)
            for sm in self.snowmen:
                if sm.surface_key == k:
                    sm.surface_key = None
                    sm.vy = 15.0
            for sb in self.snowballs:
                if sb.surface_key == k:
                    sb.surface_key = None
                    sb.vy = 15.0

    def _shed_snow_from_surface(
        self, s: SnowSurface, dx: float, dy: float, ratio: float
    ) -> None:
        if not s.heights:
            return
        for i, h in enumerate(s.heights):
            if h > 1.2 and random.random() < ratio * 0.75:
                px = s.left + (i + 0.5) * s.bin_size
                py = s.top - h * 0.5
                s.heights[i] = max(0.0, h * (1.0 - ratio))
                if len(self.micros) < 260:
                    self.micros.append(
                        MicroEffect(
                            kind="snow_chunk",
                            x=px,
                            y=py,
                            vx=dx * 2.2 + random.uniform(-45, 45),
                            vy=min(20.0, dy * 1.5) + random.uniform(-30, 40),
                            size=min(5.5, 2.0 + h * 0.22),
                            life=random.uniform(0.9, 1.8),
                            max_life=1.8,
                            color=QColor(245, 250, 255),
                        )
                    )

    def _scatter_settled_from_surface(self, surface_key: int, dx: float, dy: float) -> None:
        kept: list[SettledItem] = []
        s = self.surfaces.get(surface_key)
        for item in self.settled:
            if item.surface_key == surface_key:
                if s is not None and len(self.particles) < 350:
                    self.particles.append(
                        Particle(
                            kind=item.kind,
                            x=s.left + item.rel_x,
                            y=s.top - 4.0,
                            vx=dx * 3.0 + random.uniform(-60, 60),
                            vy=random.uniform(-90, -20),
                            size=item.size,
                            depth=0.85,
                            angle=item.angle,
                            v_angle=random.uniform(-4.5, 4.5),
                            phase=random.uniform(0, 6.28),
                            color=item.color,
                            alpha=235.0,
                        )
                    )
            else:
                kept.append(item)
        self.settled = kept

    def update_cursor(self, cx: float, cy: float, dt: float, left_down: bool = False) -> None:
        if dt <= 0:
            return
        self.left_mouse_down = left_down
        if not left_down:
            self._sweep_snow_accum = 0.0
        if self.cursor_x > -5000:
            self.prev_cursor_x = self.cursor_x
            self.prev_cursor_y = self.cursor_y
            vx = (cx - self.cursor_x) / dt
            vy = (cy - self.cursor_y) / dt
            self.cursor_vx = self.cursor_vx * 0.65 + vx * 0.35
            self.cursor_vy = self.cursor_vy * 0.65 + vy * 0.35
            if math.hypot(cx - self.cursor_x, cy - self.cursor_y) < 2.5:
                self.cursor_idle_time += dt
            else:
                self.cursor_idle_time = 0.0
        else:
            self.prev_cursor_x = cx
            self.prev_cursor_y = cy
        self.cursor_x = cx
        self.cursor_y = cy

    def _brush_snow_with_cursor(self, surfaces: list[SnowSurface]) -> None:
        """Yalnızca sol fare tuşuna basılı tutup karların üzerinden geçerken karı süpürür ve kartopu yapar!"""
        if not self.left_mouse_down or self.cursor_x < -5000:
            return
        move_dist = math.hypot(self.cursor_x - self.prev_cursor_x, self.cursor_y - self.prev_cursor_y)
        if move_dist < 1.5:
            return

        x_min = min(self.prev_cursor_x, self.cursor_x) - 26.0
        x_max = max(self.prev_cursor_x, self.cursor_x) + 26.0
        y_min = min(self.prev_cursor_y, self.cursor_y)
        y_max = max(self.prev_cursor_y, self.cursor_y)

        for s in surfaces:
            if not s.heights:
                continue
            if y_max < s.top - s.max_height - 24.0 or y_min > s.top + 20.0:
                continue
            if x_max < s.left or x_min > s.right:
                continue

            i1 = max(0, int((x_min - s.left) / s.bin_size))
            i2 = min(len(s.heights) - 1, int((x_max - s.left) / s.bin_size))
            total_removed = 0.0
            last_x = self.cursor_x
            for idx in range(i1, i2 + 1):
                h = s.heights[idx]
                if h > 0.3:
                    bin_cx = s.left + (idx + 0.5) * s.bin_size
                    sweep_strength = min(1.0, 0.55 + move_dist / 18.0)
                    removed = h * sweep_strength
                    s.heights[idx] = max(0.0, h - removed)
                    total_removed += removed
                    last_x = bin_cx

                    if removed > 0.45 and len(self.micros) < 340 and random.random() < 0.72:
                        vx_dir = max(-260.0, min(260.0, self.cursor_vx * 0.32))
                        vy_dir = max(-180.0, min(90.0, self.cursor_vy * 0.2 - 55.0))
                        self.micros.append(
                            MicroEffect(
                                kind="snow_chunk",
                                x=bin_cx,
                                y=s.top - h * 0.5,
                                vx=vx_dir + random.uniform(-45, 45),
                                vy=vy_dir + random.uniform(-35, 25),
                                size=min(5.2, 2.0 + removed * 0.35),
                                life=random.uniform(0.55, 1.35),
                                max_life=1.35,
                                color=QColor(248, 253, 255),
                            )
                        )

            # Süpürülen karlardan gerçek sürüklenebilir kartopu yuvarla!
            if total_removed > 0.4:
                clamped_x = max(s.left + 22.0, min(s.right - 22.0, last_x))
                grown = False
                for sb in self.snowballs:
                    if sb.surface_key == s.key and not sb.dragging and abs(sb.x - clamped_x) < 46.0:
                        if sb.radius < 17.5:
                            sb.radius = min(17.5, sb.radius + total_removed * 0.14)
                            grown = True
                            break
                if not grown:
                    self._sweep_snow_accum += total_removed
                    if self._sweep_snow_accum >= 10.5:
                        self._sweep_snow_accum = 0.0
                        self.snowballs.append(
                            SnowballObj(
                                uid=self._next_uid(),
                                x=clamped_x,
                                y=s.top,
                                radius=random.uniform(12.0, 14.8),
                                surface_key=s.key,
                                rel_x=clamped_x - s.left,
                                age=0.0,
                            )
                        )
                        if len(self.snowballs) > 12:
                            self.snowballs = self.snowballs[-12:]
                        for _ in range(6):
                            self.micros.append(
                                MicroEffect(
                                    kind="snow_chunk",
                                    x=clamped_x,
                                    y=s.top - 10.0,
                                    vx=random.uniform(-65, 65),
                                    vy=random.uniform(-90, -25),
                                    size=random.uniform(2.2, 4.0),
                                    life=0.6,
                                    max_life=0.6,
                                    color=QColor(255, 255, 255),
                                )
                            )

    def _active_kinds(self, cfg: AppConfig) -> list[str]:
        kinds: list[str] = []
        if cfg.effect and cfg.effect != "none":
            kinds.append(cfg.effect)
        if cfg.secondary_effect and cfg.secondary_effect != "none" and cfg.secondary_effect != cfg.effect:
            kinds.append(cfg.secondary_effect)
        return kinds

    def _target_count(self, kind: str, cfg: AppConfig, power_factor: float) -> int:
        base_map = {
            "snow": 150,
            "rain": 175,
            "leaves": 48,
            "sakura": 75,
            "stars": 14,
            "fireflies": 46,
        }
        base = base_map.get(kind, 60)
        return max(4, int(base * (cfg.intensity / 65.0) * power_factor))

    def _spawn_particle(self, kind: str, cfg: AppConfig, random_y: bool = False) -> Particle:
        wind_px = cfg.wind * 1.4
        speed_mult = cfg.speed / 55.0
        depth = random.uniform(0.35, 1.0)

        if kind == "snow":
            x = random.uniform(-80, self.width + 80)
            y = random.uniform(0, self.height) if random_y else random.uniform(-40, -5)
            size = 2.0 + depth * 4.5
            return Particle(
                kind="snow",
                x=x,
                y=y,
                vx=wind_px * (0.4 + 0.5 * depth) + random.uniform(-12, 12),
                vy=(32.0 + depth * 58.0) * speed_mult,
                size=size,
                depth=depth,
                angle=random.uniform(0, 6.28),
                v_angle=random.uniform(-1.2, 1.2),
                phase=random.uniform(0, 6.28),
                phase_speed=random.uniform(1.1, 2.5),
                color=QColor(246, 251, 255),
                alpha=110.0 + depth * 135.0,
                crystal=(depth > 0.78 and random.random() < 0.45),
            )

        if kind == "rain":
            x = random.uniform(-140, self.width + 140)
            y = random.uniform(0, self.height) if random_y else random.uniform(-90, -10)
            vy = (460.0 + depth * 420.0) * speed_mult
            vx = wind_px * 1.25 - 40.0
            return Particle(
                kind="rain",
                x=x,
                y=y,
                vx=vx,
                vy=vy,
                size=10.0 + depth * 16.0,
                depth=depth,
                color=QColor(186, 224, 255),
                alpha=60.0 + depth * 120.0,
            )

        if kind == "leaves":
            x = random.uniform(-60, self.width + 60)
            y = random.uniform(0, self.height) if random_y else random.uniform(-50, -10)
            return Particle(
                kind="leaves",
                x=x,
                y=y,
                vx=wind_px * 0.7 + random.uniform(-25, 25),
                vy=(45.0 + depth * 52.0) * speed_mult,
                size=8.0 + depth * 9.0,
                depth=depth,
                angle=random.uniform(0, 6.28),
                v_angle=random.uniform(-2.6, 2.6),
                phase=random.uniform(0, 6.28),
                phase_speed=random.uniform(1.8, 3.2),
                color=random.choice(LEAF_COLORS),
                alpha=190.0 + depth * 60.0,
            )

        if kind == "sakura":
            x = random.uniform(-60, self.width + 60)
            y = random.uniform(0, self.height) if random_y else random.uniform(-40, -5)
            return Particle(
                kind="sakura",
                x=x,
                y=y,
                vx=wind_px * 0.85 + random.uniform(-15, 30),
                vy=(35.0 + depth * 44.0) * speed_mult,
                size=5.5 + depth * 6.5,
                depth=depth,
                angle=random.uniform(0, 6.28),
                v_angle=random.uniform(-2.2, 2.2),
                phase=random.uniform(0, 6.28),
                phase_speed=random.uniform(1.6, 3.4),
                color=random.choice(SAKURA_COLORS),
                alpha=165.0 + depth * 85.0,
            )

        if kind == "stars":
            # Çapraz hızla akan meteorlar
            from_left = random.random() < 0.75
            x = random.uniform(0, self.width * 0.85) if from_left else random.uniform(self.width * 0.2, self.width)
            y = random.uniform(-60, self.height * 0.35) if not random_y else random.uniform(0, self.height * 0.5)
            angle = random.uniform(0.45, 0.92) if from_left else random.uniform(2.2, 2.7)
            spd = (360.0 + depth * 320.0) * speed_mult
            max_life = random.uniform(1.2, 2.6)
            return Particle(
                kind="stars",
                x=x,
                y=y,
                vx=math.cos(angle) * spd,
                vy=abs(math.sin(angle)) * spd,
                size=2.2 + depth * 2.6,
                depth=depth,
                color=random.choice(STAR_COLORS),
                alpha=235.0,
                life=max_life,
                max_life=max_life,
            )

        # fireflies
        x = random.uniform(20, self.width - 20)
        y = random.uniform(40, self.work_bottom - 20)
        return Particle(
            kind="fireflies",
            x=x,
            y=y,
            vx=random.uniform(-22, 22),
            vy=random.uniform(-18, 18),
            size=3.2 + depth * 4.5,
            depth=depth,
            phase=random.uniform(0, 6.28),
            phase_speed=random.uniform(1.4, 3.0),
            color=random.choice(FIREFLY_COLORS),
            alpha=220.0,
        )

    def step(self, dt: float, cfg: AppConfig, on_battery: bool = False) -> None:
        dt = min(dt, 0.05)
        self.time_elapsed += dt
        power_factor = 0.55 if (on_battery and cfg.battery_saver) else 1.0
        active_kinds = self._active_kinds(cfg)

        # Aktif olmayan efekt parçacıklarını yavaşça temizle
        if active_kinds:
            self.particles = [p for p in self.particles if p.kind in active_kinds]
        else:
            self.particles.clear()

        # Her aktif efekt için hedef parçacık sayısını tamamla
        for idx, kind in enumerate(active_kinds):
            sub_factor = power_factor if idx == 0 else power_factor * 0.5
            target = self._target_count(kind, cfg, sub_factor)
            current = sum(1 for p in self.particles if p.kind == kind)
            if current < target:
                spawn_now = min(target - current, 8)
                initial = current == 0
                for _ in range(spawn_now):
                    self.particles.append(self._spawn_particle(kind, cfg, random_y=initial))
            elif current > target + 12:
                # Fazla parçacıkları azalt
                removed = 0
                new_list = []
                for p in self.particles:
                    if p.kind == kind and removed < (current - target):
                        removed += 1
                        continue
                    new_list.append(p)
                self.particles = new_list

        # Şimşek efekti (yalnızca yağmurda, çok hafif)
        if "rain" in active_kinds:
            self.next_lightning -= dt
            if self.next_lightning <= 0:
                self.lightning_alpha = random.uniform(32.0, 56.0)
                self.next_lightning = random.uniform(11.0, 24.0)
            if self.lightning_alpha > 0:
                self.lightning_alpha = max(0.0, self.lightning_alpha - dt * 165.0)
        else:
            self.lightning_alpha = 0.0

        # Kar aktif değilse biriken karı yavaşça erit
        snow_active = "snow" in active_kinds and cfg.snow_accumulation
        if not snow_active:
            for s in self.surfaces.values():
                s.melt(dt * 3.5)
        else:
            # Kar varken çok hafif doğal erime ki kar sonsuza kadar taşmasın
            self._relax_accum += dt
            if self._relax_accum > 0.25:
                self._relax_accum = 0.0
                for s in self.surfaces.values():
                    s.relax()
                    s.melt(0.04)

        # Kardan adam zıplamasını sönümle
        for s in self.surfaces.values():
            if s.bounce > 0.0:
                s.bounce = max(0.0, s.bounce - dt * 2.8)

        # Yüzey listesi (çarpışma için)
        collision_surfaces: list[SnowSurface] = []
        if cfg.window_interaction:
            for w in self.windows:
                surf = self.surfaces.get(w.hwnd)
                if surf:
                    collision_surfaces.append(surf)
        tb_surf = self.surfaces.get(-1)
        if tb_surf:
            collision_surfaces.append(tb_surf)

        # Fare ile biriken karları süpürüp temizleme etkileşimi!
        if cfg.mouse_interaction and cfg.snow_accumulation:
            self._brush_snow_with_cursor(collision_surfaces)

        cursor_speed = math.hypot(self.cursor_vx, self.cursor_vy)
        wind_px = cfg.wind * 1.4
        speed_mult = cfg.speed / 55.0

        # Parçacıkları güncelle
        for i, p in enumerate(self.particles):
            p.phase += p.phase_speed * dt
            p.angle += p.v_angle * dt

            if p.kind == "snow":
                sway = math.sin(p.phase) * (16.0 + 18.0 * p.depth)
                target_vx = wind_px * (0.4 + 0.5 * p.depth) + sway
                p.vx += (target_vx - p.vx) * min(1.0, dt * 3.0)
                p.vy += ((32.0 + p.depth * 58.0) * speed_mult - p.vy) * min(1.0, dt * 2.5)

                # Fareyle hafif kar savurma
                if cfg.mouse_interaction and cursor_speed > 80:
                    dx = p.x - self.cursor_x
                    dy = p.y - self.cursor_y
                    dist = math.hypot(dx, dy)
                    if 1.0 < dist < 95.0:
                        push = (1.0 - dist / 95.0) * min(260.0, cursor_speed * 0.22)
                        p.vx += (self.cursor_vx * 0.14 + (dx / dist) * push) * dt * 6.0
                        p.vy += (self.cursor_vy * 0.08 + (dy / dist) * push * 0.4) * dt * 6.0

                prev_y = p.y
                p.x += p.vx * dt
                p.y += p.vy * dt

                # Yüzeye çarpma & birikme
                landed = False
                if p.depth > 0.45:
                    for s in collision_surfaces:
                        if s.left + 4 <= p.x <= s.right - 4:
                            if prev_y <= s.top + 3 and p.y >= s.top - 2:
                                if cfg.snow_accumulation:
                                    s.add_snow(p.x, 1.05 + p.depth * 1.25)
                                landed = True
                                break
                if landed or p.y > self.height + 15:
                    self.particles[i] = self._spawn_particle("snow", cfg, random_y=False)
                elif p.x < -100:
                    p.x = self.width + 60
                elif p.x > self.width + 100:
                    p.x = -60

            elif p.kind == "rain":
                prev_y = p.y
                p.x += p.vx * dt
                p.y += p.vy * dt
                hit = False
                for s in collision_surfaces:
                    if s.left <= p.x <= s.right:
                        if prev_y <= s.top + 4 and p.y >= s.top:
                            if random.random() < 0.45 and len(self.micros) < 220:
                                for _ in range(2):
                                    self.micros.append(
                                        MicroEffect(
                                            kind="splash",
                                            x=p.x,
                                            y=s.top,
                                            vx=random.uniform(-65, 65),
                                            vy=random.uniform(-110, -45),
                                            size=random.uniform(1.4, 2.4),
                                            life=0.35,
                                            max_life=0.35,
                                            color=QColor(200, 232, 255),
                                        )
                                    )
                            hit = True
                            break
                if hit or p.y > self.height + 30:
                    self.particles[i] = self._spawn_particle("rain", cfg, random_y=False)
                elif p.x < -160:
                    p.x = self.width + 100
                elif p.x > self.width + 160:
                    p.x = -100

            elif p.kind in ("leaves", "sakura"):
                sway_amp = 46.0 if p.kind == "leaves" else 38.0
                target_vx = wind_px * 0.8 + math.sin(p.phase) * sway_amp
                target_vy = (42.0 + p.depth * 48.0) * speed_mult + math.cos(p.phase * 1.3) * 14.0
                p.vx += (target_vx - p.vx) * min(1.0, dt * 2.5)
                p.vy += (target_vy - p.vy) * min(1.0, dt * 2.5)

                # Fareyle yaprak/sakura savurma
                if cfg.mouse_interaction and cursor_speed > 55:
                    dx = p.x - self.cursor_x
                    dy = p.y - self.cursor_y
                    dist = math.hypot(dx, dy)
                    if 1.0 < dist < 130.0:
                        boost = (1.0 - dist / 130.0) * min(420.0, cursor_speed * 0.38)
                        p.vx += (self.cursor_vx * 0.25 + (dx / dist) * boost) * dt * 8.0
                        p.vy += (-boost * 0.55 + self.cursor_vy * 0.15) * dt * 6.0
                        p.v_angle = max(-8.0, min(8.0, p.v_angle + random.uniform(-4, 4)))

                prev_y = p.y
                p.x += p.vx * dt
                p.y += p.vy * dt

                landed = False
                if p.vy > 0 and len(self.settled) < 60:
                    for s in collision_surfaces:
                        if s.left + 8 <= p.x <= s.right - 8:
                            if prev_y <= s.top + 3 and p.y >= s.top - 2:
                                if random.random() < 0.55:
                                    ml = random.uniform(4.5, 9.0)
                                    self.settled.append(
                                        SettledItem(
                                            kind=p.kind,
                                            surface_key=s.key,
                                            rel_x=p.x - s.left,
                                            size=p.size,
                                            angle=random.uniform(-0.35, 0.35),
                                            color=p.color,
                                            life=ml,
                                            max_life=ml,
                                        )
                                    )
                                    landed = True
                                    break
                if landed or p.y > self.height + 30:
                    self.particles[i] = self._spawn_particle(p.kind, cfg, random_y=False)
                elif p.x < -80:
                    p.x = self.width + 40
                elif p.x > self.width + 80:
                    p.x = -40

            elif p.kind == "stars":
                prev_y = p.y
                p.x += p.vx * dt
                p.y += p.vy * dt
                p.life -= dt

                # Pencere üstüne değerse kıvılcım saç!
                for s in collision_surfaces:
                    if s.key != -1 and s.left <= p.x <= s.right:
                        if prev_y <= s.top + 4 and p.y >= s.top - 2:
                            if len(self.micros) < 220:
                                for _ in range(7):
                                    self.micros.append(
                                        MicroEffect(
                                            kind="spark",
                                            x=p.x,
                                            y=s.top,
                                            vx=random.uniform(-120, 120),
                                            vy=random.uniform(-150, -35),
                                            size=random.uniform(1.6, 3.2),
                                            life=random.uniform(0.35, 0.75),
                                            max_life=0.75,
                                            color=p.color,
                                        )
                                    )
                            p.life = 0
                            break

                if p.life <= 0 or p.y > self.height + 50 or p.x < -120 or p.x > self.width + 120:
                    self.particles[i] = self._spawn_particle("stars", cfg, random_y=False)

            elif p.kind == "fireflies":
                # Yumuşak rastgele dolaşma
                p.vx += math.cos(p.phase * 0.7 + i) * 28.0 * dt
                p.vy += math.sin(p.phase * 0.9 + i) * 24.0 * dt

                # Fare dinleniyorsa merakla etrafında toplan!
                if cfg.mouse_interaction and self.cursor_x > 0:
                    dx = self.cursor_x - p.x
                    dy = self.cursor_y - p.y
                    dist = math.hypot(dx, dy)
                    if self.cursor_idle_time > 0.35 and 35.0 < dist < 320.0:
                        # Hafif yörünge çekimi
                        pull = 42.0 * (1.0 - dist / 320.0)
                        p.vx += (dx / dist * pull - dy / dist * pull * 0.45) * dt * 2.2
                        p.vy += (dy / dist * pull + dx / dist * pull * 0.45) * dt * 2.2
                    elif cursor_speed > 280 and dist < 110.0:
                        # Hızlı harekette hafifçe ürküp açılsın
                        p.vx -= (dx / max(1.0, dist)) * 160.0 * dt
                        p.vy -= (dy / max(1.0, dist)) * 160.0 * dt

                # Hız sınırı ve yumuşak sönümleme
                spd = math.hypot(p.vx, p.vy)
                max_spd = (55.0 + p.depth * 35.0) * speed_mult
                if spd > max_spd:
                    p.vx = p.vx / spd * max_spd
                    p.vy = p.vy / spd * max_spd

                p.x += p.vx * dt
                p.y += p.vy * dt

                # Ekran kenarlarından yumuşak dönüş
                if p.x < 15:
                    p.vx += 40.0 * dt
                elif p.x > self.width - 15:
                    p.vx -= 40.0 * dt
                if p.y < 15:
                    p.vy += 40.0 * dt
                elif p.y > self.work_bottom - 15:
                    p.vy -= 40.0 * dt

        # Konmuş yaprak/sakuraları güncelle (fare süpürünce havalanırlar!)
        next_settled: list[SettledItem] = []
        for item in self.settled:
            item.life -= dt
            s = self.surfaces.get(item.surface_key)
            if item.life <= 0 or s is None:
                continue
            wx = s.left + item.rel_x
            wy = s.top - 2.0
            swept = False
            if cfg.mouse_interaction and cursor_speed > 65:
                dist = math.hypot(wx - self.cursor_x, wy - self.cursor_y)
                if dist < 95.0:
                    swept = True
                    self.particles.append(
                        Particle(
                            kind=item.kind,
                            x=wx,
                            y=wy - 3.0,
                            vx=self.cursor_vx * 0.25 + random.uniform(-65, 65),
                            vy=random.uniform(-145, -55),
                            size=item.size,
                            depth=0.9,
                            angle=item.angle,
                            v_angle=random.uniform(-6, 6),
                            phase=random.uniform(0, 6.28),
                            color=item.color,
                            alpha=240.0,
                        )
                    )
            if not swept:
                next_settled.append(item)
        self.settled = next_settled

        # Mikro efektleri (sıçrama, kıvılcım, dökülen kar) güncelle
        next_micros: list[MicroEffect] = []
        for m in self.micros:
            m.life -= dt
            if m.life <= 0:
                continue
            m.vy += 380.0 * dt
            m.x += m.vx * dt
            m.y += m.vy * dt
            if m.y <= self.height + 20:
                next_micros.append(m)
        self.micros = next_micros

        # Görev çubuğu kar küreme aracını güncelle (gerçek kar toplama + önündeki kardan adamı temizleme!)
        if cfg.show_snowplow and ("snow" in active_kinds or (tb_surf and max(tb_surf.heights or [0]) > 0.3)):
            sp = self.snowplow
            sp.x += sp.direction * sp.speed * dt
            sp.wheel_angle += sp.direction * dt * 7.5
            sp.beacon_phase += dt * 7.0
            margin = 55.0
            turned = False
            if sp.x > self.width - margin:
                sp.x = self.width - margin
                sp.direction = -1
                turned = True
            elif sp.x < margin:
                sp.x = margin
                sp.direction = 1
                turned = True

            if turned and sp.pushed_snow > 0.8:
                # Ekran kenarında topladığı kar yığınını kenara savurup boşaltsın
                for _ in range(min(14, int(sp.pushed_snow) + 4)):
                    self.micros.append(
                        MicroEffect(
                            kind="snow_chunk",
                            x=sp.x - sp.direction * 24.0,
                            y=self.work_bottom - random.uniform(4.0, 14.0),
                            vx=-sp.direction * random.uniform(60, 140),
                            vy=random.uniform(-130, -40),
                            size=random.uniform(2.5, 5.0),
                            life=0.75,
                            max_life=0.75,
                            color=QColor(248, 253, 255),
                        )
                    )
                sp.pushed_snow = 0.0

            blade_x = sp.x + sp.direction * 26.0

            # 1. Önündeki kar yığınını tamamen küreyip bıçağın önünde biriktir!
            if tb_surf:
                removed = tb_surf.clear_range(blade_x - 10, blade_x + 12)
                if removed > 0.15:
                    sp.pushed_snow = min(22.0, sp.pushed_snow + removed * 0.28)
                    if len(self.micros) < 320:
                        for _ in range(min(4, max(1, int(removed * 0.5)))):
                            self.micros.append(
                                MicroEffect(
                                    kind="snow_chunk",
                                    x=blade_x + sp.direction * 6.0,
                                    y=self.work_bottom - min(14.0, sp.pushed_snow * 0.7) - 2.0,
                                    vx=sp.direction * random.uniform(45, 115),
                                    vy=random.uniform(-120, -45),
                                    size=random.uniform(2.2, 4.4),
                                    life=0.65,
                                    max_life=0.65,
                                    color=QColor(248, 253, 255),
                                )
                            )
                else:
                    # Kuru yolda bıçağın önündeki yığın çok yavaş dökülür
                    sp.pushed_snow = max(0.0, sp.pushed_snow - dt * 1.4)

            # 2. Kar küreme aracının önüne konan KARDAN ADAMLARI temizleyip sil!
            surviving_snowmen: list[SnowmanObj] = []
            for sm in self.snowmen:
                on_taskbar = (sm.surface_key == -1) or (abs(sm.y - self.work_bottom) < 20.0)
                if (not sm.dragging) and on_taskbar and abs(sm.x - blade_x) < 24.0:
                    sp.pushed_snow = min(24.0, sp.pushed_snow + 8.0)
                    scarf_q = QColor(sm.scarf_hex)
                    for k in range(26):
                        col = scarf_q if k < 6 else QColor(248, 253, 255)
                        self.micros.append(
                            MicroEffect(
                                kind="snow_chunk",
                                x=sm.x + random.uniform(-10, 10),
                                y=sm.y - random.uniform(5, 38),
                                vx=sp.direction * random.uniform(60, 185) + random.uniform(-35, 35),
                                vy=random.uniform(-210, -55),
                                size=random.uniform(2.8, 5.8),
                                life=random.uniform(0.65, 1.3),
                                max_life=1.3,
                                color=col,
                            )
                        )
                else:
                    surviving_snowmen.append(sm)
            self.snowmen = surviving_snowmen

            # 3. Önüne bırakılan (2 sn'den eski) kartoplarını da küreyip temizle!
            surviving_balls: list[SnowballObj] = []
            for sb in self.snowballs:
                on_taskbar = (sb.surface_key == -1) or (abs(sb.y - self.work_bottom) < 18.0)
                if (not sb.dragging) and sb.age > 2.2 and on_taskbar and abs(sb.x - blade_x) < 20.0:
                    sp.pushed_snow = min(24.0, sp.pushed_snow + 4.5)
                    for _ in range(12):
                        self.micros.append(
                            MicroEffect(
                                kind="snow_chunk",
                                x=sb.x + random.uniform(-6, 6),
                                y=sb.y - random.uniform(4, 16),
                                vx=sp.direction * random.uniform(55, 145),
                                vy=random.uniform(-145, -45),
                                size=random.uniform(2.4, 4.6),
                                life=0.8,
                                max_life=0.8,
                                color=QColor(248, 253, 255),
                            )
                        )
                else:
                    surviving_balls.append(sb)
            self.snowballs = surviving_balls

        # Üst sekme şeridini (Chrome vb. büyütülmüş pencereler) temizleyen mini kar küreme aracı!
        tab_surf = self._get_maximized_tab_surface()
        if cfg.show_snowplow and tab_surf is not None and ("snow" in active_kinds or max(tab_surf.heights or [0]) > 0.3):
            tp = self.tab_plow
            min_x = tab_surf.left + 36.0
            max_x = tab_surf.right - 36.0
            if max_x > min_x + 40.0:
                tp.x += tp.direction * tp.speed * dt
                tp.wheel_angle += tp.direction * dt * 8.5
                tp.beacon_phase += dt * 7.5
                turned_t = False
                if tp.x > max_x:
                    tp.x = max_x
                    tp.direction = -1
                    turned_t = True
                elif tp.x < min_x:
                    tp.x = min_x
                    tp.direction = 1
                    turned_t = True

                if turned_t and tp.pushed_snow > 0.6:
                    for _ in range(min(10, int(tp.pushed_snow) + 3)):
                        self.micros.append(
                            MicroEffect(
                                kind="snow_chunk",
                                x=tp.x - tp.direction * 18.0,
                                y=tab_surf.top - random.uniform(2.0, 9.0),
                                vx=-tp.direction * random.uniform(50, 120),
                                vy=random.uniform(-80, -10),
                                size=random.uniform(2.0, 4.0),
                                life=0.75,
                                max_life=0.75,
                                color=QColor(248, 253, 255),
                            )
                        )
                    tp.pushed_snow = 0.0

                t_blade = tp.x + tp.direction * 20.0
                t_rem = tab_surf.clear_range(t_blade - 9, t_blade + 11)
                if t_rem > 0.12:
                    tp.pushed_snow = min(15.0, tp.pushed_snow + t_rem * 0.34)
                    if len(self.micros) < 340:
                        for _ in range(min(3, max(1, int(t_rem * 0.5)))):
                            self.micros.append(
                                MicroEffect(
                                    kind="snow_chunk",
                                    x=t_blade + tp.direction * 5.0,
                                    y=tab_surf.top - 4.0,
                                    vx=tp.direction * random.uniform(40, 100),
                                    vy=random.uniform(-85, -20),
                                    size=random.uniform(1.8, 3.6),
                                    life=0.65,
                                    max_life=0.65,
                                    color=QColor(248, 253, 255),
                                )
                            )
                else:
                    tp.pushed_snow = max(0.0, tp.pushed_snow - dt * 1.6)

        # Görev çubuğu Mini Yeti hareketi
        if cfg.show_yeti:
            yt = self.yeti
            yt.x += yt.direction * yt.speed * dt
            yt.step_phase += dt * 7.5
            if yt.x > self.width - 75.0:
                yt.x = self.width - 75.0
                yt.direction = -1
            elif yt.x < 75.0:
                yt.x = 75.0
                yt.direction = 1

        # Görev çubuğu Yılbaşı Hediye Treni hareketi
        if cfg.show_train:
            tr = self.train
            tr.x += tr.direction * tr.speed * dt
            tr.smoke_timer += dt
            if tr.x > self.width + 220.0:
                tr.x = -200.0
            if tr.smoke_timer > 0.24 and len(self.micros) < 300:
                tr.smoke_timer = 0.0
                self.micros.append(
                    MicroEffect(
                        kind="snow_chunk",
                        x=tr.x + 18.0,
                        y=self.work_bottom - 34.0,
                        vx=random.uniform(-22, -6),
                        vy=random.uniform(-65, -42),
                        size=random.uniform(3.2, 5.4),
                        life=0.85,
                        max_life=0.85,
                        color=QColor(240, 246, 255),
                    )
                )

        # Etkileşimli Kardan Adamlar & Kartopları: pencere takibi + yerçekimiyle düşme!
        self._step_interactive_bodies(dt, collision_surfaces)

    def _get_maximized_tab_surface(self) -> SnowSurface | None:
        for w in self.windows:
            if w.is_maximized and w.hwnd in self.surfaces:
                return self.surfaces[w.hwnd]
        return None

    def _step_interactive_bodies(self, dt: float, surfaces: list[SnowSurface]) -> None:
        for obj in (*self.snowmen, *self.snowballs):
            if isinstance(obj, SnowballObj):
                obj.age += dt
            if isinstance(obj, SnowmanObj) and obj.bounce > 0.0:
                obj.bounce = max(0.0, obj.bounce - dt * 2.8)
            if obj.dragging:
                continue

            if obj.surface_key is not None:
                surf = self.surfaces.get(obj.surface_key)
                if surf is None:
                    obj.surface_key = None
                    obj.vy = 15.0
                else:
                    old_x, old_y = obj.x, obj.y
                    obj.x = max(surf.left + 18.0, min(surf.right - 18.0, surf.left + obj.rel_x))
                    obj.y = surf.top
                    if isinstance(obj, SnowmanObj) and math.hypot(obj.x - old_x, obj.y - old_y) > 3.5:
                        obj.bounce = min(1.0, obj.bounce + 0.5)
                    continue

            prev_y = obj.y
            obj.vy += 980.0 * dt
            obj.x += obj.vx * dt
            obj.y += obj.vy * dt
            obj.vx *= 0.96

            landed = False
            for s in surfaces:
                if s.left + 12.0 <= obj.x <= s.right - 12.0:
                    if prev_y <= s.top + 6.0 and obj.y >= s.top:
                        obj.y = s.top
                        obj.vy = 0.0
                        obj.vx = 0.0
                        obj.surface_key = s.key
                        obj.rel_x = obj.x - s.left
                        if isinstance(obj, SnowmanObj):
                            obj.bounce = 0.9
                        landed = True
                        break
            if not landed and obj.y >= self.work_bottom:
                obj.y = self.work_bottom
                obj.vy = 0.0
                obj.vx = 0.0
                obj.surface_key = -1
                obj.rel_x = obj.x
                if isinstance(obj, SnowmanObj):
                    obj.bounce = 0.9

    # -----------------------------------------------------------------------
    # Çizim (QPainter)
    # -----------------------------------------------------------------------

    def paint(self, painter: QPainter, cfg: AppConfig) -> None:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        # 1. Hafif şimşek parlaması
        if self.lightning_alpha > 1.0:
            grad = QLinearGradient(0, 0, 0, self.height * 0.55)
            grad.setColorAt(0.0, QColor(215, 232, 255, int(self.lightning_alpha)))
            grad.setColorAt(1.0, QColor(215, 232, 255, 0))
            painter.fillRect(QRectF(0, 0, self.width, self.height * 0.55), grad)

        # 2. Pencere & görev çubuğu kar birikintileri
        for s in self.surfaces.values():
            self._draw_snowdrift(painter, s)

        # 3. Konmuş yaprak ve sakura yaprakları
        for item in self.settled:
            s = self.surfaces.get(item.surface_key)
            if s is None:
                continue
            fade = min(1.0, item.life / 1.5)
            wx = s.left + item.rel_x
            wy = s.top - 1.5
            if item.kind == "leaves":
                self._draw_leaf(painter, wx, wy, item.size, item.angle, 0.55, item.color, int(230 * fade))
            else:
                self._draw_sakura(painter, wx, wy, item.size, item.angle, 0.65, item.color, int(230 * fade))

        # 4. Masaüstü Yılbaşı Ağacı (sağ alt köşe)
        if cfg.show_christmas_tree:
            self._draw_christmas_tree(painter, self.width - 78.0, self.work_bottom)

        # 5. Etkileşimli kartopları ve giydirilebilen kardan adamlar
        if cfg.show_snowmen or cfg.effect == "snow":
            self._draw_snowballs(painter)
        if cfg.show_snowmen:
            self._draw_snowmen(painter)

        # 6. Görev çubuğu + Üst sekme şeridi kar küreme araçları, Mini Yeti ve Yılbaşı Treni
        active_kinds = self._active_kinds(cfg)
        tb_surf = self.surfaces.get(-1)
        tab_surf = self._get_maximized_tab_surface()
        if cfg.show_train:
            self._draw_gift_train(painter)
        if cfg.show_yeti:
            self._draw_yeti(painter)
        if cfg.show_snowplow and ("snow" in active_kinds or (tb_surf and max(tb_surf.heights or [0]) > 0.3)):
            self._draw_snowplow(painter, self.snowplow, self.work_bottom, scale=1.0)
        if cfg.show_snowplow and tab_surf is not None and ("snow" in active_kinds or max(tab_surf.heights or [0]) > 0.3):
            self._draw_snowplow(painter, self.tab_plow, tab_surf.top, scale=0.76)

        # 7. Ana parçacıklar
        for p in self.particles:
            if p.kind == "snow":
                self._draw_snow(painter, p)
            elif p.kind == "rain":
                self._draw_rain(painter, p)
            elif p.kind == "leaves":
                tilt = 0.45 + 0.55 * abs(math.cos(p.phase * 1.4))
                self._draw_leaf(painter, p.x, p.y, p.size, p.angle, tilt, p.color, int(p.alpha))
            elif p.kind == "sakura":
                tilt = 0.4 + 0.6 * abs(math.sin(p.phase * 1.2))
                self._draw_sakura(painter, p.x, p.y, p.size, p.angle, tilt, p.color, int(p.alpha))
            elif p.kind == "stars":
                self._draw_star(painter, p)
            elif p.kind == "fireflies":
                self._draw_firefly(painter, p)

        # 8. Mikro efektler (sıçrama, kıvılcım, dökülen kar)
        for m in self.micros:
            ratio = max(0.0, m.life / m.max_life)
            c = QColor(m.color)
            c.setAlpha(int(230 * ratio))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(c)
            painter.drawEllipse(QPointF(m.x, m.y), m.size * ratio, m.size * ratio)

    def _draw_snowdrift(self, painter: QPainter, s: SnowSurface) -> None:
        if not s.heights or max(s.heights) < 0.35:
            return
        n = len(s.heights)
        path = QPainterPath()
        path.moveTo(s.left, s.top + 2.0)
        for i in range(n):
            x = s.left + (i + 0.5) * s.bin_size
            y = s.top - s.heights[i]
            if i == 0:
                path.lineTo(s.left, y)
            else:
                prev_x = s.left + (i - 0.5) * s.bin_size
                prev_y = s.top - s.heights[i - 1]
                mid_x = (prev_x + x) * 0.5
                mid_y = (prev_y + y) * 0.5
                path.quadTo(prev_x, prev_y, mid_x, mid_y)
        path.lineTo(s.right, s.top - s.heights[-1])
        path.lineTo(s.right, s.top + 2.0)
        path.closeSubpath()

        # Hafif derinlik gölgesi (açık renkli pencerelerde bile kar yığını net seçilsin)
        painter.save()
        painter.translate(0, 1.8)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(25, 48, 82, 55))
        painter.drawPath(path)
        painter.restore()

        grad = QLinearGradient(0, s.top - s.max_height, 0, s.top + 2)
        grad.setColorAt(0.0, QColor(255, 255, 255, 248))
        grad.setColorAt(0.65, QColor(232, 245, 255, 238))
        grad.setColorAt(1.0, QColor(192, 218, 246, 205))
        painter.setPen(QPen(QColor(255, 255, 255, 190), 0.9))
        painter.setBrush(grad)
        painter.drawPath(path)

    def _draw_snow(self, painter: QPainter, p: Particle) -> None:
        a = int(min(255, max(20, p.alpha)))
        if p.crystal:
            painter.save()
            painter.translate(p.x, p.y)
            painter.rotate(math.degrees(p.angle))
            # Yumuşak arka parıltı
            bg = QRadialGradient(0, 0, p.size * 1.55)
            bg.setColorAt(0.0, QColor(230, 245, 255, int(a * 0.45)))
            bg.setColorAt(1.0, QColor(230, 245, 255, 0))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(bg)
            painter.drawEllipse(QPointF(0, 0), p.size * 1.55, p.size * 1.55)

            # 6 kollu dallı kar kristali
            pen = QPen(QColor(250, 253, 255, a), 1.15)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(pen)
            r = p.size * 1.35
            for k in range(6):
                ang = k * math.pi / 3.0
                ca, sa = math.cos(ang), math.sin(ang)
                painter.drawLine(QPointF(0, 0), QPointF(ca * r, sa * r))
                # Küçük yan kristal dalları
                bx, by = ca * r * 0.58, sa * r * 0.58
                br = r * 0.34
                for side in (-0.55, 0.55):
                    painter.drawLine(
                        QPointF(bx, by),
                        QPointF(bx + math.cos(ang + side) * br, by + math.sin(ang + side) * br),
                    )
            painter.restore()
        else:
            grad = QRadialGradient(p.x, p.y, p.size * 1.35)
            grad.setColorAt(0.0, QColor(255, 255, 255, a))
            grad.setColorAt(0.5, QColor(238, 248, 255, int(a * 0.72)))
            grad.setColorAt(1.0, QColor(215, 238, 255, 0))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(grad)
            painter.drawEllipse(QPointF(p.x, p.y), p.size * 1.35, p.size * 1.35)

    def _draw_rain(self, painter: QPainter, p: Particle) -> None:
        spd = max(1.0, math.hypot(p.vx, p.vy))
        dx = (p.vx / spd) * p.size
        dy = (p.vy / spd) * p.size
        grad = QLinearGradient(p.x - dx, p.y - dy, p.x, p.y)
        grad.setColorAt(0.0, QColor(180, 222, 255, 0))
        grad.setColorAt(1.0, QColor(215, 240, 255, int(p.alpha)))
        pen = QPen(QBrush(grad), 1.0 + p.depth * 0.9)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.drawLine(QPointF(p.x - dx, p.y - dy), QPointF(p.x, p.y))

    def _draw_leaf(
        self,
        painter: QPainter,
        x: float,
        y: float,
        size: float,
        angle: float,
        tilt: float,
        color: QColor,
        alpha: int,
    ) -> None:
        painter.save()
        painter.translate(x, y)
        painter.rotate(math.degrees(angle))
        painter.scale(1.0, max(0.25, tilt))

        c = QColor(color)
        c.setAlpha(alpha)
        # 5 loblu gerçekçi akçaağaç yaprağı silueti
        path = QPainterPath()
        path.moveTo(0, -size * 1.05)
        path.lineTo(size * 0.24, -size * 0.42)
        path.lineTo(size * 0.88, -size * 0.48)
        path.lineTo(size * 0.48, size * 0.05)
        path.lineTo(size * 0.72, size * 0.48)
        path.lineTo(size * 0.16, size * 0.45)
        path.lineTo(0, size * 0.75)
        path.lineTo(-size * 0.16, size * 0.45)
        path.lineTo(-size * 0.72, size * 0.48)
        path.lineTo(-size * 0.48, size * 0.05)
        path.lineTo(-size * 0.88, -size * 0.48)
        path.lineTo(-size * 0.24, -size * 0.42)
        path.closeSubpath()
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(c)
        painter.drawPath(path)

        # Sap ve damarlar
        vein = QColor(90, 35, 10, int(alpha * 0.55))
        painter.setPen(QPen(vein, 0.9))
        painter.drawLine(QPointF(0, -size * 0.75), QPointF(0, size * 1.15))
        painter.drawLine(QPointF(0, -size * 0.1), QPointF(size * 0.52, -size * 0.3))
        painter.drawLine(QPointF(0, -size * 0.1), QPointF(-size * 0.52, -size * 0.3))
        painter.restore()

    def _draw_sakura(
        self,
        painter: QPainter,
        x: float,
        y: float,
        size: float,
        angle: float,
        tilt: float,
        color: QColor,
        alpha: int,
    ) -> None:
        painter.save()
        painter.translate(x, y)
        painter.rotate(math.degrees(angle))
        painter.scale(1.0, max(0.3, tilt))

        c = QColor(color)
        c.setAlpha(alpha)
        path = QPainterPath()
        path.moveTo(0, size * 0.85)
        path.cubicTo(size * 0.85, size * 0.25, size * 0.75, -size * 0.75, size * 0.16, -size * 0.88)
        path.lineTo(0, -size * 0.58)  # Sakura taç yaprak çentiği
        path.lineTo(-size * 0.16, -size * 0.88)
        path.cubicTo(-size * 0.75, -size * 0.75, -size * 0.85, size * 0.25, 0, size * 0.85)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(c)
        painter.drawPath(path)
        painter.restore()

    def _draw_star(self, painter: QPainter, p: Particle) -> None:
        ratio = max(0.0, min(1.0, p.life / p.max_life))
        fade = math.sin(ratio * math.pi)  # yumuşak giriş-çıkış
        spd = max(1.0, math.hypot(p.vx, p.vy))
        tail_len = 48.0 + p.depth * 72.0
        tx = p.x - (p.vx / spd) * tail_len
        ty = p.y - (p.vy / spd) * tail_len

        grad = QLinearGradient(tx, ty, p.x, p.y)
        c_tail = QColor(p.color)
        c_tail.setAlpha(0)
        c_head = QColor(p.color)
        c_head.setAlpha(int(240 * fade))
        grad.setColorAt(0.0, c_tail)
        grad.setColorAt(1.0, c_head)

        pen = QPen(QBrush(grad), p.size)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.drawLine(QPointF(tx, ty), QPointF(p.x, p.y))

        # Parlak yıldız başı
        glow = QRadialGradient(p.x, p.y, p.size * 3.8)
        glow.setColorAt(0.0, QColor(255, 255, 255, int(255 * fade)))
        c_mid = QColor(p.color)
        c_mid.setAlpha(int(140 * fade))
        glow.setColorAt(0.4, c_mid)
        glow.setColorAt(1.0, c_tail)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(glow)
        painter.drawEllipse(QPointF(p.x, p.y), p.size * 3.8, p.size * 3.8)

    def _draw_firefly(self, painter: QPainter, p: Particle) -> None:
        pulse = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(p.phase))
        glow_r = p.size * (3.2 + 1.5 * pulse)
        grad = QRadialGradient(p.x, p.y, glow_r)
        c0 = QColor(255, 255, 235, int(245 * pulse))
        c1 = QColor(p.color)
        c1.setAlpha(int(145 * pulse))
        c2 = QColor(p.color)
        c2.setAlpha(0)
        grad.setColorAt(0.0, c0)
        grad.setColorAt(0.32, c1)
        grad.setColorAt(1.0, c2)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(grad)
        painter.drawEllipse(QPointF(p.x, p.y), glow_r, glow_r)

    def _draw_snowplow(self, painter: QPainter, sp: SnowplowState, y_base: float, scale: float = 1.0) -> None:
        """Paletli (4 tekerlekli) ve önünde gerçek kar yığını toplayan sarı kar küreme aracı."""
        painter.save()
        painter.translate(sp.x, y_base)
        painter.scale(scale * (-1.0 if sp.direction < 0 else 1.0), scale)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(0, 0, 0, 58))
        painter.drawEllipse(QRectF(-24, -4, 48, 6))

        blade = QPainterPath()
        blade.moveTo(19, -1.5)
        blade.quadTo(28, -9, 31, -18.5)
        blade.lineTo(26.5, -19.5)
        blade.quadTo(23.5, -11, 16.5, -5)
        blade.closeSubpath()
        painter.setBrush(QColor(208, 218, 230))
        painter.setPen(QPen(QColor(95, 110, 130), 1.2))
        painter.drawPath(blade)

        # Bıçağın önünde gerçekten toplanıp büyüyen beyaz kar yığını!
        if sp.pushed_snow > 0.5:
            mh = min(21.0, 4.0 + sp.pushed_snow * 0.85)
            mw = min(30.0, 10.0 + sp.pushed_snow * 1.05)
            mound = QPainterPath()
            mound.moveTo(21, 0)
            mound.quadTo(27, -mh * 1.08, 26 + mw * 0.52, -mh * 0.82)
            mound.quadTo(26 + mw, -mh * 0.35, 24 + mw * 1.15, 0)
            mound.closeSubpath()
            mg = QLinearGradient(0, -mh, 0, 1)
            mg.setColorAt(0.0, QColor(255, 255, 255, 250))
            mg.setColorAt(0.75, QColor(232, 244, 255, 242))
            mg.setColorAt(1.0, QColor(196, 222, 248, 225))
            painter.setPen(QPen(QColor(255, 255, 255, 210), 0.9))
            painter.setBrush(mg)
            painter.drawPath(mound)

        painter.setPen(QPen(QColor(65, 76, 92), 2.4))
        painter.drawLine(QPointF(11, -9), QPointF(22, -10))

        body_grad = QLinearGradient(0, -28, 0, -8)
        body_grad.setColorAt(0.0, QColor(255, 220, 62))
        body_grad.setColorAt(1.0, QColor(238, 168, 12))
        painter.setBrush(body_grad)
        painter.setPen(QPen(QColor(175, 112, 8), 1.1))
        painter.drawRoundedRect(QRectF(-20, -18, 36, 10), 4, 4)
        painter.drawRoundedRect(QRectF(-10, -29, 20, 14), 5, 5)

        painter.setBrush(QColor(186, 232, 255, 235))
        painter.setPen(QPen(QColor(112, 142, 168), 0.9))
        painter.drawRoundedRect(QRectF(-4, -26.5, 11, 8.5), 2.5, 2.5)

        far = QRadialGradient(21, -12, 20)
        far.setColorAt(0.0, QColor(255, 246, 185, 145))
        far.setColorAt(1.0, QColor(255, 246, 185, 0))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(far)
        painter.drawEllipse(QPointF(23, -12), 18, 8)

        beacon_on = 0.45 + 0.55 * math.sin(sp.beacon_phase)
        b_glow = QRadialGradient(0, -32, 12)
        b_glow.setColorAt(0.0, QColor(255, 168, 0, int(225 * beacon_on)))
        b_glow.setColorAt(1.0, QColor(255, 168, 0, 0))
        painter.setBrush(b_glow)
        painter.drawEllipse(QPointF(0, -32), 12, 12)
        painter.setBrush(QColor(255, 140, 0))
        painter.drawRoundedRect(QRectF(-2.5, -33.5, 5, 4.5), 2, 2)

        # Palet gövdesi + 4 yuvarlak palet tekerleği
        painter.setBrush(QColor(54, 62, 74))
        painter.setPen(QPen(QColor(28, 32, 40), 1.3))
        painter.drawRoundedRect(QRectF(-20, -10.5, 34, 9.5), 4.7, 4.7)
        for wx in (-15.0, -6.5, 2.0, 10.0):
            painter.setBrush(QColor(214, 222, 232))
            painter.setPen(QPen(QColor(92, 102, 116), 1.0))
            painter.drawEllipse(QPointF(wx, -5.8), 3.2, 3.2)
            painter.setBrush(QColor(72, 80, 94))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QPointF(wx, -5.8), 1.2, 1.2)

        painter.restore()

    def _draw_snowballs(self, painter: QPainter) -> None:
        for sb in self.snowballs:
            painter.save()
            cy = sb.y - sb.radius
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(0, 0, 0, 48))
            painter.drawEllipse(QRectF(sb.x - sb.radius * 0.85, sb.y - 3, sb.radius * 1.7, 5))

            grad = QRadialGradient(sb.x - sb.radius * 0.3, cy - sb.radius * 0.3, sb.radius * 1.45)
            grad.setColorAt(0.0, QColor(255, 255, 255))
            grad.setColorAt(0.7, QColor(232, 244, 255))
            grad.setColorAt(1.0, QColor(188, 212, 238))
            painter.setBrush(grad)
            painter.setPen(QPen(QColor(170, 198, 226, 200), 1.0))
            painter.drawEllipse(QPointF(sb.x, cy), sb.radius, sb.radius)
            painter.restore()

    def _draw_snowmen(self, painter: QPainter) -> None:
        for idx, sm in enumerate(self.snowmen):
            self._draw_single_snowman(painter, sm, idx)

    def _draw_yeti(self, painter: QPainter) -> None:
        yt = self.yeti
        y_base = self.work_bottom
        bob = abs(math.sin(yt.step_phase)) * 3.8
        tilt = math.sin(yt.step_phase) * 5.0

        painter.save()
        painter.translate(yt.x, y_base - bob)
        if yt.direction < 0:
            painter.scale(-1.0, 1.0)
        painter.rotate(tilt)

        # Gölge
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(0, 0, 0, 48))
        painter.drawEllipse(QRectF(-15, -3 + bob, 30, 5))

        # Ayaklar
        foot_l = math.sin(yt.step_phase) * 3.5
        painter.setBrush(QColor(152, 198, 232))
        painter.drawEllipse(QPointF(-6 + foot_l, -4), 5.0, 3.5)
        painter.drawEllipse(QPointF(6 - foot_l, -4), 5.0, 3.5)

        # Tüylü beyaz gövde
        body_g = QRadialGradient(-3, -20, 22)
        body_g.setColorAt(0.0, QColor(255, 255, 255))
        body_g.setColorAt(1.0, QColor(218, 234, 248))
        painter.setBrush(body_g)
        painter.setPen(QPen(QColor(175, 200, 224), 1.0))
        painter.drawEllipse(QPointF(0, -18), 15.5, 16.5)

        # Küçük boynuzlar
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(186, 212, 235))
        for hx in (-9.0, 9.0):
            horn = QPainterPath()
            horn.moveTo(hx, -31)
            horn.quadTo(hx * 1.45, -39, hx * 1.15, -38)
            horn.lineTo(hx * 0.65, -32)
            horn.closeSubpath()
            painter.drawPath(horn)

        # Buz mavisi yüz
        painter.setBrush(QColor(148, 200, 238))
        painter.drawEllipse(QPointF(2.5, -21.5), 9.5, 7.5)

        # Gözler, pembe yanaklar & sevimli gülümseme
        painter.setBrush(QColor(30, 40, 58))
        painter.drawEllipse(QPointF(-0.5, -22.5), 1.6, 1.6)
        painter.drawEllipse(QPointF(5.5, -22.5), 1.6, 1.6)
        painter.setBrush(QColor(255, 148, 165, 165))
        painter.drawEllipse(QPointF(-3.2, -20.2), 2.1, 1.3)
        painter.drawEllipse(QPointF(8.2, -20.2), 2.1, 1.3)

        # Kırmızı atkı
        painter.setBrush(QColor(224, 62, 62))
        painter.drawRoundedRect(QRectF(-10, -13, 20, 3.8), 1.8, 1.8)
        painter.restore()

    def _draw_gift_train(self, painter: QPainter) -> None:
        tr = self.train
        y = self.work_bottom
        painter.save()
        painter.translate(tr.x, y)

        # 2 hediye vagonu (lokomotifin arkasında)
        wagons = [(-92.0, QColor(42, 157, 143), QColor(231, 111, 81)), (-48.0, QColor(58, 134, 255), QColor(255, 209, 102))]
        for wx, box_c, ribbon_c in wagons:
            # Bağlantı demiri
            painter.setPen(QPen(QColor(65, 72, 86), 2.0))
            painter.drawLine(QPointF(wx + 34, -8), QPointF(wx + 44, -8))
            # Vagon tabanı
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(138, 46, 46))
            painter.drawRoundedRect(QRectF(wx, -13, 35, 8), 2, 2)
            # Hediye paketi
            painter.setBrush(box_c)
            painter.drawRoundedRect(QRectF(wx + 5, -26, 24, 14), 2, 2)
            painter.setBrush(ribbon_c)
            painter.drawRect(QRectF(wx + 15.5, -26, 3, 14))
            painter.drawRect(QRectF(wx + 5, -20.5, 24, 3))
            # Tekerlekler
            for tx in (wx + 8, wx + 27):
                painter.setBrush(QColor(38, 42, 50))
                painter.drawEllipse(QPointF(tx, -4.5), 4.5, 4.5)
                painter.setBrush(QColor(245, 204, 88))
                painter.drawEllipse(QPointF(tx, -4.5), 1.8, 1.8)

        # Lokomotif gövdesi (kırmızı + altın şerit)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(196, 38, 46))
        painter.drawRoundedRect(QRectF(-6, -21, 34, 15), 3, 3)
        # Kabin
        painter.drawRoundedRect(QRectF(-10, -31, 18, 25), 3, 3)
        # Kabin sıcak ışıklı penceresi
        painter.setBrush(QColor(255, 224, 130))
        painter.drawRoundedRect(QRectF(-6.5, -27, 11, 9), 2, 2)
        # Baca
        painter.setBrush(QColor(45, 50, 62))
        painter.drawRoundedRect(QRectF(14, -32, 7, 12), 1.5, 1.5)
        # Altın çatı & tampon
        painter.setBrush(QColor(245, 198, 68))
        painter.drawRoundedRect(QRectF(-12, -33, 22, 3.2), 1.5, 1.5)
        # Ön far parıltısı
        far = QRadialGradient(34, -14, 24)
        far.setColorAt(0.0, QColor(255, 244, 175, 150))
        far.setColorAt(1.0, QColor(255, 244, 175, 0))
        painter.setBrush(far)
        painter.drawEllipse(QPointF(34, -14), 22, 10)
        # Lokomotif tekerlekleri
        for tx in (-2.0, 10.0, 22.0):
            painter.setBrush(QColor(36, 40, 48))
            painter.drawEllipse(QPointF(tx, -5.0), 5.2, 5.2)
            painter.setBrush(QColor(245, 204, 88))
            painter.drawEllipse(QPointF(tx, -5.0), 2.1, 2.1)

        painter.restore()

    def _draw_single_snowman(self, painter: QPainter, sm: SnowmanObj, style_idx: int) -> None:
        painter.save()
        hop = math.sin(sm.bounce * math.pi) * 10.0
        sway = math.sin(self.time_elapsed * 2.1 + style_idx * 1.7) * 2.2
        painter.translate(sm.x, sm.y - hop)
        painter.rotate(sway)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(0, 0, 0, 48))
        painter.drawEllipse(QRectF(-13, -3 + hop, 26, 5))

        painter.setPen(QPen(QColor(180, 204, 228, 195), 1.0))
        for cy, rx, ry in [(-10.0, 13.0, 11.5), (-23.5, 10.2, 9.5), (-35.5, 8.2, 8.0)]:
            g = QRadialGradient(-3, cy - 3, rx * 1.4)
            g.setColorAt(0.0, QColor(255, 255, 255))
            g.setColorAt(1.0, QColor(218, 234, 250))
            painter.setBrush(g)
            painter.drawEllipse(QPointF(0, cy), rx, ry)

        painter.setPen(QPen(QColor(115, 76, 48), 1.7))
        painter.drawLine(QPointF(-9.5, -24), QPointF(-19, -30))
        painter.drawLine(QPointF(9.5, -24), QPointF(19, -30))

        if sm.candy_cane:
            painter.setPen(QPen(QColor("#E11D48"), 2.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.drawLine(QPointF(18, -32), QPointF(18, -14))
            painter.drawArc(QRectF(18, -36, 7, 8), 0, 180 * 16)

        scarf_c = QColor(sm.scarf_hex)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(scarf_c)
        painter.drawRoundedRect(QRectF(-8.5, -29.8, 17, 4.4), 2, 2)
        painter.drawRoundedRect(QRectF(3.0, -27.5, 4.2, 9.5), 1.6, 1.6)

        if sm.bowtie:
            painter.setBrush(QColor("#F43F5E"))
            painter.drawPolygon([QPointF(-5, -25), QPointF(0, -27.5), QPointF(-5, -30)])
            painter.drawPolygon([QPointF(5, -25), QPointF(0, -27.5), QPointF(5, -30)])

        painter.setBrush(QColor(255, 148, 165, 155))
        painter.drawEllipse(QPointF(-5.0, -34.5), 1.9, 1.3)
        painter.drawEllipse(QPointF(5.0, -34.5), 1.9, 1.3)

        if sm.sunglasses:
            painter.setBrush(QColor(18, 22, 30))
            painter.drawRoundedRect(QRectF(-6.5, -39.2, 5.5, 4.2), 1.5, 1.5)
            painter.drawRoundedRect(QRectF(1.0, -39.2, 5.5, 4.2), 1.5, 1.5)
            painter.setPen(QPen(QColor(18, 22, 30), 1.4))
            painter.drawLine(QPointF(-1.0, -37.5), QPointF(1.0, -37.5))
            painter.setPen(Qt.PenStyle.NoPen)
        else:
            painter.setBrush(QColor(30, 35, 45))
            painter.drawEllipse(QPointF(-3.0, -37.0), 1.4, 1.4)
            painter.drawEllipse(QPointF(3.0, -37.0), 1.4, 1.4)

        painter.setBrush(QColor(35, 38, 45))
        painter.drawEllipse(QPointF(0.0, -22.5), 1.4, 1.4)
        painter.drawEllipse(QPointF(0.0, -17.5), 1.4, 1.4)
        painter.drawEllipse(QPointF(0.0, -10.5), 1.4, 1.4)

        nose = QPainterPath()
        nose.moveTo(0, -35.2)
        nose.lineTo(7.8, -33.8)
        nose.lineTo(0, -32.6)
        nose.closeSubpath()
        painter.setBrush(QColor(255, 126, 26))
        painter.drawPath(nose)

        hat = sm.hat
        if hat == "santa":
            hp = QPainterPath()
            hp.moveTo(-7.5, -42)
            hp.quadTo(-1, -56, 9.0, -46)
            hp.lineTo(7.5, -42)
            hp.closeSubpath()
            painter.setBrush(QColor("#DC2626"))
            painter.drawPath(hp)
            painter.setBrush(QColor("#FFFFFF"))
            painter.drawRoundedRect(QRectF(-8.5, -43.8, 17, 3.8), 1.8, 1.8)
            painter.drawEllipse(QPointF(9.5, -46.0), 2.8, 2.8)
        elif hat == "tophat":
            painter.setBrush(QColor(34, 38, 48))
            painter.drawRoundedRect(QRectF(-10.5, -44, 21, 3.0), 1.4, 1.4)
            painter.drawRoundedRect(QRectF(-6.8, -55, 13.6, 11.5), 2, 2)
            painter.setBrush(scarf_c)
            painter.drawRect(QRectF(-6.8, -46.5, 13.6, 2.6))
        elif hat == "crown":
            cr = QPainterPath()
            cr.moveTo(-7.5, -42.5)
            cr.lineTo(-8.5, -52)
            cr.lineTo(-3.5, -47.5)
            cr.lineTo(0, -54.5)
            cr.lineTo(3.5, -47.5)
            cr.lineTo(8.5, -52)
            cr.lineTo(7.5, -42.5)
            cr.closeSubpath()
            painter.setBrush(QColor("#FACC15"))
            painter.setPen(QPen(QColor("#CA8A04"), 0.9))
            painter.drawPath(cr)
        elif hat == "beanie":
            painter.setBrush(QColor("#3B82F6"))
            painter.drawChord(QRectF(-8.5, -51, 17, 17), 0, 180 * 16)
            painter.setBrush(QColor("#93C5FD"))
            painter.drawRoundedRect(QRectF(-9, -44.2, 18, 3.8), 1.8, 1.8)
            painter.setBrush(QColor("#FFFFFF"))
            painter.drawEllipse(QPointF(0, -52.5), 3.0, 3.0)
        elif hat == "headphones":
            painter.setPen(QPen(QColor("#38BDF8"), 2.6))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawArc(QRectF(-9.5, -46.5, 19, 17), 0, 180 * 16)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#0284C7"))
            painter.drawRoundedRect(QRectF(-11.5, -40, 3.8, 7.5), 1.8, 1.8)
            painter.drawRoundedRect(QRectF(7.7, -40, 3.8, 7.5), 1.8, 1.8)
        elif hat == "antlers":
            painter.setPen(QPen(QColor("#92400E"), 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            for sgn in (-1, 1):
                painter.drawLine(QPointF(sgn * 4, -42), QPointF(sgn * 10, -52))
                painter.drawLine(QPointF(sgn * 7, -47), QPointF(sgn * 12, -48))
                painter.drawLine(QPointF(sgn * 8, -49), QPointF(sgn * 6, -54))
        elif hat == "elf":
            ep = QPainterPath()
            ep.moveTo(-8, -42)
            ep.lineTo(0, -56)
            ep.lineTo(8, -42)
            ep.closeSubpath()
            painter.setBrush(QColor("#16A34A"))
            painter.drawPath(ep)
            painter.setBrush(QColor("#DC2626"))
            painter.drawRoundedRect(QRectF(-9, -44, 18, 3.5), 1.5, 1.5)
            painter.setBrush(QColor("#FACC15"))
            painter.drawEllipse(QPointF(0, -56.5), 2.5, 2.5)
        elif hat == "viking":
            painter.setBrush(QColor("#94A3B8"))
            painter.drawChord(QRectF(-8.5, -50, 17, 16), 0, 180 * 16)
            painter.setBrush(QColor("#FEF3C7"))
            for sgn in (-1, 1):
                vh = QPainterPath()
                vh.moveTo(sgn * 7.5, -44)
                vh.quadTo(sgn * 15, -45, sgn * 13, -53)
                vh.lineTo(sgn * 8, -47)
                vh.closeSubpath()
                painter.drawPath(vh)
        elif hat == "party":
            pp = QPainterPath()
            pp.moveTo(-6.5, -42)
            pp.lineTo(0, -56)
            pp.lineTo(6.5, -42)
            pp.closeSubpath()
            painter.setBrush(QColor("#EC4899"))
            painter.drawPath(pp)
            painter.setBrush(QColor("#FACC15"))
            painter.drawEllipse(QPointF(0, -56.5), 2.6, 2.6)

        painter.restore()

    def _draw_christmas_tree(self, painter: QPainter, x: float, y: float) -> None:
        painter.save()
        painter.translate(x, y)

        # Gövde
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(102, 62, 34))
        painter.drawRoundedRect(QRectF(-7, -18, 14, 18), 2, 2)

        # 3 katmanlı çam dalları
        tiers = [
            (-46, -15, 46, -15, 0, -64, QColor(24, 94, 58), QColor(16, 66, 40)),
            (-38, -42, 38, -42, 0, -90, QColor(30, 114, 68), QColor(20, 80, 48)),
            (-27, -68, 27, -68, 0, -112, QColor(38, 134, 80), QColor(24, 92, 54)),
        ]
        for x1, y1, x2, y2, tx, ty, c_top, c_bot in tiers:
            path = QPainterPath()
            path.moveTo(x1, y1)
            path.quadTo(0, y1 + 8, x2, y2)
            path.lineTo(tx, ty)
            path.closeSubpath()
            g = QLinearGradient(0, ty, 0, y1)
            g.setColorAt(0.0, c_top)
            g.setColorAt(1.0, c_bot)
            painter.setBrush(g)
            painter.drawPath(path)

        # Yanıp sönen yılbaşı ışıkları ve süsler
        lights = [
            (-22, -24, QColor(255, 82, 82)),
            (0, -28, QColor(255, 215, 64)),
            (20, -22, QColor(64, 196, 255)),
            (-16, -50, QColor(255, 215, 64)),
            (8, -54, QColor(255, 82, 82)),
            (22, -46, QColor(105, 240, 174)),
            (-10, -76, QColor(64, 196, 255)),
            (11, -74, QColor(255, 215, 64)),
            (0, -92, QColor(255, 110, 140)),
        ]
        for idx, (lx, ly, col) in enumerate(lights):
            twinkle = 0.45 + 0.55 * math.sin(self.time_elapsed * 3.4 + idx * 1.1)
            glow = QRadialGradient(lx, ly, 9.0)
            c_in = QColor(col)
            c_in.setAlpha(int(210 * twinkle))
            c_out = QColor(col)
            c_out.setAlpha(0)
            glow.setColorAt(0.0, c_in)
            glow.setColorAt(1.0, c_out)
            painter.setBrush(glow)
            painter.drawEllipse(QPointF(lx, ly), 9.0, 9.0)
            painter.setBrush(col)
            painter.drawEllipse(QPointF(lx, ly), 2.8, 2.8)

        # Tepe yıldızı
        star_pulse = 0.75 + 0.25 * math.sin(self.time_elapsed * 4.0)
        sg = QRadialGradient(0, -115, 16)
        sg.setColorAt(0.0, QColor(255, 245, 160, int(235 * star_pulse)))
        sg.setColorAt(1.0, QColor(255, 215, 64, 0))
        painter.setBrush(sg)
        painter.drawEllipse(QPointF(0, -115), 16, 16)

        star = QPainterPath()
        for k in range(10):
            r = 9.0 if k % 2 == 0 else 4.0
            a = -math.pi / 2.0 + k * math.pi / 5.0
            pt = QPointF(math.cos(a) * r, -115 + math.sin(a) * r)
            if k == 0:
                star.moveTo(pt)
            else:
                star.lineTo(pt)
        star.closeSubpath()
        painter.setBrush(QColor(255, 224, 85))
        painter.drawPath(star)

        painter.restore()
