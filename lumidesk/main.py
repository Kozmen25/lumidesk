"""LumiDesk ana giriş noktası (tek örnek + ilk kurulum tanıtım turu & lisans kilidi)."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QApplication

from .config import AppConfig
from .licensing import verify_key_offline
from .onboarding import OnboardingWindow
from .overlay import DesktopOverlay
from .ui import ControlWindow

IPC_SERVER_NAME = "LumiDesk_SingleInstance_v1"


def _notify_running_instance() -> bool:
    sock = QLocalSocket()
    sock.connectToServer(IPC_SERVER_NAME)
    if sock.waitForConnected(250):
        sock.write(b"SHOW")
        sock.flush()
        sock.waitForBytesWritten(250)
        sock.disconnectFromServer()
        return True
    return False


def main(start_minimized: bool = False, force_tour: bool = False) -> int:
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setQuitOnLastWindowClosed(False)

    if _notify_running_instance():
        return 0

    QLocalServer.removeServer(IPC_SERVER_NAME)
    server = QLocalServer()
    server.listen(IPC_SERVER_NAME)

    cfg = AppConfig.load()
    project_root = Path(__file__).resolve().parent.parent
    vbs_launcher = project_root / "LumiDesk.vbs"

    active_windows: list = []

    def get_excluded_hwnds() -> set[int]:
        res: set[int] = set()
        for w in active_windows:
            if w is not None and w.isVisible():
                res.add(int(w.winId()))
        return res

    overlay = DesktopOverlay(cfg, get_excluded_hwnds)
    control = ControlWindow(cfg, overlay, vbs_launcher)
    active_windows.append(control)

    has_valid_license = bool(cfg.license_key) and verify_key_offline(cfg.license_key).valid
    needs_onboarding = force_tour or (not has_valid_license)

    tour_holder: list[OnboardingWindow] = []

    def on_new_ipc() -> None:
        conn = server.nextPendingConnection()
        if conn:
            conn.waitForReadyRead(100)
            conn.close()
            if tour_holder and tour_holder[0].isVisible():
                tour_holder[0].showNormal()
                tour_holder[0].raise_()
                tour_holder[0].activateWindow()
            else:
                control.show_and_raise()

    server.newConnection.connect(on_new_ipc)

    overlay.show()

    if needs_onboarding:
        tour = OnboardingWindow(cfg, overlay)
        tour_holder.append(tour)
        active_windows.append(tour)

        def on_unlocked() -> None:
            control._retranslate_ui()
            control.show_and_raise()

        tour.language_changed.connect(control._set_language)
        tour.unlocked.connect(on_unlocked)
        tour.show()
    else:
        if not start_minimized:
            control.show()

    return app.exec()


if __name__ == "__main__":
    minimized = "--minimized" in sys.argv
    force_tour = "--tour" in sys.argv
    sys.exit(main(start_minimized=minimized, force_tour=force_tour))
