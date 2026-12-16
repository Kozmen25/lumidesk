"""Şeffaf masaüstü efekt katmanı (tıklama geçirgen + kardan adam/kartopu etkileşimi)."""

from __future__ import annotations

import math
import time
from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtGui import QGuiApplication, QPainter
from PySide6.QtWidgets import QWidget

from .config import AppConfig
from .particles import WeatherEngine
from .wardrobe import SnowmanWardrobePopup
from .win32_bridge import (
    get_cursor_pos,
    get_visible_windows,
    get_work_area,
    is_fullscreen_app_active,
    is_left_mouse_down,
    is_on_battery,
    keep_overlay_topmost,
    make_window_clickthrough,
    set_window_clickthrough,
)


class DesktopOverlay(QWidget):
    """
    Normalde %100 tıklama geçirgen (click-through) çalışır.
    İmleç yalnızca bir Kardan Adam veya Kartopu üzerine geldiğinde
    sürükleme / üst üste koyma / giydirme menüsü için geçici olarak etkileşimi açar.
    """

    def __init__(self, cfg: AppConfig, exclude_hwnds_provider) -> None:
        super().__init__(None)
        self.cfg = cfg
        self.exclude_hwnds_provider = exclude_hwnds_provider
        self.auto_paused_fullscreen = False
        self.on_battery = False

        self._clickthrough = True
        self._drag_target: tuple[str, int] | None = None
        self._press_pos = (0.0, 0.0)
        self._did_drag = False
        self._wardrobe_popup: SnowmanWardrobePopup | None = None

        self.setWindowTitle("LumiDesk Overlay")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowDoesNotAcceptFocus
        )

        screen = QGuiApplication.primaryScreen()
        geo = screen.geometry()
        dpr = screen.devicePixelRatio()
        _, _, _, work_bottom = get_work_area(dpr)
        self.setGeometry(geo)

        self.engine = WeatherEngine(
            width=float(geo.width()),
            height=float(geo.height()),
            work_bottom=float(min(geo.height(), work_bottom)),
        )

        self._last_frame = time.perf_counter()
        self._frame_timer = QTimer(self)
        self._frame_timer.timeout.connect(self._on_frame)
        self._frame_timer.start(16)

        self._win_timer = QTimer(self)
        self._win_timer.timeout.connect(self._poll_windows)
        self._win_timer.start(85)

        self._sys_timer = QTimer(self)
        self._sys_timer.timeout.connect(self._poll_system_state)
        self._sys_timer.start(2000)

        screen.geometryChanged.connect(self._on_screen_changed)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        make_window_clickthrough(int(self.winId()))
        self._clickthrough = True

    def _set_clickthrough(self, enabled: bool) -> None:
        if enabled != self._clickthrough:
            self._clickthrough = enabled
            set_window_clickthrough(int(self.winId()), enabled)
            self.setCursor(Qt.CursorShape.ArrowCursor if enabled else Qt.CursorShape.OpenHandCursor)

    def _on_screen_changed(self, geo) -> None:
        self.setGeometry(geo)
        dpr = self.devicePixelRatioF()
        _, _, _, work_bottom = get_work_area(dpr)
        self.engine.resize(float(geo.width()), float(geo.height()), float(min(geo.height(), work_bottom)))

    def _poll_system_state(self) -> None:
        self.on_battery = is_on_battery()
        target_interval = 33 if (self.on_battery and self.cfg.battery_saver) else 16
        if self._frame_timer.interval() != target_interval:
            self._frame_timer.setInterval(target_interval)

        if self.cfg.pause_on_fullscreen:
            excl = self.exclude_hwnds_provider()
            excl.add(int(self.winId()))
            self.auto_paused_fullscreen = is_fullscreen_app_active(
                excl,
                dpr=self.devicePixelRatioF(),
                screen_w=float(self.width()),
                screen_h=float(self.height()),
            )
        else:
            self.auto_paused_fullscreen = False

        if not self.auto_paused_fullscreen and not self.cfg.paused:
            keep_overlay_topmost(int(self.winId()))

    def _poll_windows(self) -> None:
        if self.cfg.paused or self.auto_paused_fullscreen:
            return
        if not self.cfg.window_interaction:
            self.engine.update_windows([], self.cfg)
            return
        excl = self.exclude_hwnds_provider()
        excl.add(int(self.winId()))
        dpr = self.devicePixelRatioF()
        wins = get_visible_windows(
            excl,
            dpr=dpr,
            screen_w=float(self.width()),
            screen_h=float(self.height()),
        )
        self.engine.update_windows(wins, self.cfg)

    def _on_frame(self) -> None:
        now = time.perf_counter()
        dt = now - self._last_frame
        self._last_frame = now

        if self.cfg.paused or self.auto_paused_fullscreen:
            self._set_clickthrough(True)
            self.update()
            return

        cx, cy = get_cursor_pos(self.devicePixelRatioF())
        left_down = is_left_mouse_down() and (self._drag_target is None)
        self.engine.update_cursor(cx, cy, max(0.005, dt), left_down=left_down)

        # Sadece kardan adam veya kartopu üstündeyken (ya da sürüklerken) fare etkileşimini yakala!
        if self._drag_target is not None:
            self._set_clickthrough(False)
        else:
            hit = self.engine.hit_test_interactive(cx, cy, self.cfg)
            self._set_clickthrough(hit is None)

        self.engine.step(dt, self.cfg, on_battery=self.on_battery)
        self.update()

    # -----------------------------------------------------------------------
    # Kartopu Sürükleme & Kardan Adam Giydirme Menüsü Etkileşimleri
    # -----------------------------------------------------------------------

    def mousePressEvent(self, event) -> None:
        if event.button() != Qt.MouseButton.LeftButton:
            return
        pos = event.position()
        hit = self.engine.hit_test_interactive(pos.x(), pos.y(), self.cfg)
        if hit is None:
            return
        self._drag_target = hit
        self._press_pos = (pos.x(), pos.y())
        self._did_drag = False
        kind, uid = hit
        obj = self.engine.get_snowman(uid) if kind == "snowman" else self.engine.get_snowball(uid)
        if obj is not None:
            obj.dragging = True
            obj.surface_key = None
        self.setCursor(Qt.CursorShape.ClosedHandCursor)

    def mouseMoveEvent(self, event) -> None:
        if self._drag_target is None:
            return
        pos = event.position()
        if math.hypot(pos.x() - self._press_pos[0], pos.y() - self._press_pos[1]) > 5.0:
            self._did_drag = True
        kind, uid = self._drag_target
        obj = self.engine.get_snowman(uid) if kind == "snowman" else self.engine.get_snowball(uid)
        if obj is not None:
            obj.x = pos.x()
            obj.y = pos.y() + (12.0 if kind == "snowball" else 18.0)
            self.update()

    def mouseReleaseEvent(self, event) -> None:
        if self._drag_target is None:
            return
        kind, uid = self._drag_target
        self._drag_target = None
        self.setCursor(Qt.CursorShape.OpenHandCursor)

        if not self._did_drag and kind == "snowman":
            sm = self.engine.get_snowman(uid)
            if sm is not None:
                sm.dragging = False
                self._open_wardrobe_for(sm)
            return

        new_snowman = self.engine.drop_interactive(kind, uid)
        if new_snowman is not None:
            # İki kartopu birleşip yeni kardan adam oldu — giydirme menüsünü hemen aç!
            self._open_wardrobe_for(new_snowman)
        self.update()

    def _open_wardrobe_for(self, snowman) -> None:
        if self._wardrobe_popup is not None:
            self._wardrobe_popup.close()
        popup = SnowmanWardrobePopup(snowman, lang=self.cfg.language)
        popup.updated.connect(self.update)
        popup.deleted.connect(self.engine.remove_snowman)
        # Kardan adamın hemen üst-yanında ekrandan taşmayacak şekilde konumlandır
        px = int(min(self.width() - 348, max(16, snowman.x + 26)))
        py = int(min(self.height() - 330, max(24, snowman.y - 260)))
        popup.move(QPoint(px, py))
        popup.show()
        self._wardrobe_popup = popup

    def clear_snow(self) -> None:
        self.engine.clear_all_accumulation()
        self.update()

    def trigger_blizzard(self) -> None:
        self.engine.trigger_blizzard(self.cfg)
        self.update()

    def spawn_snowballs(self) -> None:
        self.engine.spawn_snowball_pair()
        self.update()

    def paintEvent(self, event) -> None:
        if self.cfg.paused or self.auto_paused_fullscreen:
            return
        painter = QPainter(self)
        self.engine.paint(painter, self.cfg)
        painter.end()
