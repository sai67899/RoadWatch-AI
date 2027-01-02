"""Exercise two similar replays in separate local Mem0 processes."""
import subprocess
import sys
import tempfile
from pathlib import Path


def check(db, clip, *args, expect=0):
    result = subprocess.run([sys.executable, "recall/gaps.py", "--db", db, "--clip", clip,
                             *args], capture_output=True, text=True)
    if result.returncode != expect:
        raise RuntimeError(result.stderr or result.stdout)
    return result.stderr if expect else result.stdout


def require(output, expected):
    if expected not in output:
        raise AssertionError(f"Expected {expected!r} in {output!r}")


def main():
    short = "runs/short-after/events.jsonl"
    long = "runs/long-after/events.jsonl"
    for path in (short, long):
        if not Path(path).is_file():
            raise SystemExit("Run the two replays in LONG_HOLD.md first")
    with tempfile.TemporaryDirectory() as db:
        cases = [("short", short, "reacquired", 32), ("long", long, "unlinked", 34)]
        for count in (1, 0):
            for clip, path, _, _ in cases:
                require(check(db, clip, "--index", path), f"Added {count} new gaps")
        for clip, path, outcome, end in cases:
            output = check(db, clip, "--query", "person skipped 31", "--compare", path, "--context")
            require(output, f"{clip} | person track 1 missing frames 30 through {end}")
            require(output, f"{outcome} at frame {end+1}")
            require(output, f"decoded input matched through frame {end+1}")
            require(output, "frame 31: observation skipped")
            if output.count("missing frames") != 1:
                raise AssertionError("Unexpected additional gap")
            print(output)
        require(check(db, "short", "--query", "person skipped 34"), "No matching gaps")
        require(check(db, "long", "--query", "bicycle skipped 31"), "No matching gaps")
        require(check(db, "short", "--query", "person skipped 31", "--compare", long,
                      expect=2), "Replay input mismatch through frame 33")
        print("PASS: two matches, zero duplicate inserts, wrong frame/class/clip rejected")


if __name__ == "__main__":
    main()
