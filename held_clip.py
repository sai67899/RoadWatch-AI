"""Hold a visible pedestrian for three extra frames in the Intel demo."""
from pathlib import Path

import cv2 as cv

from roadwatch import asset


def main():
    Path("runs").mkdir(exist_ok=True)
    cap = cv.VideoCapture(asset("street.mp4"))
    out = cv.VideoWriter("runs/held.mkv", cv.VideoWriter_fourcc(*"FFV1"),
                         cap.get(cv.CAP_PROP_FPS), (768, 432))
    try:
        if not out.isOpened():
            raise RuntimeError("FFV1 encoder required")
        for n in range(36):
            ok, image = cap.read()
            if not ok or image.shape[:2] != (432, 768):
                raise ValueError(f"Unexpected demo frame {n}")
            if n == 29:
                held = image.copy()
            out.write(held if 30 <= n <= 32 else image)
    finally:
        cap.release()
        out.release()


if __name__ == "__main__":
    main()
