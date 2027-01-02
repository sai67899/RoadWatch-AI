"""Index RoadWatch tracking gap events after a replay."""
import argparse
from collections import deque
import json
import re
from pathlib import Path

from store import Store, LABELS


def summaries(lines, clip, *, include_overlay=False):
    # Tracker IDs can return after at most three missed frames.
    skipped = deque(maxlen=3)
    for line in lines:
        if not line.strip():
            continue
        row = json.loads(line)
        if row.get("observation_skipped"):
            skipped.append(int(row["frame"]))
        if include_overlay and row.get("overlay_only_change"):
            n = row["frame"]
            prefix = row.get("input_prefix_sha256")
            if type(n) is not int or n < 1 or not re.fullmatch(r"[0-9a-f]{64}", prefix or ""):
                raise ValueError("Overlay review needs a positive frame and --fingerprint")
            for d in row["detections"]:
                if d["label"] not in LABELS or type(d["track"]) is not int or d["track"] < 1:
                    raise ValueError("Invalid overlay detection")
                yield (f"{clip} | {d['label']} track {d['track']} overlay change only "
                       f"at frame {n} | prefix {prefix}")
        linked = [d for d in row["detections"]
                  if d.get("event") in ("reacquired", "motion_reacquired")]
        events = [(d, False) for d in linked]
        events.extend((d, True) for d in row.get("unlinked_tracks", []))
        for detection, unlinked in events:
            end = int(row["frame"])
            gap = int(row["resumed_after_skips"] if unlinked else detection["gap_frames"])
            if not 0 < gap <= end:
                raise ValueError(f"Invalid gap at frame {end}")
            if detection["label"] not in LABELS:
                raise ValueError("Unexpected road-user label")
            if type(detection["track"]) is not int or detection["track"] < 1:
                raise ValueError("Expected a positive numeric track ID")
            prefix = row.get("input_prefix_sha256")
            if prefix is not None and not re.fullmatch(r"[0-9a-f]{64}", prefix):
                raise ValueError("Invalid decoded input fingerprint")
            evidence = f" | prefix {prefix}" if prefix else ""
            outcome = "reacquired"
            if unlinked:
                outcome = "unlinked"
                evidence = " | skipped repeats all" + evidence
            else:
                held = [str(n) for n in skipped if end-gap <= n < end]
                if held:
                    evidence = " | skipped repeats " + ",".join(held) + evidence
            yield (f"{clip} | {detection['label']} track {detection['track']} "
                   f"missing frames {end-gap} through {end-1} "
                   f"({gap} frame gap), {outcome} at frame {end}{evidence}")


def continuity(frames, label, start, end):
    """Inspect only the candidate's IDs across the gap and both neighbors."""
    if start < 1 or any(n not in frames for n in range(start-1, end+2)):
        return "unavailable"
    ids = [[d["track"] for d in frames[n] if d["label"] == label]
           for n in range(start-1, end+2)]
    if any(len(group) > 1 for group in ids):
        return "ambiguous (multiple detections)"
    if any(not group for group in ids):
        return "interrupted (missing detection)"
    if any(group != ids[0] for group in ids):
        return "interrupted (ID changed)"
    weak = [str(n) for n in range(start-1, end+2)
            if any(d["label"] == label and d.get("event") == "continued_low"
                   for d in frames[n])]
    status = f"continuous candidate ID {ids[0][0]}"
    if weak:
        status += " (weak continuation at " + ", ".join(weak) + ")"
    return status


def compare(matches, lines, *, context=False):
    """Report same-class evidence in aligned frames, never infer identity."""
    frames = {}
    prefixes = {}
    repeats = {}
    for line in lines:
        if not line.strip():
            continue
        row = json.loads(line)
        n = row["frame"]
        if n in frames:
            raise ValueError(f"Duplicate replay frame {n}")
        frames[n] = row["detections"]
        if row.get("overlay_only_change"):
            repeats[n] = "only overlay changed"
        elif row.get("observation_skipped"):
            repeats[n] = "observation skipped (repeat)"
        elif row.get("repeat_count") or row.get("stale_suspected"):
            repeats[n] = "repeat suspected"
        prefixes[n] = row.get("input_prefix_sha256")
    for summary in matches:
        details = summary.split(" | ", 1)[1]
        label = details.split()[0]
        overlay = re.search(r"overlay change only at frame (\d+)", details)
        if overlay:
            start = end = int(overlay[1])
        else:
            start, end = map(int, re.search(r"missing frames (\d+) through (\d+)", details).groups())
        yield summary
        expected = details.partition(" | prefix ")[2]
        if expected:
            through = end if overlay else end + 1
            actual = prefixes.get(through)
            if not actual:
                raise ValueError(f"Missing input fingerprint at frame {through}")
            if expected != actual:
                raise ValueError(f"Replay input mismatch through frame {through}")
            yield f"  decoded input matched through frame {through}"
        if context:
            status = continuity(frames, label, start, end)
            if overlay or any(n in repeats for n in range(start-1, end+2)):
                status = "fresh continuity unverified (repeat evidence)"
            yield f"  frames {start-1}..{end+1}: {status}"
        for n in range(start, end + 1):
            if n not in frames:
                yield f"  frame {n}: unavailable"
                continue
            if n in repeats and not frames[n]:
                yield f"  frame {n}: {repeats[n]}"
                continue
            boxes = [f"track {d['track']} score {d['score']:.3f}"
                     + (" (weak continuation)" if d.get("event") == "continued_low" else "")
                     for d in frames[n] if d["label"] == label]
            note = f" ({repeats[n]})" if n in repeats else ""
            yield f"  frame {n}: {label} " + (", ".join(boxes) or "absent") + note


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--include-overlay", action="store_true",
                        help="Also index fingerprinted overlay-only detections for review")
    parser.add_argument("--index", type=Path)
    parser.add_argument("--clip", help="Stable, unique replay name")
    parser.add_argument("--query")
    parser.add_argument("--compare", type=Path, help="Aligned candidate events.jsonl")
    parser.add_argument("--context", action="store_true",
                        help="Check candidate track continuity through both sides of each gap")
    parser.add_argument("--db", default="~/.roadwatch-recall")
    args = parser.parse_args()
    if not (args.index or args.query) or (args.index and not args.clip):
        parser.error("Use --index FILE with --clip NAME, or --query TEXT")
    if args.context and not args.compare:
        parser.error("--context requires --compare")
    if args.compare and not (args.clip and args.query):
        parser.error("--compare needs --query and the historical --clip")
    if args.clip and not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", args.clip):
        parser.error("Use a short anonymous clip ID with letters, digits, - or _")
    store = Store(args.db, "roadwatch")
    if args.index:
        with args.index.open(encoding="utf8") as stream:
            rows = list(summaries(stream, args.clip, include_overlay=args.include_overlay))
        kind = "records" if args.include_overlay else "gaps"
        print(f"Added {store.add(rows)} new {kind}")
    if args.query:
        matches = store.search(args.query, clip=args.clip)
        if args.compare and matches:
            if any(" | prefix " not in item for item in matches):
                print("Warning: historical input without fingerprint. Alignment unverified.")
            with args.compare.open(encoding="utf8") as stream:
                try:
                    matches = list(compare(matches, stream, context=args.context))
                except ValueError as error:
                    parser.error(str(error))
        print("\n".join(matches) or "No matching gaps")


if __name__ == "__main__":
    main()
