"""
constants.py – Application-wide constants and default paths.

All paths are relative to the project root (FaceTrackPro/).
"""

import os

# ---------------------------------------------------------------------------
# Project root is two levels up from this file's directory:
#   FaceTrackPro/src/utils/  →  FaceTrackPro/
# ---------------------------------------------------------------------------
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(_THIS_DIR, os.pardir, os.pardir))

# ---------------------------------------------------------------------------
# Data directories
# ---------------------------------------------------------------------------
DATA_DIR = os.path.join(PROJECT_ROOT, "data")
DATASET_DIR = os.path.join(DATA_DIR, "dataset")
UNKNOWN_FACES_DIR = os.path.join(DATA_DIR, "unknown_faces")
LOGS_DIR = os.path.join(DATA_DIR, "logs")
DATABASE_DIR = os.path.join(DATA_DIR, "database")

# ---------------------------------------------------------------------------
# File paths
# ---------------------------------------------------------------------------
DATABASE_PATH = os.path.join(DATABASE_DIR, "faces.db")
ATTENDANCE_CSV_PATH = os.path.join(LOGS_DIR, "attendance.csv")
SETTINGS_PATH = os.path.join(PROJECT_ROOT, "config", "settings.json")
LOG_FILE_PATH = os.path.join(LOGS_DIR, "app.log")

# ---------------------------------------------------------------------------
# Application metadata
# ---------------------------------------------------------------------------
APP_NAME = "FaceTrack Pro"
APP_VERSION = "1.0.0"
APP_AUTHOR = "FaceTrack Team"
APP_DESCRIPTION = "Real-Time Face Recognition System"

# ---------------------------------------------------------------------------
# Default settings (fallbacks if settings.json is missing/corrupt)
# ---------------------------------------------------------------------------
DEFAULT_SETTINGS = {
    "recognition_threshold": 0.50,
    "camera_index": 0,
    "save_unknown_faces": True,
    "enable_attendance_logging": True,
    "show_confidence": True,
    "show_bounding_boxes": True,
    "dark_mode": True,
    "gpu_acceleration": False,
    "process_every_n_frames": 2,
    "duplicate_log_cooldown_seconds": 120,
    "frame_resize_scale": 0.25,
}

# ---------------------------------------------------------------------------
# Supported image extensions
# ---------------------------------------------------------------------------
SUPPORTED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

# ---------------------------------------------------------------------------
# Ensure all required directories exist
# ---------------------------------------------------------------------------
for _d in (DATA_DIR, DATASET_DIR, UNKNOWN_FACES_DIR, LOGS_DIR, DATABASE_DIR):
    os.makedirs(_d, exist_ok=True)
