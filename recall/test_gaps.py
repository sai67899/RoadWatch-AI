import json
import unittest
from gaps import summaries


class GapTest(unittest.TestCase):
    def test_gap(self):
        row = {"frame": 31, "detections": [{"event": "new"},
               {"event": "reacquired", "track": 1, "label": "person",
                "gap_frames": 1, "box": [567]}]}
        result = list(summaries([json.dumps(row)], "demo"))
        self.assertEqual(len(result), 1)
        self.assertIn("missing frames 30 through 30", result[0])
        self.assertNotIn("567", result[0])

    def test_bad_gap(self):
        with self.assertRaises(ValueError):
            list(summaries(['{"frame":1,"detections":[{"event":"reacquired","gap_frames":2}]}'], "demo"))

    def test_compare_distinguishes_absence_from_missing_log(self):
        from gaps import compare
        gap = "demo | person track 1 missing frames 30 through 31 (2 frame gap), reacquired at frame 32"
        row = json.dumps({"frame": 30, "detections": [{"label": "car"}]})
        self.assertEqual(list(compare([gap], [row])),
                         [gap, "  frame 30: person absent", "  frame 31: unavailable"])
        with self.assertRaises(ValueError):
            list(compare([gap], [row, row]))

    def test_motion_recovery_is_indexed(self):
        row = {"frame": 8, "detections": [{"event": "motion_reacquired", "track": 3,
                                          "label": "person", "gap_frames": 1}]}
        self.assertIn("missing frames 7 through 7", next(summaries([json.dumps(row)], "motion")))

    def test_persistent_exact_retrieval(self):
        import subprocess
        import sys
        import tempfile
        from pathlib import Path
        from store import Store
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(__file__).resolve().parents[1]
            command = [sys.executable, "recall/gaps.py", "--db", tmp, "--clip", "example",
                       "--index", "example/events.jsonl"]
            for count in (1, 0):
                output = subprocess.check_output(command, cwd=root, text=True)
                self.assertIn(f"Added {count} new gaps", output)
            store = Store(tmp, "roadwatch")
            self.assertEqual(len(store.search("person missing 30", "example")), 1)
            for query in ("bicycle missing 30", "person missing 31", "person missing 1"):
                self.assertFalse(store.search(query))
            self.assertFalse(store.search("person missing 30", "other"))
            gap = "blur | person track 2 missing frames 29 through 31 (3 frame gap), reacquired at frame 32"
            self.assertEqual(store.add([gap, gap]), 1)
            self.assertEqual(store.search("person missing 30", "blur"), [gap])

    def test_reject_free_text_in_indexed_fields(self):
        for label, track in [("unexpected", 1), ("person", "free text")]:
            row = {"frame": 4, "detections": [{"event": "reacquired", "track": track,
                                               "label": label, "gap_frames": 1}]}
            with self.assertRaises(ValueError):
                list(summaries([json.dumps(row)], "demo"))

    def test_compare_reports_new_track_without_assuming_identity(self):
        from gaps import compare
        gap = "demo | person track 1 missing frames 30 through 30 (1 frame gap), reacquired at frame 31"
        row = json.dumps({"frame": 30, "detections": [{"label": "person", "track": 8, "score": .48}]})
        self.assertEqual(list(compare([gap], [row])), [gap, "  frame 30: person track 8 score 0.480"])

    def test_fingerprint_checks_return_frame_before_comparison(self):
        from gaps import compare
        row = {"frame": 31, "input_prefix_sha256": "a"*64,
               "detections": [{"event": "reacquired", "label": "person", "track": 1,
                               "gap_frames": 1}]}
        matches = list(summaries([json.dumps(row)], "demo"))
        result = list(compare(matches, [json.dumps(row)]))
        self.assertIn("  decoded input matched through frame 31", result)
        self.assertIn("  frame 30: unavailable", result)
        for fingerprint in (None, "b"*64):
            row["input_prefix_sha256"] = fingerprint
            with self.assertRaises(ValueError):
                list(compare(matches, [json.dumps(row)]))

    def test_reject_invalid_fingerprint(self):
        row = {"frame": 8, "input_prefix_sha256": "not a digest",
               "detections": [{"event": "reacquired", "label": "person", "track": 2,
                               "gap_frames": 1}]}
        with self.assertRaises(ValueError):
            list(summaries([json.dumps(row)], "demo"))

    def test_candidate_context_checks_both_neighbors_and_id_changes(self):
        from gaps import continuity
        person = {"track": 8, "label": "person"}
        other = {"track": 7, "label": "person"}
        rows = {i: [person] for i in range(28, 32)}
        self.assertEqual(continuity(rows, "person", 29, 30), "continuous candidate ID 8")
        for frame in rows:
            for detections, reason in [([other], "ID changed"), ([], "missing detection"),
                                       ([person, other], "ambiguous")]:
                self.assertIn(reason, continuity({**rows, frame: detections}, "person", 29, 30))
        del rows[28]
        self.assertEqual(continuity(rows, "person", 29, 30), "unavailable")

    def test_context_never_matches_historical_id_by_number(self):
        from gaps import compare
        gap = "demo | person track 1 missing frames 30 through 30 (1 frame gap), reacquired at frame 31"
        rows = [json.dumps({"frame": n, "detections": [
            {"track": 8, "label": "person", "score": .71}, {"track": 1, "label": "car"}]})
                for n in range(29, 32)]
        self.assertIn("  frames 29..31: continuous candidate ID 8",
                      list(compare([gap], rows, context=True)))

    def test_skipped_frames_are_not_reported_as_absent(self):
        from gaps import compare
        data = [{"frame": 29, "detections": []},
                {"frame": 30, "observation_skipped": True, "detections": []},
                {"frame": 31, "detections": [{"track": 1, "label": "person",
                                               "event": "reacquired", "gap_frames": 1}]}]
        rows = list(map(json.dumps, data))
        matches = list(summaries(rows, "held"))
        self.assertIn("skipped repeats 30", matches[0])
        result = list(compare(matches, rows, context=True))
        self.assertIn("  frame 30: observation skipped (repeat)", result)
        self.assertIn("unverified", result[1])

    def test_repeated_same_id_cannot_confirm_fresh_continuity(self):
        from gaps import compare
        gap = "held | person track 1 missing frames 30 through 30 (1 frame gap), reacquired at frame 31"
        rows = [json.dumps({"frame": n, "repeat_count": int(n == 30),
                            "detections": [{"label": "person", "track": 1, "score": .85}]})
                for n in (29, 30, 31)]
        result = list(compare([gap], rows, context=True))
        self.assertIn("unverified", result[1])
        self.assertIn("repeat suspected", result[2])

    def test_mixed_gap_query_filters_exact_skipped_frames(self):
        from store import Store
        from unittest.mock import Mock
        store = Store.__new__(Store)
        store.filters = {}
        store.db = Mock()
        gap = ("held | person track 1 missing frames 30 through 31 (2 frame gap), "
               "reacquired at frame 32 | skipped repeats 30 | prefix " + "a"*64)
        store.db.get_all.return_value = {"results": [{"memory": gap}]}
        self.assertEqual(store.search("person skipped 30"), [gap])
        self.assertFalse(store.search("person skipped 31"))
        self.assertEqual(store.search("person missing 31"), [gap])

    def test_unlinked_history_filters(self):
        from store import Store
        from unittest.mock import Mock
        row = {"frame": 35, "resumed_after_skips": 5, "detections": [],
               "unlinked_tracks": [{"label": "person", "track": 1}]}
        gap, = summaries([json.dumps(row)], "long")
        self.assertIn("missing frames 30 through 34 (5 frame gap), unlinked at frame 35", gap)
        store = Store.__new__(Store)
        store.filters = {}
        store.db = Mock()
        store.db.get_all.return_value = {"results": [{"memory": gap}]}
        for n in range(30, 35):
            self.assertEqual(store.search(f"person unlinked skipped {n}"), [gap])
        for query in ("person skipped 29", "person skipped 35", "person reacquired 31"):
            self.assertFalse(store.search(query))

    def test_invalid_unlinked_id(self):
        row = {"frame": 35, "resumed_after_skips": 5, "detections": [],
               "unlinked_tracks": [{"label": "person", "track": "unknown"}]}
        with self.assertRaises(ValueError):
            list(summaries([json.dumps(row)], "long"))

    def test_overlay_review_is_separate_from_missing(self):
        from gaps import compare
        from store import Store
        from unittest.mock import Mock
        row = {"frame": 30, "input_prefix_sha256": "a"*64, "overlay_only_change": True,
               "detections": [{"track": 1, "label": "person", "score": .85}]}
        lines = [json.dumps(row)]
        self.assertFalse(list(summaries(lines, "tick")))
        event, = summaries(lines, "tick", include_overlay=True)
        store = Store.__new__(Store)
        store.filters = {}
        store.db = Mock()
        store.db.get_all.return_value = {"results": [{"memory": event}]}
        self.assertEqual(store.search("person overlay 30", "tick"), [event])
        for query in ("person overlay 1", "person missing 30", "car overlay 30", "person"):
            self.assertFalse(store.search(query))
        self.assertFalse(store.search("overlay 30", "other"))
        self.assertIn("only overlay changed", list(compare([event], lines))[-1])
        row.pop("overlay_only_change")
        self.assertIn("fresh continuity unverified", list(compare(
            [event], [json.dumps(row)], context=True))[2])
        row["input_prefix_sha256"] = "b"*64
        with self.assertRaisesRegex(ValueError, "mismatch through frame 30"):
            list(compare([event], [json.dumps(row)]))

    def test_overlay_requires_fingerprint(self):
        row = {"frame": 30, "overlay_only_change": True, "detections": []}
        with self.assertRaisesRegex(ValueError, "fingerprint"):
            list(summaries([json.dumps(row)], "tick", include_overlay=True))

    def test_context_distinguishes_weak_continuation_from_strong_retry(self):
        from gaps import compare
        gap = "demo | person track 7 missing frames 30 through 30 (1 frame gap), reacquired at frame 31"
        person = dict(track=1, label="person", score=.46, event="tracked")
        weak = dict(person, event="continued_low", score=.278)
        def replay(middle):
            rows = [json.dumps({"frame": n, "detections": [
                middle if n == 30 else person, dict(weak, label="car", track=9)]})
                for n in range(29, 32)]
            return list(compare([gap], rows, context=True))
        result = replay(weak)
        self.assertIn("weak continuation at 30", result[1])
        self.assertIn("score 0.278 (weak continuation)", result[2])
        self.assertNotIn("weak", " ".join(replay(person)))
        self.assertIn("ID changed", replay(dict(weak, track=2))[1])

    def test_weak_neighbors_and_ambiguity(self):
        from gaps import continuity
        weak = dict(track=1, label="person", event="continued_low")
        frames = {29: [weak], 30: [dict(weak, event="tracked")], 31: [weak]}
        self.assertIn("weak continuation at 29, 31", continuity(frames, "person", 30, 30))
        frames[30].append(dict(weak, track=2))
        self.assertIn("ambiguous", continuity(frames, "person", 30, 30))
