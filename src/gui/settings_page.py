"""
settings_page.py – Persistent settings with sliders, checkboxes, spinboxes.

Reads / writes ``config/settings.json``.
"""

import json
import os

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QDoubleSpinBox,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSlider,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from src.utils.constants import DEFAULT_SETTINGS, SETTINGS_PATH
from src.utils.logger import get_logger

log = get_logger(__name__)


class SettingsManager:
    """Load / save settings from JSON file."""

    def __init__(self, path: str = SETTINGS_PATH):
        self.path = path
        self.settings = dict(DEFAULT_SETTINGS)
        self.load()

    def load(self):
        if os.path.isfile(self.path):
            try:
                with open(self.path, "r") as f:
                    data = json.load(f)
                self.settings.update(data)
                log.info("Settings loaded from %s", self.path)
            except (json.JSONDecodeError, OSError) as exc:
                log.warning("Failed to load settings, using defaults: %s", exc)
        else:
            self.save()  # create default file

    def save(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        try:
            with open(self.path, "w") as f:
                json.dump(self.settings, f, indent=4)
            log.info("Settings saved to %s", self.path)
        except OSError as exc:
            log.error("Failed to save settings: %s", exc)

    def get(self, key: str, default=None):
        return self.settings.get(key, default)

    def set(self, key: str, value):
        self.settings[key] = value

    def reset(self):
        self.settings = dict(DEFAULT_SETTINGS)
        self.save()


# ─── Helper: labelled row ────────────────────────────────────────────────
def _make_row(label_text: str, widget, stretch_widget: bool = False):
    """Create a horizontal layout with a left-aligned label and widget."""
    row = QHBoxLayout()
    row.setSpacing(12)
    lbl = QLabel(label_text)
    lbl.setMinimumWidth(180)
    lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
    row.addWidget(lbl)
    if stretch_widget:
        row.addWidget(widget, 1)
    else:
        row.addWidget(widget)
        row.addStretch()
    return row


class SettingsPage(QWidget):
    """Full settings UI page."""

    settings_changed = Signal()

    def __init__(self, settings_mgr: SettingsManager, parent=None):
        super().__init__(parent)
        self.mgr = settings_mgr
        self._build_ui()
        self._load_values()

    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        # Scroll area so everything fits on smaller screens
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        outer.addWidget(scroll)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(40, 28, 40, 28)
        layout.setSpacing(18)
        scroll.setWidget(container)

        header = QLabel("⚙️  Settings")
        header.setObjectName("PageHeader")
        layout.addWidget(header)

        # ── Recognition ──────────────────────────────────────────────
        rec_group = QGroupBox("Recognition")
        rec_vbox = QVBoxLayout(rec_group)
        rec_vbox.setSpacing(14)
        rec_vbox.setContentsMargins(16, 22, 16, 16)

        # Threshold: label + slider + value label
        thresh_row = QHBoxLayout()
        thresh_row.setSpacing(12)
        thresh_lbl = QLabel("Recognition Threshold:")
        thresh_lbl.setMinimumWidth(180)
        thresh_lbl.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        self.threshold_slider = QSlider(Qt.Orientation.Horizontal)
        self.threshold_slider.setRange(10, 90)
        self.threshold_slider.setTickInterval(5)
        self.threshold_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.threshold_value_lbl = QLabel("0.50")
        self.threshold_value_lbl.setMinimumWidth(50)
        self.threshold_value_lbl.setStyleSheet(
            "color: #7c83ff; font-size: 15px; font-weight: bold;"
        )
        self.threshold_slider.valueChanged.connect(
            lambda v: self.threshold_value_lbl.setText(f"{v / 100:.2f}")
        )
        thresh_row.addWidget(thresh_lbl)
        thresh_row.addWidget(self.threshold_slider, 1)
        thresh_row.addWidget(self.threshold_value_lbl)
        rec_vbox.addLayout(thresh_row)

        # Process every N frames
        self.n_frames_spin = QSpinBox()
        self.n_frames_spin.setRange(1, 10)
        self.n_frames_spin.setFixedWidth(100)
        rec_vbox.addLayout(_make_row("Process Every N Frames:", self.n_frames_spin))

        # GPU
        self.gpu_check = QCheckBox("Enable GPU Acceleration (if supported)")
        gpu_row = QHBoxLayout()
        gpu_row.addSpacing(192)
        gpu_row.addWidget(self.gpu_check)
        gpu_row.addStretch()
        rec_vbox.addLayout(gpu_row)

        layout.addWidget(rec_group)

        # ── Camera ───────────────────────────────────────────────────
        cam_group = QGroupBox("Camera")
        cam_vbox = QVBoxLayout(cam_group)
        cam_vbox.setSpacing(14)
        cam_vbox.setContentsMargins(16, 22, 16, 16)

        self.camera_spin = QSpinBox()
        self.camera_spin.setRange(0, 10)
        self.camera_spin.setFixedWidth(100)
        cam_vbox.addLayout(_make_row("Camera Index:", self.camera_spin))

        layout.addWidget(cam_group)

        # ── Display ──────────────────────────────────────────────────
        disp_group = QGroupBox("Display")
        disp_vbox = QVBoxLayout(disp_group)
        disp_vbox.setSpacing(10)
        disp_vbox.setContentsMargins(16, 22, 16, 16)

        self.show_boxes_check = QCheckBox("Show Bounding Boxes")
        self.show_conf_check = QCheckBox("Show Confidence Score")
        self.dark_mode_check = QCheckBox("Dark Mode")
        for cb in (self.show_boxes_check, self.show_conf_check, self.dark_mode_check):
            row = QHBoxLayout()
            row.addSpacing(192)
            row.addWidget(cb)
            row.addStretch()
            disp_vbox.addLayout(row)

        layout.addWidget(disp_group)

        # ── Logging & Unknown Faces ──────────────────────────────────
        log_group = QGroupBox("Logging & Unknown Faces")
        log_vbox = QVBoxLayout(log_group)
        log_vbox.setSpacing(10)
        log_vbox.setContentsMargins(16, 22, 16, 16)

        self.attendance_check = QCheckBox("Enable Attendance Logging")
        self.unknown_check = QCheckBox("Save Unknown Face Snapshots")
        for cb in (self.attendance_check, self.unknown_check):
            row = QHBoxLayout()
            row.addSpacing(192)
            row.addWidget(cb)
            row.addStretch()
            log_vbox.addLayout(row)

        self.cooldown_spin = QSpinBox()
        self.cooldown_spin.setRange(10, 600)
        self.cooldown_spin.setSuffix("  seconds")
        self.cooldown_spin.setFixedWidth(140)
        log_vbox.addLayout(_make_row("Duplicate Log Cooldown:", self.cooldown_spin))

        layout.addWidget(log_group)

        # ── Buttons ──────────────────────────────────────────────────
        btn_row = QHBoxLayout()
        btn_row.addStretch()

        self.save_btn = QPushButton("💾  Save Settings")
        self.save_btn.setObjectName("PrimaryButton")
        self.save_btn.clicked.connect(self._save)
        btn_row.addWidget(self.save_btn)

        self.reset_btn = QPushButton("🔄  Reset to Defaults")
        self.reset_btn.setObjectName("DangerButton")
        self.reset_btn.clicked.connect(self._reset)
        btn_row.addWidget(self.reset_btn)

        layout.addLayout(btn_row)
        layout.addStretch()

    # ── Value I/O ─────────────────────────────────────────────────────
    def _load_values(self):
        s = self.mgr.settings
        thresh = s.get("recognition_threshold", 0.50)
        self.threshold_slider.setValue(int(thresh * 100))
        self.threshold_value_lbl.setText(f"{thresh:.2f}")
        self.n_frames_spin.setValue(s.get("process_every_n_frames", 2))
        self.gpu_check.setChecked(s.get("gpu_acceleration", False))
        self.camera_spin.setValue(s.get("camera_index", 0))
        self.show_boxes_check.setChecked(s.get("show_bounding_boxes", True))
        self.show_conf_check.setChecked(s.get("show_confidence", True))
        self.dark_mode_check.setChecked(s.get("dark_mode", True))
        self.attendance_check.setChecked(s.get("enable_attendance_logging", True))
        self.unknown_check.setChecked(s.get("save_unknown_faces", True))
        self.cooldown_spin.setValue(s.get("duplicate_log_cooldown_seconds", 120))

    def _save(self):
        self.mgr.set("recognition_threshold", self.threshold_slider.value() / 100)
        self.mgr.set("process_every_n_frames", self.n_frames_spin.value())
        self.mgr.set("gpu_acceleration", self.gpu_check.isChecked())
        self.mgr.set("camera_index", self.camera_spin.value())
        self.mgr.set("show_bounding_boxes", self.show_boxes_check.isChecked())
        self.mgr.set("show_confidence", self.show_conf_check.isChecked())
        self.mgr.set("dark_mode", self.dark_mode_check.isChecked())
        self.mgr.set("enable_attendance_logging", self.attendance_check.isChecked())
        self.mgr.set("save_unknown_faces", self.unknown_check.isChecked())
        self.mgr.set("duplicate_log_cooldown_seconds", self.cooldown_spin.value())
        self.mgr.save()
        self.settings_changed.emit()
        QMessageBox.information(self, "Settings", "Settings saved successfully.")

    def _reset(self):
        reply = QMessageBox.question(
            self,
            "Reset Settings",
            "Reset all settings to defaults?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.mgr.reset()
            self._load_values()
            self.settings_changed.emit()
