"""
dashboard_page.py – Dashboard with stats cards and system info.
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from src.database.db_manager import DatabaseManager
from src.utils.constants import APP_DESCRIPTION, APP_NAME, APP_VERSION


class StatsCard(QFrame):
    """A single statistics card widget."""

    def __init__(self, title: str, value: str, icon: str = "", parent=None):
        super().__init__(parent)
        self.setObjectName("StatsCard")
        self.setFixedHeight(140)
        self.setMinimumWidth(200)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(8)

        # Icon + title row
        header = QHBoxLayout()
        if icon:
            icon_lbl = QLabel(icon)
            icon_lbl.setStyleSheet("font-size: 22px;")
            header.addWidget(icon_lbl)
        title_lbl = QLabel(title)
        title_lbl.setObjectName("CardTitle")
        header.addWidget(title_lbl)
        header.addStretch()
        layout.addLayout(header)

        # Value
        self.value_label = QLabel(value)
        self.value_label.setObjectName("CardValue")
        layout.addWidget(self.value_label)
        layout.addStretch()

    def set_value(self, value: str):
        self.value_label.setText(value)


class DashboardPage(QWidget):
    """Dashboard overview page."""

    def __init__(self, db: DatabaseManager, parent=None):
        super().__init__(parent)
        self.db = db
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 24, 30, 24)
        layout.setSpacing(20)

        # Header
        header = QLabel(f"📊  {APP_NAME} Dashboard")
        header.setObjectName("PageHeader")
        layout.addWidget(header)

        subtitle = QLabel(f"{APP_DESCRIPTION}  •  v{APP_VERSION}")
        subtitle.setObjectName("PageSubtitle")
        layout.addWidget(subtitle)

        # Stats grid
        grid = QGridLayout()
        grid.setSpacing(16)

        self.card_persons = StatsCard("Registered Persons", "0", "👤")
        self.card_images = StatsCard("Total Face Images", "0", "🖼️")
        self.card_today = StatsCard("Today's Attendance", "0", "📝")
        self.card_status = StatsCard("System Status", "Ready", "✅")

        grid.addWidget(self.card_persons, 0, 0)
        grid.addWidget(self.card_images, 0, 1)
        grid.addWidget(self.card_today, 1, 0)
        grid.addWidget(self.card_status, 1, 1)

        layout.addLayout(grid)

        # Quick Info
        info_frame = QFrame()
        info_frame.setObjectName("InfoFrame")
        info_layout = QVBoxLayout(info_frame)
        info_layout.setContentsMargins(20, 16, 20, 16)

        info_title = QLabel("ℹ️  Quick Start Guide")
        info_title.setObjectName("InfoTitle")
        info_layout.addWidget(info_title)

        steps = [
            "1️⃣  Go to <b>Dataset Manager</b> → Add persons with face images",
            "2️⃣  Go to <b>Live Recognition</b> → Click <b>Start Recognition</b>",
            "3️⃣  View attendance records in <b>Attendance Logs</b>",
            "4️⃣  Adjust recognition threshold in <b>Settings</b>",
        ]
        for step in steps:
            lbl = QLabel(step)
            lbl.setWordWrap(True)
            lbl.setStyleSheet("padding: 2px 0;")
            info_layout.addWidget(lbl)

        layout.addWidget(info_frame)
        layout.addStretch()

    def refresh(self):
        """Reload stats from DB."""
        try:
            self.card_persons.set_value(str(self.db.total_persons()))
            self.card_images.set_value(str(self.db.total_embeddings()))
            self.card_today.set_value(str(self.db.get_today_attendance_count()))
            self.card_status.set_value("Ready")
        except Exception:
            self.card_status.set_value("⚠ Error")
