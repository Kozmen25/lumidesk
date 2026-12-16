"""LumiDesk 10 Adımlı Etkileşimli Tanıtım Turu ve Shopier Lisans / Ödeme Ekranı."""

from __future__ import annotations

import math
import random
import webbrowser

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (
    QColor,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from .config import AppConfig
from .licensing import (
    LICENSE_API_URL,
    PRICE_1PC_TRY,
    PRICE_1PC_USD,
    PRICE_5PC_TRY,
    PRICE_5PC_USD,
    SHOPIER_PRODUCT_URL_1PC,
    SHOPIER_PRODUCT_URL_5PC,
    SUPPORT_URL,
    activate_license_key,
)
from .overlay import DesktopOverlay
from .wallpapers import WALLPAPER_THEMES, render_wallpaper_image

# ---------------------------------------------------------------------------
# Onboarding Çoklu Dil Metinleri (TR, EN, DE, ES, FR)
# ---------------------------------------------------------------------------

ONBOARDING_I18N: dict[str, dict[str, str]] = {
    "tr": {
        "lang_title": "Dilini seç",
        "lang_sub": "İstediğin zaman Ayarlar'dan değiştirebilirsin.",
        "welcome_title": "Merhaba, LumiDesk'e hoş geldin",
        "welcome_sub": "Artık bilgisayarının bir havası var. Kendine sıcak bir şey al,\naltı efekti de sana ekranında canlı gösterelim.",
        "eff_snow_title": "Kar her yere yağar",
        "eff_snow_sub": "Açık pencerelerinin, sekme şeridinin ve görev çubuğunun üstünde birikir.\nFare imlecini karın üstünden geçirip süpürebilir veya pencereyi sallayıp dökebilirsin!",
        "eff_snow_tip": "İpucu: Şu an ekranında canlı kar yağıyor — farenle karı süpürmeyi dene!",
        "eff_rain_title": "Huzurlu bir yağmur",
        "eff_rain_sub": "Yağmur damlaları açık pencerelerinin üstünde sıçrar, arada hafif şimşekler çakar.\nTüm tıklamaların arkadaki pencerelere engelsiz geçer.",
        "eff_leaves_title": "Sonbahar rüzgarı",
        "eff_leaves_sub": "Kızıl ve altın akçaağaç yaprakları ekranında süzülüp kenarlara konar.\nFarenle süpürdüğünde yapraklar neşeyle havalanır.",
        "eff_sakura_title": "Sakura mevsimi",
        "eff_sakura_sub": "Yumuşak pembe kiraz çiçeği yaprakları masana sakinlik katar.\nÇalışırken veya dinlenirken göz yormadan süzülür.",
        "eff_stars_title": "Yıldız yağmuru",
        "eff_stars_sub": "Kayan yıldızlar ekranından süzülür ve pencerelerine değdiğinde\naltın kıvılcımlar saçarak parlar.",
        "eff_fireflies_title": "Gece ateş böcekleri",
        "eff_fireflies_sub": "Yumuşak parlayan ateş böcekleri ekranında dolaşır.\nFare imlecini sabit bıraktığında merakla etrafında toplanırlar.",
        "wp_title": "Duvar kâğıdın, senin kararın",
        "wp_sub": "Her efekt her duvar kâğıdında çalışır, sevdiğin kalsın.\nYa da el boyaması dinamik duvar kâğıtlarımızdan birini tek tıkla koy.",
        "wp_foot": "İçeri girince Duvar Kâğıtları bölümünde bulursun.",
        "pay_title": "Bir kez öde. Sonsuza dek senin.",
        "pay_sub": "Abonelik yok. Tüm efektler, tüm duvar kâğıtları, tüm güncellemeler. Güzel bir kahveden bile ucuz.",
        "best_value": "En avantajlı",
        "once_forever": "bir kez, sonsuza dek senin",
        "feat_1pc": "✓  1 PC",
        "feat_5pc": "✓  En fazla 5 PC",
        "feat_all": "✓  Tüm efektler ve duvar kâğıtları dahil",
        "feat_updates": "✓  Gelecekteki tüm güncellemeler",
        "buy_btn": "{price} • Shopier ile Satın Al",
        "trust_line": "⛄  ♡  Shopier güvencesiyle ödeme • Lisans anahtarın anında e-postana gelir",
        "have_key": "Zaten bir anahtarın var mı?",
        "unlock": "Kilidi aç",
        "help_prefix": "Anahtarını mı kaybettin ya da e-posta gelmedi mi?",
        "help_link": "Yardım al",
        "back": "Geri",
        "next": "İleri",
        "shopier_opened": "Shopier ödeme sayfası tarayıcıda açıldı. Ödeme tamamlanınca anahtarın e-postana gelecek!",
        "err_format": "Geçersiz format. Örnek: LUMI-P1XXX-XXXXX-XXXXX",
        "err_invalid": "Lisans anahtarı doğrulanamadı. Lütfen e-postandaki anahtarı kontrol et.",
        "err_limit": "Bu lisans anahtarı maksimum cihaz limitine ulaşmış.",
        "err_revoked": "Bu lisans anahtarı iptal edilmiş.",
        "unlocked_ok": "Lisans doğrulandı! LumiDesk açılıyor...",
    },
    "en": {
        "lang_title": "Choose your language",
        "lang_sub": "You can change this anytime in Settings.",
        "welcome_title": "Hello, welcome to LumiDesk",
        "welcome_sub": "Your PC finally has weather. Grab something warm,\nand let's preview all six effects live on your screen.",
        "eff_snow_title": "Snow falls everywhere",
        "eff_snow_sub": "Accumulates on your open windows, tab bar, and taskbar.\nSweep your cursor over the snow to brush it off, or shake a window!",
        "eff_snow_tip": "Tip: Live snow is falling right now — try brushing it with your cursor!",
        "eff_rain_title": "Cozy rain on glass",
        "eff_rain_sub": "Raindrops splash off your open windows with subtle lightning.\nEvery click passes straight through to your apps.",
        "eff_leaves_title": "Autumn breeze",
        "eff_leaves_sub": "Crimson and golden maple leaves drift and rest on window edges.\nSweep your mouse across them to scatter them into the air.",
        "eff_sakura_title": "Sakura season",
        "eff_sakura_sub": "Delicate cherry blossom petals float gently across your desktop,\nkeeping your workspace calm and peaceful.",
        "eff_stars_title": "Star shower",
        "eff_stars_sub": "Shooting stars streak across your screen and burst into\ngolden sparks whenever they graze an open window.",
        "eff_fireflies_title": "Twilight fireflies",
        "eff_fireflies_sub": "Warm bioluminescent fireflies drift lazily across your desktop.\nHold your cursor still and watch them gather around!",
        "wp_title": "Your wallpaper, your call",
        "wp_sub": "Every effect works on any wallpaper, keep your favorite.\nOr apply one of our hand-painted adaptive wallpapers in one click.",
        "wp_foot": "You'll find them all inside the Wallpapers tab.",
        "pay_title": "Pay once. Yours forever.",
        "pay_sub": "No subscriptions. All effects, all wallpapers, all future updates. Cheaper than a cozy scarf.",
        "best_value": "Best value",
        "once_forever": "one time, yours forever",
        "feat_1pc": "✓  1 PC",
        "feat_5pc": "✓  Up to 5 PCs",
        "feat_all": "✓  All effects & wallpapers included",
        "feat_updates": "✓  All future updates",
        "buy_btn": "Get for {price} (Shopier)",
        "trust_line": "⛄  ♡  Secure Shopier checkout • License key emailed instantly",
        "have_key": "Already have a key?",
        "unlock": "Unlock",
        "help_prefix": "Lost your key or didn't receive the email?",
        "help_link": "Get help",
        "back": "Back",
        "next": "Next",
        "shopier_opened": "Shopier checkout opened in your browser. Your key will be emailed right after payment!",
        "err_format": "Invalid format. Expected: LUMI-P1XXX-XXXXX-XXXXX",
        "err_invalid": "Could not verify license key. Please double-check your email.",
        "err_limit": "This license key has reached its maximum device limit.",
        "err_revoked": "This license key has been revoked.",
        "unlocked_ok": "License verified! Opening LumiDesk...",
    },
    "de": {
        "lang_title": "Wähle deine Sprache",
        "lang_sub": "Du kannst sie jederzeit in den Einstellungen ändern.",
        "welcome_title": "Hallo, willkommen bei LumiDesk",
        "welcome_sub": "Dein PC hat jetzt echtes Wetter. Mach es dir gemütlich,\nwir zeigen dir alle sechs Effekte live auf deinem Bildschirm.",
        "eff_snow_title": "Schnee überall",
        "eff_snow_sub": "Sammelt sich auf Fenstern, Tabs und der Taskleiste.\nWische den Schnee mit der Maus weg oder schüttle ein Fenster!",
        "eff_snow_tip": "Tipp: Schnee fällt live — probiere das Wegwischen mit der Maus!",
        "eff_rain_title": "Sanfter Regen",
        "eff_rain_sub": "Regentropfen spritzen an Fensterkanten ab, Klicks gehen immer durch.",
        "eff_leaves_title": "Herbstwind",
        "eff_leaves_sub": "Goldene Ahornblätter landen auf Fenstern und wirbeln beim Mauskontakt auf.",
        "eff_sakura_title": "Sakura-Blüte",
        "eff_sakura_sub": "Zarte Kirschblütenblätter schweben friedlich über deinen Desktop.",
        "eff_stars_title": "Sternschnuppen",
        "eff_stars_sub": "Leuchtende Meteore sprühen goldene Funken an Fensterkanten.",
        "eff_fireflies_title": "Glühwürmchen",
        "eff_fireflies_sub": "Sanft leuchtende Glühwürmchen versammeln sich um deinen ruhenden Zeiger.",
        "wp_title": "Dein Hintergrund, deine Wahl",
        "wp_sub": "Jeder Effekt funktioniert auf jedem Hintergrund — oder wähle\neines unserer handgemalten dynamischen Hintergrundbilder.",
        "wp_foot": "Alle Hintergründe findest du im Bereich Hintergründe.",
        "pay_title": "Einmal zahlen. Für immer deins.",
        "pay_sub": "Kein Abo. Alle Effekte, alle Hintergründe, alle Updates.",
        "best_value": "Beste Wahl",
        "once_forever": "einmalig, für immer deins",
        "feat_1pc": "✓  1 PC",
        "feat_5pc": "✓  Bis zu 5 PCs",
        "feat_all": "✓  Alle Effekte & Hintergründe",
        "feat_updates": "✓  Alle zukünftigen Updates",
        "buy_btn": "Für {price} kaufen (Shopier)",
        "trust_line": "⛄  ♡  Sichere Shopier-Zahlung • Schlüssel sofort per E-Mail",
        "have_key": "Hast du schon einen Schlüssel?",
        "unlock": "Freischalten",
        "help_prefix": "Schlüssel verloren oder keine E-Mail erhalten?",
        "help_link": "Hilfe erhalten",
        "back": "Zurück",
        "next": "Weiter",
        "shopier_opened": "Shopier-Checkout im Browser geöffnet. Dein Schlüssel kommt sofort per E-Mail!",
        "err_format": "Ungültiges Format. Beispiel: LUMI-P1XXX-XXXXX-XXXXX",
        "err_invalid": "Lizenzschlüssel ungültig. Bitte E-Mail prüfen.",
        "err_limit": "Maximale Geräteanzahl für diesen Schlüssel erreicht.",
        "err_revoked": "Dieser Schlüssel wurde gesperrt.",
        "unlocked_ok": "Lizenz aktiviert! LumiDesk wird geöffnet...",
    },
    "es": {
        "lang_title": "Elige tu idioma",
        "lang_sub": "Puedes cambiarlo cuando quieras en Ajustes.",
        "welcome_title": "Hola, bienvenido a LumiDesk",
        "welcome_sub": "Tu PC por fin tiene clima propio. Ponte cómodo,\nte mostraremos los seis efectos en vivo en tu pantalla.",
        "eff_snow_title": "Nieve en toda tu pantalla",
        "eff_snow_sub": "Se acumula en ventanas, pestañas y la barra de tareas.\n¡Pasa el cursor sobre la nieve para barrerla o agita una ventana!",
        "eff_snow_tip": "Consejo: ¡La nieve cae en vivo ahora mismo, bárrela con el ratón!",
        "eff_rain_title": "Lluvia relajante",
        "eff_rain_sub": "Las gotas salpican sobre tus ventanas sin bloquear ningún clic.",
        "eff_leaves_title": "Brisa de otoño",
        "eff_leaves_sub": "Hojas de arce se posan en tus ventanas y vuelan al pasar el cursor.",
        "eff_sakura_title": "Temporada Sakura",
        "eff_sakura_sub": "Pétalos rosados de cerezo flotan suavemente en tu escritorio.",
        "eff_stars_title": "Lluvia de estrellas",
        "eff_stars_sub": "Meteoros luminosos lanzan chispas doradas al rozar tus ventanas.",
        "eff_fireflies_title": "Luciérnagas nocturnas",
        "eff_fireflies_sub": "Deja el ratón quieto unos segundos y mira cómo se acercan.",
        "wp_title": "Tu fondo, tu decisión",
        "wp_sub": "Cada efecto funciona con cualquier fondo, o aplica uno de\nnuestros fondos ilustrados adaptativos en un solo clic.",
        "wp_foot": "Los encontrarás todos en la pestaña Fondos Dinámicos.",
        "pay_title": "Paga una vez. Tuyo para siempre.",
        "pay_sub": "Sin suscripciones. Todos los efectos, fondos y actualizaciones futuras.",
        "best_value": "Mejor opción",
        "once_forever": "un solo pago, para siempre",
        "feat_1pc": "✓  1 PC",
        "feat_5pc": "✓  Hasta 5 PCs",
        "feat_all": "✓  Todos los efectos y fondos incluidos",
        "feat_updates": "✓  Todas las actualizaciones futuras",
        "buy_btn": "Comprar por {price} (Shopier)",
        "trust_line": "⛄  ♡  Pago seguro con Shopier • Clave enviada al instante a tu correo",
        "have_key": "¿Ya tienes una clave?",
        "unlock": "Desbloquear",
        "help_prefix": "¿Perdiste tu clave o no llegó el correo?",
        "help_link": "Pedir ayuda",
        "back": "Atrás",
        "next": "Siguiente",
        "shopier_opened": "Shopier abierto en tu navegador. ¡Tu clave llegará al correo al completar el pago!",
        "err_format": "Formato inválido. Ejemplo: LUMI-P1XXX-XXXXX-XXXXX",
        "err_invalid": "Clave inválida. Revisa el correo de compra.",
        "err_limit": "Esta clave alcanzó el límite máximo de PCs.",
        "err_revoked": "Esta clave ha sido revocada.",
        "unlocked_ok": "¡Licencia activada! Abriendo LumiDesk...",
    },
    "fr": {
        "lang_title": "Choisissez votre langue",
        "lang_sub": "Vous pouvez la changer à tout moment dans les Paramètres.",
        "welcome_title": "Bonjour, bienvenue sur LumiDesk",
        "welcome_sub": "Votre PC a enfin sa propre météo. Installez-vous,\ndécouvrons les six effets en direct sur votre écran.",
        "eff_snow_title": "La neige tombe partout",
        "eff_snow_sub": "S'accumule sur vos fenêtres, onglets et barre des tâches.\nBalayez la neige avec la souris ou secouez une fenêtre !",
        "eff_snow_tip": "Astuce : La neige tombe en direct — essayez de la balayer !",
        "eff_rain_title": "Pluie apaisante",
        "eff_rain_sub": "Les gouttes éclaboussent vos fenêtres sans jamais bloquer vos clics.",
        "eff_leaves_title": "Brise d'automne",
        "eff_leaves_sub": "Les feuilles d'érable se posent et tourbillonnent au passage du curseur.",
        "eff_sakura_title": "Saison Sakura",
        "eff_sakura_sub": "De délicats pétales de cerisier flottent doucement sur votre bureau.",
        "eff_stars_title": "Pluie d'étoiles",
        "eff_stars_sub": "Des météores brillants font jaillir des étincelles sur vos fenêtres.",
        "eff_fireflies_title": "Lucioles du soir",
        "eff_fireflies_sub": "Laissez votre souris immobile et regardez-les se rassembler autour !",
        "wp_title": "Votre fond d'écran, votre choix",
        "wp_sub": "Chaque effet fonctionne sur n'importe quel fond, ou appliquez\nl'un de nos fonds illustrés adaptatifs en un clic.",
        "wp_foot": "Retrouvez-les tous dans l'onglet Fonds d'écran.",
        "pay_title": "Payez une fois. À vous pour toujours.",
        "pay_sub": "Sans abonnement. Tous les effets, fonds d'écran et mises à jour inclus.",
        "best_value": "Meilleure offre",
        "once_forever": "une fois, à vous pour toujours",
        "feat_1pc": "✓  1 PC",
        "feat_5pc": "✓  Jusqu'à 5 PCs",
        "feat_all": "✓  Tous les effets et fonds inclus",
        "feat_updates": "✓  Toutes les futures mises à jour",
        "buy_btn": "Obtenir pour {price} (Shopier)",
        "trust_line": "⛄  ♡  Paiement Shopier • Clé de licence envoyée par e-mail instantanément",
        "have_key": "Vous avez déjà une clé ?",
        "unlock": "Déverrouiller",
        "help_prefix": "Clé perdue ou e-mail non reçu ?",
        "help_link": "Obtenir de l'aide",
        "back": "Retour",
        "next": "Suivant",
        "shopier_opened": "Page Shopier ouverte. Votre clé arrivera par e-mail dès le paiement validé !",
        "err_format": "Format invalide. Exemple : LUMI-P1XXX-XXXXX-XXXXX",
        "err_invalid": "Clé introuvable. Vérifiez votre e-mail.",
        "err_limit": "Nombre maximum d'appareils atteint pour cette clé.",
        "err_revoked": "Cette clé a été révoquée.",
        "unlocked_ok": "Licence activée ! Ouverture de LumiDesk...",
    },
}


def _ot(lang: str, key: str) -> str:
    return (ONBOARDING_I18N.get(lang) or ONBOARDING_I18N["tr"]).get(
        key, ONBOARDING_I18N["en"].get(key, key)
    )


# ---------------------------------------------------------------------------
# Vektörel Mascot İkonu & Net Bayrak Çizimleri (Windows Emoji Sorunu Olmadan!)
# ---------------------------------------------------------------------------

def create_mascot_pixmap(size: int = 86) -> QPixmap:
    """LumiDesk'in özgün kristal kar küresi uygulama ikonunu yumuşak çerçeveyle döndürür."""
    from .paths import get_assets_dir

    icon_path = get_assets_dir() / "lumidesk_icon.png"
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    s = float(size)

    if icon_path.exists():
        raw = QPixmap(str(icon_path)).scaled(
            size - 4,
            size - 4,
            Qt.AspectRatioMode.KeepAspectRatioByExpanding,
            Qt.TransformationMode.SmoothTransformation,
        )
        clip = QPainterPath()
        clip.addRoundedRect(QRectF(2, 2, s - 4, s - 4), s * 0.22, s * 0.22)
        p.setClipPath(clip)
        p.drawPixmap(2, 2, raw)
        p.setClipping(False)
        p.setPen(QPen(QColor(180, 225, 255, 110), 1.6))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(QRectF(2, 2, s - 4, s - 4), s * 0.22, s * 0.22)
    p.end()
    return pm


def create_flag_pixmap(code: str, w: int = 58, h: int = 38) -> QPixmap:
    """TR, EN, DE, ES, FR için pürüzsüz yuvarlak köşeli vektörel bayrak çizer."""
    pm = QPixmap(w, h)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    clip = QPainterPath()
    clip.addRoundedRect(QRectF(0, 0, w, h), 6, 6)
    p.setClipPath(clip)
    p.setPen(Qt.PenStyle.NoPen)

    if code == "tr":
        p.fillRect(0, 0, w, h, QColor("#E30A17"))
        p.setBrush(QColor("#FFFFFF"))
        p.drawEllipse(QPointF(w * 0.40, h * 0.50), h * 0.28, h * 0.28)
        p.setBrush(QColor("#E30A17"))
        p.drawEllipse(QPointF(w * 0.46, h * 0.50), h * 0.22, h * 0.22)
        # Yıldız
        star = QPainterPath()
        cx, cy = w * 0.64, h * 0.50
        for i in range(10):
            r = h * (0.13 if i % 2 == 0 else 0.055)
            ang = -math.pi / 2 + i * math.pi / 5
            pt = QPointF(cx + math.cos(ang) * r, cy + math.sin(ang) * r)
            if i == 0:
                star.moveTo(pt)
            else:
                star.lineTo(pt)
        star.closeSubpath()
        p.setBrush(QColor("#FFFFFF"))
        p.drawPath(star)

    elif code == "en":
        # Union Jack
        p.fillRect(0, 0, w, h, QColor("#012169"))
        p.setPen(QPen(QColor("#FFFFFF"), 7))
        p.drawLine(0, 0, w, h)
        p.drawLine(w, 0, 0, h)
        p.setPen(QPen(QColor("#C8102E"), 3))
        p.drawLine(0, 0, w, h)
        p.drawLine(w, 0, 0, h)
        p.setPen(Qt.PenStyle.NoPen)
        p.fillRect(0, int(h * 0.36), w, int(h * 0.28), QColor("#FFFFFF"))
        p.fillRect(int(w * 0.40), 0, int(w * 0.20), h, QColor("#FFFFFF"))
        p.fillRect(0, int(h * 0.42), w, int(h * 0.16), QColor("#C8102E"))
        p.fillRect(int(w * 0.44), 0, int(w * 0.12), h, QColor("#C8102E"))

    elif code == "de":
        p.fillRect(0, 0, w, h // 3, QColor("#111111"))
        p.fillRect(0, h // 3, w, h // 3, QColor("#DD0000"))
        p.fillRect(0, 2 * h // 3, w, h - 2 * (h // 3), QColor("#FFCE00"))

    elif code == "es":
        p.fillRect(0, 0, w, h // 4, QColor("#AA151B"))
        p.fillRect(0, h // 4, w, h // 2, QColor("#F1BF00"))
        p.fillRect(0, 3 * h // 4, w, h - 3 * (h // 4), QColor("#AA151B"))

    elif code == "fr":
        p.fillRect(0, 0, w // 3, h, QColor("#0055A4"))
        p.fillRect(w // 3, 0, w // 3, h, QColor("#FFFFFF"))
        p.fillRect(2 * w // 3, 0, w - 2 * (w // 3), h, QColor("#EF4135"))

    p.end()
    return pm


class LanguageCard(QPushButton):
    """Bayraklı, seçili olduğunda mavi onay rozeti gösteren cam efektli dil kartı."""

    def __init__(self, code: str, native_name: str, parent=None) -> None:
        super().__init__(parent)
        self.code = code
        self.setCheckable(True)
        self.setFixedSize(134, 118)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 14, 10, 12)
        lay.setSpacing(10)
        lay.setAlignment(Qt.AlignmentFlag.AlignCenter)

        flag_lbl = QLabel()
        flag_lbl.setPixmap(create_flag_pixmap(code, 58, 38))
        flag_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        flag_lbl.setStyleSheet("background: transparent;")
        lay.addWidget(flag_lbl)

        name_lbl = QLabel(native_name)
        name_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        name_lbl.setStyleSheet("color: #F1F5F9; font-size: 13px; font-weight: 700; background: transparent;")
        lay.addWidget(name_lbl)

        # Sağ üstte seçili rozeti
        self.check_badge = QLabel("✓", self)
        self.check_badge.setFixedSize(22, 22)
        self.check_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.check_badge.setStyleSheet(
            "background-color: #38BDF8; color: #FFFFFF; border-radius: 11px; font-weight: 900; font-size: 12px;"
        )
        self.check_badge.move(self.width() - 30, 8)
        self.check_badge.hide()

        self.toggled.connect(self._update_style)
        self._update_style(False)

    def _update_style(self, checked: bool) -> None:
        self.check_badge.setVisible(checked)
        if checked:
            self.setStyleSheet(
                "QPushButton { background-color: rgba(56, 114, 196, 130); "
                "border: 2px solid #60A5FA; border-radius: 16px; }"
            )
        else:
            self.setStyleSheet(
                "QPushButton { background-color: rgba(30, 52, 98, 125); "
                "border: 1px solid rgba(148, 184, 240, 40); border-radius: 16px; }"
                "QPushButton:hover { background-color: rgba(44, 76, 136, 145); "
                "border-color: rgba(96, 165, 250, 140); }"
            )


class StepDots(QWidget):
    """Alt ortadaki modern adım noktaları (aktif adım uzun beyaz hap)."""

    def __init__(self, count: int, parent=None) -> None:
        super().__init__(parent)
        self.count = count
        self.current = 0
        self.setFixedHeight(16)
        self.setFixedWidth(count * 16 + 24)

    def set_current(self, idx: int) -> None:
        self.current = idx
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setPen(Qt.PenStyle.NoPen)
        total_w = (self.count - 1) * 14 + 24
        x = (self.width() - total_w) * 0.5
        cy = self.height() * 0.5
        for i in range(self.count):
            if i == self.current:
                p.setBrush(QColor("#FFFFFF"))
                p.drawRoundedRect(QRectF(x, cy - 3.5, 20, 7), 3.5, 3.5)
                x += 26
            else:
                p.setBrush(QColor(255, 255, 255, 78))
                p.drawEllipse(QPointF(x + 3.5, cy), 3.5, 3.5)
                x += 14
        p.end()


# ---------------------------------------------------------------------------
# Ana 10 Adımlı Tanıtım & Shopier Ödeme Penceresi
# ---------------------------------------------------------------------------

EFFECT_TOUR_SLIDES: list[tuple[str, str, str, str]] = [
    ("snow", "❄️", "eff_snow_title", "eff_snow_sub"),
    ("rain", "🌧️", "eff_rain_title", "eff_rain_sub"),
    ("leaves", "🍂", "eff_leaves_title", "eff_leaves_sub"),
    ("sakura", "🌸", "eff_sakura_title", "eff_sakura_sub"),
    ("stars", "✨", "eff_stars_title", "eff_stars_sub"),
    ("fireflies", "💫", "eff_fireflies_title", "eff_fireflies_sub"),
]


class OnboardingWindow(QWidget):
    """Adım adım canlı tanıtım turu + Shopier ödeme & lisans aktivasyon penceresi."""

    unlocked = Signal()
    language_changed = Signal(str)

    def __init__(self, cfg: AppConfig, overlay: DesktopOverlay, demo_only: bool = False) -> None:
        super().__init__()
        self.cfg = cfg
        self.overlay = overlay
        self.demo_only = demo_only  # Ayarlardan "Tanıtımı Tekrar İzle" ile açıldıysa
        self.mascot_pm = create_mascot_pixmap(84)

        self.setWindowTitle("LumiDesk")
        self.setMinimumSize(940, 620)
        self.resize(980, 650)

        # Arka planda süzülen hafif kar taneleri (pencere içi atmosfer)
        self._bg_flakes = [
            [random.uniform(0, 980), random.uniform(0, 650), random.uniform(1.5, 4.2), random.uniform(18, 48), random.uniform(80, 210)]
            for _ in range(55)
        ]
        self._snow_timer = QTimer(self)
        self._snow_timer.timeout.connect(self._tick_bg_snow)
        self._snow_timer.start(30)

        self._build_ui()
        self._retranslate()
        self._go_to(0)

    def _t(self, key: str) -> str:
        return _ot(self.cfg.language, key)

    def _tick_bg_snow(self) -> None:
        w, h = max(1, self.width()), max(1, self.height())
        for f in self._bg_flakes:
            f[1] += f[3] * 0.03
            f[0] += math.sin(f[1] * 0.025) * 0.6
            if f[1] > h + 8:
                f[1] = -8.0
                f[0] = random.uniform(0, w)
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = float(self.width()), float(self.height())

        # Derin kış gecesi lacivert degrade arka plan (ekran görüntülerindeki atmosfer)
        grad = QLinearGradient(0, 0, 0, h)
        grad.setColorAt(0.0, QColor("#091633"))
        grad.setColorAt(0.55, QColor("#0F2450"))
        grad.setColorAt(1.0, QColor("#0A1938"))
        p.fillRect(QRectF(0, 0, w, h), grad)

        # Üst-orta yumuşak ay/kuzey ışığı parıltısı
        glow = QRadialGradient(w * 0.5, h * 0.25, w * 0.52)
        glow.setColorAt(0.0, QColor(56, 132, 230, 38))
        glow.setColorAt(1.0, QColor(15, 36, 80, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(glow)
        p.drawRect(QRectF(0, 0, w, h))

        # Pencere içi yumuşak bokeh kar taneleri
        for fx, fy, fr, _spd, al in self._bg_flakes:
            fg = QRadialGradient(fx, fy, fr * 1.4)
            fg.setColorAt(0.0, QColor(255, 255, 255, int(al)))
            fg.setColorAt(1.0, QColor(220, 238, 255, 0))
            p.setBrush(fg)
            p.drawEllipse(QPointF(fx, fy), fr * 1.4, fr * 1.4)

        p.end()

    # -----------------------------------------------------------------------
    # UI Kurulumu (10 Sayfa)
    # -----------------------------------------------------------------------

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(32, 24, 32, 22)
        root.setSpacing(10)

        self.stack = QStackedWidget()
        self.stack.setStyleSheet("background: transparent;")

        # 0: Dil Seçimi
        self.stack.addWidget(self._build_language_slide())
        # 1: Hoş Geldin
        self.stack.addWidget(self._build_welcome_slide())
        # 2..7: 6 Canlı Efekt Tanıtım Slaytı
        self.effect_slide_widgets: list[tuple[QLabel, QLabel, QLabel | None]] = []
        for eff_key, emoji, _tk, _sk in EFFECT_TOUR_SLIDES:
            self.stack.addWidget(self._build_effect_slide(eff_key, emoji))
        # 8: Duvar Kâğıdı Galerisi
        self.stack.addWidget(self._build_wallpaper_slide())
        # 9: Shopier Ödeme & Lisans Aktivasyon Ekranı
        self.stack.addWidget(self._build_paywall_slide())

        root.addWidget(self.stack, 1)

        # Alt Navigasyon Çubuğu (Geri • Adım Noktaları • İleri)
        nav = QHBoxLayout()
        nav.setContentsMargins(4, 4, 4, 0)

        self.back_btn = QPushButton()
        self.back_btn.setFixedHeight(40)
        self.back_btn.setMinimumWidth(94)
        self.back_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.back_btn.setStyleSheet(
            "QPushButton { background-color: rgba(255,255,255,22); color: #E2EBFF; "
            "border: 1px solid rgba(255,255,255,35); border-radius: 20px; padding: 0 20px; font-weight: 700; font-size: 13px; }"
            "QPushButton:hover { background-color: rgba(255,255,255,40); }"
        )
        self.back_btn.clicked.connect(self._prev_step)
        nav.addWidget(self.back_btn)

        nav.addStretch(1)
        self.dots = StepDots(self.stack.count())
        nav.addWidget(self.dots)
        nav.addStretch(1)

        self.next_btn = QPushButton()
        self.next_btn.setFixedHeight(40)
        self.next_btn.setMinimumWidth(104)
        self.next_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.next_btn.setStyleSheet(
            "QPushButton { background-color: #FFFFFF; color: #0F172A; "
            "border: none; border-radius: 20px; padding: 0 24px; font-weight: 800; font-size: 13px; }"
            "QPushButton:hover { background-color: #E2ECFF; }"
        )
        self.next_btn.clicked.connect(self._next_step)
        nav.addWidget(self.next_btn)

        root.addLayout(nav)

    def _build_language_slide(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.setSpacing(14)

        icon_lbl = QLabel()
        icon_lbl.setPixmap(self.mascot_pm)
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(icon_lbl)

        self.lbl_lang_title = QLabel()
        self.lbl_lang_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_lang_title.setStyleSheet("font-size: 32px; font-weight: 800; color: #FFFFFF;")
        lay.addWidget(self.lbl_lang_title)

        self.lbl_lang_sub = QLabel()
        self.lbl_lang_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_lang_sub.setStyleSheet("font-size: 14px; color: #B6C7E8;")
        lay.addWidget(self.lbl_lang_sub)
        lay.addSpacing(12)

        row = QHBoxLayout()
        row.setSpacing(14)
        row.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lang_cards: dict[str, LanguageCard] = {}
        langs = [
            ("tr", "Türkçe"),
            ("en", "English"),
            ("de", "Deutsch"),
            ("es", "Español"),
            ("fr", "Français"),
        ]
        for code, native in langs:
            card = LanguageCard(code, native)
            card.setChecked(self.cfg.language == code)
            card.clicked.connect(lambda _c, cd=code: self._pick_language(cd))
            row.addWidget(card)
            self.lang_cards[code] = card
        lay.addLayout(row)
        return w

    def _build_welcome_slide(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.setSpacing(16)

        icon_lbl = QLabel()
        icon_lbl.setPixmap(create_mascot_pixmap(104))
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(icon_lbl)

        self.lbl_welcome_title = QLabel()
        self.lbl_welcome_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_welcome_title.setStyleSheet("font-size: 36px; font-weight: 800; color: #FFFFFF;")
        lay.addWidget(self.lbl_welcome_title)

        self.lbl_welcome_sub = QLabel()
        self.lbl_welcome_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_welcome_sub.setStyleSheet("font-size: 16px; color: #C2D4F5; line-height: 1.5;")
        lay.addWidget(self.lbl_welcome_sub)

        # Alt dekoratif sevimli rozetler
        deco = QLabel("⛄    ❄️    🎄    🚂    ✨")
        deco.setAlignment(Qt.AlignmentFlag.AlignCenter)
        deco.setStyleSheet("font-size: 28px; margin-top: 24px;")
        lay.addWidget(deco)
        return w

    def _build_effect_slide(self, eff_key: str, emoji: str) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.setSpacing(14)

        badge = QLabel(emoji)
        badge.setFixedSize(94, 94)
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge.setStyleSheet(
            "font-size: 46px; background-color: rgba(30, 62, 122, 145); "
            "border: 1px solid rgba(147, 197, 253, 80); border-radius: 26px;"
        )
        lay.addWidget(badge, 0, Qt.AlignmentFlag.AlignHCenter)

        title = QLabel()
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 34px; font-weight: 800; color: #FFFFFF;")
        lay.addWidget(title)

        sub = QLabel()
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub.setWordWrap(True)
        sub.setMaximumWidth(640)
        sub.setStyleSheet("font-size: 16px; color: #C6D8FA;")
        lay.addWidget(sub, 0, Qt.AlignmentFlag.AlignHCenter)

        tip_lbl = None
        if eff_key == "snow":
            tip_lbl = QLabel()
            tip_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            tip_lbl.setStyleSheet(
                "background-color: rgba(56, 189, 248, 36); border: 1px solid rgba(56, 189, 248, 120); "
                "color: #E0F2FE; border-radius: 14px; padding: 8px 18px; font-size: 13px; font-weight: 700;"
            )
            lay.addSpacing(8)
            lay.addWidget(tip_lbl, 0, Qt.AlignmentFlag.AlignHCenter)

        self.effect_slide_widgets.append((title, sub, tip_lbl))
        return w

    def _build_wallpaper_slide(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.setSpacing(10)

        self.lbl_wp_title = QLabel()
        self.lbl_wp_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_wp_title.setStyleSheet("font-size: 32px; font-weight: 800; color: #FFFFFF;")
        lay.addWidget(self.lbl_wp_title)

        self.lbl_wp_sub = QLabel()
        self.lbl_wp_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_wp_sub.setStyleSheet("font-size: 15px; color: #BDD1F6;")
        lay.addWidget(self.lbl_wp_sub)
        lay.addSpacing(6)

        grid = QGridLayout()
        grid.setSpacing(14)
        self.wp_gallery_labels: dict[str, QLabel] = {}
        for idx, (key, _t, _d, _e, native_hr) in enumerate(WALLPAPER_THEMES):
            box = QWidget()
            bl = QVBoxLayout(box)
            bl.setContentsMargins(0, 0, 0, 0)
            bl.setSpacing(6)

            img_lbl = QLabel()
            img_lbl.setFixedSize(236, 132)
            img = render_wallpaper_image(key, native_hr, width=236, height=132)
            img_lbl.setPixmap(QPixmap.fromImage(img))
            img_lbl.setStyleSheet(
                "border: 2px solid rgba(255, 255, 255, 95); border-radius: 12px;"
            )
            bl.addWidget(img_lbl, 0, Qt.AlignmentFlag.AlignHCenter)

            cap = QLabel()
            cap.setAlignment(Qt.AlignmentFlag.AlignCenter)
            cap.setStyleSheet("color: #E6EEFF; font-size: 13px; font-weight: 700;")
            bl.addWidget(cap)
            self.wp_gallery_labels[key] = cap
            grid.addWidget(box, idx // 3, idx % 3)

        lay.addLayout(grid)
        lay.addSpacing(4)
        self.lbl_wp_foot = QLabel()
        self.lbl_wp_foot.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_wp_foot.setStyleSheet("font-size: 13px; color: #8BA4D4;")
        lay.addWidget(self.lbl_wp_foot)
        return w

    def _build_paywall_slide(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.setSpacing(10)

        self.lbl_pay_title = QLabel()
        self.lbl_pay_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_pay_title.setStyleSheet("font-size: 32px; font-weight: 800; color: #FFFFFF;")
        lay.addWidget(self.lbl_pay_title)

        self.lbl_pay_sub = QLabel()
        self.lbl_pay_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_pay_sub.setStyleSheet("font-size: 14px; color: #B9CCF0;")
        lay.addWidget(self.lbl_pay_sub)
        lay.addSpacing(6)

        # 2 Fiyat Kartı (1 PC & 5 PC "En avantajlı")
        cards_row = QHBoxLayout()
        cards_row.setSpacing(20)
        cards_row.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Kart 1: 1 PC
        c1 = QFrame()
        c1.setFixedSize(292, 266)
        c1.setStyleSheet(
            "QFrame { background-color: rgba(25, 45, 86, 175); "
            "border: 1px solid rgba(148, 184, 240, 50); border-radius: 18px; }"
        )
        c1_lay = QVBoxLayout(c1)
        c1_lay.setContentsMargins(22, 22, 22, 20)
        c1_lay.setSpacing(6)

        l1_top = QLabel("1 PC")
        l1_top.setAlignment(Qt.AlignmentFlag.AlignCenter)
        l1_top.setStyleSheet("color: #A6BCE6; font-size: 13px; font-weight: 700; border: none; background: transparent;")
        c1_lay.addWidget(l1_top)

        self.lbl_price_1 = QLabel(PRICE_1PC_TRY)
        self.lbl_price_1.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_price_1.setStyleSheet("color: #FFFFFF; font-size: 40px; font-weight: 900; border: none; background: transparent;")
        c1_lay.addWidget(self.lbl_price_1)

        self.lbl_once_1 = QLabel()
        self.lbl_once_1.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_once_1.setStyleSheet("color: #9EB5E0; font-size: 12px; border: none; background: transparent;")
        c1_lay.addWidget(self.lbl_once_1)
        c1_lay.addSpacing(6)

        self.lbl_f1_a = QLabel()
        self.lbl_f1_b = QLabel()
        self.lbl_f1_c = QLabel()
        for fl in (self.lbl_f1_a, self.lbl_f1_b, self.lbl_f1_c):
            fl.setStyleSheet("color: #DCE8FF; font-size: 12px; border: none; background: transparent;")
            c1_lay.addWidget(fl)
        c1_lay.addStretch(1)

        self.btn_buy_1 = QPushButton()
        self.btn_buy_1.setFixedHeight(40)
        self.btn_buy_1.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_buy_1.setStyleSheet(
            "QPushButton { background-color: rgba(255,255,255,26); color: #FFFFFF; "
            "border: 1px solid rgba(255,255,255,40); border-radius: 20px; font-weight: 700; font-size: 13px; }"
            "QPushButton:hover { background-color: rgba(255,255,255,45); }"
        )
        self.btn_buy_1.clicked.connect(lambda: self._open_shopier("1pc"))
        c1_lay.addWidget(self.btn_buy_1)
        cards_row.addWidget(c1)

        # Kart 2: 5 PC (Öne çıkarılan mavi çerçeveli kart)
        c5_wrap = QWidget()
        c5_wrap.setFixedSize(296, 282)
        c5_wrap.setStyleSheet("background: transparent;")

        c5 = QFrame(c5_wrap)
        c5.setGeometry(2, 14, 292, 266)
        c5.setStyleSheet(
            "QFrame { background-color: rgba(28, 54, 106, 200); "
            "border: 2px solid #3B82F6; border-radius: 18px; }"
        )
        c5_lay = QVBoxLayout(c5)
        c5_lay.setContentsMargins(22, 22, 22, 20)
        c5_lay.setSpacing(6)

        l5_top = QLabel("5 PC")
        l5_top.setAlignment(Qt.AlignmentFlag.AlignCenter)
        l5_top.setStyleSheet("color: #93C5FD; font-size: 13px; font-weight: 700; border: none; background: transparent;")
        c5_lay.addWidget(l5_top)

        self.lbl_price_5 = QLabel(PRICE_5PC_TRY)
        self.lbl_price_5.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_price_5.setStyleSheet("color: #FFFFFF; font-size: 40px; font-weight: 900; border: none; background: transparent;")
        c5_lay.addWidget(self.lbl_price_5)

        self.lbl_once_5 = QLabel()
        self.lbl_once_5.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_once_5.setStyleSheet("color: #9EB5E0; font-size: 12px; border: none; background: transparent;")
        c5_lay.addWidget(self.lbl_once_5)
        c5_lay.addSpacing(6)

        self.lbl_f5_a = QLabel()
        self.lbl_f5_b = QLabel()
        self.lbl_f5_c = QLabel()
        for fl in (self.lbl_f5_a, self.lbl_f5_b, self.lbl_f5_c):
            fl.setStyleSheet("color: #E8F1FF; font-size: 12px; border: none; background: transparent;")
            c5_lay.addWidget(fl)
        c5_lay.addStretch(1)

        self.btn_buy_5 = QPushButton()
        self.btn_buy_5.setFixedHeight(40)
        self.btn_buy_5.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_buy_5.setStyleSheet(
            "QPushButton { background-color: #2563EB; color: #FFFFFF; "
            "border: 1px solid #60A5FA; border-radius: 20px; font-weight: 800; font-size: 13px; }"
            "QPushButton:hover { background-color: #3B82F6; }"
        )
        self.btn_buy_5.clicked.connect(lambda: self._open_shopier("5pc"))
        c5_lay.addWidget(self.btn_buy_5)

        # Üstte yüzen "En avantajlı" mavi rozet
        self.badge_best = QLabel(c5_wrap)
        self.badge_best.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.badge_best.setFixedSize(118, 24)
        self.badge_best.move(89, 2)
        self.badge_best.setStyleSheet(
            "background-color: #3B82F6; color: #FFFFFF; border-radius: 12px; font-size: 11px; font-weight: 800;"
        )
        cards_row.addWidget(c5_wrap)
        lay.addLayout(cards_row)

        # Güven satırı
        self.lbl_trust = QLabel()
        self.lbl_trust.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_trust.setStyleSheet("color: #CBD9F5; font-size: 13px; font-weight: 600;")
        lay.addWidget(self.lbl_trust)

        # Lisans anahtarı giriş alanı ("Zaten bir anahtarın var mı?")
        self.lbl_have_key = QLabel()
        self.lbl_have_key.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_have_key.setStyleSheet("color: #9EB5E0; font-size: 12px; margin-top: 2px;")
        lay.addWidget(self.lbl_have_key)

        key_row = QHBoxLayout()
        key_row.setAlignment(Qt.AlignmentFlag.AlignCenter)
        key_row.setSpacing(10)

        self.key_input = QLineEdit()
        self.key_input.setFixedSize(360, 40)
        self.key_input.setPlaceholderText("LUMI-XXXXX-XXXXX-XXXXX")
        if self.cfg.license_key:
            self.key_input.setText(self.cfg.license_key)
        self.key_input.setStyleSheet(
            "QLineEdit { background-color: rgba(255,255,255,18); color: #FFFFFF; "
            "border: 1px solid rgba(148,184,240,65); border-radius: 20px; "
            "padding: 0 18px; font-family: Consolas, monospace; font-size: 13px; letter-spacing: 1px; }"
            "QLineEdit:focus { border: 2px solid #38BDF8; background-color: rgba(255,255,255,28); }"
        )
        self.key_input.returnPressed.connect(self._on_unlock_clicked)
        key_row.addWidget(self.key_input)

        self.btn_unlock = QPushButton()
        self.btn_unlock.setFixedSize(124, 40)
        self.btn_unlock.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_unlock.setStyleSheet(
            "QPushButton { background-color: rgba(255,255,255,28); color: #FFFFFF; "
            "border: 1px solid rgba(255,255,255,48); border-radius: 20px; padding: 0 20px; font-weight: 700; font-size: 13px; }"
            "QPushButton:hover { background-color: #2563EB; border-color: #60A5FA; }"
        )
        self.btn_unlock.clicked.connect(self._on_unlock_clicked)
        key_row.addWidget(self.btn_unlock)
        lay.addLayout(key_row)

        self.lbl_pay_feedback = QLabel("")
        self.lbl_pay_feedback.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_pay_feedback.setStyleSheet("font-size: 12px; font-weight: 700; color: #38BDF8;")
        lay.addWidget(self.lbl_pay_feedback)

        # Yardım bağlantısı
        help_row = QHBoxLayout()
        help_row.setAlignment(Qt.AlignmentFlag.AlignCenter)
        help_row.setSpacing(6)
        self.lbl_help_prefix = QLabel()
        self.lbl_help_prefix.setStyleSheet("color: #8CA3D1; font-size: 12px;")
        help_row.addWidget(self.lbl_help_prefix)

        self.btn_help = QPushButton()
        self.btn_help.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_help.setStyleSheet(
            "QPushButton { background: transparent; border: none; color: #60A5FA; font-size: 12px; font-weight: 700; }"
            "QPushButton:hover { text-decoration: underline; }"
        )
        self.btn_help.clicked.connect(lambda: webbrowser.open(SUPPORT_URL))
        help_row.addWidget(self.btn_help)
        lay.addLayout(help_row)
        return w

    # -----------------------------------------------------------------------
    # Dil, Navigasyon ve Lisans Mantığı
    # -----------------------------------------------------------------------

    def _pick_language(self, code: str) -> None:
        self.cfg.language = code
        self.cfg.save()
        for cd, card in self.lang_cards.items():
            card.blockSignals(True)
            card.setChecked(cd == code)
            card._update_style(cd == code)
            card.blockSignals(False)
        self._retranslate()
        self.language_changed.emit(code)

    def _retranslate(self) -> None:
        self.lbl_lang_title.setText(self._t("lang_title"))
        self.lbl_lang_sub.setText(self._t("lang_sub"))
        self.lbl_welcome_title.setText(self._t("welcome_title"))
        self.lbl_welcome_sub.setText(self._t("welcome_sub"))

        for idx, (_ek, _em, tk, sk) in enumerate(EFFECT_TOUR_SLIDES):
            tl, sl, tip = self.effect_slide_widgets[idx]
            tl.setText(self._t(tk))
            sl.setText(self._t(sk))
            if tip is not None:
                tip.setText(self._t("eff_snow_tip"))

        from .i18n import tr as main_tr

        self.lbl_wp_title.setText(self._t("wp_title"))
        self.lbl_wp_sub.setText(self._t("wp_sub"))
        self.lbl_wp_foot.setText(self._t("wp_foot"))
        for key, lbl in self.wp_gallery_labels.items():
            lbl.setText(main_tr(self.cfg.language, f"theme_{key}"))

        is_tr = self.cfg.language == "tr"
        p1 = PRICE_1PC_TRY if is_tr else PRICE_1PC_USD
        p5 = PRICE_5PC_TRY if is_tr else PRICE_5PC_USD

        self.lbl_pay_title.setText(self._t("pay_title"))
        self.lbl_pay_sub.setText(self._t("pay_sub"))
        self.lbl_price_1.setText(p1)
        self.lbl_price_5.setText(p5)
        self.lbl_once_1.setText(self._t("once_forever"))
        self.lbl_once_5.setText(self._t("once_forever"))
        self.lbl_f1_a.setText(self._t("feat_1pc"))
        self.lbl_f1_b.setText(self._t("feat_all"))
        self.lbl_f1_c.setText(self._t("feat_updates"))
        self.lbl_f5_a.setText(self._t("feat_5pc"))
        self.lbl_f5_b.setText(self._t("feat_all"))
        self.lbl_f5_c.setText(self._t("feat_updates"))
        self.btn_buy_1.setText(self._t("buy_btn").format(price=p1))
        self.btn_buy_5.setText(self._t("buy_btn").format(price=p5))
        self.badge_best.setText(self._t("best_value"))
        self.lbl_trust.setText(self._t("trust_line"))
        self.lbl_have_key.setText(self._t("have_key"))
        self.btn_unlock.setText(self._t("unlock"))
        self.lbl_help_prefix.setText(self._t("help_prefix"))
        self.btn_help.setText(self._t("help_link"))
        self.back_btn.setText(self._t("back"))
        self.next_btn.setText(self._t("next"))

    def _go_to(self, idx: int) -> None:
        idx = max(0, min(self.stack.count() - 1, idx))
        self.stack.setCurrentIndex(idx)
        self.dots.set_current(idx)

        self.back_btn.setVisible(idx > 0)
        is_last = idx == self.stack.count() - 1
        self.next_btn.setVisible(not is_last)

        # Canlı efekt önizleme slaytlarında masaüstündeki gerçek efekti değiştir!
        if 2 <= idx <= 7:
            eff_key = EFFECT_TOUR_SLIDES[idx - 2][0]
            self.cfg.effect = eff_key
            self.cfg.paused = False
        elif idx in (0, 1, 8, 9):
            self.cfg.effect = "snow"
            self.cfg.paused = False

    def _prev_step(self) -> None:
        self._go_to(self.stack.currentIndex() - 1)

    def _next_step(self) -> None:
        self._go_to(self.stack.currentIndex() + 1)

    def _open_shopier(self, plan: str) -> None:
        if plan == "5pc":
            url = self.cfg.shopier_url_5pc.strip() or SHOPIER_PRODUCT_URL_5PC
        else:
            url = self.cfg.shopier_url_1pc.strip() or SHOPIER_PRODUCT_URL_1PC

        if "LUMIDESK_1PC" in url or "LUMIDESK_5PC" in url:
            self.lbl_pay_feedback.setStyleSheet("font-size: 12px; font-weight: 700; color: #FBBF24;")
            msg = (
                "Shopier ürün linki henüz tanımlanmamış! Ayarlar → Shopier Ürün Linkleri bölümünden kendi Shopier ürün URL'ni ekleyebilirsin."
                if self.cfg.language == "tr"
                else "Shopier product URL not configured yet. Add your real Shopier product link in Settings → Shopier Links."
            )
            self.lbl_pay_feedback.setText(f"⚠️ {msg}")
            return

        webbrowser.open(url)
        self.lbl_pay_feedback.setStyleSheet("font-size: 12px; font-weight: 700; color: #38BDF8;")
        self.lbl_pay_feedback.setText(f"🛒 {self._t('shopier_opened')}")

    def _on_unlock_clicked(self) -> None:
        key = self.key_input.text().strip()
        api_url = self.cfg.license_api_url or LICENSE_API_URL
        res = activate_license_key(key, api_url=api_url)
        if res.valid:
            self.cfg.license_key = key.strip().upper()
            self.cfg.license_plan = res.plan
            self.cfg.onboarding_completed = True
            self.cfg.save()
            self.lbl_pay_feedback.setStyleSheet("font-size: 13px; font-weight: 800; color: #6EE7B7;")
            self.lbl_pay_feedback.setText(f"✅ {self._t('unlocked_ok')}")
            QTimer.singleShot(650, self._finish_unlock)
        else:
            err_map = {
                "invalid_format": "err_format",
                "device_limit": "err_limit",
                "revoked": "err_revoked",
            }
            msg_key = err_map.get(res.message, "err_invalid")
            self.lbl_pay_feedback.setStyleSheet("font-size: 12px; font-weight: 700; color: #FDA4AF;")
            self.lbl_pay_feedback.setText(f"⚠️ {self._t(msg_key)}")

    def _finish_unlock(self) -> None:
        self.unlocked.emit()
        self.close()
