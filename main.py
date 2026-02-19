"""
FaceTrack Pro – Real-Time Face Recognition System
==================================================

Entry point: splash screen → database init → encode dataset → main window.

Usage:
    cd FaceTrackPro
    python main.py
"""

import sys
import os

# ── Ensure the project root is on sys.path ──
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from PySide6.QtCore import Qt, QThread, Signal, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication,
    QLabel,
    QProgressBar,
    QSplashScreen,
    QVBoxLayout,
    QWidget,
)

from src.utils.constants import APP_NAME, APP_VERSION
from src.utils.logger import get_logger

log = get_logger("main")


# ──────────────────────────────────────────────────────────────────────
# Startup worker – runs DB init + encoding in background
# ──────────────────────────────────────────────────────────────────────
class StartupWorker(QThread):
    """Runs heavy initialisation in a background thread."""

    progress = Signal(str)   # status message
    finished_startup = Signal(object, object)  # db, settings_mgr

    def run(self):
        try:
            self.progress.emit("Initialising database…")
            from src.database.db_manager import DatabaseManager
            db = DatabaseManager()

            self.progress.emit("Loading settings…")
            from src.gui.settings_page import SettingsManager
            settings_mgr = SettingsManager()

            self.progress.emit("Syncing dataset embeddings…")
            from src.recognition.encoder import encode_dataset
            count = encode_dataset(
                db,
                progress_callback=lambda c, t, m: self.progress.emit(m),
            )
            if count > 0:
                self.progress.emit(f"Encoded {count} new face(s)")
            else:
                self.progress.emit("Embeddings up to date")

            self.progress.emit("Ready!")
            self.finished_startup.emit(db, settings_mgr)

        except Exception as exc:
            log.exception("Startup error")
            self.progress.emit(f"ERROR: {exc}")


# ──────────────────────────────────────────────────────────────────────
# Splash screen widget
# ──────────────────────────────────────────────────────────────────────
class SplashWidget(QWidget):
    """Modern splash screen shown during startup."""

    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)
        self.setFixedSize(480, 300)
        self.setStyleSheet(
            """
            QWidget {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #0f0f1a, stop:1 #1a1a3a);
                border: 2px solid #3a7bd5;
                border-radius: 16px;
            }
            """
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 30, 40, 30)
        layout.setSpacing(12)

        # Title
        title = QLabel(f"🧠  {APP_NAME}")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 28px; font-weight: bold; color: #7c83ff; border: none;")
        layout.addWidget(title)

        # Version
        ver = QLabel(f"v{APP_VERSION}")
        ver.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ver.setStyleSheet("font-size: 13px; color: #888; border: none;")
        layout.addWidget(ver)

        layout.addSpacing(20)

        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)  # indeterminate
        self.progress_bar.setFixedHeight(6)
        self.progress_bar.setStyleSheet(
            """
            QProgressBar {
                background: #1a1a2e;
                border: none;
                border-radius: 3px;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #3a7bd5, stop:1 #6c5ce7);
                border-radius: 3px;
            }
            """
        )
        layout.addWidget(self.progress_bar)

        # Status
        self.status_label = QLabel("Starting up…")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setStyleSheet("font-size: 12px; color: #aaa; border: none;")
        layout.addWidget(self.status_label)

        layout.addStretch()

        # Center on screen
        self._center()

    def _center(self):
        screen = QApplication.primaryScreen()
        if screen:
            geo = screen.geometry()
            x = (geo.width() - self.width()) // 2
            y = (geo.height() - self.height()) // 2
            self.move(x, y)

    def set_status(self, message: str):
        self.status_label.setText(message)


# ──────────────────────────────────────────────────────────────────────
# Application bootstrap
# ──────────────────────────────────────────────────────────────────────
def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)

    # Global font
    font = QFont("Segoe UI", 13)
    font.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
    app.setFont(font)

    # Show splash
    splash = SplashWidget()
    splash.show()

    # Start background init
    worker = StartupWorker()
    worker.progress.connect(splash.set_status)

    main_window = None

    def on_ready(db, settings_mgr):
        nonlocal main_window
        from src.gui.main_window import MainWindow
        main_window = MainWindow(db, settings_mgr)
        main_window.show()
        splash.close()

    worker.finished_startup.connect(on_ready)
    worker.start()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
