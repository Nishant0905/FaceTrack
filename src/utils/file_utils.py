"""
file_utils.py – Helpers for file / directory operations.
"""

import os
import shutil
from typing import List, Optional

from src.utils.constants import DATASET_DIR, SUPPORTED_IMAGE_EXTENSIONS
from src.utils.logger import get_logger

log = get_logger(__name__)


def ensure_dir(path: str) -> str:
    """Create directory (and parents) if it does not exist. Returns *path*."""
    os.makedirs(path, exist_ok=True)
    return path


def is_image_file(filepath: str) -> bool:
    """Return True if *filepath* has a supported image extension."""
    _, ext = os.path.splitext(filepath)
    return ext.lower() in SUPPORTED_IMAGE_EXTENSIONS


def list_image_files(directory: str) -> List[str]:
    """Return a sorted list of absolute paths to image files in *directory*."""
    if not os.path.isdir(directory):
        return []
    return sorted(
        os.path.join(directory, f)
        for f in os.listdir(directory)
        if is_image_file(f)
    )


def list_persons(dataset_dir: str = DATASET_DIR) -> List[str]:
    """Return sorted list of person names (sub-folder names) in the dataset."""
    if not os.path.isdir(dataset_dir):
        return []
    return sorted(
        name
        for name in os.listdir(dataset_dir)
        if os.path.isdir(os.path.join(dataset_dir, name))
        and not name.startswith(".")
    )


def copy_image_to_dataset(
    src_path: str,
    person_name: str,
    dataset_dir: str = DATASET_DIR,
) -> Optional[str]:
    """
    Copy an image into ``dataset_dir/<person_name>/``.

    Returns the destination path on success, or ``None`` on failure.
    """
    if not os.path.isfile(src_path):
        log.error("Source file does not exist: %s", src_path)
        return None

    person_dir = ensure_dir(os.path.join(dataset_dir, person_name))
    basename = os.path.basename(src_path)

    # Avoid filename collisions by appending a counter
    dst_path = os.path.join(person_dir, basename)
    counter = 1
    while os.path.exists(dst_path):
        name, ext = os.path.splitext(basename)
        dst_path = os.path.join(person_dir, f"{name}_{counter}{ext}")
        counter += 1

    try:
        shutil.copy2(src_path, dst_path)
        log.info("Copied %s → %s", src_path, dst_path)
        return dst_path
    except OSError as exc:
        log.error("Failed to copy image: %s", exc)
        return None


def delete_person_folder(person_name: str, dataset_dir: str = DATASET_DIR) -> bool:
    """Delete the entire folder for *person_name*. Returns True on success."""
    person_dir = os.path.join(dataset_dir, person_name)
    if not os.path.isdir(person_dir):
        log.warning("Person folder does not exist: %s", person_dir)
        return False
    try:
        shutil.rmtree(person_dir)
        log.info("Deleted person folder: %s", person_dir)
        return True
    except OSError as exc:
        log.error("Failed to delete folder: %s", exc)
        return False


def delete_image_file(image_path: str) -> bool:
    """Delete a single image file. Returns True on success."""
    if not os.path.isfile(image_path):
        return False
    try:
        os.remove(image_path)
        log.info("Deleted image: %s", image_path)
        return True
    except OSError as exc:
        log.error("Failed to delete image: %s", exc)
        return False
