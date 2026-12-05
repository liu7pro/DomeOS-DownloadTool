from __future__ import annotations

import ctypes
import logging
import sys
from logging.handlers import RotatingFileHandler

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication, QIcon
from PySide6.QtWidgets import QApplication

from domeos.config import APP_ID, APP_NAME, APP_VERSION, ORG_NAME, asset_path, log_dir
from domeos.main_window import MainWindow
from domeos.theme import apply_theme


def setup_logging() -> None:
    try:
        handler = RotatingFileHandler(
            log_dir() / "app.log",
            maxBytes=1024 * 1024,
            backupCount=2,
            encoding="utf-8",
        )
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
            handlers=[handler],
        )
    except OSError:
        logging.basicConfig(level=logging.INFO)


def main() -> int:
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "DomeOS.DownloadTool.2"
            )
        except (AttributeError, OSError):
            pass

    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setApplicationName(APP_ID)
    app.setApplicationDisplayName(APP_NAME)
    app.setOrganizationName(ORG_NAME)
    app.setOrganizationDomain("DomeOS")
    app.setApplicationVersion(APP_VERSION)
    app.setWindowIcon(QIcon(str(asset_path("app_icon.ico"))))
    apply_theme(app)
    setup_logging()

    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
