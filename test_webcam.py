"""
test_webcam.py – Quick sanity check that the webcam is accessible.

Usage:
    cd FaceTrackPro
    python test_webcam.py
"""

import sys
import cv2


def test_webcam(camera_index: int = 0, frames: int = 10):
    print(f"[*] Opening camera index {camera_index}…")
    cap = cv2.VideoCapture(camera_index)

    if not cap.isOpened():
        print(f"[FAIL] Cannot open camera {camera_index}.")
        print("       – Check that no other app is using the camera.")
        print("       – On macOS, grant Terminal camera permission in System Settings.")
        return False

    print(f"[OK]  Camera opened. Capturing {frames} frames…")
    success_count = 0
    for i in range(frames):
        ret, frame = cap.read()
        if ret:
            h, w = frame.shape[:2]
            print(f"  Frame {i + 1}/{frames}: {w}×{h} ✓")
            success_count += 1
        else:
            print(f"  Frame {i + 1}/{frames}: FAILED ✗")

    cap.release()

    if success_count == frames:
        print(f"\n[PASS] All {frames} frames captured successfully.")
        return True
    else:
        print(f"\n[WARN] {success_count}/{frames} frames captured.")
        return success_count > 0


if __name__ == "__main__":
    idx = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    ok = test_webcam(idx)
    sys.exit(0 if ok else 1)
