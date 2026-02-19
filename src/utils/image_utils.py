"""
image_utils.py – Image loading, resizing, format conversion, face validation.
"""

import cv2
import numpy as np
from PySide6.QtGui import QImage, QPixmap
from typing import Optional, Tuple

from src.utils.logger import get_logger

log = get_logger(__name__)


def load_image_rgb(path: str) -> Optional[np.ndarray]:
    """Load an image from disk and return it in RGB format (or None on error)."""
    try:
        img = cv2.imread(path)
        if img is None:
            log.warning("Could not read image: %s", path)
            return None
        return cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    except Exception as exc:
        log.error("Error loading image %s: %s", path, exc)
        return None


def resize_frame(frame: np.ndarray, scale: float = 0.25) -> np.ndarray:
    """Resize a frame by the given *scale* factor."""
    h, w = frame.shape[:2]
    new_w, new_h = int(w * scale), int(h * scale)
    return cv2.resize(frame, (new_w, new_h), interpolation=cv2.INTER_AREA)


def numpy_to_qpixmap(frame_rgb: np.ndarray) -> QPixmap:
    """Convert a NumPy RGB image to a ``QPixmap`` for display in PySide6."""
    h, w, ch = frame_rgb.shape
    bytes_per_line = ch * w
    qimg = QImage(frame_rgb.data, w, h, bytes_per_line, QImage.Format.Format_RGB888)
    return QPixmap.fromImage(qimg)


def draw_face_boxes(
    frame: np.ndarray,
    face_locations: list,
    names: list,
    confidences: list,
    show_boxes: bool = True,
    show_conf: bool = True,
    scale: float = 1.0,
) -> np.ndarray:
    """
    Draw bounding boxes and labels on the frame.

    Parameters
    ----------
    frame : np.ndarray
        BGR frame from OpenCV.
    face_locations : list of (top, right, bottom, left)
        Face locations (in the *original* frame scale).
    names : list of str
        Recognised names (or "Unknown").
    confidences : list of float
        Confidence / distance values.
    show_boxes : bool
        Whether to draw rectangles.
    show_conf : bool
        Whether to show confidence values.
    scale : float
        If face_locations were detected on a *resized* frame, pass the
        inverse scale so boxes are drawn correctly on the full frame.

    Returns
    -------
    np.ndarray  – the annotated frame (same object, mutated in-place).
    """
    inv = int(1 / scale) if scale < 1.0 else 1
    for (top, right, bottom, left), name, conf in zip(
        face_locations, names, confidences
    ):
        top *= inv
        right *= inv
        bottom *= inv
        left *= inv

        # Colour: green for known, red for unknown
        colour = (0, 200, 80) if name != "Unknown" else (0, 0, 230)

        if show_boxes:
            cv2.rectangle(frame, (left, top), (right, bottom), colour, 2)

        label = name
        if show_conf and name != "Unknown":
            label = f"{name} ({conf:.0%})"

        # Label background
        label_size, _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 1)
        label_w, label_h = label_size
        cv2.rectangle(
            frame,
            (left, top - label_h - 10),
            (left + label_w + 6, top),
            colour,
            cv2.FILLED,
        )
        cv2.putText(
            frame,
            label,
            (left + 3, top - 5),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            1,
            cv2.LINE_AA,
        )

    return frame


def validate_face_count(image_rgb: np.ndarray) -> Tuple[int, list]:
    """
    Detect how many faces are in *image_rgb* using OpenCV Haar cascade.

    Returns (count, face_locations) where face_locations is a list of
    (top, right, bottom, left) tuples.
    """
    from src.recognition.detector import detect_faces

    locations = detect_faces(image_rgb)
    return len(locations), locations
