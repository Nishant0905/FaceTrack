"""
test_dataset_loader.py – Verify dataset images load and encode correctly.

Usage:
    cd FaceTrackPro
    python test_dataset_loader.py
"""

import os
import sys

# Ensure project root on path
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.utils.constants import DATASET_DIR
from src.utils.file_utils import list_persons, list_image_files
from src.utils.image_utils import load_image_rgb
from src.database.db_manager import DatabaseManager
from src.recognition.encoder import compute_embedding


def test_dataset():
    print("=" * 60)
    print("FaceTrack Pro – Dataset Loader Test")
    print("=" * 60)

    # Check dataset directory
    if not os.path.isdir(DATASET_DIR):
        print(f"[WARN] Dataset directory does not exist: {DATASET_DIR}")
        print("       Creating it now…")
        os.makedirs(DATASET_DIR, exist_ok=True)

    persons = list_persons()
    print(f"\n[*] Found {len(persons)} person(s) in dataset:")

    if not persons:
        print("    (none – add images to data/dataset/<PersonName>/ to test)")
        print("\n[PASS] No images to test, but infrastructure works.")
        return True

    total_images = 0
    total_encoded = 0
    errors = 0

    db = DatabaseManager()

    for name in persons:
        person_dir = os.path.join(DATASET_DIR, name)
        images = list_image_files(person_dir)
        print(f"\n  👤 {name}: {len(images)} image(s)")

        for img_path in images:
            total_images += 1
            img = load_image_rgb(img_path)
            if img is None:
                print(f"    ✗ Cannot read: {os.path.basename(img_path)}")
                errors += 1
                continue

            emb = compute_embedding(img)
            if emb is None:
                print(f"    ✗ No face found: {os.path.basename(img_path)}")
                errors += 1
                continue

            # Store in DB
            pid = db.add_person(name)
            db.add_embedding(pid, img_path, emb)
            total_encoded += 1
            print(f"    ✓ {os.path.basename(img_path)} → embedding ({emb.shape})")

    print(f"\n{'=' * 60}")
    print(f"Results: {total_encoded}/{total_images} images encoded, {errors} errors")

    # Verify DB retrieval
    all_embs = db.get_all_embeddings()
    total_db = sum(len(v) for v in all_embs.values())
    print(f"DB check: {len(all_embs)} person(s), {total_db} embedding(s) stored")
    print("=" * 60)

    if errors == 0:
        print("\n[PASS] All images loaded and encoded successfully.")
    else:
        print(f"\n[WARN] {errors} image(s) had issues.")

    return errors == 0


if __name__ == "__main__":
    ok = test_dataset()
    sys.exit(0 if ok else 1)
