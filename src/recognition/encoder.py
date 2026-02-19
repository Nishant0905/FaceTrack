"""
encoder.py – Face embedding extraction and dataset encoding using DeepFace.

Uses ``deepface`` with the ``Facenet`` model for 128-d face embeddings.
No dlib or C++ compilation required.
"""

import os
from typing import Callable, Dict, List, Optional, Tuple

import cv2
import numpy as np

from src.database.db_manager import DatabaseManager
from src.utils.constants import DATASET_DIR
from src.utils.file_utils import list_image_files, list_persons
from src.utils.image_utils import load_image_rgb
from src.utils.logger import get_logger

log = get_logger(__name__)

# Model name for DeepFace — Facenet produces 128-d embeddings, good balance
# of speed and accuracy. Downloads model weights on first use (~90MB).
_MODEL_NAME = "Facenet"


def compute_embedding(image_rgb: np.ndarray) -> Optional[np.ndarray]:
    """
    Compute a face embedding for the *first* face found in the image.

    Returns a numpy array (128-d for Facenet) or None if no face detected.
    """
    from deepface import DeepFace

    try:
        # DeepFace expects BGR by default when given a numpy array via img_path
        image_bgr = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2BGR)
        results = DeepFace.represent(
            img_path=image_bgr,
            model_name=_MODEL_NAME,
            enforce_detection=True,
            detector_backend="opencv",  # fast, no extra deps
        )
        if results and len(results) > 0:
            return np.array(results[0]["embedding"], dtype=np.float64)
        return None
    except ValueError:
        # "Face could not be detected" — expected for images with no face
        return None
    except Exception as exc:
        log.warning("Embedding computation failed: %s", exc)
        return None


def compute_embeddings_at_locations(
    image_rgb: np.ndarray, face_locations: list
) -> List[np.ndarray]:
    """
    Compute embeddings for faces at the given locations.

    Crops each face region and runs embedding extraction individually.
    face_locations is a list of (top, right, bottom, left) tuples.
    """
    from deepface import DeepFace

    embeddings = []
    for (top, right, bottom, left) in face_locations:
        # Add some padding to the crop for better recognition
        h, w = image_rgb.shape[:2]
        pad = int(0.1 * max(bottom - top, right - left))
        t = max(0, top - pad)
        b = min(h, bottom + pad)
        l = max(0, left - pad)
        r = min(w, right + pad)

        face_crop = image_rgb[t:b, l:r]
        if face_crop.size == 0:
            continue

        face_bgr = cv2.cvtColor(face_crop, cv2.COLOR_RGB2BGR)
        try:
            results = DeepFace.represent(
                img_path=face_bgr,
                model_name=_MODEL_NAME,
                enforce_detection=False,  # we already detected
                detector_backend="skip",  # skip detection, use whole crop
            )
            if results and len(results) > 0:
                embeddings.append(
                    np.array(results[0]["embedding"], dtype=np.float64)
                )
        except Exception as exc:
            log.debug("Embedding failed for face crop: %s", exc)
            continue

    return embeddings


def encode_dataset(
    db: DatabaseManager,
    dataset_dir: str = DATASET_DIR,
    progress_callback: Optional[Callable[[int, int, str], None]] = None,
    force: bool = False,
) -> int:
    """
    Walk the dataset folder, compute embeddings for new images, and store
    them in the database.

    Parameters
    ----------
    db : DatabaseManager
    dataset_dir : str
    progress_callback : callable(current, total, message)
        Optional callback for UI progress bars.
    force : bool
        If True, re-encode all images (not just new ones).

    Returns
    -------
    int – number of new embeddings added.
    """
    persons = list_persons(dataset_dir)
    if not persons:
        log.info("No persons found in dataset directory.")
        return 0

    # Gather all image paths
    all_images: List[Tuple[str, str]] = []  # (person_name, image_path)
    for person in persons:
        person_dir = os.path.join(dataset_dir, person)
        images = list_image_files(person_dir)
        for img_path in images:
            all_images.append((person, img_path))

    total = len(all_images)
    if total == 0:
        return 0

    stored_paths = db.get_stored_image_paths() if not force else set()
    added = 0

    for idx, (person_name, img_path) in enumerate(all_images):
        if progress_callback:
            progress_callback(idx + 1, total, f"Encoding {person_name}…")

        if img_path in stored_paths and not force:
            continue  # already encoded

        img_rgb = load_image_rgb(img_path)
        if img_rgb is None:
            log.warning("Skipping unreadable image: %s", img_path)
            continue

        embedding = compute_embedding(img_rgb)
        if embedding is None:
            log.warning("No face found in %s – skipping", img_path)
            continue

        person_id = db.add_person(person_name)
        db.add_embedding(person_id, img_path, embedding)
        added += 1
        log.debug("Encoded %s for %s", os.path.basename(img_path), person_name)

    log.info(
        "Dataset encoding complete: %d new embeddings from %d images", added, total
    )
    return added
