"""Reproduce a held walker, a moving control and a still control with FFV1."""
from pathlib import Path
import cv2 as cv
from roadwatch import asset


def main():
    Path("runs").mkdir(exist_ok=True)
    cap = cv.VideoCapture(asset("street.mp4"))
    writers = {name: cv.VideoWriter(f"runs/{name}.mkv", cv.VideoWriter_fourcc(*"FFV1"),
                                    cap.get(cv.CAP_PROP_FPS), (768, 432))
               for name in ("clock-hold", "clock-moving", "still")}
    try:
        if not all(writer.isOpened() for writer in writers.values()):
            raise RuntimeError("FFV1 encoder required")
        for n in range(36):
            ok, frame = cap.read()
            if not ok or frame.shape[:2] != (432, 768):
                raise ValueError(f"Invalid frame {n}")
            if n == 29:
                anchor = frame.copy()
            for name, writer in writers.items():
                hold = name != "clock-moving" and 30 <= n <= 34
                image = anchor.copy() if hold else frame.copy()
                tick = 29 if hold and name == "still" else n
                image[:32, :112] = 0
                cv.putText(image, f"{tick/12:.3f}s", (5, 23), 0, .6, (255,)*3, 1, cv.LINE_AA)
                writer.write(image)
    finally:
        cap.release()
        for writer in writers.values():
            writer.release()


if __name__ == "__main__":
    main()
