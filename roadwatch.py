"""Offline road-user detection, tracking and telemetry."""
import argparse
from collections import deque
import hashlib
import json
import time
import urllib.request
from pathlib import Path

import cv2 as cv
import numpy as np

ASSETS = {
    "model.onnx": ("https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/object_detection_yolox/object_detection_yolox_2022nov.onnx",
                   "c5c2d13e59ae883e6af3b45daea64af4833a4951c92d116ec270d9ddbe998063"),
    "street.mp4": ("https://raw.githubusercontent.com/intel-iot-devkit/sample-videos/master/person-bicycle-car-detection.mp4",
                   "452b11b7e0efbd019f1d9570d0c790e90416ad4ad29eec6003872d08443140ef")
}
LABELS = {0:"person", 1:"bicycle", 2:"car", 3:"motorcycle", 5:"bus", 7:"truck"}


def asset(name):
    path = Path("cache") / name
    path.parent.mkdir(exist_ok=True)
    url, digest = ASSETS[name]
    if not path.exists():
        print("Downloading", name, flush=True)
        with urllib.request.urlopen(url, timeout=120) as response:
            data = response.read()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError("Unexpected download. Check upstream version.")
        path.write_bytes(data)
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Invalid {path}. Remove and rerun.")
    return str(path)


def stretch_contrast(frame, *, robust=False):
    """Expand narrow midtone ranges with one shared BGR lookup table."""
    low, high = int(frame.min()), int(frame.max())
    if robust and (low < 16 or high > 239):
        # Ignore sparse extremes only when estimating the range. Keep
        # all pixels in the detector input, including any overlay.
        valid = cv.inRange(frame, (16, 16, 16), (239, 239, 239))
        if (valid.size - cv.countNonZero(valid)) * 200 <= valid.size:
            samples = frame[valid != 0]
            low, high = int(samples.min()), int(samples.max())
    span = high - low
    if span < 16 or span > 64 or low < 16 or high > 239:
        return frame, 1.0, 0.0
    gain = min(8.0, 224.0 / span)
    offset = 128.0 - (low + high) * gain / 2
    lut = np.clip(np.rint(np.arange(256) * gain + offset), 0, 255)
    return cv.LUT(frame, lut.astype(np.uint8)), gain, offset


def lift_dark(frame, *, continuous=False):
    """Bounded global gain for dim uint8 BGR inputs, inference only."""
    gray = cv.cvtColor(frame, cv.COLOR_BGR2GRAY)
    median = float(np.median(gray))
    # In continuous mode the gain reaches unity at the target itself.
    cutoff = 100 if continuous else 45
    if median >= cutoff or median == 0:
        return frame, 1.0
    gain = min(8.0, 100.0 / median)
    return cv.convertScaleAbs(frame, alpha=gain), gain


def lift_shadows(frame):
    """Lift locally dark neighborhoods, protecting bright pixels and black."""
    gray = cv.cvtColor(frame, cv.COLOR_BGR2GRAY)
    local = cv.boxFilter(gray, cv.CV_32F, (31, 31))
    # A bright pixel inside a dark region should not inherit its full gain.
    if np.count_nonzero(local < 40) < .01 * gray.size:
        return frame, 1.0
    gain = np.clip(1 + (40 - local) / 4, 1, 8)
    gain = np.minimum(gain, 255.0 / np.maximum(frame.max(axis=2), 1).astype(np.float32))
    gain[gray == 0] = 1
    if gain.max() == 1:
        return frame, 1.0
    return np.rint(frame * gain[:, :, None]).astype(np.uint8), float(gain.max())


class Detector:
    def __init__(self, threshold):
        self.net = cv.dnn.readNetFromONNX(asset("model.onnx"))
        self.threshold = threshold
        grids, strides = [], []
        for stride in (8, 16, 32):
            size = 640 // stride
            y, x = np.indices((size, size))
            grids.append(np.stack((x, y), -1).reshape(-1, 2))
            strides.append(np.full((size * size, 1), stride))
        self.grid = np.vstack(grids)
        self.stride = np.vstack(strides)

    def detect(self, frame):
        h, w = frame.shape[:2]
        scale = 640 / max(h, w)
        padded = np.full((640, 640, 3), 114, np.uint8)
        resized = cv.resize(frame, (round(w*scale), round(h*scale)))
        padded[:resized.shape[0], :resized.shape[1]] = resized
        self.net.setInput(cv.dnn.blobFromImage(padded, swapRB=True))
        raw = self.net.forward()[0]
        classes = raw[:, 5:].argmax(1)
        scores = raw[:, 4] * raw[:, 5:].max(1)
        # Decode YOLOX grid offsets to source-image pixel coordinates.
        centers = (raw[:, :2] + self.grid) * self.stride / scale
        sizes = np.exp(raw[:, 2:4]) * self.stride / scale
        boxes = np.column_stack((centers - sizes/2, sizes)).round().astype(int)
        # Compare visible areas only. Padding can make duplicate proposals
        # look distinct, and a padding-only box must never win suppression.
        bounds = (w, h)
        ends = np.clip(boxes[:, :2] + boxes[:, 2:], 0, bounds)
        boxes[:, :2] = np.clip(boxes[:, :2], 0, bounds)
        boxes[:, 2:] = ends - boxes[:, :2]
        visible = (boxes[:, 2:] > 0).all(axis=1)
        results = []
        for category, label in LABELS.items():
            ids = np.where(visible & (classes == category) & (scores > self.threshold))[0]
            if not len(ids):
                continue
            keep = cv.dnn.NMSBoxes(boxes[ids].tolist(), scores[ids].tolist(),
                                   self.threshold, 0.45)
            for i in ids[np.asarray(keep, dtype=int).ravel()]:
                x, y, bw, bh = boxes[i].tolist()
                box = [x, y, x+bw, y+bh]
                results.append((label, float(scores[i]), box))
        return sorted(results, key=lambda d: -d[1])


def retry_missing(detector, image, detections, labels, *, tracker=None, frame=0, threshold=0.):
    """Use one mirrored inference for all requested classes lacking usable boxes."""
    missing = set(labels)
    for label, score, box in detections:
        if label in missing and (score >= threshold or tracker is None
                                 or tracker.can_continue(frame, label, box)):
            missing.remove(label)
    if not missing:
        return detections, missing
    width = image.shape[1]
    combined = [d for d in detections if d[0] not in missing]
    for label, score, box in detector.detect(cv.flip(image, 1)):
        if label in missing:
            x1, y1, x2, y2 = box
            combined.append((label, score, [width-x2, y1, width-x1, y2]))
    return sorted(combined, key=lambda d: -d[1]), missing


def tile_missing(detector, image, detections, threshold, *, target, tracker=None, frame=0):
    """Retry when no target can start or continue a track on two overlapping landscape crops."""
    h, w = image.shape[:2]
    span = (3*w + 4)//5
    if w <= h or span >= w:
        return detections, False
    if any(label == target and (score >= threshold or tracker is None
                                   or tracker.can_continue(frame, label, box))
           for label, score, box in detections):
        return detections, False
    # A rejected weak box must neither duplicate a crop nor count as a hit.
    detections = [d for d in detections if d[0] != target]
    candidates = []
    for left in (0, w-span):
        for label, score, box in detector.detect(image[:, left:left+span]):
            if label != target:
                continue
            x1, y1, x2, y2 = box
            # Reject cuts at internal seams but retain the real frame edges.
            if (left and x1 == 0) or (not left and x2 == span):
                continue
            mapped = [left+x1, y1, left+x2, y2]
            # The detector enforces the configured lower floor. Weak crops
            # need a prior match in source coordinates and cannot start IDs.
            if score < threshold and (tracker is None or
                                      not tracker.can_continue(frame, label, mapped)):
                continue
            candidates.append((label, score, mapped))
    kept = []
    for proposal in sorted(candidates, key=lambda d: -d[1]):
        if all(iou(proposal[2], other[2]) <= .45 for other in kept):
            kept.append(proposal)
    return sorted([*detections, *kept], key=lambda d: -d[1]), True


def tile_bicycle(detector, image, detections, threshold, *, tracker=None, frame=0):
    return tile_missing(detector, image, detections, threshold, target="bicycle",
                        tracker=tracker, frame=frame)


def retry_person(detector, image, detections, **kwargs):
    boxes, missing = retry_missing(detector, image, detections, {"person"}, **kwargs)
    return boxes, bool(missing)


def iou(a, b):
    def area(box):
        return max(0, box[2]-box[0]) * max(0, box[3]-box[1])
    overlap = area([max(a[0],b[0]), max(a[1],b[1]), min(a[2],b[2]), min(a[3],b[3])])
    return overlap / max(1, area(a)+area(b)-overlap)


def exclude_overlay(frame, rect):
    """Mask a private copy for the selected diagnostic only."""
    if rect is None:
        return frame
    x, y, w, h = rect
    height, width = frame.shape[:2]
    if (min(x, y) < 0 or min(w, h) <= 0 or x+w > width or
            y+h > height or w*h == width*height):
        raise ValueError("Overlay must be inside and smaller than the frame")
    masked = frame.copy()
    masked[y:y+h, x:x+w] = 0
    return masked


def whiteout_metrics(frame, *, regions=False):
    """Measure widespread near-white pixels in decoded BGR before gain."""
    mask = cv.inRange(frame, (250, 250, 250), (255, 255, 255))
    count = cv.countNonZero(mask)
    full = count * 100 >= 98 * mask.size
    metrics = dict(near_white_fraction=count / mask.size, whiteout_suspected=full)
    if regions:
        metrics["white_cells"] = [] if full else _adjacent_cells(mask)
    return metrics


def near_black(frame, ignore=None, *, sparse=False):
    """Optionally tolerate one bright pixel per 10,000 unmasked pixels."""
    image = exclude_overlay(frame, ignore)
    if not sparse:
        return int(image.max()) <= 4
    dark = cv.inRange(image, (0, 0, 0), (4, 4, 4))
    inspected = dark.size - (ignore[2]*ignore[3] if ignore is not None else 0)
    bright = dark.size - cv.countNonZero(dark)
    return bright * 10000 <= inspected


def dark_regions(frame):
    """Return adjacent near-black cells on a row-major 4x4 diagnostic grid."""
    mask = cv.inRange(frame, (0, 0, 0), (4, 4, 4))
    if cv.countNonZero(mask) == mask.size:
        return []
    return _adjacent_cells(mask)


def _adjacent_cells(mask):
    """Find edge-connected cells with at least 98% coverage."""
    h, w = mask.shape
    if min(h, w) < 4:
        return []
    cells = set()
    for i in range(16):
        y, x = divmod(i, 4)
        cell = mask[y*h//4:(y+1)*h//4, x*w//4:(x+1)*w//4]
        if cv.countNonZero(cell)*100 >= 98*cell.size:
            cells.add(i)
    return sorted(i for i in cells if i-4 in cells or i+4 in cells
                  or (i%4 and i-1 in cells) or (i%4 != 3 and i+1 in cells))


class RepeatMonitor:
    """Report repeated decoded images relative to the start of each run."""
    def __init__(self, ignore=None, *, tolerant=False, cycle=False):
        self.ignore = ignore
        self.tolerant = tolerant
        self.history = deque(maxlen=2) if cycle else None
        self.cycle_hits = 0
        self.previous_overlay = None
        self.overlay_changes = 0
        self.previous = None
        self.repeats = 0
        self.flagged = 0

    def observe(self, frame):
        original = frame
        frame = exclude_overlay(frame, self.ignore)
        same = False
        if self.previous is not None and self.previous.shape == frame.shape:
            if self.tolerant:
                # Compare to the anchor, so small changes cannot accumulate unnoticed.
                same = cv.norm(frame, self.previous, cv.NORM_INF) <= 2
            else:
                same = np.array_equal(self.previous, frame)
        self.repeats = self.repeats + 1 if same else 0
        if not same:
            self.previous = frame.copy()
        suspect = self.repeats >= 3
        if self.history is not None:
            # Require distinct neighbors so a normal freeze stays a repeat.
            alternating = (len(self.history) == 2
                           and np.array_equal(frame, self.history[0])
                           and not np.array_equal(frame, self.history[1]))
            self.cycle_hits = self.cycle_hits + 1 if alternating else 0
            self.history.append(frame.copy())
            cycle_suspected = self.cycle_hits >= 4
            suspect = suspect or cycle_suspected
        self.flagged += int(suspect)
        quality = dict(repeat_count=self.repeats, stale_suspected=suspect)
        if self.ignore and not self.tolerant:
            x, y, w, h = self.ignore
            overlay = original[y:y+h, x:x+w]
            changed = same and not np.array_equal(overlay, self.previous_overlay)
            quality["overlay_only_change"] = changed
            self.overlay_changes += int(changed)
            self.previous_overlay = overlay.copy()
        if self.history is not None:
            quality["cycle_suspected"] = cycle_suspected
        return quality


class Tracker:
    WEAK_IOU = .5

    def __init__(self, *, allow_weak_chains=True, motion_gap=False, prefer_direct=False):
        self.motion_gap = motion_gap
        self.prefer_direct = prefer_direct
        self.velocity = {}
        self.allow_weak_chains = allow_weak_chains
        self.active = {}
        self.count = 0

    def _recover(self, available, frame, label, box):
        # Rescue only a unique strong match after one to three missing frames.
        matches = []
        for k in available & self.velocity.keys():
            kind, last, seen, _ = self.active[k]
            dt = frame - seen
            if kind != label or dt < 2:
                continue
            dx, dy = self.velocity[k]
            projected = [v + dt*d for v, d in zip(last, (dx, dy, dx, dy))]
            if iou(box, projected) >= .6:
                matches.append(k)
        return matches[0] if len(matches) == 1 else None

    def _ordered(self, frame, detections, threshold, available, reserved):
        weak, strong = [], []
        sole = {}
        claims = {}
        sole_claims = {}
        for detection in sorted(detections, key=lambda d: -d[1]):
            label, score, box = detection
            if score < threshold:
                weak.append(detection)
                continue
            matches = [(iou(box, self.active[k][1]), k) for k in available
                       if self.active[k][0] == label]
            viable = [(v, k) for v, k in matches if v >= .25]
            for _, key in viable:
                claims[key] = claims.get(key, 0) + 1
            if len(viable) == 1:
                value, key = viable[0]
                sole_claims[key] = sole_claims.get(key, 0) + 1
                sole[key] = max(value, sole.get(key, 0))
            strong.append((detection, viable))

        # Motion is a fallback. A single strong box with a clear direct
        # match should not lose its ID to a higher-scoring projection.
        if self.motion_gap and self.prefer_direct:
            reserved.update(k for k, value in sole.items()
                            if claims[k] == 1 and value >= .6)

        # Two fresh tracks, two strong boxes, and both prefer the same ID.
        # Giving that ID to the box with more to lose maximizes total IoU.
        margins = {}
        for _, viable in strong:
            if len(viable) == 2:
                (best, key), (second, other) = sorted(viable, reverse=True)
                if best > second:
                    pair = (key, other)
                    margins[pair] = max(margins.get(pair, 0), best - second)

        # Give a tighter sole claimant first choice when the competing
        # detection has a second fresh match. Keep score order otherwise.
        deferred = []
        for detection, viable in strong:
            if len(viable) == 1:
                value, key = viable[0]
                if (claims[key] == 2 and self.active[key][2] == frame-1
                        and sole[key] > value
                        and sole_claims[key] == 2):
                    deferred.append(detection)
                    continue
            if (len(viable) == 2 and
                    all(self.active[k][2] == frame-1 for _, k in viable)):
                # Only an isolated pair qualifies. Unrelated detections
                # elsewhere in the frame cannot change this decision.
                (value, key), (alt, other) = sorted(viable, reverse=True)
                if (claims[key] == claims[other] == 2 and value > alt
                        and margins.get((key, other), 0) > value - alt + 1e-9):
                    deferred.append(detection)
                    continue
                if claims[key] == 2 and claims[other] == 1 and sole.get(key, 0) > value:
                    deferred.append(detection)
                    continue
            yield detection
        yield from deferred

        # Strong assignments have consumed their tracks. Rank weak proposals
        # by continuity with remaining eligible tracks, then by score.
        def continuity(detection):
            label, _, box = detection
            return max((iou(box, self.active[k][1]) for k in available
                        if self._eligible(k, label, frame, True)), default=0)

        yield from sorted(weak, key=continuity, reverse=True)

    def _eligible(self, key, label, frame, weak):
        kind, _, seen, was_weak = self.active[key]
        return kind == label and (not weak or (
            seen == frame - 1 and (self.allow_weak_chains or not was_weak)))

    def resolve_vehicle_pairs(self, frame, detections, threshold):
        """Resolve isolated car/truck duplicates before assigning track IDs."""
        cars = [i for i, d in enumerate(detections) if d[0] == "car"]
        trucks = [i for i, d in enumerate(detections) if d[0] == "truck"]
        pairs = {}
        for i in cars:
            for j in trucks:
                if iou(detections[i][2], detections[j][2]) >= .90:
                    pairs.setdefault(i, []).append(j)
                    pairs.setdefault(j, []).append(i)

        def supported(detection):
            label, _, box = detection
            return any(kind == label and not weak and 1 <= frame-seen <= 2
                       and iou(last, box) >= .60
                       for kind, last, seen, weak in self.active.values())

        removed = {}
        for i in cars:
            if len(pairs.get(i, [])) != 1:
                continue
            j = pairs[i][0]
            if len(pairs[j]) != 1:
                continue
            high, low = sorted((i, j), key=lambda k: (-detections[k][1], k))
            first, second = detections[high], detections[low]
            if first[1] < threshold:
                continue
            a, b = supported(first), supported(second)
            if a and b:
                continue
            # A recent track breaks near ties between two strong predictions.
            if b and second[1] >= threshold and first[1]-second[1] <= .05:
                high, low = low, high
            label, score, box = detections[low]
            removed[low] = dict(label=label, score=score, box=box,
                                kept_label=detections[high][0],
                                iou=iou(first[2], second[2]))
        return [d for i, d in enumerate(detections) if i not in removed], list(removed.values())

    def can_continue(self, frame, label, box):
        """Check a weak proposal before assignment without mutating history."""
        return any(self._eligible(k, label, frame, True)
                   and iou(box, track[1]) >= self.WEAK_IOU
                   for k, track in self.active.items())

    def update(self, frame, detections, threshold=0.):
        self.active = {k:v for k,v in self.active.items() if frame-v[2] <= 4}
        self.velocity = {k:v for k,v in self.velocity.items() if k in self.active}
        available = set(self.active)
        rows = []
        # Strong matches get first choice. A weak box can only continue a
        # same-class track from the previous frame. Require fresh strong
        # evidence before another weak match when the optional limit is enabled.
        reserved = set()
        for label, score, box in self._ordered(frame, detections, threshold, available, reserved):
            weak = score < threshold
            candidates = [(iou(box, self.active[k][1]), k) for k in available
                          if self._eligible(k, label, frame, weak)]
            # On exact overlap ties prefer the most recent observation.
            overlap, key = max(candidates, default=(0, 0), key=lambda match: (
                match[0], self.active[match[1]][2], match[1]))
            if weak and overlap < self.WEAK_IOU:
                continue
            recovered = None
            if self.motion_gap and not weak and overlap < .25:
                candidate = self._recover(available, frame, label, box)
                # Check ambiguity before excluding reserved IDs.
                if candidate not in reserved:
                    recovered = candidate
            if overlap >= .25 or recovered is not None:
                if recovered is not None:
                    key = recovered
                available.remove(key)
                gap = frame - self.active[key][2] - 1
                event = "continued_low" if weak else ("reacquired" if gap else "tracked")
            else:
                self.count += 1
                key, gap, event = self.count, 0, "new"
            if recovered is not None:
                event = "motion_reacquired"
            self.velocity.pop(key, None)
            if self.motion_gap and not weak and key in self.active:
                _, prev, seen, was_weak = self.active[key]
                if not was_weak and seen == frame - 1:
                    self.velocity[key] = tuple(
                        (box[j]+box[j+2]-prev[j]-prev[j+2])/2 for j in (0, 1))
            self.active[key] = (label, box, frame, weak)
            rows.append(dict(track=key, label=label, score=score, box=box,
                             event=event, gap_frames=gap))
        return rows


class RepeatRecovery:
    """Record IDs that fail to link on the first fresh frame after skips."""
    def __init__(self):
        self.last = {}
        self.skips = 0
        self.unlinked = 0

    def observe(self, skipped, rows):
        if skipped:
            self.skips += 1
            return {}
        current = {row["track"]: row["label"] for row in rows}
        event = {}
        if self.skips:
            lost = [{"track": key, "label": label} for key, label in self.last.items()
                    if current.get(key) != label]
            self.unlinked += len(lost)
            event = {"resumed_after_skips": self.skips, "unlinked_tracks": lost}
            self.skips = 0
        self.last = current
        return event


def review_title(row):
    """Make below-threshold continuations identifiable without color cues."""
    prefix = "WEAK " if row["event"] == "continued_low" else ""
    return f"{prefix}{row['label']} #{row['track']}  {row['score']:.0%}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", nargs="?")
    parser.add_argument("--frames", type=int, default=0, help="0 processes full clip")
    parser.add_argument("--threshold", type=float, default=.35)
    lighting = parser.add_mutually_exclusive_group()
    lighting.add_argument("--robust-contrast", action="store_true",
                          help="Allow up to 0.5 percent extreme pixels during contrast estimation")
    lighting.add_argument("--stretch-contrast", action="store_true",
                          help="Expand narrow midtone ranges for inference only")
    lighting.add_argument("--lift-shadows", action="store_true",
                          help="Apply local bounded gain to dark neighborhoods for inference")
    lighting.add_argument("--normalize-dark", action="store_true",
                          help="Extend bounded gain smoothly to median 100")
    lighting.add_argument("--lift-dark", action="store_true",
                        help="Apply bounded gain to dark detector inputs only")
    parser.add_argument("--resolve-vehicles", action="store_true",
                        help="Resolve near-identical car and truck boxes before tracking")
    parser.add_argument("--tile-person", action="store_true",
                        help="Retry on two landscape crops if no person can start or continue a track")
    parser.add_argument("--tile-bicycle", action="store_true",
                        help="Retry on two landscape crops if no bicycle can start or continue a track")
    parser.add_argument("--mirror-bicycle", action="store_true",
                        help="Retry when no bicycle can start or continue a track")
    parser.add_argument("--mirror-person", action="store_true",
                        help="Retry when no person can start or continue a track")
    parser.add_argument("--white-regions", action="store_true",
                        help="Flag adjacent near-white cells in a 4x4 grid")
    parser.add_argument("--dark-regions", action="store_true",
                        help="Flag adjacent near-black cells in a 4x4 grid")
    parser.add_argument("--sparse-blackout", action="store_true",
                        help="Allow one bright pixel per 10000 inspected pixels in blackout checks")
    parser.add_argument("--blackout-ignore", type=int, nargs=4, metavar=("X","Y","W","H"),
                        help="Exclude a fixed overlay from near-black checks only (pixels)")
    parser.add_argument("--skip-exact-repeats", action="store_true",
                        help="Advance time without observations on identical decoded frames")
    parser.add_argument("--repeat-cycle", action="store_true",
                        help="Flag exact alternating two-frame loops")
    parser.add_argument("--tolerant-repeat", action="store_true",
                        help="Allow up to two levels of pixel jitter in repeat checks")
    parser.add_argument("--repeat-ignore", type=int, nargs=4, metavar=("X","Y","W","H"),
                        help="Exclude a fixed overlay from repeat checks only (pixels)")
    parser.add_argument("--prefer-direct", action="store_true",
                        help="With --motion-gap, protect unique strong last-box matches")
    parser.add_argument("--motion-gap", action="store_true",
                        help="Attempt constant-velocity association across short gaps")
    parser.add_argument("--limit-weak", action="store_true",
                        help="Require a strong match between weak continuations")
    parser.add_argument("--continue-at", type=float,
                        help="Optional lower score floor for matching existing IDs")
    parser.add_argument("--fingerprint", action="store_true",
                        help="Record cumulative decoded input hashes for local replay comparison")
    parser.add_argument("--out", default="runs/demo")
    args = parser.parse_args()
    if not 0 < args.threshold < 1 or args.frames < 0:
        parser.error("Use threshold between 0 and 1 and nonnegative frame limit")
    if args.continue_at is not None and not 0 < args.continue_at < args.threshold:
        parser.error("--continue-at must be positive and below --threshold")
    if args.prefer_direct and not args.motion_gap:
        parser.error("--prefer-direct requires --motion-gap")
    if args.limit_weak and args.continue_at is None:
        parser.error("--limit-weak requires --continue-at")
    if args.skip_exact_repeats and (args.tolerant_repeat or args.repeat_ignore):
        parser.error("--skip-exact-repeats requires exact full-frame comparison")
    cv.setNumThreads(4)
    cap = cv.VideoCapture(args.video or asset("street.mp4"))
    ok, frame = cap.read()
    if not ok:
        parser.error("Cannot decode input video")
    try:
        RepeatMonitor(args.repeat_ignore).observe(frame)
        exclude_overlay(frame, args.blackout_ignore)
    except ValueError as error:
        parser.error(str(error))
    detector, tracker = Detector(args.continue_at or args.threshold), Tracker(
        allow_weak_chains=not args.limit_weak, motion_gap=args.motion_gap,
        prefer_direct=args.prefer_direct)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    h, w = frame.shape[:2]
    fps = cap.get(cv.CAP_PROP_FPS) or 30
    fingerprint = hashlib.sha256(f"{w}x{h}@{fps!r}:BGR8".encode()) if args.fingerprint else None
    writer = cv.VideoWriter(str(out/"review.mp4"), cv.VideoWriter_fourcc(*"mp4v"), fps, (w,h+54))
    if not writer.isOpened():
        raise RuntimeError("MP4 writer unavailable")
    timings, counts, gaps = [], {}, 0
    monitor = RepeatMonitor(args.repeat_ignore, tolerant=args.tolerant_repeat, cycle=args.repeat_cycle)
    bright_frames = partial_frames = black_frames = white_frames = 0
    recovery = RepeatRecovery()
    continued = retries = suppressed = skipped = 0
    tile_counts = {label: [0, 0] for label, enabled in
                   (("person", args.tile_person), ("bicycle", args.tile_bicycle)) if enabled}
    mirror_counts = {label: 0 for label, enabled in
                     (("person", args.mirror_person), ("bicycle", args.mirror_bicycle))
                     if enabled}
    with (out/"events.jsonl").open("w") as log:
        while ok and (not args.frames or len(timings) < args.frames):
            n = len(timings)
            quality = monitor.observe(frame)
            if fingerprint is not None:
                fingerprint.update(frame.tobytes())
                quality["input_prefix_sha256"] = fingerprint.hexdigest()
            quality["near_black"] = near_black(frame, args.blackout_ignore, sparse=args.sparse_blackout)
            if args.dark_regions:
                quality["dark_cells"] = dark_regions(frame)
                partial_frames += int(bool(quality["dark_cells"]))
            quality.update(whiteout_metrics(frame, regions=args.white_regions))
            bright_frames += int(bool(quality.get("white_cells")))
            white_frames += int(quality["whiteout_suspected"])
            black_frames += int(quality["near_black"])
            start = time.perf_counter()
            image, gain = frame, 1.0
            if args.stretch_contrast or args.robust_contrast:
                image, gain, offset = stretch_contrast(frame, robust=args.robust_contrast)
                quality["input_offset"] = round(offset, 4)
            elif args.lift_shadows:
                image, quality["max_shadow_gain"] = lift_shadows(frame)
            elif args.lift_dark or args.normalize_dark:
                image, gain = lift_dark(frame, continuous=args.normalize_dark)
            quality["input_gain"] = round(gain, 4)
            skip = args.skip_exact_repeats and quality["repeat_count"] > 0
            if args.skip_exact_repeats:
                quality["observation_skipped"] = skip
            if skip:
                # Age tracks normally. No inference pass may refresh stale boxes.
                skipped += 1
                detections, missing = [], set()
                if mirror_counts:
                    quality.update(mirror_retry=False, mirror_classes=[])
                for target in tile_counts:
                    quality[f"{target}_tile_retry"] = False
            else:
                detections = detector.detect(image)
                if mirror_counts:
                    detections, missing = retry_missing(
                        detector, image, detections, mirror_counts, tracker=tracker,
                        frame=n, threshold=args.threshold)
                    quality["mirror_retry"] = bool(missing)
                    quality["mirror_classes"] = sorted(missing)
                    retries += int(bool(missing))
                for target, stats in tile_counts.items():
                    detections, tiled = tile_missing(
                        detector, image, detections, args.threshold, target=target,
                        tracker=tracker, frame=n)
                    quality[f"{target}_tile_retry"] = tiled
                    if tiled:
                        stats[0] += 1
                        stats[1] += int(any(d[0] == target for d in detections))
            if args.resolve_vehicles:
                detections, conflicts = tracker.resolve_vehicle_pairs(n, detections, args.threshold)
                quality["suppressed_vehicles"] = conflicts
                suppressed += len(conflicts)
            rows = tracker.update(n, detections, args.threshold if args.continue_at else 0.)
            if args.skip_exact_repeats:
                quality.update(recovery.observe(skip, rows))
            if mirror_counts:
                for label in missing:
                    if quality.get(f"{label}_tile_retry"):
                        continue  # A later crop pass supplied any match here.
                    mirror_counts[label] += int(any(row["label"] == label for row in rows))
            ms = round((time.perf_counter()-start)*1000, 2)
            timings.append(ms)
            for row in rows:
                label = row["label"]
                weak = row["event"] == "continued_low"
                continued += int(weak)
                counts[label] = counts.get(label, 0)+1
                gaps += int(row["event"] in ("reacquired", "motion_reacquired"))
                x,y,r,b = row["box"]
                color = (139,235,63) if label == "person" else (36,200,255)
                cv.rectangle(frame, (x,y), (r,b), color, 2)
                if weak:
                    color = (255, 190, 255)
                title = review_title(row)
                width = max(175, cv.getTextSize(title, 0, .5, 1)[0][0] + 10)
                left, top = max(0,min(x,w-width)), max(23,y)
                cv.rectangle(frame,(left,top-23),(left+width-1,top),color,-1)
                cv.putText(frame,title,(left+5,top-6),0,.5,(19,24,31),1,cv.LINE_AA)
            log.write(json.dumps(dict(frame=n,seconds=round(n/fps,3),latency_ms=ms,
                                      objects=len(rows),detections=rows, **quality))+"\n")
            canvas = cv.copyMakeBorder(frame,54,0,0,0,cv.BORDER_CONSTANT,value=(40,29,19))
            cv.putText(canvas,"ROADWATCH", (16,35),0,.72,(149,245,83),2,cv.LINE_AA)
            cv.putText(canvas,f"{n/fps:06.2f}s     FRAME {n:04}     OBJECTS {len(rows)}",
                       (190,34),0,.56,(246,246,246),1,cv.LINE_AA)
            warning = None
            if skip:
                warning = "REPEAT - NO NEW OBSERVATION"
            elif quality["whiteout_suspected"]:
                warning = "NEAR WHITE"
            elif quality["near_black"]:
                warning = "NEAR BLACK"
            elif quality.get("white_cells"):
                warning = "WHITE REGION"
            elif quality.get("dark_cells"):
                warning = "DARK REGION"
            elif quality.get("cycle_suspected"):
                warning = "TWO-FRAME LOOP"
            elif quality.get("overlay_only_change"):
                warning = "ONLY OVERLAY CHANGED - CHECK DATA"
            elif quality["stale_suspected"]:
                warning = "NEAR REPEAT" if args.tolerant_repeat else "REPEATED IMAGE"
            if not warning and quality.get("unlinked_tracks"):
                warning = (f"RESUMED AFTER {quality['resumed_after_skips']} SKIPS"
                           f" / {len(quality['unlinked_tracks'])} UNLINKED")
            if warning:
                cv.rectangle(canvas, (0, 0), (w-1, 53), (30, 42, 150), -1)
                cv.putText(canvas, f"{warning}   /   FRAME {n}", (12, 34),
                           0, .6, (255, 255, 255), 2, cv.LINE_AA)
            writer.write(canvas)
            ok, frame = cap.read()
    writer.release()
    cap.release()
    summary = dict(whiteout_frames=white_frames, near_black_frames=black_frames, stale_suspected_frames=monitor.flagged, frames=len(timings), threshold=args.threshold, tracks=tracker.count,
                   detections_by_class=counts, reacquisitions=gaps,
                   p95_detection_tracking_ms=round(float(np.percentile(timings,95)),2))
    for target, (attempts, hits) in tile_counts.items():
        summary[f"{target}_tile_retries"] = attempts
        summary[f"{target}_tile_hits"] = hits
    if args.skip_exact_repeats:
        summary["skipped_repeat_frames"] = skipped
        summary["unlinked_after_repeats"] = recovery.unlinked
    if args.lift_shadows:
        summary["lift_shadows"] = True
    if args.resolve_vehicles:
        summary["suppressed_vehicle_boxes"] = suppressed
    if args.dark_regions:
        summary["dark_region_frames"] = partial_frames
    if args.white_regions:
        summary["white_region_frames"] = bright_frames
    if mirror_counts:
        summary["mirror_retries"] = retries
        for label, count in mirror_counts.items():
            summary[f"mirror_{label}_frames"] = count
    if args.motion_gap:
        summary["prefer_direct"] = args.prefer_direct
    if args.repeat_ignore and not args.tolerant_repeat:
        summary["overlay_only_frames"] = monitor.overlay_changes
    summary.update(repeat_cycle=args.repeat_cycle, tolerant_repeat=args.tolerant_repeat, sparse_blackout=args.sparse_blackout, robust_contrast=args.robust_contrast, stretch_contrast=args.stretch_contrast, blackout_ignore=args.blackout_ignore, normalize_dark=args.normalize_dark, lift_dark=args.lift_dark, repeat_ignore=args.repeat_ignore, motion_gap=args.motion_gap, limit_weak=args.limit_weak, continue_at=args.continue_at, continued_low=continued)
    (out/"summary.json").write_text(json.dumps(summary,indent=2))
    print(summary)


if __name__ == "__main__":
    main()
