"""
webcam_page.py – Live webcam recognition page.

Features:
- Start / Stop recognition
- Real-time annotated video feed
- FPS counter
- Capture Unknown face
- Register new person from webcam
- Attendance logging with duplicate cooldown
"""

import os
import time
from datetime import datetime

import cv2
import numpy as np
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from src.database.db_manager import DatabaseManager
from src.gui.settings_page import SettingsManager
from src.recognition.recognizer import RecognitionThread
from src.utils.constants import DATASET_DIR, UNKNOWN_FACES_DIR
from src.utils.file_utils import copy_image_to_dataset, ensure_dir
from src.utils.image_utils import numpy_to_qpixmap
from src.utils.logger import get_logger

log = get_logger(__name__)


class WebcamPage(QWidget):
    """Live webcam recognition page."""

    dataset_changed = Signal()

    def __init__(
        self,
        db: DatabaseManager,
        settings: SettingsManager,
        parent=None,
    ):
        super().__init__(parent)
        self.db = db
        self.settings = settings
        self._rec_thread: RecognitionThread | None = None
        self._last_frame: np.ndarray | None = None
        self._last_results: list = []
        self._log_cooldown: dict = {}  # name → last_log_timestamp
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 24, 30, 24)
        layout.setSpacing(12)

        header = QLabel("📸  Live Recognition")
        header.setObjectName("PageHeader")
        layout.addWidget(header)

        # --- Video feed ---
        self.video_label = QLabel("Camera feed will appear here")
        self.video_label.setObjectName("VideoFeed")
        self.video_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.video_label.setMinimumSize(640, 480)
        self.video_label.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        self.video_label.setStyleSheet(
            "background: #1a1a2e; border-radius: 12px; color: #888; font-size: 16px;"
        )
        layout.addWidget(self.video_label)

        # --- Info bar ---
        info_row = QHBoxLayout()
        self.fps_label = QLabel("FPS: --")
        self.fps_label.setStyleSheet("color: #0f0; font-weight: bold; font-size: 14px;")
        info_row.addWidget(self.fps_label)

        self.status_label = QLabel("⏹  Stopped")
        self.status_label.setStyleSheet("font-size: 13px; color: #aaa;")
        info_row.addWidget(self.status_label)
        info_row.addStretch()

        self.faces_label = QLabel("Faces: 0")
        self.faces_label.setStyleSheet("font-size: 13px; color: #aaa;")
        info_row.addWidget(self.faces_label)
        layout.addLayout(info_row)

        # --- Buttons ---
        btn_row = QHBoxLayout()

        self.start_btn = QPushButton("▶️  Start Recognition")
        self.start_btn.setObjectName("PrimaryButton")
        self.start_btn.clicked.connect(self.start_recognition)
        btn_row.addWidget(self.start_btn)

        self.stop_btn = QPushButton("⏹  Stop Recognition")
        self.stop_btn.setObjectName("DangerButton")
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self.stop_recognition)
        btn_row.addWidget(self.stop_btn)

        btn_row.addStretch()

        self.capture_btn = QPushButton("📷  Capture Unknown")
        self.capture_btn.setEnabled(False)
        self.capture_btn.clicked.connect(self._capture_unknown)
        btn_row.addWidget(self.capture_btn)

        self.register_btn = QPushButton("🧑  Register From Webcam")
        self.register_btn.setEnabled(False)
        self.register_btn.clicked.connect(self._register_from_webcam)
        btn_row.addWidget(self.register_btn)

        layout.addLayout(btn_row)

    # ------------------------------------------------------------------
    # Start / Stop
    # ------------------------------------------------------------------

    def start_recognition(self):
        """Start the recognition thread."""
        embeddings = self.db.get_all_embeddings()
        settings = self.settings.settings

        self._rec_thread = RecognitionThread(
            known_embeddings=embeddings,
            camera_index=settings.get("camera_index", 0),
            threshold=settings.get("recognition_threshold", 0.50),
            process_every_n=settings.get("process_every_n_frames", 2),
            resize_scale=settings.get("frame_resize_scale", 0.25),
            show_boxes=settings.get("show_bounding_boxes", True),
            show_confidence=settings.get("show_confidence", True),
            model="cnn" if settings.get("gpu_acceleration") else "hog",
        )
        self._rec_thread.frame_ready.connect(self._on_frame)
        self._rec_thread.results_ready.connect(self._on_results)
        self._rec_thread.fps_updated.connect(self._on_fps)
        self._rec_thread.error_occurred.connect(self._on_error)
        self._rec_thread.finished.connect(self._on_thread_finished)
        self._rec_thread.start()

        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.capture_btn.setEnabled(True)
        self.register_btn.setEnabled(True)
        self.status_label.setText("🟢  Running")
        log.info("Recognition started")

    def stop_recognition(self):
        """Stop the recognition thread."""
        if self._rec_thread and self._rec_thread.isRunning():
            self._rec_thread.stop()
            self._rec_thread.wait(3000)
        self._on_thread_finished()

    def _on_thread_finished(self):
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.capture_btn.setEnabled(False)
        self.register_btn.setEnabled(False)
        self.status_label.setText("⏹  Stopped")
        self.fps_label.setText("FPS: --")
        self.faces_label.setText("Faces: 0")

    # ------------------------------------------------------------------
    # Signal handlers
    # ------------------------------------------------------------------

    def _on_frame(self, bgr_frame: np.ndarray):
        """Display the annotated frame."""
        self._last_frame = bgr_frame.copy()
        rgb = cv2.cvtColor(bgr_frame, cv2.COLOR_BGR2RGB)
        pixmap = numpy_to_qpixmap(rgb)
        scaled = pixmap.scaled(
            self.video_label.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.video_label.setPixmap(scaled)

    def _on_results(self, results: list):
        """Handle recognition results: log attendance, update UI."""
        self._last_results = results
        self.faces_label.setText(f"Faces: {len(results)}")

        settings = self.settings.settings
        cooldown = settings.get("duplicate_log_cooldown_seconds", 120)
        now = time.time()

        for r in results:
            name = r["name"]
            conf = r["confidence"]

            # --- Attendance logging ---
            if settings.get("enable_attendance_logging", True) and name != "Unknown":
                last = self._log_cooldown.get(name, 0)
                if now - last >= cooldown:
                    self.db.log_attendance(
                        person_name=name,
                        camera_id=settings.get("camera_index", 0),
                        confidence=conf,
                    )
                    self._log_cooldown[name] = now
                    log.info("Logged attendance for %s (%.2f)", name, conf)

            # --- Unknown face snapshot ---
            if (
                name == "Unknown"
                and settings.get("save_unknown_faces", True)
                and self._last_frame is not None
            ):
                last_unk = self._log_cooldown.get("__unknown__", 0)
                if now - last_unk >= 10:  # throttle unknown saves to every 10s
                    self._save_unknown_snapshot()
                    self._log_cooldown["__unknown__"] = now

    def _on_fps(self, fps: float):
        self.fps_label.setText(f"FPS: {fps:.1f}")

    def _on_error(self, msg: str):
        log.error("Recognition error: %s", msg)
        QMessageBox.critical(self, "Camera Error", msg)
        self._on_thread_finished()

    # ------------------------------------------------------------------
    # Capture / Register
    # ------------------------------------------------------------------

    def _save_unknown_snapshot(self):
        """Save current frame as unknown face snapshot."""
        if self._last_frame is None:
            return
        ensure_dir(UNKNOWN_FACES_DIR)
        ts = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        path = os.path.join(UNKNOWN_FACES_DIR, f"unknown_{ts}.jpg")
        cv2.imwrite(path, self._last_frame)
        log.info("Saved unknown snapshot: %s", path)

    def _capture_unknown(self):
        """Manual capture of current frame as unknown face."""
        if self._last_frame is None:
            QMessageBox.warning(self, "No Frame", "No camera frame available.")
            return
        self._save_unknown_snapshot()
        QMessageBox.information(self, "Captured", "Unknown face snapshot saved.")

    def _register_from_webcam(self):
        """Capture current frame, ask for name, register to dataset."""
        if self._last_frame is None:
            QMessageBox.warning(self, "No Frame", "No camera frame available.")
            return

        name, ok = QInputDialog.getText(
            self, "Register Person", "Enter the person's name:"
        )
        if not ok or not name.strip():
            return
        name = name.strip()

        # Save temp image
        ensure_dir(DATASET_DIR)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        temp_path = os.path.join(DATASET_DIR, f"_temp_{ts}.jpg")
        cv2.imwrite(temp_path, self._last_frame)

        # Copy to dataset
        dst = copy_image_to_dataset(temp_path, name)
        if dst:
            from src.recognition.encoder import compute_embedding
            from src.utils.image_utils import load_image_rgb

            img = load_image_rgb(dst)
            if img is not None:
                emb = compute_embedding(img)
                if emb is not None:
                    pid = self.db.add_person(name)
                    self.db.add_embedding(pid, dst, emb)

                    # Hot-reload embeddings into thread
                    if self._rec_thread and self._rec_thread.isRunning():
                        self._rec_thread.update_embeddings(
                            self.db.get_all_embeddings()
                        )

                    QMessageBox.information(
                        self,
                        "Registered",
                        f"'{name}' registered and ready for recognition.",
                    )
                    self.dataset_changed.emit()
                else:
                    QMessageBox.warning(
                        self, "No Face", "Could not detect a face in the captured frame."
                    )
            else:
                QMessageBox.warning(self, "Error", "Failed to read saved image.")
        # Clean up temp
        try:
            os.remove(temp_path)
        except OSError:
            pass

    # ------------------------------------------------------------------
    # Cleanup
    # ------------------------------------------------------------------

    def cleanup(self):
        """Stop thread gracefully (call on app close)."""
        self.stop_recognition()

    def reload_embeddings(self):
        """Reload embeddings into recognition thread (e.g. after dataset change)."""
        if self._rec_thread and self._rec_thread.isRunning():
            self._rec_thread.update_embeddings(self.db.get_all_embeddings())
