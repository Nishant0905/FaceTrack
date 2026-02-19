"""
detector.py – Face detection using OpenCV's Haar cascades (fast, no dlib needed).

Falls back to a reliable built-in OpenCV detector that works on every platform.
"""

from typing import List, Tuple

import cv2
import numpy as np

from src.utils.logger import get_logger

log = get_logger(__name__)

# Load the Haar cascade once at module level
_CASCADE_PATH = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
_face_cascade = cv2.CascadeClassifier(_CASCADE_PATH)


def detect_faces(
    image_rgb: np.ndarray, model: str = "hog"
) -> List[Tuple[int, int, int, int]]:
    """
    Detect face bounding boxes in an RGB image.

    Returns list of (top, right, bottom, left) tuples — same format as
    face_recognition for drop-in compatibility.
    """
    try:
        gray = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2GRAY)
        detections = _face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(30, 30),
            flags=cv2.CASCADE_SCALE_IMAGE,
        )

        # Convert from (x, y, w, h) → (top, right, bottom, left)
        locations = []
        for (x, y, w, h) in detections:
            top = y
            right = x + w
            bottom = y + h
            left = x
            locations.append((top, right, bottom, left))

        return locations
    except Exception as exc:
        log.error("Face detection failed: %s", exc)
        return []
