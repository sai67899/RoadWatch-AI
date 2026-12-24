"""Compare exact and overlay-excluded repeat checks on the same sample."""
from pathlib import Path
import cv2 as cv
from roadwatch import RepeatMonitor, asset

RECT = (0, 0, 112, 32)


def plot(flags, masked):
    name = "after" if masked else "before"
    title = "Clock excluded" if masked else "Full image"
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" width="680" height="235" viewBox="0 0 680 235">',
             '<rect width="680" height="235" fill="#102334"/>',
             '<g font-family="sans-serif" fill="#eef6ff" font-size="16">',
             f'<text x="22" y="34" font-size="22">{title} · {sum(flags)} of 36 repeats flagged</text>',
             '<text x="22" y="66">Synthetic clock advances on every frame</text>']
    for j, (label, data, color) in enumerate([
        ("Injected hold", [1 <= i <= 36 for i in range(40)], "#f8ac63"),
        ("Warning", flags[:40], "#58dabe")
    ]):
        y = 90 + j*44
        lines.append(f'<text x="22" y="{y+19}">{label}</text>')
        for i, on in enumerate(data):
            fill = color if on else "#354961"
            lines.append(f'<rect x="{143+13*i}" y="{y}" width="11" height="25" fill="{fill}"/>')
    for i in (0, 3, 10, 20, 30, 37):
        lines.append(f'<text x="{148+13*i}" y="189" text-anchor="middle">{i}</text>')
    lines.append('<text x="22" y="189">Frame</text></g></svg>')
    Path(__file__).with_name("media").joinpath(f"clock-{name}.svg").write_text("\n".join(lines)+"\n")


def run():
    cap = cv.VideoCapture(asset("street.mp4"))
    monitors = [RepeatMonitor(), RepeatMonitor(RECT), RepeatMonitor(RECT)]
    logs = [[], [], []]
    for i in range(647):
        ok, frame = cap.read()
        if not ok:
            raise RuntimeError(f"Missing frame {i}")
        if i == 0:
            first = frame.copy()
        held = first.copy() if i <= 36 else frame.copy()
        for image in (held, frame):
            image[:32, :112] = 0
            cv.putText(image, f"{i/12:05.2f}s", (4, 23), 0, .65, (255,255,255), 1)
        for monitor, image, log in zip(monitors, (held, held, frame), logs):
            log.append(monitor.observe(image)["stale_suspected"])
    cap.release()
    for i, log in enumerate(logs):
        print(i, "warning frames", [n for n, flag in enumerate(log) if flag])
    plot(logs[0], False)
    plot(logs[1], True)


if __name__ == "__main__":
    run()
