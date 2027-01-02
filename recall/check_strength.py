"""Check one remembered walker gap against two real CPU replays (STRENGTH.md)."""
import tempfile
from check_holds import check, require


def main():
    with tempfile.TemporaryDirectory() as db:
        for expected in (1, 0):
            result = check(db, "walker", "--index", "runs/m04-base/events.jsonl")
            require(result, f"Added {expected} new gaps")
        for name, weak in (("after", True), ("strong", False)):
            result = check(db, "walker", "--query", "person missing 30", "--context",
                           "--compare", f"runs/m04-{name}/events.jsonl")
            require(result, "decoded input matched through frame 31")
            require(result, "frames 29..31: continuous candidate ID 1")
            require(result, "frame 30: person track 1 score")
            if weak:
                require(result, "weak continuation at 30")
                require(result, "(weak continuation)")
            elif "weak continuation" in result:
                raise AssertionError(result)
            print(name, result)
        for query in ("bicycle missing 30", "person missing 31"):
            require(check(db, "walker", "--query", query), "No matching gaps")
        require(check(db, "other", "--query", "person missing 30"), "No matching gaps")
        print("PASS: distinct continuation evidence, zero duplicates, class/frame/clip controls")


if __name__ == "__main__":
    main()
