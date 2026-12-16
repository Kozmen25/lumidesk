"""LumiDesk v2 Modern Kenar Çubuklu Kontrol Paneli, Çoklu Dil Desteği ve Sistem Tepsisi."""

from __future__ import annotations

import datetime
import math
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import (
    QAction,
    QColor,
    QGuiApplication,
    QIcon,
    QLinearGradient,
    QPainter,
    QPen,
    QPixmap,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QAbstractButton,
    QApplication,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QPushButton,
    QScrollArea,
    QSlider,
    QStackedWidget,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from .config import AppConfig
from .i18n import LANGUAGES, tr
from .overlay import DesktopOverlay
from .wallpapers import (
    TIME_PRESETS,
    WALLPAPER_THEMES,
    format_hour_label,
    generate_and_save_wallpaper,
    render_wallpaper_image,
)
from .win32_bridge import is_autostart_enabled, set_autostart, set_windows_wallpaper

EFFECT_META: list[tuple[str, str, str, str]] = [
    ("snow", "❄️", "eff_snow", "eff_snow_desc"),
    ("rain", "🌧️", "eff_rain", "eff_rain_desc"),
    ("leaves", "🍂", "eff_leaves", "eff_leaves_desc"),
    ("sakura", "🌸", "eff_sakura", "eff_sakura_desc"),
    ("stars", "✨", "eff_stars", "eff_stars_desc"),
    ("fireflies", "💫", "eff_fireflies", "eff_fireflies_desc"),
]

TIME_KEYS: list[tuple[str, float]] = [
    ("time_dawn", 5.2),
    ("time_sunrise", 6.8),
    ("time_morning", 9.5),
    ("time_noon", 13.0),
    ("time_golden", 17.3),
    ("time_sunset", 19.0),
    ("time_twilight", 20.5),
    ("time_night", 23.2),
]

STYLESHEET = """
QMainWindow, QWidget#CentralRoot {
    background-color: #111521;
    color: #ECF2FF;
    font-family: "Segoe UI", sans-serif;
    font-size: 13px;
}
QWidget#Sidebar {
    background-color: #0B0E17;
    border-right: 1px solid #1E263B;
}
QWidget#MainArea, QWidget#PageWidget, QScrollArea#PageScroll {
    background-color: #111521;
    border: none;
}
QLabel {
    color: #E5EDFF;
    background: transparent;
}
QLabel#Muted {
    color: #8A99BA;
    font-size: 12px;
}
QLabel#SectionTitle {
    color: #FFFFFF;
    font-size: 14px;
    font-weight: 700;
}
QFrame#Card {
    background-color: #181F31;
    border: 1px solid #26314C;
    border-radius: 13px;
}
QFrame#FeatureRow {
    background-color: #181F31;
    border: 1px solid #25304A;
    border-radius: 12px;
}
QFrame#FeatureRow:hover {
    border-color: #36476D;
}
QPushButton#NavBtn {
    background-color: transparent;
    border: none;
    border-left: 3px solid transparent;
    border-radius: 9px;
    color: #93A3C4;
    padding: 10px 12px;
    text-align: left;
    font-size: 13px;
    font-weight: 600;
}
QPushButton#NavBtn:hover {
    background-color: #151C2D;
    color: #E2EBFF;
}
QPushButton#NavBtn:checked {
    background-color: #1A2742;
    border-left: 3px solid #38BDF8;
    color: #FFFFFF;
}
QPushButton#EffectBtn {
    background-color: #151C2C;
    border: 1px solid #283450;
    border-radius: 12px;
    color: #D8E3FC;
    padding: 11px 12px;
    text-align: left;
    font-size: 13px;
    font-weight: 600;
}
QPushButton#EffectBtn:hover {
    background-color: #1E2840;
    border-color: #4EA8DE;
}
QPushButton#EffectBtn:checked {
    background-color: #1D3554;
    border: 2px solid #38BDF8;
    color: #FFFFFF;
}
QPushButton#ThumbCard {
    background-color: #151B2B;
    border: 1px solid #27324D;
    border-radius: 11px;
    color: #D5E0FA;
    padding: 5px;
    font-size: 12px;
    font-weight: 600;
}
QPushButton#ThumbCard:hover {
    background-color: #1E2840;
    border-color: #4EA8DE;
}
QPushButton#ThumbCard:checked {
    background-color: #1E3656;
    border: 2px solid #38BDF8;
    color: #FFFFFF;
}
QPushButton#PillBtn {
    background-color: #151C2C;
    border: 1px solid #283450;
    border-radius: 9px;
    color: #C7D4F0;
    padding: 6px 10px;
    font-size: 12px;
    font-weight: 600;
}
QPushButton#PillBtn:hover {
    background-color: #212C45;
    border-color: #56B4E9;
}
QPushButton#PrimaryBtn {
    background-color: #2563EB;
    border: 1px solid #3B82F6;
    border-radius: 10px;
    color: #FFFFFF;
    padding: 9px 16px;
    font-weight: 700;
}
QPushButton#PrimaryBtn:hover {
    background-color: #3B82F6;
}
QPushButton#SecondaryBtn {
    background-color: #1E263B;
    border: 1px solid #324061;
    border-radius: 10px;
    color: #E2EBFF;
    padding: 8px 13px;
    font-weight: 600;
}
QPushButton#SecondaryBtn:hover {
    background-color: #283450;
}
QPushButton#DangerBtn {
    background-color: #2A1922;
    border: 1px solid #59283B;
    border-radius: 10px;
    color: #FDA4AF;
    padding: 8px 13px;
    font-weight: 600;
}
QPushButton#DangerBtn:hover {
    background-color: #3D1F2D;
}
QComboBox {
    background-color: #171E30;
    border: 1px solid #2F3D5E;
    border-radius: 9px;
    padding: 5px 10px;
    color: #ECF2FF;
    font-weight: 600;
}
QComboBox::drop-down {
    border: none;
    width: 20px;
}
QComboBox QAbstractItemView {
    background-color: #171E30;
    border: 1px solid #344468;
    selection-background-color: #2563EB;
    color: #ECF2FF;
}
QSlider::groove:horizontal {
    height: 6px;
    background: #242E47;
    border-radius: 3px;
}
QSlider::handle:horizontal {
    background: #38BDF8;
    width: 16px;
    height: 16px;
    margin: -5px 0;
    border-radius: 8px;
}
QSlider::sub-page:horizontal {
    background: #2563EB;
    border-radius: 3px;
}
QScrollBar:vertical {
    background: #111521;
    width: 8px;
    border-radius: 4px;
    margin: 2px;
}
QScrollBar::handle:vertical {
    background: #2C3857;
    min-height: 28px;
    border-radius: 4px;
}
QScrollBar::handle:vertical:hover {
    background: #435582;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
"""


# ---------------------------------------------------------------------------
# Özel Modern Toggle Anahtarı & Özellik Kartı
# ---------------------------------------------------------------------------

class ToggleSwitch(QAbstractButton):
    """iOS/macOS tarzında pürüzsüz yuvarlak geçiş anahtarı."""

    def __init__(self, checked: bool = False, parent=None) -> None:
        super().__init__(parent)
        self.setCheckable(True)
        self.setChecked(checked)
        self.setFixedSize(44, 24)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        bg = QColor("#2563EB") if self.isChecked() else QColor("#2A344E")
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(bg)
        p.drawRoundedRect(QRectF(0, 0, w, h), h / 2.0, h / 2.0)

        knob_d = h - 6.0
        kx = (w - knob_d - 3.0) if self.isChecked() else 3.0
        p.setBrush(QColor("#FFFFFF"))
        p.drawEllipse(QRectF(kx, 3.0, knob_d, knob_d))
        p.end()


class FeatureToggleCard(QFrame):
    """İkon, başlık, açıklama ve sağda modern toggle anahtarı içeren kart."""

    def __init__(self, icon_text: str, checked: bool, on_toggled, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("FeatureRow")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 10, 14, 10)
        lay.setSpacing(12)

        self.icon_lbl = QLabel(icon_text)
        self.icon_lbl.setStyleSheet("font-size: 20px;")
        self.icon_lbl.setFixedWidth(28)
        self.icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self.icon_lbl)

        text_box = QVBoxLayout()
        text_box.setSpacing(2)
        self.title_lbl = QLabel("")
        self.title_lbl.setStyleSheet("font-size: 13px; font-weight: 700; color: #FFFFFF;")
        self.desc_lbl = QLabel("")
        self.desc_lbl.setObjectName("Muted")
        self.desc_lbl.setWordWrap(True)
        text_box.addWidget(self.title_lbl)
        text_box.addWidget(self.desc_lbl)
        lay.addLayout(text_box, 1)

        self.toggle = ToggleSwitch(checked)
        self.toggle.toggled.connect(on_toggled)
        lay.addWidget(self.toggle)

    def set_texts(self, title: str, desc: str) -> None:
        self.title_lbl.setText(title)
        self.desc_lbl.setText(desc)


class WallpaperThumbCard(QPushButton):
    """Gerçek el boyaması duvar kâğıdı küçük önizlemesi gösteren seçilebilir kart."""

    def __init__(self, theme_key: str, pixmap: QPixmap, parent=None) -> None:
        super().__init__(parent)
        self.theme_key = theme_key
        self.setObjectName("ThumbCard")
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(104)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 6, 6, 5)
        lay.setSpacing(4)

        self.img_lbl = QLabel()
        self.img_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.img_lbl.setFixedHeight(68)
        self.img_lbl.setPixmap(
            pixmap.scaled(150, 68, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
        )
        self.img_lbl.setStyleSheet("border-radius: 7px;")
        lay.addWidget(self.img_lbl)

        self.title_lbl = QLabel("")
        self.title_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title_lbl.setStyleSheet("font-size: 12px; font-weight: 700;")
        lay.addWidget(self.title_lbl)

    def set_title(self, text: str) -> None:
        self.title_lbl.setText(text)


def create_app_icon() -> QIcon:
    from .paths import get_assets_dir

    icon_path = get_assets_dir() / "lumidesk_icon.png"
    if icon_path.exists():
        return QIcon(str(icon_path))
    size = 64
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    return QIcon(pm)


# ---------------------------------------------------------------------------
# Ana Kontrol Paneli Penceresi
# ---------------------------------------------------------------------------

class ControlWindow(QMainWindow):
    quit_requested = Signal()

    def __init__(self, cfg: AppConfig, overlay: DesktopOverlay, vbs_launcher: Path) -> None:
        super().__init__()
        self.cfg = cfg
        self.overlay = overlay
        self.vbs_launcher = vbs_launcher
        self._first_hide_notified = False
        self._playing_day = False

        self.app_icon = create_app_icon()
        self.setWindowIcon(self.app_icon)
        self.setMinimumSize(940, 640)
        self.resize(980, 670)
        self.setStyleSheet(STYLESHEET)

        self.cfg.autostart = is_autostart_enabled()

        self._build_ui()
        self._build_tray()
        self._retranslate_ui()

        self._day_anim_timer = QTimer(self)
        self._day_anim_timer.timeout.connect(self._step_day_preview)

        self._auto_wp_timer = QTimer(self)
        self._auto_wp_timer.timeout.connect(self._sync_realtime_wallpaper)
        self._auto_wp_timer.start(15 * 60 * 1000)

        self._status_timer = QTimer(self)
        self._status_timer.timeout.connect(self._update_status_line)
        self._status_timer.start(1200)

        self._refresh_wallpaper_preview()

    def _t(self, key: str) -> str:
        return tr(self.cfg.language, key)

    # -----------------------------------------------------------------------
    # Arayüz Kurulumu
    # -----------------------------------------------------------------------

    def _build_ui(self) -> None:
        root = QWidget()
        root.setObjectName("CentralRoot")
        self.setCentralWidget(root)

        outer = QHBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # --- SOL KENAR ÇUBUĞU (SIDEBAR) ---
        sidebar = QWidget()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(218)
        sb_lay = QVBoxLayout(sidebar)
        sb_lay.setContentsMargins(14, 18, 14, 16)
        sb_lay.setSpacing(8)

        # Marka başlığı
        brand_row = QHBoxLayout()
        brand_row.setSpacing(10)
        logo_lbl = QLabel()
        logo_lbl.setPixmap(self.app_icon.pixmap(QSize(34, 34)))
        brand_row.addWidget(logo_lbl)
        brand_txt = QVBoxLayout()
        brand_txt.setSpacing(0)
        name_lbl = QLabel("LumiDesk")
        name_lbl.setStyleSheet("font-size: 18px; font-weight: 800; color: #FFFFFF;")
        ver_lbl = QLabel("v2.0 • Studio")
        ver_lbl.setStyleSheet("font-size: 11px; color: #38BDF8; font-weight: 600;")
        brand_txt.addWidget(name_lbl)
        brand_txt.addWidget(ver_lbl)
        brand_row.addLayout(brand_txt, 1)
        sb_lay.addLayout(brand_row)
        sb_lay.addSpacing(14)

        # Navigasyon butonları
        self.nav_buttons: list[QPushButton] = []
        nav_icons = ["❄️", "🎄", "🖼️", "⚙️"]
        for idx, ic in enumerate(nav_icons):
            btn = QPushButton(ic)
            btn.setObjectName("NavBtn")
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setChecked(idx == 0)
            btn.clicked.connect(lambda _c, i=idx: self._switch_page(i))
            sb_lay.addWidget(btn)
            self.nav_buttons.append(btn)

        sb_lay.addStretch(1)

        # Canlı durum kutusu
        status_box = QFrame()
        status_box.setObjectName("Card")
        st_lay = QVBoxLayout(status_box)
        st_lay.setContentsMargins(10, 8, 10, 8)
        st_lay.setSpacing(6)
        self.status_lbl = QLabel("● ...")
        self.status_lbl.setStyleSheet("font-size: 11px; color: #6EE7B7; font-weight: 700;")
        self.status_lbl.setWordWrap(True)
        st_lay.addWidget(self.status_lbl)
        sb_lay.addWidget(status_box)

        # Alt hızlı butonlar
        self.pause_btn = QPushButton()
        self.pause_btn.setObjectName("SecondaryBtn")
        self.pause_btn.clicked.connect(self._toggle_pause)
        sb_lay.addWidget(self.pause_btn)

        bottom_pair = QHBoxLayout()
        bottom_pair.setSpacing(6)
        self.hide_btn = QPushButton()
        self.hide_btn.setObjectName("SecondaryBtn")
        self.hide_btn.clicked.connect(self.hide)
        bottom_pair.addWidget(self.hide_btn, 1)

        self.quit_btn = QPushButton()
        self.quit_btn.setObjectName("DangerBtn")
        self.quit_btn.clicked.connect(self._quit_app)
        bottom_pair.addWidget(self.quit_btn)
        sb_lay.addLayout(bottom_pair)

        outer.addWidget(sidebar)

        # --- SAĞ ANA İÇERİK ALANI ---
        main_area = QWidget()
        main_area.setObjectName("MainArea")
        ma_lay = QVBoxLayout(main_area)
        ma_lay.setContentsMargins(22, 16, 22, 16)
        ma_lay.setSpacing(12)

        # Üst Başlık + Hızlı Dil Seçici
        top_bar = QHBoxLayout()
        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        self.page_title_lbl = QLabel("")
        self.page_title_lbl.setStyleSheet("font-size: 19px; font-weight: 800; color: #FFFFFF;")
        self.page_sub_lbl = QLabel("")
        self.page_sub_lbl.setObjectName("Muted")
        title_col.addWidget(self.page_title_lbl)
        title_col.addWidget(self.page_sub_lbl)
        top_bar.addLayout(title_col, 1)

        lang_icon = QLabel("🌐")
        lang_icon.setStyleSheet("font-size: 15px;")
        top_bar.addWidget(lang_icon)

        self.top_lang_combo = QComboBox()
        self.top_lang_combo.setFixedWidth(134)
        for code, label in LANGUAGES:
            self.top_lang_combo.addItem(label, code)
        self.top_lang_combo.currentIndexChanged.connect(self._on_top_lang_changed)
        top_bar.addWidget(self.top_lang_combo)
        ma_lay.addLayout(top_bar)

        # Sayfa yığını (4 sayfa)
        self.stack = QStackedWidget()
        self.stack.addWidget(self._build_weather_page())
        self.stack.addWidget(self._build_decor_page())
        self.stack.addWidget(self._build_wallpaper_page())
        self.stack.addWidget(self._build_settings_page())
        ma_lay.addWidget(self.stack, 1)

        outer.addWidget(main_area, 1)

    def _wrap_scroll(self, widget: QWidget) -> QScrollArea:
        sc = QScrollArea()
        sc.setObjectName("PageScroll")
        sc.setWidgetResizable(True)
        sc.setFrameShape(QFrame.Shape.NoFrame)
        sc.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        sc.setWidget(widget)
        return sc

    def _build_weather_page(self) -> QWidget:
        page = QWidget()
        page.setObjectName("PageWidget")
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 4, 6, 4)
        lay.setSpacing(12)

        # Kart 1: Ana Efektler
        eff_card = QFrame()
        eff_card.setObjectName("Card")
        ec_lay = QVBoxLayout(eff_card)
        ec_lay.setContentsMargins(16, 14, 16, 14)
        ec_lay.setSpacing(10)

        self.lbl_sec_main = QLabel()
        self.lbl_sec_main.setObjectName("SectionTitle")
        ec_lay.addWidget(self.lbl_sec_main)

        grid = QGridLayout()
        grid.setSpacing(9)
        self.effect_buttons: dict[str, QPushButton] = {}
        for idx, (key, _emoji, _tk, _dk) in enumerate(EFFECT_META):
            btn = QPushButton()
            btn.setObjectName("EffectBtn")
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setChecked(self.cfg.effect == key)
            btn.clicked.connect(lambda _c, k=key: self._select_effect(k))
            grid.addWidget(btn, idx // 2, idx % 2)
            self.effect_buttons[key] = btn
        ec_lay.addLayout(grid)
        lay.addWidget(eff_card)

        # Kart 2: İkinci Efekt & Hızlı Aksiyonlar
        mix_card = QFrame()
        mix_card.setObjectName("Card")
        mx_lay = QHBoxLayout(mix_card)
        mx_lay.setContentsMargins(16, 12, 16, 12)
        mx_lay.setSpacing(10)

        self.lbl_secondary = QLabel()
        self.lbl_secondary.setObjectName("Muted")
        mx_lay.addWidget(self.lbl_secondary)

        self.sec_combo = QComboBox()
        self.sec_combo.setMinimumWidth(165)
        self.sec_combo.currentIndexChanged.connect(self._on_secondary_changed)
        mx_lay.addWidget(self.sec_combo)
        mx_lay.addStretch(1)

        self.blizzard_btn = QPushButton()
        self.blizzard_btn.setObjectName("PrimaryBtn")
        self.blizzard_btn.clicked.connect(self._on_blizzard_clicked)
        mx_lay.addWidget(self.blizzard_btn)

        self.spawn_ball_btn = QPushButton()
        self.spawn_ball_btn.setObjectName("SecondaryBtn")
        self.spawn_ball_btn.clicked.connect(self._on_spawn_snowballs)
        mx_lay.addWidget(self.spawn_ball_btn)

        self.clear_snow_btn = QPushButton()
        self.clear_snow_btn.setObjectName("SecondaryBtn")
        self.clear_snow_btn.clicked.connect(self.overlay.clear_snow)
        mx_lay.addWidget(self.clear_snow_btn)
        lay.addWidget(mix_card)

        # Kart 3: Fizik Kaydırıcıları
        sl_card = QFrame()
        sl_card.setObjectName("Card")
        sl_box = QVBoxLayout(sl_card)
        sl_box.setContentsMargins(16, 14, 16, 14)
        sl_box.setSpacing(10)

        self.lbl_sec_physics = QLabel()
        self.lbl_sec_physics.setObjectName("SectionTitle")
        sl_box.addWidget(self.lbl_sec_physics)

        sl_grid = QGridLayout()
        sl_grid.setHorizontalSpacing(14)
        sl_grid.setVerticalSpacing(10)

        self.lbl_intensity = QLabel()
        self.lbl_speed = QLabel()
        self.lbl_wind = QLabel()
        self.intensity_val = QLabel(f"%{self.cfg.intensity}")
        self.speed_val = QLabel(f"%{self.cfg.speed}")
        self.wind_val = QLabel(f"{self.cfg.wind:+d}")

        self.intensity_sl = QSlider(Qt.Orientation.Horizontal)
        self.intensity_sl.setRange(10, 100)
        self.intensity_sl.setValue(self.cfg.intensity)
        self.intensity_sl.valueChanged.connect(self._on_sliders_changed)

        self.speed_sl = QSlider(Qt.Orientation.Horizontal)
        self.speed_sl.setRange(20, 100)
        self.speed_sl.setValue(self.cfg.speed)
        self.speed_sl.valueChanged.connect(self._on_sliders_changed)

        self.wind_sl = QSlider(Qt.Orientation.Horizontal)
        self.wind_sl.setRange(-100, 100)
        self.wind_sl.setValue(self.cfg.wind)
        self.wind_sl.valueChanged.connect(self._on_sliders_changed)

        for r, (lbl, sl, val) in enumerate([
            (self.lbl_intensity, self.intensity_sl, self.intensity_val),
            (self.lbl_speed, self.speed_sl, self.speed_val),
            (self.lbl_wind, self.wind_sl, self.wind_val),
        ]):
            lbl.setMinimumWidth(82)
            val.setMinimumWidth(46)
            val.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            val.setStyleSheet("color: #38BDF8; font-weight: 700;")
            sl_grid.addWidget(lbl, r, 0)
            sl_grid.addWidget(sl, r, 1)
            sl_grid.addWidget(val, r, 2)
        sl_box.addLayout(sl_grid)
        lay.addWidget(sl_card)
        lay.addStretch(1)
        return self._wrap_scroll(page)

    def _build_decor_page(self) -> QWidget:
        page = QWidget()
        page.setObjectName("PageWidget")
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 4, 6, 8)
        lay.setSpacing(10)

        self.lbl_sec_win_snow = QLabel()
        self.lbl_sec_win_snow.setObjectName("SectionTitle")
        lay.addWidget(self.lbl_sec_win_snow)

        self.card_mouse = FeatureToggleCard("🖱️", self.cfg.mouse_interaction, self._on_toggles_changed)
        self.card_tab_ledge = FeatureToggleCard("📑", self.cfg.maximized_tab_ledge, self._on_toggles_changed)
        self.card_win = FeatureToggleCard("🖥️", self.cfg.window_interaction, self._on_toggles_changed)
        self.card_accum = FeatureToggleCard("🏔️", self.cfg.snow_accumulation, self._on_toggles_changed)
        for c in (self.card_mouse, self.card_tab_ledge, self.card_win, self.card_accum):
            lay.addWidget(c)

        lay.addSpacing(6)
        self.lbl_sec_chars = QLabel()
        self.lbl_sec_chars.setObjectName("SectionTitle")
        lay.addWidget(self.lbl_sec_chars)

        self.card_plow = FeatureToggleCard("🚜", self.cfg.show_snowplow, self._on_toggles_changed)
        self.card_snowmen = FeatureToggleCard("⛄", self.cfg.show_snowmen, self._on_toggles_changed)
        self.card_yeti = FeatureToggleCard("🐾", self.cfg.show_yeti, self._on_toggles_changed)
        self.card_train = FeatureToggleCard("🚂", self.cfg.show_train, self._on_toggles_changed)
        self.card_tree = FeatureToggleCard("🎄", self.cfg.show_christmas_tree, self._on_toggles_changed)
        for c in (self.card_plow, self.card_snowmen, self.card_yeti, self.card_train, self.card_tree):
            lay.addWidget(c)

        lay.addStretch(1)
        return self._wrap_scroll(page)

    def _build_wallpaper_page(self) -> QWidget:
        page = QWidget()
        page.setObjectName("PageWidget")
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 4, 6, 8)
        lay.setSpacing(10)

        # Üst Canlı Önizleme + Kontroller
        stage_card = QFrame()
        stage_card.setObjectName("Card")
        st_lay = QHBoxLayout(stage_card)
        st_lay.setContentsMargins(14, 12, 14, 12)
        st_lay.setSpacing(14)

        self.wp_preview = QLabel()
        self.wp_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.wp_preview.setFixedSize(288, 162)
        self.wp_preview.setStyleSheet("background-color: #0B0E17; border-radius: 10px;")
        st_lay.addWidget(self.wp_preview)

        right_col = QVBoxLayout()
        right_col.setSpacing(7)
        self.wp_title_lbl = QLabel("")
        self.wp_title_lbl.setStyleSheet("font-size: 15px; font-weight: 800; color: #FFFFFF;")
        self.wp_desc_lbl = QLabel("")
        self.wp_desc_lbl.setObjectName("Muted")
        self.wp_desc_lbl.setWordWrap(True)
        right_col.addWidget(self.wp_title_lbl)
        right_col.addWidget(self.wp_desc_lbl)

        # Saat slider + Günü oynat
        hr_row = QHBoxLayout()
        self.hour_lbl = QLabel("")
        self.hour_lbl.setStyleSheet("color: #38BDF8; font-weight: 700;")
        hr_row.addWidget(self.hour_lbl)
        hr_row.addStretch(1)
        self.play_day_btn = QPushButton()
        self.play_day_btn.setObjectName("PillBtn")
        self.play_day_btn.clicked.connect(self._toggle_play_day)
        hr_row.addWidget(self.play_day_btn)
        right_col.addLayout(hr_row)

        self.hour_sl = QSlider(Qt.Orientation.Horizontal)
        self.hour_sl.setRange(0, 240)
        self.hour_sl.setValue(int(self.cfg.wallpaper_time_hour * 10))
        self.hour_sl.valueChanged.connect(self._on_hour_slider)
        right_col.addWidget(self.hour_sl)

        # 8 saat ön ayarı (4x2)
        t_grid = QGridLayout()
        t_grid.setSpacing(5)
        self.time_buttons: list[tuple[QPushButton, str, float]] = []
        for idx, (tkey, hr) in enumerate(TIME_KEYS):
            btn = QPushButton()
            btn.setObjectName("PillBtn")
            btn.clicked.connect(lambda _c, h=hr: self._set_preview_hour(h))
            t_grid.addWidget(btn, idx // 4, idx % 4)
            self.time_buttons.append((btn, tkey, hr))
        right_col.addLayout(t_grid)
        st_lay.addLayout(right_col, 1)
        lay.addWidget(stage_card)

        # 6 Gerçek Görselli Tema Kartı (3x2)
        thumb_grid = QGridLayout()
        thumb_grid.setSpacing(8)
        self.theme_cards: dict[str, WallpaperThumbCard] = {}
        for idx, (key, _t, _d, _e, native_hr) in enumerate(WALLPAPER_THEMES):
            thumb_img = render_wallpaper_image(key, native_hr, width=220, height=124)
            card = WallpaperThumbCard(key, QPixmap.fromImage(thumb_img))
            card.setChecked(self.cfg.wallpaper_theme == key)
            card.clicked.connect(lambda _c, k=key: self._select_wallpaper_theme(k))
            thumb_grid.addWidget(card, idx // 3, idx % 3)
            self.theme_cards[key] = card
        lay.addLayout(thumb_grid)

        # Alt Uygulama Barı
        bar_card = QFrame()
        bar_card.setObjectName("Card")
        b_lay = QHBoxLayout(bar_card)
        b_lay.setContentsMargins(14, 10, 14, 10)
        b_lay.setSpacing(10)

        self.wp_auto_toggle = ToggleSwitch(self.cfg.wallpaper_auto_sync)
        self.wp_auto_toggle.toggled.connect(self._on_wp_auto_toggled)
        b_lay.addWidget(self.wp_auto_toggle)

        self.lbl_wp_auto = QLabel()
        self.lbl_wp_auto.setObjectName("Muted")
        b_lay.addWidget(self.lbl_wp_auto, 1)

        self.now_btn = QPushButton()
        self.now_btn.setObjectName("SecondaryBtn")
        self.now_btn.clicked.connect(self._set_now_hour)
        b_lay.addWidget(self.now_btn)

        self.apply_wp_btn = QPushButton()
        self.apply_wp_btn.setObjectName("PrimaryBtn")
        self.apply_wp_btn.clicked.connect(self._apply_wallpaper_now)
        b_lay.addWidget(self.apply_wp_btn)
        lay.addWidget(bar_card)

        self.wp_feedback_lbl = QLabel("")
        self.wp_feedback_lbl.setStyleSheet("color: #6EE7B7; font-weight: 700;")
        self.wp_feedback_lbl.setAlignment(Qt.AlignmentFlag.AlignRight)
        lay.addWidget(self.wp_feedback_lbl)
        lay.addStretch(1)
        return self._wrap_scroll(page)

    def _build_settings_page(self) -> QWidget:
        page = QWidget()
        page.setObjectName("PageWidget")
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 4, 6, 8)
        lay.setSpacing(10)

        # Dil Kartı
        lang_card = QFrame()
        lang_card.setObjectName("FeatureRow")
        lc_lay = QHBoxLayout(lang_card)
        lc_lay.setContentsMargins(14, 12, 14, 12)
        lc_lay.setSpacing(12)
        ic = QLabel("🌐")
        ic.setStyleSheet("font-size: 20px;")
        lc_lay.addWidget(ic)
        self.lbl_lang_card = QLabel()
        self.lbl_lang_card.setStyleSheet("font-size: 13px; font-weight: 700; color: #FFFFFF;")
        lc_lay.addWidget(self.lbl_lang_card, 1)
        self.settings_lang_combo = QComboBox()
        self.settings_lang_combo.setMinimumWidth(160)
        for code, label in LANGUAGES:
            self.settings_lang_combo.addItem(label, code)
        self.settings_lang_combo.currentIndexChanged.connect(self._on_settings_lang_changed)
        lc_lay.addWidget(self.settings_lang_combo)
        lay.addWidget(lang_card)

        self.card_fs = FeatureToggleCard("🎮", self.cfg.pause_on_fullscreen, self._on_toggles_changed)
        self.card_bat = FeatureToggleCard("🔋", self.cfg.battery_saver, self._on_toggles_changed)
        self.card_auto = FeatureToggleCard("🚀", self.cfg.autostart, self._on_toggles_changed)
        for c in (self.card_fs, self.card_bat, self.card_auto):
            lay.addWidget(c)

        # Lisans & Tanıtım Turu Kartı
        lic_card = QFrame()
        lic_card.setObjectName("FeatureRow")
        lic_lay = QHBoxLayout(lic_card)
        lic_lay.setContentsMargins(14, 12, 14, 12)
        lic_lay.setSpacing(12)
        lic_ic = QLabel("🔑")
        lic_ic.setStyleSheet("font-size: 20px;")
        lic_lay.addWidget(lic_ic)
        lic_txt = QVBoxLayout()
        lic_txt.setSpacing(2)
        self.lbl_lic_title = QLabel()
        self.lbl_lic_title.setStyleSheet("font-size: 13px; font-weight: 700; color: #FFFFFF;")
        self.lbl_lic_desc = QLabel()
        self.lbl_lic_desc.setObjectName("Muted")
        lic_txt.addWidget(self.lbl_lic_title)
        lic_txt.addWidget(self.lbl_lic_desc)
        lic_lay.addLayout(lic_txt, 1)

        self.replay_tour_btn = QPushButton()
        self.replay_tour_btn.setObjectName("SecondaryBtn")
        self.replay_tour_btn.clicked.connect(self._open_onboarding_demo)
        lic_lay.addWidget(self.replay_tour_btn)
        lay.addWidget(lic_card)

        # Shopier Mağaza Linkleri Kartı
        shp_card = QFrame()
        shp_card.setObjectName("Card")
        shp_lay = QVBoxLayout(shp_card)
        shp_lay.setContentsMargins(14, 12, 14, 12)
        shp_lay.setSpacing(8)
        self.lbl_shp_title = QLabel("🛒 Shopier Ürün Linkleri")
        self.lbl_shp_title.setObjectName("SectionTitle")
        shp_lay.addWidget(self.lbl_shp_title)

        input_style = (
            "QLineEdit { background-color: #111625; color: #ECF2FF; border: 1px solid #2E3C5E; "
            "border-radius: 8px; padding: 6px 10px; font-size: 12px; }"
            "QLineEdit:focus { border-color: #38BDF8; }"
        )
        self.inp_shopier_1 = QLineEdit(self.cfg.shopier_url_1pc)
        self.inp_shopier_1.setPlaceholderText("1 PC Shopier ürün linki (örn: https://www.shopier.com/12345678)")
        self.inp_shopier_1.setStyleSheet(input_style)
        shp_lay.addWidget(self.inp_shopier_1)

        self.inp_shopier_5 = QLineEdit(self.cfg.shopier_url_5pc)
        self.inp_shopier_5.setPlaceholderText("5 PC Shopier ürün linki (örn: https://www.shopier.com/87654321)")
        self.inp_shopier_5.setStyleSheet(input_style)
        shp_lay.addWidget(self.inp_shopier_5)

        shp_btn_row = QHBoxLayout()
        self.lbl_shp_saved = QLabel("")
        self.lbl_shp_saved.setStyleSheet("color: #6EE7B7; font-size: 12px; font-weight: 600;")
        shp_btn_row.addWidget(self.lbl_shp_saved, 1)
        save_shp_btn = QPushButton("💾 Linkleri Kaydet")
        save_shp_btn.setObjectName("PrimaryBtn")
        save_shp_btn.clicked.connect(self._save_shopier_links)
        shp_btn_row.addWidget(save_shp_btn)
        shp_lay.addLayout(shp_btn_row)
        lay.addWidget(shp_card)

        lay.addSpacing(8)
        reset_row = QHBoxLayout()
        reset_row.addStretch(1)
        self.reset_btn = QPushButton()
        self.reset_btn.setObjectName("SecondaryBtn")
        self.reset_btn.clicked.connect(self._reset_defaults)
        reset_row.addWidget(self.reset_btn)
        lay.addLayout(reset_row)
        lay.addStretch(1)
        return self._wrap_scroll(page)

    def _build_tray(self) -> None:
        self.tray = QSystemTrayIcon(self.app_icon, self)
        self.tray_menu = QMenu()
        self.tray_open_act = QAction(self)
        self.tray_open_act.triggered.connect(self.show_and_raise)
        self.tray_menu.addAction(self.tray_open_act)

        self.tray_eff_menu = self.tray_menu.addMenu("")
        self.tray_eff_actions: dict[str, QAction] = {}
        for key, emoji, _tk, _dk in EFFECT_META:
            a = QAction(self)
            a.triggered.connect(lambda _c, k=key: self._select_effect(k))
            self.tray_eff_menu.addAction(a)
            self.tray_eff_actions[key] = a
        self.tray_off_act = QAction(self)
        self.tray_off_act.triggered.connect(lambda: self._select_effect("none"))
        self.tray_eff_menu.addAction(self.tray_off_act)

        self.tray_pause_act = QAction(self)
        self.tray_pause_act.triggered.connect(self._toggle_pause)
        self.tray_menu.addAction(self.tray_pause_act)

        self.tray_clear_act = QAction(self)
        self.tray_clear_act.triggered.connect(self.overlay.clear_snow)
        self.tray_menu.addAction(self.tray_clear_act)

        self.tray_menu.addSeparator()
        self.tray_quit_act = QAction(self)
        self.tray_quit_act.triggered.connect(self._quit_app)
        self.tray_menu.addAction(self.tray_quit_act)

        self.tray.setContextMenu(self.tray_menu)
        self.tray.activated.connect(self._on_tray_activated)
        self.tray.show()

    # -----------------------------------------------------------------------
    # Canlı Çoklu Dil Güncellemesi
    # -----------------------------------------------------------------------

    def _retranslate_ui(self) -> None:
        self.setWindowTitle(self._t("window_title"))
        self.tray.setToolTip(self._t("window_title"))

        # Dil combo kutularını senkronize et
        for combo in (self.top_lang_combo, self.settings_lang_combo):
            combo.blockSignals(True)
            idx = combo.findData(self.cfg.language)
            if idx >= 0:
                combo.setCurrentIndex(idx)
            combo.blockSignals(False)

        # Kenar çubuğu navigasyonu (& karakterini Qt kısayolu sanmasın diye && yap)
        nav_labels = [
            f"❄️   {self._t('nav_weather')}",
            f"🎄   {self._t('nav_decor')}",
            f"🖼️   {self._t('nav_wallpapers')}",
            f"⚙️   {self._t('nav_settings')}",
        ]
        for btn, txt in zip(self.nav_buttons, nav_labels):
            btn.setText(txt.replace("&", "&&"))

        self._update_header_title()
        self.page_sub_lbl.setText(self._t("subtitle"))

        pause_txt = f"▶  {self._t('resume')}" if self.cfg.paused else f"⏸  {self._t('pause')}"
        self.pause_btn.setText(pause_txt)
        self.hide_btn.setText(self._t("minimize_tray"))
        self.quit_btn.setText(self._t("quit"))

        # Sayfa 1: Hava Efektleri
        self.lbl_sec_main.setText(self._t("sec_main_effect"))
        for key, emoji, tk, dk in EFFECT_META:
            self.effect_buttons[key].setText(f"{emoji}  {self._t(tk)}\n{self._t(dk)}")

        self.lbl_secondary.setText(self._t("secondary_label"))
        self.sec_combo.blockSignals(True)
        self.sec_combo.clear()
        self.sec_combo.addItem(self._t("none"), "none")
        for key, emoji, tk, _dk in EFFECT_META:
            self.sec_combo.addItem(f"{emoji} {self._t(tk)}", key)
        sidx = self.sec_combo.findData(self.cfg.secondary_effect)
        if sidx >= 0:
            self.sec_combo.setCurrentIndex(sidx)
        self.sec_combo.blockSignals(False)

        self.blizzard_btn.setText(f"🌨️ {self._t('blizzard_burst')}")
        self.spawn_ball_btn.setText("⛄ Kartopu Ekle" if self.cfg.language == "tr" else "⛄ Add Snowballs")
        self.clear_snow_btn.setText(f"🧹 {self._t('clear_snow')}")
        self.lbl_sec_physics.setText(self._t("sec_physics"))
        self.lbl_intensity.setText(self._t("intensity"))
        self.lbl_speed.setText(self._t("speed"))
        self.lbl_wind.setText(self._t("wind"))

        # Sayfa 2: Süsler & Karakterler
        self.lbl_sec_win_snow.setText(self._t("sec_window_snow"))
        self.card_mouse.set_texts(self._t("cb_mouse_inter"), self._t("cb_mouse_inter_desc"))
        self.card_tab_ledge.set_texts(self._t("cb_tab_ledge"), self._t("cb_tab_ledge_desc"))
        self.card_win.set_texts(self._t("cb_win_inter"), self._t("cb_win_inter_desc"))
        self.card_accum.set_texts(self._t("cb_accum"), self._t("cb_accum_desc"))

        self.lbl_sec_chars.setText(self._t("sec_characters"))
        self.card_plow.set_texts(self._t("cb_plow"), self._t("cb_plow_desc"))
        self.card_snowmen.set_texts(self._t("cb_snowmen"), self._t("cb_snowmen_desc"))
        self.card_yeti.set_texts(self._t("cb_yeti"), self._t("cb_yeti_desc"))
        self.card_train.set_texts(self._t("cb_train"), self._t("cb_train_desc"))
        self.card_tree.set_texts(self._t("cb_tree"), self._t("cb_tree_desc"))

        # Sayfa 3: Duvar Kâğıtları
        for key, _t, _d, _e, _h in WALLPAPER_THEMES:
            self.theme_cards[key].set_title(self._t(f"theme_{key}"))
        for btn, tkey, _hr in self.time_buttons:
            btn.setText(self._t(tkey))
        self.play_day_btn.setText(
            f"⏸ {self._t('stop_day')}" if self._playing_day else f"▶ {self._t('play_day')}"
        )
        self.lbl_wp_auto.setText(self._t("wp_auto_sync"))
        self.now_btn.setText(f"🕒 {self._t('now_hour')}")
        self.apply_wp_btn.setText(f"🖼️ {self._t('apply_wp')}")

        # Sayfa 4: Sistem
        self.lbl_lang_card.setText(self._t("language_label"))
        self.card_fs.set_texts(self._t("cb_fs"), self._t("cb_fs_desc"))
        self.card_bat.set_texts(self._t("cb_bat"), self._t("cb_bat_desc"))
        self.card_auto.set_texts(self._t("cb_auto"), self._t("cb_auto_desc"))
        plan_txt = (self.cfg.license_plan or "1pc").upper()
        if self.cfg.language == "tr":
            self.lbl_lic_title.setText(f"Aktif Lisans ({plan_txt})")
            self.lbl_lic_desc.setText(self.cfg.license_key or "Henüz lisans girilmedi")
            self.replay_tour_btn.setText("🎬 Tanıtım & Ödeme Ekranı")
        else:
            self.lbl_lic_title.setText(f"Active License ({plan_txt})")
            self.lbl_lic_desc.setText(self.cfg.license_key or "No license key set")
            self.replay_tour_btn.setText("🎬 Replay Welcome Tour")
        self.reset_btn.setText(f"↺ {self._t('reset_defaults')}")

        # Sistem tepsisi menüsü
        self.tray_open_act.setText(f"⚙️ {self._t('tray_open')}")
        self.tray_eff_menu.setTitle(f"❄️ {self._t('tray_effects')}")
        for key, emoji, tk, _dk in EFFECT_META:
            self.tray_eff_actions[key].setText(f"{emoji} {self._t(tk)}")
        self.tray_off_act.setText(f"🚫 {self._t('tray_off')}")
        self.tray_pause_act.setText(pause_txt)
        self.tray_clear_act.setText(f"🧹 {self._t('clear_snow')}")
        self.tray_quit_act.setText(f"❌ {self._t('quit')}")

        self._refresh_wallpaper_preview()
        self._update_status_line()

    def _update_header_title(self) -> None:
        idx = self.stack.currentIndex()
        keys = ["nav_weather", "nav_decor", "nav_wallpapers", "nav_settings"]
        self.page_title_lbl.setText(self._t(keys[idx]))

    def _switch_page(self, idx: int) -> None:
        self.stack.setCurrentIndex(idx)
        for i, b in enumerate(self.nav_buttons):
            b.setChecked(i == idx)
        self._update_header_title()

    def _set_language(self, lang_code: str) -> None:
        if lang_code and lang_code != self.cfg.language:
            self.cfg.language = lang_code
            self.cfg.save()
            self._retranslate_ui()

    def _on_top_lang_changed(self) -> None:
        self._set_language(self.top_lang_combo.currentData())

    def _on_settings_lang_changed(self) -> None:
        self._set_language(self.settings_lang_combo.currentData())

    # -----------------------------------------------------------------------
    # Etkileşim & Olay İşleyicileri
    # -----------------------------------------------------------------------

    def show_and_raise(self) -> None:
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def _on_tray_activated(self, reason) -> None:
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            if self.isVisible():
                self.hide()
            else:
                self.show_and_raise()

    def closeEvent(self, event) -> None:
        event.ignore()
        self.hide()
        if not self._first_hide_notified:
            self._first_hide_notified = True
            self.tray.showMessage(
                self._t("tray_hidden_title"),
                self._t("tray_hidden_msg"),
                self.app_icon,
                3500,
            )

    def _select_effect(self, key: str) -> None:
        self.cfg.effect = key
        for k, btn in self.effect_buttons.items():
            btn.setChecked(k == key)
        if key != "none" and self.cfg.paused:
            self._toggle_pause()
        self.cfg.save()
        self._update_status_line()

    def _on_secondary_changed(self) -> None:
        val = self.sec_combo.currentData()
        if val is not None:
            self.cfg.secondary_effect = val
            self.cfg.save()

    def _on_blizzard_clicked(self) -> None:
        if self.cfg.effect != "snow":
            self._select_effect("snow")
        self.overlay.trigger_blizzard()

    def _on_spawn_snowballs(self) -> None:
        if not self.cfg.show_snowmen:
            self.cfg.show_snowmen = True
            self.card_snowmen.toggle.setChecked(True)
            self.cfg.save()
        self.overlay.spawn_snowballs()

    def _save_shopier_links(self) -> None:
        self.cfg.shopier_url_1pc = self.inp_shopier_1.text().strip()
        self.cfg.shopier_url_5pc = self.inp_shopier_5.text().strip()
        self.cfg.save()
        self.lbl_shp_saved.setText("✅ Kaydedildi!" if self.cfg.language == "tr" else "✅ Saved!")
        QTimer.singleShot(3000, lambda: self.lbl_shp_saved.setText(""))

    def _open_onboarding_demo(self) -> None:
        from .onboarding import OnboardingWindow

        self._demo_tour = OnboardingWindow(self.cfg, self.overlay, demo_only=True)
        self._demo_tour.language_changed.connect(self._set_language)
        self._demo_tour.unlocked.connect(self._retranslate_ui)
        self._demo_tour.show()

    def _on_sliders_changed(self) -> None:
        self.cfg.intensity = self.intensity_sl.value()
        self.cfg.speed = self.speed_sl.value()
        self.cfg.wind = self.wind_sl.value()
        self.intensity_val.setText(f"%{self.cfg.intensity}")
        self.speed_val.setText(f"%{self.cfg.speed}")
        self.wind_val.setText(f"{self.cfg.wind:+d}")
        self.cfg.save()

    def _on_toggles_changed(self) -> None:
        self.cfg.mouse_interaction = self.card_mouse.toggle.isChecked()
        self.cfg.maximized_tab_ledge = self.card_tab_ledge.toggle.isChecked()
        self.cfg.window_interaction = self.card_win.toggle.isChecked()
        self.cfg.snow_accumulation = self.card_accum.toggle.isChecked()

        self.cfg.show_snowplow = self.card_plow.toggle.isChecked()
        self.cfg.show_snowmen = self.card_snowmen.toggle.isChecked()
        self.cfg.show_yeti = self.card_yeti.toggle.isChecked()
        self.cfg.show_train = self.card_train.toggle.isChecked()
        self.cfg.show_christmas_tree = self.card_tree.toggle.isChecked()

        self.cfg.pause_on_fullscreen = self.card_fs.toggle.isChecked()
        self.cfg.battery_saver = self.card_bat.toggle.isChecked()

        want_auto = self.card_auto.toggle.isChecked()
        if want_auto != self.cfg.autostart:
            self.cfg.autostart = want_auto
            set_autostart(want_auto, self.vbs_launcher)
        self.cfg.save()

    def _reset_defaults(self) -> None:
        lang = self.cfg.language
        fresh = AppConfig(language=lang)
        for field_name in AppConfig.__dataclass_fields__:
            setattr(self.cfg, field_name, getattr(fresh, field_name))
        self.cfg.save()

        for k, btn in self.effect_buttons.items():
            btn.setChecked(k == self.cfg.effect)
        self.intensity_sl.setValue(self.cfg.intensity)
        self.speed_sl.setValue(self.cfg.speed)
        self.wind_sl.setValue(self.cfg.wind)

        self.card_mouse.toggle.setChecked(self.cfg.mouse_interaction)
        self.card_tab_ledge.toggle.setChecked(self.cfg.maximized_tab_ledge)
        self.card_win.toggle.setChecked(self.cfg.window_interaction)
        self.card_accum.toggle.setChecked(self.cfg.snow_accumulation)
        self.card_plow.toggle.setChecked(self.cfg.show_snowplow)
        self.card_snowmen.toggle.setChecked(self.cfg.show_snowmen)
        self.card_yeti.toggle.setChecked(self.cfg.show_yeti)
        self.card_train.toggle.setChecked(self.cfg.show_train)
        self.card_tree.toggle.setChecked(self.cfg.show_christmas_tree)
        self.card_fs.toggle.setChecked(self.cfg.pause_on_fullscreen)
        self.card_bat.toggle.setChecked(self.cfg.battery_saver)
        self._retranslate_ui()

    def _toggle_pause(self) -> None:
        self.cfg.paused = not self.cfg.paused
        pause_txt = f"▶  {self._t('resume')}" if self.cfg.paused else f"⏸  {self._t('pause')}"
        self.pause_btn.setText(pause_txt)
        self.tray_pause_act.setText(pause_txt)
        self.cfg.save()
        self._update_status_line()

    def _update_status_line(self) -> None:
        if self.cfg.paused:
            self.status_lbl.setStyleSheet("font-size: 11px; color: #FBBF24; font-weight: 700;")
            self.status_lbl.setText(f"●  {self._t('status_paused')}")
        elif self.overlay.auto_paused_fullscreen:
            self.status_lbl.setStyleSheet("font-size: 11px; color: #FBBF24; font-weight: 700;")
            self.status_lbl.setText(f"●  {self._t('status_fullscreen')}")
        else:
            self.status_lbl.setStyleSheet("font-size: 11px; color: #6EE7B7; font-weight: 700;")
            mode = (
                self._t("status_battery")
                if (self.overlay.on_battery and self.cfg.battery_saver)
                else self._t("status_active")
            )
            eff = next((f"{em} {self._t(tk)}" for k, em, tk, _d in EFFECT_META if k == self.cfg.effect), self._t("none"))
            self.status_lbl.setText(f"●  {eff} • {mode}")

    # -----------------------------------------------------------------------
    # Dinamik Duvar Kâğıdı İşlemleri
    # -----------------------------------------------------------------------

    def _select_wallpaper_theme(self, key: str) -> None:
        self.cfg.wallpaper_theme = key
        for k, card in self.theme_cards.items():
            card.setChecked(k == key)
        meta = next((item for item in WALLPAPER_THEMES if item[0] == key), None)
        if meta is not None:
            self._set_preview_hour(meta[4])
            if meta[3] and meta[3] != self.cfg.effect:
                self._select_effect(meta[3])
        else:
            self.cfg.save()
            self._refresh_wallpaper_preview()

    def _set_preview_hour(self, hour: float) -> None:
        self.cfg.wallpaper_time_hour = hour % 24.0
        self.hour_sl.blockSignals(True)
        self.hour_sl.setValue(int(self.cfg.wallpaper_time_hour * 10))
        self.hour_sl.blockSignals(False)
        self.cfg.save()
        self._refresh_wallpaper_preview()

    def _on_hour_slider(self, val: int) -> None:
        self.cfg.wallpaper_time_hour = val / 10.0
        self.cfg.save()
        self._refresh_wallpaper_preview()

    def _set_now_hour(self) -> None:
        now = datetime.datetime.now()
        self._set_preview_hour(now.hour + now.minute / 60.0)

    def _toggle_play_day(self) -> None:
        self._playing_day = not self._playing_day
        if self._playing_day:
            self.play_day_btn.setText(f"⏸ {self._t('stop_day')}")
            self._day_anim_timer.start(80)
        else:
            self.play_day_btn.setText(f"▶ {self._t('play_day')}")
            self._day_anim_timer.stop()

    def _step_day_preview(self) -> None:
        self._set_preview_hour((self.cfg.wallpaper_time_hour + 0.18) % 24.0)

    def _refresh_wallpaper_preview(self) -> None:
        img = render_wallpaper_image(
            self.cfg.wallpaper_theme,
            self.cfg.wallpaper_time_hour,
            width=288,
            height=162,
        )
        self.wp_preview.setPixmap(QPixmap.fromImage(img))
        self.wp_title_lbl.setText(self._t(f"theme_{self.cfg.wallpaper_theme}"))
        self.wp_desc_lbl.setText(self._t(f"theme_{self.cfg.wallpaper_theme}_desc"))
        self.hour_lbl.setText(f"{self._t('wp_time')}: {format_hour_label(self.cfg.wallpaper_time_hour)}")

    def _apply_wallpaper_now(self) -> None:
        screen = QGuiApplication.primaryScreen()
        size = screen.size()
        dpr = screen.devicePixelRatio()
        w = max(1280, int(size.width() * dpr))
        h = max(720, int(size.height() * dpr))
        out_path = generate_and_save_wallpaper(
            self.cfg.wallpaper_theme,
            self.cfg.wallpaper_time_hour,
            width=w,
            height=h,
        )
        ok = set_windows_wallpaper(out_path)
        if ok:
            self.wp_feedback_lbl.setText(
                f"✅ {self._t('wp_applied')} ({w}×{h}, {format_hour_label(self.cfg.wallpaper_time_hour)})"
            )
        else:
            self.wp_feedback_lbl.setText(f"⚠️ {self._t('wp_error')}")
        QTimer.singleShot(5000, lambda: self.wp_feedback_lbl.setText(""))

    def _on_wp_auto_toggled(self, checked: bool) -> None:
        self.cfg.wallpaper_auto_sync = checked
        self.cfg.save()
        if checked:
            self._sync_realtime_wallpaper()

    def _sync_realtime_wallpaper(self) -> None:
        if not self.cfg.wallpaper_auto_sync:
            return
        now = datetime.datetime.now()
        self._set_preview_hour(now.hour + now.minute / 60.0)
        self._apply_wallpaper_now()

    def _quit_app(self) -> None:
        self.cfg.save()
        self.tray.hide()
        self.overlay.close()
        self.quit_requested.emit()
        QApplication.quit()
