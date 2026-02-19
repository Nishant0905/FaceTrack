"""
main_window.py – Application main window with sidebar navigation,
                 stacked pages, and a modern dark-themed stylesheet.
"""

import os
import shutil

from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from src.database.db_manager import DatabaseManager
from src.gui.dashboard_page import DashboardPage
from src.gui.dataset_page import DatasetPage
from src.gui.logs_page import LogsPage
from src.gui.settings_page import SettingsManager, SettingsPage
from src.gui.webcam_page import WebcamPage
from src.utils.constants import APP_NAME, APP_VERSION, APP_DESCRIPTION
from src.utils.logger import get_logger

log = get_logger(__name__)


# ──────────────────────────────────────────────────────────────────────
# Dark theme stylesheet
# ──────────────────────────────────────────────────────────────────────
DARK_STYLESHEET = """
/* ── Global ── */
QWidget {
    background-color: #0f0f1a;
    color: #e0e0e0;
    font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif;
    font-size: 13px;
}

/* ── Sidebar ── */
#Sidebar {
    background-color: #12122a;
    border-right: 1px solid #2a2a4a;
    min-width: 220px;
    max-width: 220px;
}

#SidebarTitle {
    color: #7c83ff;
    font-size: 18px;
    font-weight: bold;
    padding: 20px 16px 6px 16px;
}

#SidebarSubtitle {
    color: #666;
    font-size: 10px;
    padding: 0 16px 12px 16px;
}

#SidebarButton {
    text-align: left;
    padding: 12px 18px;
    border: none;
    border-radius: 8px;
    margin: 2px 10px;
    color: #aaa;
    font-size: 13px;
    font-weight: 500;
}

#SidebarButton:hover {
    background-color: #1e1e3a;
    color: #ddd;
}

#SidebarButton:checked {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #3a7bd5, stop:1 #6c5ce7);
    color: #ffffff;
    font-weight: bold;
}

/* ── Page headers ── */
#PageHeader {
    font-size: 22px;
    font-weight: bold;
    color: #ffffff;
    padding-bottom: 4px;
}

#PageSubtitle {
    color: #888;
    font-size: 12px;
    padding-bottom: 8px;
}

/* ── Stats Cards ── */
#StatsCard {
    background: #1a1a2e;
    border: 1px solid #2a2a4a;
    border-radius: 12px;
}

#StatsCard:hover {
    border-color: #3a7bd5;
}

#CardTitle {
    font-size: 12px;
    color: #aaa;
    font-weight: 500;
}

#CardValue {
    font-size: 28px;
    font-weight: bold;
    color: #7c83ff;
}

/* ── Info Frame ── */
#InfoFrame {
    background: #1a1a2e;
    border: 1px solid #2a2a4a;
    border-radius: 12px;
}

#InfoTitle {
    font-weight: bold;
    font-size: 14px;
    color: #ddd;
}

/* ── Person Card ── */
#PersonCard {
    background: #1a1a2e;
    border: 1px solid #2a2a4a;
    border-radius: 12px;
}

#PersonCard:hover {
    border-color: #3a7bd5;
    background: #1e1e3a;
}

/* ── Buttons ── */
#PrimaryButton {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #3a7bd5, stop:1 #6c5ce7);
    color: white;
    border: none;
    border-radius: 8px;
    padding: 10px 20px;
    font-weight: bold;
    font-size: 13px;
}

#PrimaryButton:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #4a8be5, stop:1 #7c6cf7);
}

#PrimaryButton:disabled {
    background: #333;
    color: #666;
}

#DangerButton {
    background: #c0392b;
    color: white;
    border: none;
    border-radius: 8px;
    padding: 10px 20px;
    font-weight: bold;
    font-size: 13px;
}

#DangerButton:hover {
    background: #e74c3c;
}

#DangerButton:disabled {
    background: #333;
    color: #666;
}

QPushButton {
    background: #1e1e3a;
    color: #ddd;
    border: 1px solid #3a3a5a;
    border-radius: 8px;
    padding: 8px 16px;
    font-size: 13px;
}

QPushButton:hover {
    background: #2a2a4a;
    border-color: #5a5a7a;
}

QPushButton:disabled {
    background: #1a1a2a;
    color: #555;
    border-color: #2a2a3a;
}

/* ── Inputs ── */
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QDateEdit {
    background: #1e1e3a;
    border: 1px solid #3a3a5a;
    border-radius: 6px;
    padding: 6px 10px;
    color: #ffffff;
    font-size: 13px;
    min-height: 28px;
}

QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {
    border-color: #3a7bd5;
}

/* Force white text inside spin box internal editor */
QSpinBox QLineEdit, QDoubleSpinBox QLineEdit {
    background: transparent;
    border: none;
    color: #ffffff;
    font-size: 13px;
    font-weight: bold;
    padding: 0;
}

/* Spin box up/down buttons */
QSpinBox::up-button, QDoubleSpinBox::up-button,
QSpinBox::down-button, QDoubleSpinBox::down-button {
    background: #2a2a4a;
    border: none;
    width: 20px;
}

QSpinBox::up-button:hover, QDoubleSpinBox::up-button:hover,
QSpinBox::down-button:hover, QDoubleSpinBox::down-button:hover {
    background: #3a7bd5;
}

QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {
    image: none;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-bottom: 5px solid #cccccc;
    width: 0; height: 0;
}

QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {
    image: none;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-top: 5px solid #cccccc;
    width: 0; height: 0;
}

/* ComboBox dropdown arrow */
QComboBox::drop-down {
    background: #2a2a4a;
    border: none;
    width: 24px;
}

QComboBox QAbstractItemView {
    background: #1e1e3a;
    color: #ffffff;
    selection-background-color: #3a7bd5;
    border: 1px solid #3a3a5a;
}

/* ── Group Box ── */
QGroupBox {
    border: 1px solid #2a2a4a;
    border-radius: 10px;
    margin-top: 16px;
    padding: 18px 14px 14px 14px;
    font-weight: bold;
    color: #bbb;
}

QGroupBox::title {
    subcontrol-origin: margin;
    left: 16px;
    padding: 0 8px;
}

/* ── Form labels (inside GroupBox) ── */
QGroupBox QLabel {
    color: #dddddd;
    font-size: 13px;
}

/* ── Table ── */
QTableWidget {
    background: #12122a;
    alternate-background-color: #1a1a2e;
    border: 1px solid #2a2a4a;
    border-radius: 8px;
    gridline-color: #2a2a4a;
    color: #ddd;
}

QHeaderView::section {
    background: #1e1e3a;
    color: #bbb;
    border: none;
    border-bottom: 1px solid #3a3a5a;
    padding: 8px;
    font-weight: bold;
}

QTableWidget::item:selected {
    background: #3a7bd5;
    color: white;
}

/* ── Slider ── */
QSlider::groove:horizontal {
    background: #2a2a4a;
    height: 6px;
    border-radius: 3px;
}

QSlider::handle:horizontal {
    background: #3a7bd5;
    width: 18px;
    margin: -6px 0;
    border-radius: 9px;
}

QSlider::sub-page:horizontal {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #3a7bd5, stop:1 #6c5ce7);
    border-radius: 3px;
}

/* ── Checkbox ── */
QCheckBox {
    spacing: 8px;
    color: #ddd;
}

QCheckBox::indicator {
    width: 18px;
    height: 18px;
    border: 2px solid #3a3a5a;
    border-radius: 4px;
    background: #1a1a2e;
}

QCheckBox::indicator:checked {
    background: #3a7bd5;
    border-color: #3a7bd5;
}

/* ── Progress Bar ── */
QProgressBar {
    background: #1a1a2e;
    border: 1px solid #2a2a4a;
    border-radius: 6px;
    text-align: center;
    color: #ddd;
    height: 22px;
}

QProgressBar::chunk {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #3a7bd5, stop:1 #6c5ce7);
    border-radius: 5px;
}

/* ── ScrollArea ── */
QScrollArea {
    border: none;
}

QScrollBar:vertical {
    background: #12122a;
    width: 8px;
    border-radius: 4px;
}

QScrollBar::handle:vertical {
    background: #3a3a5a;
    border-radius: 4px;
    min-height: 30px;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}

/* ── Status Bar ── */
QStatusBar {
    background: #0a0a18;
    color: #888;
    border-top: 1px solid #2a2a4a;
    font-size: 11px;
    padding: 4px 12px;
}

/* ── Video Feed ── */
#VideoFeed {
    background: #0a0a18;
    border: 2px solid #2a2a4a;
    border-radius: 12px;
}

/* ── Message Box ── */
QMessageBox {
    background: #1a1a2e;
}

QMessageBox QPushButton {
    min-width: 80px;
    padding: 6px 16px;
}
"""


# ──────────────────────────────────────────────────────────────────────
# Sidebar nav button helper
# ──────────────────────────────────────────────────────────────────────
class NavButton(QPushButton):
    """Checkable sidebar navigation button."""

    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self.setObjectName("SidebarButton")
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(40)


# ──────────────────────────────────────────────────────────────────────
# About page (simple)
# ──────────────────────────────────────────────────────────────────────
class AboutPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(16)

        title = QLabel(f"🧠  {APP_NAME}")
        title.setObjectName("PageHeader")
        layout.addWidget(title)

        info_lines = [
            f"<b>Version:</b> {APP_VERSION}",
            f"<b>Description:</b> {APP_DESCRIPTION}",
            "",
            "<b>Technologies:</b>",
            "• PySide6 (Qt for Python)",
            "• OpenCV for webcam capture",
            "• face_recognition (dlib) for face detection & embedding",
            "• SQLite for persistent storage",
            "",
            "<b>Features:</b>",
            "• Multi-face real-time recognition",
            "• Dataset management with face validation",
            "• Attendance logging with cooldown",
            "• Unknown face capture",
            "• Register faces directly from webcam",
            "• Persistent settings",
            "• Dark mode UI",
            "",
            "Built with ❤️ for production-grade face recognition.",
        ]
        for line in info_lines:
            lbl = QLabel(line)
            lbl.setWordWrap(True)
            lbl.setTextFormat(Qt.TextFormat.RichText)
            layout.addWidget(lbl)

        layout.addStretch()


# ──────────────────────────────────────────────────────────────────────
# Main window
# ──────────────────────────────────────────────────────────────────────
class MainWindow(QMainWindow):
    """Application main window with sidebar navigation."""

    def __init__(self, db: DatabaseManager, settings_mgr: SettingsManager):
        super().__init__()
        self.db = db
        self.settings_mgr = settings_mgr

        self.setWindowTitle(f"{APP_NAME} v{APP_VERSION}")
        self.setMinimumSize(1100, 700)
        self.resize(1280, 800)

        # Apply stylesheet
        self.setStyleSheet(DARK_STYLESHEET)

        self._build_ui()
        log.info("Main window initialised")

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # ── Sidebar ──
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(0, 0, 0, 0)
        sidebar_layout.setSpacing(0)

        # Logo / Title
        title = QLabel(f"  🧠 {APP_NAME}")
        title.setObjectName("SidebarTitle")
        sidebar_layout.addWidget(title)

        subtitle = QLabel(f"  v{APP_VERSION}")
        subtitle.setObjectName("SidebarSubtitle")
        sidebar_layout.addWidget(subtitle)

        # Nav buttons
        self.nav_buttons: list[NavButton] = []
        nav_items = [
            ("📊  Dashboard", 0),
            ("📸  Live Recognition", 1),
            ("📂  Dataset Manager", 2),
            ("📋  Attendance Logs", 3),
            ("⚙️  Settings", 4),
            ("ℹ️  About", 5),
        ]
        for label, idx in nav_items:
            btn = NavButton(label)
            btn.clicked.connect(lambda checked, i=idx: self._switch_page(i))
            sidebar_layout.addWidget(btn)
            self.nav_buttons.append(btn)

        sidebar_layout.addStretch()

        # Reset button at bottom of sidebar
        reset_btn = QPushButton("🔁  Reset System")
        reset_btn.setObjectName("DangerButton")
        reset_btn.setStyleSheet(
            reset_btn.styleSheet() + "margin: 10px;"
        )
        reset_btn.clicked.connect(self._reset_system)
        sidebar_layout.addWidget(reset_btn)

        main_layout.addWidget(sidebar)

        # ── Page stack ──
        self.stack = QStackedWidget()
        main_layout.addWidget(self.stack, 1)

        # Create pages
        self.dashboard_page = DashboardPage(self.db)
        self.webcam_page = WebcamPage(self.db, self.settings_mgr)
        self.dataset_page = DatasetPage(self.db)
        self.logs_page = LogsPage(self.db)
        self.settings_page = SettingsPage(self.settings_mgr)
        self.about_page = AboutPage()

        self.stack.addWidget(self.dashboard_page)   # 0
        self.stack.addWidget(self.webcam_page)       # 1
        self.stack.addWidget(self.dataset_page)      # 2
        self.stack.addWidget(self.logs_page)          # 3
        self.stack.addWidget(self.settings_page)      # 4
        self.stack.addWidget(self.about_page)         # 5

        # Connections
        self.dataset_page.dataset_changed.connect(self._on_dataset_changed)
        self.webcam_page.dataset_changed.connect(self._on_dataset_changed)
        self.settings_page.settings_changed.connect(self._on_settings_changed)

        # ── Status bar ──
        status = QStatusBar()
        self.setStatusBar(status)
        status.showMessage(f"{APP_NAME} v{APP_VERSION}  •  Ready")

        # Default page
        self._switch_page(0)

    def _switch_page(self, index: int):
        """Switch the stacked widget and update nav button states."""
        self.stack.setCurrentIndex(index)
        for i, btn in enumerate(self.nav_buttons):
            btn.setChecked(i == index)

        # Refresh data when switching to certain pages
        if index == 0:
            self.dashboard_page.refresh()
        elif index == 2:
            self.dataset_page.refresh()
        elif index == 3:
            self.logs_page.refresh()

    def _on_dataset_changed(self):
        """Refresh dashboard + reload webcam embeddings when dataset changes."""
        self.dashboard_page.refresh()
        self.webcam_page.reload_embeddings()

    def _on_settings_changed(self):
        """React to settings changes."""
        log.info("Settings changed – will apply on next recognition start")

    def _reset_system(self):
        """Factory reset: clear DB, logs, and dataset."""
        reply = QMessageBox.critical(
            self,
            "⚠️  Reset System",
            "This will DELETE all data:\n"
            "• All registered persons\n"
            "• All face embeddings\n"
            "• All attendance logs\n"
            "• All unknown face snapshots\n\n"
            "Are you absolutely sure?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            confirm = QMessageBox.question(
                self,
                "Final Confirmation",
                "Type YES to confirm system reset.\nThis CANNOT be undone.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if confirm == QMessageBox.StandardButton.Yes:
                from src.utils.constants import DATASET_DIR, UNKNOWN_FACES_DIR

                self.webcam_page.stop_recognition()
                self.db.reset_all()

                # Clear dataset folders
                for d in (DATASET_DIR, UNKNOWN_FACES_DIR):
                    if os.path.isdir(d):
                        shutil.rmtree(d)
                        os.makedirs(d, exist_ok=True)

                self.dashboard_page.refresh()
                self.dataset_page.refresh()
                self.logs_page.refresh()
                QMessageBox.information(
                    self, "Reset", "System has been completely reset."
                )

    def closeEvent(self, event):
        """Clean up webcam thread on close."""
        self.webcam_page.cleanup()
        event.accept()

