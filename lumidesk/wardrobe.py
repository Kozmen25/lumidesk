"""Kardan Adam Giydirme Menüsü ('Şık görünüyor!' / 'Looking sharp.' pop-up penceresi)."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

HATS: list[tuple[str, str, str, str]] = [
    ("santa", "🎅", "Noel Şapkası", "Santa Hat"),
    ("tophat", "🎩", "Silindir", "Top Hat"),
    ("crown", "👑", "Taç", "Crown"),
    ("beanie", "🧶", "Bere", "Beanie"),
    ("headphones", "🎧", "Kulaklık", "Headphones"),
    ("antlers", "🦌", "Boynuz", "Antlers"),
    ("elf", "🧝", "Elf", "Elf Hat"),
    ("viking", "⚔️", "Viking", "Viking"),
    ("party", "🎉", "Parti", "Party Hat"),
    ("none", "🚫", "Şapkasız", "No Hat"),
]

SCARVES: list[tuple[str, str, str]] = [
    ("#D63031", "Kırmızı", "Red"),
    ("#27AE60", "Yeşil", "Green"),
    ("#2980B9", "Mavi", "Blue"),
    ("#F39C12", "Altın", "Gold"),
    ("#9B59B6", "Mor", "Purple"),
    ("#E84393", "Pembe", "Pink"),
]

EXTRAS: list[tuple[str, str, str, str]] = [
    ("candy_cane", "🍬", "Şeker Baston", "Candy Cane"),
    ("sunglasses", "🕶️", "Gözlük", "Sunglasses"),
    ("bowtie", "🎀", "Papyon", "Bowtie"),
]


class SnowmanWardrobePopup(QWidget):
    """Videodaki 'Looking sharp.' tarzında kardan adam giydirme açılır penceresi."""

    updated = Signal()
    deleted = Signal(int)

    def __init__(self, snowman, lang: str = "tr", parent=None) -> None:
        super().__init__(parent)
        self.snowman = snowman
        self.lang = lang

        self.setWindowFlags(
            Qt.WindowType.Popup
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedWidth(332)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        card = QFrame()
        card.setStyleSheet(
            "QFrame { background-color: rgba(20, 25, 38, 244); "
            "border: 1px solid rgba(148, 184, 240, 80); border-radius: 16px; }"
            "QLabel { color: #ECF2FF; background: transparent; border: none; }"
            "QPushButton { background-color: rgba(255,255,255,14); color: #E2EBFF; "
            "border: 1px solid rgba(255,255,255,24); border-radius: 10px; padding: 6px 4px; "
            "font-size: 11px; font-weight: 600; }"
            "QPushButton:hover { background-color: rgba(56,189,248,48); border-color: #38BDF8; }"
            "QPushButton:checked { background-color: rgba(37,99,235,180); border: 1px solid #60A5FA; color: #FFFFFF; }"
        )
        lay = QVBoxLayout(card)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(10)

        # Başlık
        hdr = QHBoxLayout()
        title = QLabel("⛄ Şık görünüyor!" if lang == "tr" else "⛄ Looking sharp.")
        title.setStyleSheet("font-size: 15px; font-weight: 800; color: #FFFFFF;")
        hdr.addWidget(title, 1)

        del_btn = QPushButton("🗑️")
        del_btn.setFixedSize(28, 28)
        del_btn.setToolTip("Kardan adamı kaldır" if lang == "tr" else "Remove snowman")
        del_btn.clicked.connect(self._on_delete)
        hdr.addWidget(del_btn)
        lay.addLayout(hdr)

        # Şapkalar (5x2)
        lbl_h = QLabel("Şapka" if lang == "tr" else "Hat")
        lbl_h.setStyleSheet("font-size: 11px; font-weight: 700; color: #94A3B8;")
        lay.addWidget(lbl_h)

        hat_grid = QGridLayout()
        hat_grid.setSpacing(6)
        self.hat_btns: dict[str, QPushButton] = {}
        for idx, (hkey, emoji, tr_name, en_name) in enumerate(HATS):
            btn = QPushButton(f"{emoji}\n{tr_name if lang == 'tr' else en_name}")
            btn.setCheckable(True)
            btn.setChecked(snowman.hat == hkey)
            btn.setFixedHeight(44)
            btn.clicked.connect(lambda _c, k=hkey: self._pick_hat(k))
            hat_grid.addWidget(btn, idx // 5, idx % 5)
            self.hat_btns[hkey] = btn
        lay.addLayout(hat_grid)

        # Atkı rengi
        lbl_s = QLabel("Atkı Rengi" if lang == "tr" else "Scarf Color")
        lbl_s.setStyleSheet("font-size: 11px; font-weight: 700; color: #94A3B8;")
        lay.addWidget(lbl_s)

        sc_row = QHBoxLayout()
        sc_row.setSpacing(8)
        for hex_col, tr_n, en_n in SCARVES:
            btn = QPushButton()
            btn.setFixedSize(36, 26)
            btn.setToolTip(tr_n if lang == "tr" else en_n)
            btn.setStyleSheet(
                f"QPushButton {{ background-color: {hex_col}; border-radius: 8px; "
                f"border: {'2px solid #FFFFFF' if snowman.scarf_hex == hex_col else '1px solid rgba(255,255,255,60)'}; }}"
            )
            btn.clicked.connect(lambda _c, hc=hex_col: self._pick_scarf(hc))
            sc_row.addWidget(btn)
        lay.addLayout(sc_row)

        # Aksesuarlar
        lbl_e = QLabel("Aksesuarlar" if lang == "tr" else "Accessories")
        lbl_e.setStyleSheet("font-size: 11px; font-weight: 700; color: #94A3B8;")
        lay.addWidget(lbl_e)

        ex_row = QHBoxLayout()
        ex_row.setSpacing(6)
        for ekey, emoji, tr_n, en_n in EXTRAS:
            btn = QPushButton(f"{emoji} {tr_n if lang == 'tr' else en_n}")
            btn.setCheckable(True)
            btn.setChecked(getattr(snowman, ekey, False))
            btn.clicked.connect(lambda checked, k=ekey: self._toggle_extra(k, checked))
            ex_row.addWidget(btn)
        lay.addLayout(ex_row)

        outer.addWidget(card)

    def _pick_hat(self, hkey: str) -> None:
        self.snowman.hat = hkey
        for k, b in self.hat_btns.items():
            b.setChecked(k == hkey)
        self.updated.emit()

    def _pick_scarf(self, hex_col: str) -> None:
        self.snowman.scarf_hex = hex_col
        self.updated.emit()
        self.close()

    def _toggle_extra(self, attr: str, checked: bool) -> None:
        setattr(self.snowman, attr, checked)
        self.updated.emit()

    def _on_delete(self) -> None:
        self.deleted.emit(self.snowman.uid)
        self.close()
