"""Index RoadWatch reacquisition events after a replay."""
import argparse
import json
from pathlib import Path

from store import Store


def summaries(lines, clip):
    for line in lines:
        if not line.strip():
            continue
        row = json.loads(line)
        for detection in row["detections"]:
            if detection.get("event") != "reacquired":
                continue
            end = int(row["frame"])
            gap = int(detection["gap_frames"])
            if not 0 < gap <= end:
                raise ValueError(f"Invalid gap at frame {end}")
            yield (f"{clip} | {detection['label']} track {detection['track']} "
                   f"missing frames {end-gap} through {end-1} "
                   f"({gap} frame gap), reacquired at frame {end}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", type=Path)
    parser.add_argument("--clip", help="Stable, unique replay name")
    parser.add_argument("--query")
    parser.add_argument("--db", default="~/.roadwatch-recall")
    args = parser.parse_args()
    if not (args.index or args.query) or (args.index and not args.clip):
        parser.error("Use --index FILE with --clip NAME, or --query TEXT")
    store = Store(args.db, "roadwatch")
    if args.index:
        with args.index.open(encoding="utf8") as stream:
            rows = list(summaries(stream, args.clip))
        print(f"Added {store.add(rows)} new gaps")
    if args.query:
        print("\n".join(store.search(args.query)) or "No matching gaps")


if __name__ == "__main__":
    main()
