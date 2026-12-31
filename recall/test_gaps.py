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
