"""Compare tracker outputs on controlled scores and stored accepted detections."""
import json
from pathlib import Path
from roadwatch import Tracker

ROOT = Path(__file__).resolve().parent
SCORES = [.90, .80, .22, .21, .24, .20, .19, .85]


def simulate(legacy):
    tracker = Tracker(allow_weak_chains=legacy)
    return [tracker.update(i, [("person", score, [0, 0, 20, 40])], .35)
            for i, score in enumerate(SCORES)]


def errors(rows, truth):
    return (sum(bool(r) and not t for r, t in zip(rows, truth)),
            sum(not r and bool(t) for r, t in zip(rows, truth)))


def plot(rows, name, title):
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="680" height="294" viewBox="0 0 680 294">',
           '<rect width="680" height="294" fill="#102334"/>',
           '<g fill="#f8fafc" font-family="sans-serif" font-size="16">',
           f'<text x="20" y="32" font-size="21">{title}</text>',
           '<text x="20" y="60">Synthetic replay · person leaves after frame 1 and returns at 7</text>']
    truth = [1, 1, 0, 0, 0, 0, 0, 1]
    for y, label in enumerate(["Frame", "Score", "Person present", "Tracker output"]):
        svg.append(f'<text x="20" y="{98+y*42}">{label}</text>')
    for i, row in enumerate(rows):
        x = 184 + 61*i
        color = "#60dec6" if truth[i] else "#ffac65" if row else "#b2c3d4"
        for j, value in enumerate([i, f"{SCORES[i]:.2f}", "Yes" if truth[i] else "No",
                                   "ID "+str(row[0]["track"]) if row else "–"]):
            fill = color if j == 3 else "#f8fafc"
            svg.append(f'<text x="{x}" y="{98+j*42}" fill="{fill}">{value}</text>')
    svg.append(f'<text x="20" y="270" fill="#ffac65">False track frames (orange)   {errors(rows, truth)[0]} / 5</text></g></svg>')
    (ROOT/"media"/name).write_text("\n".join(svg)+"\n")


def replay():
    tracker = Tracker(allow_weak_chains=False)
    records = (ROOT/"example/continued.jsonl").read_text().splitlines()
    for line in records:
        frame = json.loads(line)
        boxes = [(r["label"], r["score"], r["box"]) for r in frame["detections"]]
        if tracker.update(frame["frame"], boxes, .35) != frame["detections"]:
            raise ValueError(f"Mismatch at frame {frame['frame']}")
    return len(records)


if __name__ == "__main__":
    print("Stored frames matched", replay())
    for legacy, name, title in [(True, "weak-before.svg", "Before · repeated weak matches"),
                                (False, "weak-after.svg", "After · one weak match per strong observation")]:
        rows = simulate(legacy)
        plot(rows, name, title)
        for truth in ([1,1,0,0,0,0,0,1], [1]*8):
            print(title, truth, "false positives and misses", errors(rows, truth))
