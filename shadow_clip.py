"""Apply brief simulated local exposure drops to the public demo."""
from pathlib import Path

import cv2 as cv

from roadwatch import asset


def main():
    Path("runs").mkdir(exist_ok=True)
    cap = cv.VideoCapture(asset("street.mp4"))
    out = cv.VideoWriter("runs/shadow.mkv", cv.VideoWriter_fourcc(*"FFV1"),
                         cap.get(cv.CAP_PROP_FPS), (768, 432))
    try:
        if not out.isOpened():
            raise RuntimeError("FFV1 encoder required")
        for n in range(36):
            ok, image = cap.read()
            if not ok or image.shape[:2] != (432, 768):
                raise ValueError(f"Unexpected demo frame {n}")
            if n < 4 or 14 <= n <= 17 or 28 <= n <= 30:
                image[:, 480:] = cv.convertScaleAbs(image[:, 480:], alpha=.06)
            out.write(image)
    finally:
        cap.release()
        out.release()


if __name__ == "__main__":
    main()
