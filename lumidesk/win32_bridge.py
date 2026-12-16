"""Windows Win32 API köprüsü: tıklama geçiren katman, pencere takibi, pil, tam ekran ve duvar kâğıdı."""

from __future__ import annotations

import ctypes
from ctypes import wintypes
from dataclasses import dataclass
from pathlib import Path
import winreg

user32 = ctypes.windll.user32
dwmapi = ctypes.windll.dwmapi
kernel32 = ctypes.windll.kernel32
shell32 = ctypes.windll.shell32

# Window styles
GWL_EXSTYLE = -20
WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_NOACTIVATE = 0x08000000
WS_EX_TOPMOST = 0x00000008

HWND_TOPMOST = -1
SWP_NOMOVE = 0x0002
SWP_NOSIZE = 0x0001
SWP_NOACTIVATE = 0x0010
SWP_SHOWWINDOW = 0x0040

# DWM attributes
DWMWA_EXTENDED_FRAME_BOUNDS = 9
DWMWA_CLOAKED = 14

# SystemParametersInfo
SPI_GETWORKAREA = 0x0030
SPI_SETDESKWALLPAPER = 0x0014
SPIF_UPDATEINIFILE = 0x01
SPIF_SENDCHANGE = 0x02

# Ignored Windows shell / system classes
IGNORED_CLASSES = {
    "Progman",
    "WorkerW",
    "Shell_TrayWnd",
    "Shell_SecondaryTrayWnd",
    "Windows.UI.Core.CoreWindow",
    "ApplicationManager_ImmersiveShellWindow",
    "ForegroundStaging",
    "MultitaskingViewFrame",
    "Xaml_WindowedPopupClass",
    "NotifyIconOverflowWindow",
    "TopLevelWindowForOverflowXamlIsland",
    "EdgeUiInputTopWndClass",
    "NativeHWNDHost",
    "tooltips_class32",
    "DV2ControlHost",
    "MsgrIMEWindowClass",
    "SysShadow",
}


class RECT(ctypes.Structure):
    _fields_ = [
        ("left", wintypes.LONG),
        ("top", wintypes.LONG),
        ("right", wintypes.LONG),
        ("bottom", wintypes.LONG),
    ]


class SYSTEM_POWER_STATUS(ctypes.Structure):
    _fields_ = [
        ("ACLineStatus", ctypes.c_byte),
        ("BatteryFlag", ctypes.c_byte),
        ("BatteryLifePercent", ctypes.c_byte),
        ("SystemStatusFlag", ctypes.c_byte),
        ("BatteryLifeTime", wintypes.DWORD),
        ("BatteryFullLifeTime", wintypes.DWORD),
    ]


@dataclass
class WindowRect:
    hwnd: int
    left: float
    top: float
    right: float
    bottom: float
    z_order: int = 0
    is_maximized: bool = False

    @property
    def width(self) -> float:
        return self.right - self.left

    @property
    def height(self) -> float:
        return self.bottom - self.top


def make_window_clickthrough(hwnd: int) -> None:
    """Pencereyi tamamen tıklama geçirgen (click-through) ve odak çalmayan katman yapar."""
    set_window_clickthrough(hwnd, True)


def set_window_clickthrough(hwnd: int, clickthrough: bool) -> None:
    """Tıklama geçirgenliğini dinamik açıp kapatır (yalnızca kardan adam/kartopu üstünde etkileşim için)."""
    try:
        style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        base = style | WS_EX_LAYERED | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE
        if clickthrough:
            new_style = base | WS_EX_TRANSPARENT
        else:
            new_style = base & ~WS_EX_TRANSPARENT
        if new_style != style:
            user32.SetWindowLongW(hwnd, GWL_EXSTYLE, new_style)
    except Exception:
        pass


def keep_overlay_topmost(hwnd: int) -> None:
    """Katmanın her zaman en üstte kalmasını sağlar (odak çalmadan)."""
    try:
        user32.SetWindowPos(
            hwnd,
            HWND_TOPMOST,
            0,
            0,
            0,
            0,
            SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE,
        )
    except Exception:
        pass


def _is_window_cloaked(hwnd: int) -> bool:
    cloaked = ctypes.c_int(0)
    res = dwmapi.DwmGetWindowAttribute(
        hwnd,
        DWMWA_CLOAKED,
        ctypes.byref(cloaked),
        ctypes.sizeof(cloaked),
    )
    return res == 0 and cloaked.value != 0


def _get_window_rect_physical(hwnd: int) -> RECT | None:
    rect = RECT()
    res = dwmapi.DwmGetWindowAttribute(
        hwnd,
        DWMWA_EXTENDED_FRAME_BOUNDS,
        ctypes.byref(rect),
        ctypes.sizeof(rect),
    )
    if res != 0:
        if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
            return None
    return rect


def _get_class_name(hwnd: int) -> str:
    buf = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, buf, 256)
    return buf.value


def get_visible_windows(
    exclude_hwnds: set[int],
    dpr: float = 1.0,
    screen_w: float = 1920.0,
    screen_h: float = 1080.0,
) -> list[WindowRect]:
    """Masaüstündeki görünür, simge durumunda olmayan ve gizli (cloaked) olmayan pencereleri döndürür."""
    results: list[WindowRect] = []
    scale = max(dpr, 0.5)
    z_counter = [0]

    WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def callback(hwnd: int, _lparam: int) -> bool:
        if hwnd in exclude_hwnds:
            return True
        if not user32.IsWindowVisible(hwnd):
            return True
        if user32.IsIconic(hwnd):
            return True

        # Araç pencereleri ve çok küçük/gizli sistem katmanlarını atla
        ex_style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        if ex_style & WS_EX_TOOLWINDOW:
            return True

        cls_name = _get_class_name(hwnd)
        if cls_name in IGNORED_CLASSES:
            return True

        if _is_window_cloaked(hwnd):
            return True

        # Başlığı olmayan boş katmanları filtrele
        title_len = user32.GetWindowTextLengthW(hwnd)
        if title_len == 0:
            return True

        rect = _get_window_rect_physical(hwnd)
        if rect is None:
            return True

        left = rect.left / scale
        top = rect.top / scale
        right = rect.right / scale
        bottom = rect.bottom / scale
        w = right - left
        h = bottom - top

        # Çok küçük pencereleri veya ekran dışı pencereleri atla
        if w < 140 or h < 80:
            return True
        if right <= 0 or left >= screen_w or bottom <= 0 or top >= screen_h:
            return True

        is_max = (top <= 10 and w >= screen_w * 0.90 and h >= screen_h * 0.80)

        z_counter[0] += 1
        results.append(
            WindowRect(
                hwnd=hwnd,
                left=max(0.0, left),
                top=max(0.0, top),
                right=min(screen_w, right),
                bottom=min(screen_h, bottom),
                z_order=z_counter[0],
                is_maximized=is_max,
            )
        )
        # En üstteki 10 pencere yeterli (performans için)
        return len(results) < 10

    cb = WNDENUMPROC(callback)
    user32.EnumWindows(cb, 0)
    return results


def get_work_area(dpr: float = 1.0) -> tuple[float, float, float, float]:
    """Görev çubuğu hariç çalışma alanını (left, top, right, bottom) mantıksal piksel cinsinden verir."""
    rect = RECT()
    scale = max(dpr, 0.5)
    if user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(rect), 0):
        return (
            rect.left / scale,
            rect.top / scale,
            rect.right / scale,
            rect.bottom / scale,
        )
    return (0.0, 0.0, 1920.0, 1040.0)


def get_cursor_pos(dpr: float = 1.0) -> tuple[float, float]:
    pt = wintypes.POINT()
    scale = max(dpr, 0.5)
    if user32.GetCursorPos(ctypes.byref(pt)):
        return (pt.x / scale, pt.y / scale)
    return (-9999.0, -9999.0)


def is_left_mouse_down() -> bool:
    """Sol fare tuşuna şu an basılı tutulup tutulmadığını kontrol eder (VK_LBUTTON)."""
    try:
        return bool(user32.GetAsyncKeyState(0x01) & 0x8000)
    except Exception:
        return False


def is_fullscreen_app_active(
    exclude_hwnds: set[int],
    dpr: float = 1.0,
    screen_w: float = 1920.0,
    screen_h: float = 1080.0,
) -> bool:
    """Ön plandaki uygulama tam ekran (oyun, film vb.) ise True döner."""
    try:
        fg = user32.GetForegroundWindow()
        if not fg or fg in exclude_hwnds:
            return False
        cls_name = _get_class_name(fg)
        if cls_name in IGNORED_CLASSES:
            return False
        rect = _get_window_rect_physical(fg)
        if rect is None:
            return False
        scale = max(dpr, 0.5)
        w = (rect.right - rect.left) / scale
        h = (rect.bottom - rect.top) / scale
        # Görev çubuğunu bile kaplıyorsa tam ekrandır
        return (
            rect.left / scale <= 2
            and rect.top / scale <= 2
            and w >= screen_w - 4
            and h >= screen_h - 4
        )
    except Exception:
        return False


def is_on_battery() -> bool:
    """Bilgisayar pilde (şarjdan çıkarılmış) çalışıyorsa True döner."""
    try:
        status = SYSTEM_POWER_STATUS()
        if kernel32.GetSystemPowerStatus(ctypes.byref(status)):
            # ACLineStatus: 0 = Offline (pil), 1 = Online (priz), 255 = Bilinmiyor
            return status.ACLineStatus == 0 or status.SystemStatusFlag == 1
    except Exception:
        pass
    return False


def set_windows_wallpaper(image_path: str | Path) -> bool:
    """Windows masaüstü duvar kâğıdını anında günceller."""
    abs_path = str(Path(image_path).resolve())
    try:
        res = user32.SystemParametersInfoW(
            SPI_SETDESKWALLPAPER,
            0,
            abs_path,
            SPIF_UPDATEINIFILE | SPIF_SENDCHANGE,
        )
        return bool(res)
    except Exception:
        return False


AUTOSTART_REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
AUTOSTART_VALUE_NAME = "LumiDesk"


def set_autostart(enabled: bool, vbs_launcher: Path) -> bool:
    """Windows başlangıcına LumiDesk ekler veya kaldırır (.exe ve .vbs uyumlu)."""
    import sys

    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, AUTOSTART_REG_PATH, 0, winreg.KEY_SET_VALUE
        ) as key:
            if enabled:
                if getattr(sys, "frozen", False):
                    cmd = f'"{Path(sys.executable).resolve()}" --minimized'
                else:
                    cmd = f'wscript.exe "{vbs_launcher.resolve()}"'
                winreg.SetValueEx(key, AUTOSTART_VALUE_NAME, 0, winreg.REG_SZ, cmd)
            else:
                try:
                    winreg.DeleteValue(key, AUTOSTART_VALUE_NAME)
                except FileNotFoundError:
                    pass
        return True
    except OSError:
        return False


def is_autostart_enabled() -> bool:
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, AUTOSTART_REG_PATH, 0, winreg.KEY_READ
        ) as key:
            winreg.QueryValueEx(key, AUTOSTART_VALUE_NAME)
            return True
    except OSError:
        return False
