"""
recognizer.py – QThread-based real-time face recognition pipeline.

Signals emitted per frame:
    frame_ready(np.ndarray)     – annotated BGR frame for display
    results_ready(list)         – list of {"name": str, "confidence": float} dicts
    fps_updated(float)          – current FPS
    error_occurred(str)         – error message
"""

import time
from typing import Dict, List

import cv2
import numpy as np
from PySide6.QtCore import QThread, Signal

from src.recognition.detector import detect_faces
from src.recognition.encoder import compute_embeddings_at_locations
from src.utils.image_utils import draw_face_boxes, resize_frame
from src.utils.logger import get_logger

log = get_logger(__name__)


def _cosine_distance(a: np.ndarray, b: np.ndarray) -> float:
    """Compute cosine distance between two vectors (0 = identical, 2 = opposite)."""
    dot = np.dot(a, b)
    norm = np.linalg.norm(a) * np.linalg.norm(b)
    if norm == 0:
        return 2.0
    return 1.0 - (dot / norm)


class RecognitionThread(QThread):
    """
    Background thread that captures webcam frames, runs face detection
    and recognition, and emits annotated frames via Qt signals.
    """

    # Signals
    frame_ready = Signal(np.ndarray)
    results_ready = Signal(list)
    fps_updated = Signal(float)
    error_occurred = Signal(str)

    def __init__(
        self,
        known_embeddings: Dict[str, List[np.ndarray]],
        camera_index: int = 0,
        threshold: float = 0.50,
        process_every_n: int = 2,
        resize_scale: float = 0.25,
        show_boxes: bool = True,
        show_confidence: bool = True,
        model: str = "hog",
        parent=None,
    ):
        super().__init__(parent)
        self.known_embeddings = known_embeddings
        self.camera_index = camera_index
        self.threshold = threshold
        self.process_every_n = max(1, process_every_n)
        self.resize_scale = resize_scale
        self.show_boxes = show_boxes
        self.show_confidence = show_confidence
        self.model = model

        self._running = False
        self._frame_count = 0

        # Flatten known embeddings into parallel lists for fast comparison
        self._known_names: List[str] = []
        self._known_encs: List[np.ndarray] = []
        self._rebuild_known_lists()

        # Cache of last detection results (used to draw boxes between recognition frames)
        self._last_locations = []
        self._last_names = []
        self._last_confidences = []

    # ------------------------------------------------------------------
    # Public helpers
    # ------------------------------------------------------------------

    def update_embeddings(self, embeddings: Dict[str, List[np.ndarray]]):
        """Hot-reload embeddings without restarting the thread."""
        self.known_embeddings = embeddings
        self._rebuild_known_lists()

    def update_settings(self, **kwargs):
        """Update settings dynamically."""
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)

    def stop(self):
        """Request graceful stop."""
        self._running = False

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _rebuild_known_lists(self):
        self._known_names = []
        self._known_encs = []
        for name, encs in self.known_embeddings.items():
            for enc in encs:
                self._known_names.append(name)
                self._known_encs.append(enc)

    def _recognise(
        self, face_encodings: List[np.ndarray]
    ) -> List[Dict]:
        """
        Compare *face_encodings* against the known set using cosine distance.

        Returns a list of dicts: {"name": str, "confidence": float}.
        Confidence is ``1 - cosine_distance`` (higher is better).
        The threshold comparison uses cosine distance directly.
        """
        results = []
        if not self._known_encs:
            for _ in face_encodings:
                results.append({"name": "Unknown", "confidence": 0.0})
            return results

        for encoding in face_encodings:
            distances = [
                _cosine_distance(encoding, known)
                for known in self._known_encs
            ]
            best_idx = int(np.argmin(distances))
            best_dist = distances[best_idx]

            if best_dist <= self.threshold:
                name = self._known_names[best_idx]
                confidence = max(0.0, 1.0 - best_dist)
            else:
                name = "Unknown"
                confidence = 0.0
            results.append({"name": name, "confidence": confidence})

        return results

    # ------------------------------------------------------------------
    # Thread main loop
    # ------------------------------------------------------------------

    def run(self):
        """Main capture → detect → recognise → emit loop."""
        self._running = True
        cap = cv2.VideoCapture(self.camera_index)

        if not cap.isOpened():
            self.error_occurred.emit(
                f"Cannot open camera index {self.camera_index}. "
                "Check permissions or try a different camera."
            )
            return

        log.info("Recognition thread started (camera %d)", self.camera_index)
        fps_timer = time.time()
        frame_counter = 0

        try:
            while self._running:
                ret, frame = cap.read()
                if not ret:
                    self.error_occurred.emit("Failed to read frame from camera.")
                    break

                self._frame_count += 1
                frame_counter += 1

                # --- Run detection/recognition on every Nth frame ---
                if self._frame_count % self.process_every_n == 0:
                    small = resize_frame(
                        cv2.cvtColor(frame, cv2.COLOR_BGR2RGB),
                        self.resize_scale,
                    )
                    locations = detect_faces(small, self.model)

                    if locations:
                        encodings = compute_embeddings_at_locations(small, locations)
                        # Only match if we got embeddings
                        if encodings:
                            results = self._recognise(encodings)
                            # Trim results/locations to match
                            min_len = min(len(locations), len(encodings), len(results))
                            self._last_locations = locations[:min_len]
                            self._last_names = [r["name"] for r in results[:min_len]]
                            self._last_confidences = [
                                r["confidence"] for r in results[:min_len]
                            ]
                            self.results_ready.emit(results[:min_len])
                        else:
                            self._last_locations = locations
                            self._last_names = ["Unknown"] * len(locations)
                            self._last_confidences = [0.0] * len(locations)
                            self.results_ready.emit(
                                [{"name": "Unknown", "confidence": 0.0}]
                                * len(locations)
                            )
                    else:
                        self._last_locations = []
                        self._last_names = []
                        self._last_confidences = []
                        self.results_ready.emit([])

                # --- Draw cached boxes on every frame for smoothness ---
                annotated = draw_face_boxes(
                    frame,
                    self._last_locations,
                    self._last_names,
                    self._last_confidences,
                    show_boxes=self.show_boxes,
                    show_conf=self.show_confidence,
                    scale=self.resize_scale,
                )

                self.frame_ready.emit(annotated)

                # --- FPS calculation (every second) ---
                elapsed = time.time() - fps_timer
                if elapsed >= 1.0:
                    fps = frame_counter / elapsed
                    self.fps_updated.emit(fps)
                    frame_counter = 0
                    fps_timer = time.time()

        except Exception as exc:
            log.exception("Recognition thread error")
            self.error_occurred.emit(str(exc))
        finally:
            cap.release()
            log.info("Recognition thread stopped")
