import unittest
from roadwatch import Tracker, iou

person = ("person", .9, [0,0,20,30])


class TrackingTests(unittest.TestCase):
    def setUp(self):
        self.t = Tracker()
        self.t.update(0, [person])

    def test_overlap(self):
        self.assertEqual(iou(person[2], person[2]), 1)
        self.assertEqual(iou(person[2], [21,30,35,50]), 0)

    def test_gap(self):
        self.t.update(1, [])
        row = self.t.update(2, [person])[0]
        self.assertEqual((row["event"],row["gap_frames"],row["track"]),("reacquired",1,1))

    def test_expiry(self):
        self.assertEqual(self.t.update(5,[person])[0]["track"],2)

    def test_unique_assignment(self):
        rows = self.t.update(1,[person,person])
        self.assertEqual([r["track"] for r in rows],[1,2])

    def test_class_change(self):
        self.assertEqual(self.t.update(1,[("car",.8,person[2])])[0]["track"],2)
