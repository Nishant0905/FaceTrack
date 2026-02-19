"""
logs_page.py – Attendance log viewer with search, filter, export, and clear.
"""

import csv
import os
from datetime import date, datetime

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDateEdit,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.database.db_manager import DatabaseManager
from src.utils.logger import get_logger

log = get_logger(__name__)


class LogsPage(QWidget):
    """Attendance logs viewer."""

    def __init__(self, db: DatabaseManager, parent=None):
        super().__init__(parent)
        self.db = db
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 24, 30, 24)
        layout.setSpacing(12)

        header = QLabel("📋  Attendance Logs")
        header.setObjectName("PageHeader")
        layout.addWidget(header)

        # --- Filter row ---
        filter_row = QHBoxLayout()

        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("🔍 Search by name…")
        self.name_input.setMinimumWidth(200)
        self.name_input.textChanged.connect(self.refresh)
        filter_row.addWidget(self.name_input)

        self.date_edit = QDateEdit()
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDate(date.today())
        self.date_edit.setDisplayFormat("yyyy-MM-dd")
        filter_row.addWidget(QLabel("Date:"))
        filter_row.addWidget(self.date_edit)

        self.filter_date_check = QPushButton("Filter by Date")
        self.filter_date_check.setCheckable(True)
        self.filter_date_check.toggled.connect(self.refresh)
        filter_row.addWidget(self.filter_date_check)

        filter_row.addStretch()

        self.refresh_btn = QPushButton("🔄  Refresh")
        self.refresh_btn.clicked.connect(self.refresh)
        filter_row.addWidget(self.refresh_btn)

        layout.addLayout(filter_row)

        # --- Table ---
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(
            ["ID", "Name", "Timestamp", "Camera", "Confidence", "Status"]
        )
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        layout.addWidget(self.table)

        # --- Action buttons ---
        btn_row = QHBoxLayout()

        count_lbl_text = "Showing 0 records"
        self.count_label = QLabel(count_lbl_text)
        btn_row.addWidget(self.count_label)
        btn_row.addStretch()

        export_btn = QPushButton("📥  Export to CSV")
        export_btn.setObjectName("PrimaryButton")
        export_btn.clicked.connect(self._export_csv)
        btn_row.addWidget(export_btn)

        clear_btn = QPushButton("🗑️  Clear All Logs")
        clear_btn.setObjectName("DangerButton")
        clear_btn.clicked.connect(self._clear_logs)
        btn_row.addWidget(clear_btn)

        layout.addLayout(btn_row)

    def refresh(self):
        """Reload table from DB."""
        name = self.name_input.text().strip()
        date_str = ""
        if self.filter_date_check.isChecked():
            date_str = self.date_edit.date().toString("yyyy-MM-dd")

        rows = self.db.get_attendance_logs(name_filter=name, date_filter=date_str)
        self.table.setRowCount(len(rows))

        for r, row in enumerate(rows):
            for c, val in enumerate(row):
                item = QTableWidgetItem(str(val))
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.table.setItem(r, c, item)

        self.count_label.setText(f"Showing {len(rows)} records")

    def _export_csv(self):
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Attendance",
            f"attendance_{datetime.now().strftime('%Y%m%d')}.csv",
            "CSV Files (*.csv)",
        )
        if not path:
            return

        try:
            rows = self.db.get_attendance_logs(limit=100000)
            with open(path, "w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(
                    ["ID", "Name", "Timestamp", "Camera_ID", "Confidence", "Status"]
                )
                writer.writerows(rows)
            QMessageBox.information(
                self, "Export", f"Exported {len(rows)} records to\n{path}"
            )
        except Exception as exc:
            QMessageBox.critical(self, "Export Error", str(exc))

    def _clear_logs(self):
        reply = QMessageBox.warning(
            self,
            "Clear Logs",
            "Are you sure you want to delete ALL attendance logs?\nThis cannot be undone.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.db.clear_attendance()
            self.refresh()
