"""Matched CPU experiment with synthetic underexposure."""
from pathlib import Path
import cv2 as cv
from roadwatch import asset, Detector, lift_dark


def plot(rows, mode):
    title = "Bounded gain" if mode else "Uncorrected"
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" width="740" height="225" viewBox="0 0 740 225">',
             '<rect width="740" height="225" fill="#102334"/>',
             '<g font-family="sans-serif" font-size="16" fill="#edf4ff">',
             f'<text x="20" y="35" font-size="22">{title} · synthetic dimming to 6% intensity</text>']
    for i, name in enumerate(["Frame", "Visible person", "YOLOX score"]):
        lines.append(f'<text x="20" y="{80+40*i}">{name}</text>')
    for j, (frame, scores) in enumerate(rows):
        score = scores[mode]
        for i, text in enumerate([frame, "Yes" if frame >= 28 else "No",
                                  f"{score:.2f}" if score else "–"]):
            color = "#ffb462" if i == 2 and bool(score) != (frame >= 28) else "#eef4ff"
            lines.append(f'<text x="{165+48*j}" y="{80+40*i}" fill="{color}">{text}</text>')
    lines.append('<text x="20" y="204">Dash = no accepted person box. Orange = mismatch with visual label.</text></g></svg>')
    name = "after" if mode else "before"
    Path(__file__).with_name("media").joinpath(f"dim-{name}.svg").write_text("\n".join(lines)+"\n")


if __name__ == "__main__":
    cv.setNumThreads(3)
    net = Detector(.35)
    cap = cv.VideoCapture(asset("street.mp4"))
    rows = []
    for i in range(36):
        ok, frame = cap.read()
        if not ok:
            raise RuntimeError("Incomplete clip")
        if 4 <= i < 28:
            continue
        dim = cv.convertScaleAbs(frame, alpha=.06)
        scores = []
        for image in (dim, lift_dark(dim)[0]):
            boxes = [(score, box) for label, score, box in net.detect(image) if label == "person"]
            print(i, boxes, flush=True)
            scores.append(max((s for s, _ in boxes), default=0))
        rows.append((i, scores))
    cap.release()
    for mode in (0, 1):
        plot(rows, mode)
