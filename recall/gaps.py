"""Index RoadWatch reacquisition events after a replay."""
import argparse
import json
import re
from pathlib import Path

from store import Store


def summaries(lines, clip):
    for line in lines:
        if not line.strip():
            continue
        row = json.loads(line)
        for detection in row["detections"]:
            if detection.get("event") not in ("reacquired", "motion_reacquired"):
                continue
            end = int(row["frame"])
            gap = int(detection["gap_frames"])
            if not 0 < gap <= end:
                raise ValueError(f"Invalid gap at frame {end}")
            if detection["label"] not in {"person", "bicycle", "car", "truck", "bus", "motorcycle"}:
                raise ValueError("Unexpected road-user label")
            if type(detection["track"]) is not int or detection["track"] < 1:
                raise ValueError("Expected a positive numeric track ID")
            prefix = row.get("input_prefix_sha256")
            if prefix is not None and not re.fullmatch(r"[0-9a-f]{64}", prefix):
                raise ValueError("Invalid decoded input fingerprint")
            evidence = f" | prefix {prefix}" if prefix else ""
            yield (f"{clip} | {detection['label']} track {detection['track']} "
                   f"missing frames {end-gap} through {end-1} "
                   f"({gap} frame gap), reacquired at frame {end}{evidence}")


def compare(matches, lines):
    """Report same-class evidence in aligned frames, never infer identity."""
    frames = {}
    prefixes = {}
    for line in lines:
        if not line.strip():
            continue
        row = json.loads(line)
        n = row["frame"]
        if n in frames:
            raise ValueError(f"Duplicate replay frame {n}")
        frames[n] = row["detections"]
        prefixes[n] = row.get("input_prefix_sha256")
    for summary in matches:
        details = summary.split(" | ", 1)[1]
        label = details.split()[0]
        start, end = map(int, re.search(r"missing frames (\d+) through (\d+)", details).groups())
        yield summary
        expected = details.partition(" | prefix ")[2]
        if expected:
            actual = prefixes.get(end + 1)
            if not actual:
                raise ValueError(f"Missing input fingerprint at return frame {end+1}")
            if expected != actual:
                raise ValueError(f"Replay input mismatch through frame {end+1}")
            yield f"  decoded input matched through frame {end+1}"
        for n in range(start, end + 1):
            if n not in frames:
                yield f"  frame {n}: unavailable"
                continue
            boxes = [f"track {d['track']} score {d['score']:.3f}"
                     for d in frames[n] if d["label"] == label]
            yield f"  frame {n}: {label} " + (", ".join(boxes) or "absent")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", type=Path)
    parser.add_argument("--clip", help="Stable, unique replay name")
    parser.add_argument("--query")
    parser.add_argument("--compare", type=Path, help="Aligned candidate events.jsonl")
    parser.add_argument("--db", default="~/.roadwatch-recall")
    args = parser.parse_args()
    if not (args.index or args.query) or (args.index and not args.clip):
        parser.error("Use --index FILE with --clip NAME, or --query TEXT")
    if args.compare and not (args.clip and args.query):
        parser.error("--compare needs --query and the historical --clip")
    if args.clip and not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", args.clip):
        parser.error("Use a short anonymous clip ID with letters, digits, - or _")
    store = Store(args.db, "roadwatch")
    if args.index:
        with args.index.open(encoding="utf8") as stream:
            rows = list(summaries(stream, args.clip))
        print(f"Added {store.add(rows)} new gaps")
    if args.query:
        matches = store.search(args.query, clip=args.clip)
        if args.compare and matches:
            if any(" | prefix " not in item for item in matches):
                print("Warning: historical input without fingerprint. Alignment unverified.")
            with args.compare.open(encoding="utf8") as stream:
                try:
                    matches = list(compare(matches, stream))
                except ValueError as error:
                    parser.error(str(error))
        print("\n".join(matches) or "No matching gaps")


if __name__ == "__main__":
    main()
