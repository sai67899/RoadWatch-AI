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

    def test_frame_30_continuation(self):
        t = Tracker()
        t.update(29, [("person", .8534, [535, 289, 582, 391])], .35)
        row, = t.update(30, [("person", .2776, [537, 284, 583, 390])], .35)
        self.assertEqual((row["track"], row["event"], row["score"]), (1, "continued_low", .2776))
        self.assertEqual(t.update(31, [("person", .8666, [536, 279, 586, 387])], .35)[0]["event"], "tracked")

    def test_weak_box_never_starts_or_revives(self):
        weak = ("person", .2, person[2])
        self.assertEqual(Tracker().update(0, [weak], .35), [])
        self.assertEqual(self.t.update(2, [weak], .35), [])
        self.assertEqual(self.t.count, 1)

    def test_weak_box_needs_overlap_and_class(self):
        boxes = [("person", .2, [8, 0, 28, 30]), ("car", .2, person[2])]
        self.assertEqual(self.t.update(1, boxes, .35), [])

    def test_strong_match_has_priority(self):
        rows = self.t.update(1, [("person", .2, person[2]), person], .35)
        self.assertEqual([r["score"] for r in rows], [.9])

    def test_weak_chain_tradeoff(self):
        from weak_replay import simulate, errors
        absent = [1, 1, 0, 0, 0, 0, 0, 1]
        for legacy, false_frames, misses in [(True, 5, 0), (False, 1, 4)]:
            rows = simulate(legacy)
            self.assertEqual(errors(rows, absent), (false_frames, 0))
            self.assertEqual(errors(rows, [1]*8), (0, misses))

    def test_limit_resets_on_strong_match(self):
        t = Tracker(allow_weak_chains=False)
        weak = ("person", .2, person[2])
        rows = [t.update(i, [box], .35) for i, box in
                enumerate([person, weak, weak, person, weak])]
        self.assertEqual([r[0]["event"] if r else None for r in rows],
                         ["new", "continued_low", None, "reacquired", "continued_low"])
        self.assertEqual(t.count, 1)

    def test_stored_clip_with_limit(self):
        from weak_replay import replay
        self.assertEqual(replay(), 200)

    def test_motion_grid(self):
        from motion_replay import counts, walk
        self.assertEqual(counts(False), 3)
        self.assertEqual(counts(True), 12)
        self.assertEqual(counts(True, 40), 0)
        rows = walk(True)
        self.assertEqual(rows[2:4], [[], []])
        self.assertEqual(rows[-1][0]["event"], "motion_reacquired")
        self.assertEqual(rows[-1][0]["gap_frames"], 2)

    def test_motion_gates(self):
        from motion_replay import walk
        self.assertEqual(walk(True, label="car")[-1][0]["track"], 2)
        self.assertEqual(walk(True, gap=4)[-1][0]["track"], 2)
        self.assertFalse(walk(True, score=.2)[-1])

    def test_motion_ambiguous(self):
        t = Tracker(motion_gap=True)
        def box(x):
            return ("person", .9, [x, 0, x+20, 40])
        t.update(0, [box(0), box(64)])
        t.update(1, [box(8), box(56)])
        self.assertEqual(t.update(4, [box(32)])[0]["event"], "new")


class RepeatTests(unittest.TestCase):
    def setUp(self):
        from roadwatch import RepeatMonitor, np
        self.m = RepeatMonitor()
        self.frame = np.zeros((4, 6, 3), dtype=np.uint8)

    def test_delay_and_reset(self):
        alerts = [self.m.observe(self.frame)["stale_suspected"] for _ in range(6)]
        self.assertEqual(alerts, [False]*3 + [True]*3)
        self.frame[0, 0, 0] = 1
        self.assertEqual(self.m.observe(self.frame), dict(repeat_count=0, stale_suspected=False))
        self.assertEqual(self.m.flagged, 3)

    def test_overlay_does_not_mutate_reference(self):
        original = self.frame.copy()
        self.m.observe(self.frame)
        self.frame[:] = 255
        self.assertEqual(self.m.observe(original)["repeat_count"], 1)

    def test_changing_pixels(self):
        for i in range(12):
            self.frame[1, 1] = i
            self.assertFalse(self.m.observe(self.frame)["stale_suspected"])

    def test_overlay_exclusion_and_live_pixel(self):
        from roadwatch import RepeatMonitor
        monitor = RepeatMonitor((1, 0, 2, 1))
        for i in range(5):
            self.frame[0, 1:3] = i
            self.assertEqual(monitor.observe(self.frame)["stale_suspected"], i >= 3)
            self.assertEqual(self.frame[0, 1, 0], i)
        self.frame[0, 3] = 1
        self.assertEqual(monitor.observe(self.frame)["repeat_count"], 0)

    def test_invalid_repeat_exclusions(self):
        from roadwatch import RepeatMonitor
        for rect in [(-1,0,2,1), (5,0,2,1), (0,0,0,2), (0,0,6,4), (0,3,1,2)]:
            with self.assertRaises(ValueError):
                RepeatMonitor(rect).observe(self.frame)


class DarkInputTests(unittest.TestCase):
    def test_gain_cap_and_saturation(self):
        from roadwatch import np, lift_dark
        image = np.full((5, 5, 3), 8, np.uint8)
        image[0, 0] = 90
        result, gain = lift_dark(image)
        self.assertEqual(gain, 8)
        self.assertEqual(result[0, 0, 0], 255)
        self.assertEqual(result[1, 1, 0], 64)
        self.assertEqual(image[1, 1, 0], 8)

    def test_black_and_normal_unchanged(self):
        from roadwatch import np, lift_dark
        for level in (0, 45, 150):
            image = np.full((5, 5, 3), level, np.uint8)
            result, gain = lift_dark(image)
            self.assertEqual(gain, 1)
            self.assertIs(result, image)

    def test_gain_targets_median(self):
        from roadwatch import np, lift_dark
        result, gain = lift_dark(np.full((5, 5, 3), 40, np.uint8))
        self.assertEqual(gain, 2.5)
        self.assertTrue((result == 100).all())


class ExposureTests(unittest.TestCase):
    def test_legacy_boundary_and_smooth_option(self):
        from roadwatch import np, lift_dark
        inputs = [np.full((4, 4, 3), v, np.uint8) for v in (44, 45, 99, 100, 101)]
        for mode, expected in [(False, [100, 45, 99, 100, 101]),
                               (True, [100, 100, 100, 100, 101])]:
            values = [int(lift_dark(f, continuous=mode)[0][0, 0, 0]) for f in inputs]
            self.assertEqual(values, expected)

    def test_continuous_uniform_ramp(self):
        from roadwatch import np, lift_dark
        previous = 0
        for i in range(256):
            image = np.full((4, 4, 3), i, np.uint8)
            result, gain = lift_dark(image, continuous=True)
            self.assertTrue(1 <= gain <= 8)
            self.assertTrue((image == i).all())
            self.assertGreaterEqual(int(result.min()), previous)
            previous = int(result.min())


class WeakCompetitionTests(unittest.TestCase):
    def choose(self, boxes):
        tracker = Tracker()
        tracker.update(0, [("person", .9, [20, 0, 40, 30])])
        return tracker.update(1, boxes, .35)

    def test_closer_weak_wins_in_either_order(self):
        near = ("person", .21, [22, 0, 42, 30])
        far = ("person", .32, [14, 0, 34, 30])
        for boxes in ([near, far], [far, near]):
            row, = self.choose(boxes)
            self.assertEqual((row["track"], row["box"]), (1, near[2]))

    def test_equal_overlap_uses_score(self):
        row, = self.choose([("person", .21, [24, 0, 44, 30]),
                            ("person", .32, [16, 0, 36, 30])])
        self.assertEqual(row["score"], .32)


class BlackoutTests(unittest.TestCase):
    def test_boundary_all_channels(self):
        from roadwatch import near_black, np
        image = np.full((8, 8, 3), 4, np.uint8)
        self.assertTrue(near_black(image))
        image[0, 0, 2] = 5
        self.assertFalse(near_black(image))

    def test_changing_black_levels_and_recovery(self):
        from roadwatch import near_black, RepeatMonitor, np
        monitor = RepeatMonitor()
        for level in (0, 2, 1, 4, 3, 100):
            frame = np.full((8, 8, 3), level, np.uint8)
            self.assertFalse(monitor.observe(frame)["stale_suspected"])
            self.assertEqual(near_black(frame), level <= 4)


class BlackoutOverlayTests(unittest.TestCase):
    def test_mask_is_local_and_non_destructive(self):
        from roadwatch import near_black, np
        frame = np.zeros((6, 10, 3), np.uint8)
        frame[1:3, 2:6] = 255
        region = (2, 1, 4, 2)
        original = frame.copy()
        self.assertTrue(near_black(frame, region))
        np.testing.assert_array_equal(frame, original)
        self.assertFalse(near_black(frame))
        frame[2, 6, 0] = 5
        self.assertFalse(near_black(frame, region))

    def test_invalid_blackout_regions(self):
        from roadwatch import near_black, np
        for rect in [(0, 0, 4, 4), (-1, 0, 2, 2), (0, 0, 0, 2), (2, 2, 3, 1)]:
            with self.assertRaises(ValueError):
                near_black(np.zeros((4, 4, 3), np.uint8), rect)


class PairTests(unittest.TestCase):
    def test_competing_walkers(self):
        import roadwatch
        from pair_replay import pair
        for left in range(14, 19):
            for reverse in (True, False):
                self.assertEqual(pair(roadwatch, left, 27, reverse), [1, 2])

    def test_looser_sole_claim_does_not_displace_better_match(self):
        import roadwatch
        from pair_replay import pair
        self.assertEqual(pair(roadwatch, 10, 27), [3, 1])


class IsolatedPairTests(unittest.TestCase):
    def test_distant_walker_does_not_change_pair(self):
        import roadwatch
        from pair_replay import pair
        for x in (64, 84, 120):
            for reverse in (False, True):
                for left in range(14, 19):
                    self.assertEqual(pair(roadwatch, left, 27, reverse, x), [1, 2, 3])

    def test_shared_alternative_keeps_score_priority(self):
        t = Tracker()
        def box(x, score):
            return ("person", score, [x, 0, x+20, 40])
        t.update(0, [box(20, .95), box(36, .85)])
        rows = t.update(1, [box(14, .70), box(27, .92), box(38, .80)])
        self.assertEqual([(r["box"][0], r["track"]) for r in rows],
                         [(27, 1), (38, 2), (14, 3)])


class EdgeSuppressionTests(unittest.TestCase):
    def test_same_visible_box(self):
        import roadwatch
        from edge_replay import boundary, decode
        for h in (40, 80, 100, 120, 140):
            (label, score, box), = decode(roadwatch, boundary(h))
            self.assertEqual((label, box), ("person", [100, 280, 120, 320]))
            self.assertAlmostEqual(score, .9)

    def test_padding_only_cannot_suppress_visible_box(self):
        import roadwatch
        from edge_replay import decode
        rows = decode(roadwatch, [(100, 320, 20, 80, .95, 0),
                                  (100, 280, 20, 120, .8, 0)])
        (label, score, box), = rows
        self.assertEqual((label, box), ("person", [100, 280, 120, 320]))
        self.assertAlmostEqual(score, .8)

    def test_neighbors_and_other_classes_survive(self):
        import roadwatch
        from edge_replay import decode
        rows = decode(roadwatch, [(100, 280, 20, 120, .9, 0),
                                  (119, 280, 20, 40, .8, 0),
                                  (100, 280, 20, 40, .7, 1)])
        self.assertEqual([r[0] for r in rows], ["person", "person", "bicycle"])


class ScorePrecisionTests(unittest.TestCase):
    def test_new_track_uses_unrounded_score(self):
        import roadwatch
        from score_replay import probe, SCORES
        for score in SCORES:
            self.assertEqual(bool(probe(roadwatch, score)), score >= .35)
        # Rounding down can also hide a valid start at custom thresholds.
        self.assertTrue(probe(roadwatch, .35004, threshold=.35003))

    def test_subthreshold_match_stays_weak(self):
        import roadwatch
        from score_replay import probe
        row, = probe(roadwatch, .34999, previous=True)
        self.assertEqual((row["track"], row["event"]), (1, "continued_low"))
        self.assertLess(row["score"], .35)


class BicycleTieTests(unittest.TestCase):
    def test_assignment_independent_of_initial_score_order(self):
        import roadwatch
        from bike_replay import ride
        for reverse in (False, True):
            for step in range(8, 16):
                rows = ride(roadwatch, step, reverse)
                self.assertEqual(rows[0]["track"], rows[-1]["track"])
                self.assertEqual(rows[-1]["event"], "tracked")

    def test_strictly_better_overlap_still_wins(self):
        import roadwatch
        from bike_replay import ride
        row = ride(roadwatch, offset=1)[-1]
        self.assertEqual((row["track"], row["event"]), (2, "reacquired"))
        self.assertEqual(ride(roadwatch, offset=-1, reverse=True)[-1]["track"], 2)


class WhiteoutTests(unittest.TestCase):
    def test_boundary_and_small_dark_overlay(self):
        from roadwatch import np, whiteout_metrics
        frame = np.full((10, 10, 3), 250, np.uint8)
        frame[0, :2] = 0
        original = frame.copy()
        self.assertEqual(whiteout_metrics(frame),
                         dict(near_white_fraction=.98, whiteout_suspected=True))
        np.testing.assert_array_equal(original, frame)
        frame[0, 2, 1] = 249
        self.assertFalse(whiteout_metrics(frame)["whiteout_suspected"])

    def test_local_glare_and_single_channel_are_insufficient(self):
        from roadwatch import np, whiteout_metrics
        frame = np.zeros((20, 20, 3), np.uint8)
        frame[:, :, 2] = 255
        frame[:5] = 255
        self.assertEqual(whiteout_metrics(frame),
                         dict(near_white_fraction=.25, whiteout_suspected=False))


class ContrastTests(unittest.TestCase):
    def test_shared_gain_and_source_preservation(self):
        from roadwatch import stretch_contrast, np
        frame = np.array([[[160, 176, 192]]], dtype=np.uint8)
        original = frame.copy()
        result, gain, offset = stretch_contrast(frame)
        self.assertEqual((gain, offset), (7, -1104))
        np.testing.assert_array_equal(result, [[[16, 128, 240]]])
        np.testing.assert_array_equal(frame, original)

    def test_reject_extremes_noise_and_normal_contrast(self):
        from roadwatch import stretch_contrast, np
        for low, high in [(0, 32), (220, 255), (100, 100), (100, 115), (80, 145)]:
            frame = np.array([[[low, high, high]]], dtype=np.uint8)
            self.assertIs(stretch_contrast(frame)[0], frame)
        for span in (16, 64):
            frame = np.array([[[100, 100, 100+span]]], dtype=np.uint8)
            self.assertEqual(stretch_contrast(frame)[1], min(8, 224/span))


class RobustContrastTests(unittest.TestCase):
    def test_sparse_extremes_and_limit(self):
        from roadwatch import stretch_contrast, np
        for extreme in (0, 255):
            frame = np.full((10, 20, 3), 160, np.uint8)
            frame[5:] = 188
            frame[0, 0] = extreme
            source = frame.copy()
            self.assertIs(stretch_contrast(frame)[0], frame)
            adjusted, gain, _ = stretch_contrast(frame, robust=True)
            self.assertEqual(gain, 8)
            self.assertEqual(int(adjusted[0, 0, 0]), extreme)
            np.testing.assert_array_equal(frame, source)
            frame[0, 1, 2] = extreme
            self.assertIs(stretch_contrast(frame, robust=True)[0], frame)

    def test_overlay_does_not_amplify_flat_image(self):
        from roadwatch import stretch_contrast, np
        frame = np.full((20, 20, 3), 160, np.uint8)
        frame[0, 0] = 255
        self.assertIs(stretch_contrast(frame, robust=True)[0], frame)


class SparseBlackoutTests(unittest.TestCase):
    def test_budget_counts_pixels_and_preserves_input(self):
        from roadwatch import near_black, np
        frame = np.full((100, 100, 3), 4, np.uint8)
        frame[0, 0] = 255
        source = frame.copy()
        self.assertFalse(near_black(frame))
        self.assertTrue(near_black(frame, sparse=True))
        np.testing.assert_array_equal(frame, source)
        frame[0, 1, 0] = 5
        self.assertFalse(near_black(frame, sparse=True))

    def test_masked_area_does_not_inflate_budget(self):
        from roadwatch import near_black, np
        frame = np.zeros((100, 200, 3), np.uint8)
        frame[:, :100] = 255
        frame[0, 101] = 255
        self.assertTrue(near_black(frame, (0, 0, 100, 100), sparse=True))
        self.assertFalse(near_black(frame, (0, 0, 101, 100), sparse=True))


class DarkRegionTests(unittest.TestCase):
    def test_quadrant_on_odd_dimensions(self):
        from roadwatch import dark_regions, np
        frame = np.full((43, 47, 3), 100, np.uint8)
        frame[21:, 23:] = 0
        original = frame.copy()
        self.assertEqual(dark_regions(frame), [10, 11, 14, 15])
        np.testing.assert_array_equal(frame, original)
        self.assertEqual(dark_regions(frame*0), [])

    def test_no_row_wrap_or_isolated_cell(self):
        from roadwatch import dark_regions, np
        frame = np.full((40, 40, 3), 100, np.uint8)
        frame[:10, 30:] = 4
        frame[10:20, :10] = 4
        self.assertEqual(dark_regions(frame), [])
        frame[:10, 20:30] = 4
        frame[0, 20:22, 0] = 5
        self.assertEqual(dark_regions(frame), [2, 3])
        frame[0, 22, 0] = 5
        self.assertEqual(dark_regions(frame), [])


class SingleTrackCompetitionTests(unittest.TestCase):
    def test_closer_claim_keeps_fresh_identity(self):
        import roadwatch
        from claim_replay import scene
        for left in range(14, 19):
            self.assertEqual([r["track"] for r in scene(roadwatch, left)], [1, 2])

    def test_stale_match_keeps_existing_priority(self):
        import roadwatch
        from claim_replay import scene
        self.assertEqual([r["track"] for r in scene(roadwatch, gap=1)], [2, 1])

    def test_weak_match_cannot_displace_strong_match(self):
        tracker = Tracker()
        tracker.update(0, [("person", .95, [20, 0, 60, 40])])
        rows = tracker.update(1, [("person", .28, [16, 0, 56, 40]),
                                  ("person", .92, [42, 0, 82, 40])], .35)
        self.assertEqual([(r["track"], r["box"][0]) for r in rows], [(1, 42)])


class DarkGridFallbackTests(unittest.TestCase):
    def test_light_artifacts_between_whole_frame_and_tile_thresholds(self):
        from roadwatch import dark_regions, near_black, np
        frame = np.zeros((400, 400, 3), np.uint8)
        for y in range(0, 400, 100):
            for x in range(0, 400, 100):
                frame[y, x:x+4] = 255
        self.assertFalse(near_black(frame, sparse=True))
        self.assertEqual(dark_regions(frame), list(range(16)))
        frame.fill(4)
        self.assertTrue(near_black(frame))
        self.assertEqual(dark_regions(frame), [])


class TolerantRepeatTests(unittest.TestCase):
    def test_jitter_counts_and_larger_single_channel_change_resets(self):
        from roadwatch import RepeatMonitor, np
        exact, tolerant = RepeatMonitor(), RepeatMonitor(tolerant=True)
        for i, level in enumerate((50, 51, 52, 51)):
            frame = np.full((6, 6, 3), level, np.uint8)
            self.assertFalse(exact.observe(frame)["stale_suspected"])
            self.assertEqual(tolerant.observe(frame)["repeat_count"], i)
        frame.fill(50)
        frame[0, 0, 1] = 53
        self.assertFalse(tolerant.observe(frame)["stale_suspected"])

    def test_anchor_prevents_gradual_drift_from_counting_as_stale(self):
        from roadwatch import RepeatMonitor, np
        monitor = RepeatMonitor(tolerant=True)
        for level in range(10, 30):
            frame = np.full((5, 5, 3), level, np.uint8)
            self.assertFalse(monitor.observe(frame)["stale_suspected"])

    def test_overlay_is_excluded_in_both_modes(self):
        from roadwatch import RepeatMonitor, np
        monitor = RepeatMonitor((0, 0, 1, 1), tolerant=True)
        for i in range(4):
            frame = np.full((5, 5, 3), 100 + i%3, np.uint8)
            frame[0, 0] = 10*i
            self.assertEqual(monitor.observe(frame)["stale_suspected"], i == 3)


class RepeatCycleTests(unittest.TestCase):
    def test_cycle_requires_six_frames_and_clears_on_new_view(self):
        from roadwatch import RepeatMonitor, np
        monitor = RepeatMonitor(cycle=True)
        for i, level in enumerate((50, 70, 50, 70, 50, 70, 50, 90)):
            frame = np.full((5, 5, 3), level, np.uint8)
            result = monitor.observe(frame)
            self.assertEqual(result["cycle_suspected"], i in (5, 6))
            self.assertEqual(result["stale_suspected"], i in (5, 6))

    def test_static_frames_use_existing_repeat_warning(self):
        from roadwatch import RepeatMonitor, np
        monitor = RepeatMonitor(cycle=True)
        for i in range(8):
            result = monitor.observe(np.zeros((5, 5, 3), np.uint8))
            self.assertFalse(result["cycle_suspected"])
            self.assertEqual(result["stale_suspected"], i >= 3)


class DensePairTests(unittest.TestCase):
    def test_two_shared_choices_use_total_overlap(self):
        import roadwatch
        from dense_replay import replay
        for x in (118, 119):
            for reverse in (True, False):
                self.assertEqual(replay(roadwatch, x, reverse), [1, 2])

    def test_stale_tracks_and_third_claim_keep_score_order(self):
        import roadwatch
        from dense_replay import replay
        self.assertEqual(replay(roadwatch, gap=True), [2, 1])
        self.assertEqual(replay(roadwatch, extra=True), [2, 1, 3])

    def test_weak_clutter_cannot_create_or_displace_a_track(self):
        from dense_replay import person
        tracker = Tracker()
        tracker.update(0, [person(100, .95), person(140, .85)])
        rows = tracker.update(1, [person(119, .92), person(80, .70),
                                  person(100, .30)], .35)
        self.assertEqual([(r["box"][0], r["track"]) for r in rows],
                         [(80, 1), (119, 2)])


class WhiteRegionTests(unittest.TestCase):
    def test_partial_washout_and_recovery(self):
        from roadwatch import np, whiteout_metrics
        frame = np.zeros((25, 33, 3), np.uint8)
        frame[12:, 16:] = 250
        original = frame.copy()
        result = whiteout_metrics(frame, regions=True)
        self.assertEqual(result.pop("white_cells"), [10, 11, 14, 15])
        self.assertEqual(result, whiteout_metrics(frame))
        self.assertFalse(result["whiteout_suspected"])
        np.testing.assert_array_equal(original, frame)
        frame[:, :, 0] = 249
        self.assertEqual(whiteout_metrics(frame, regions=True)["white_cells"], [])

    def test_exact_coverage_and_isolated_cell(self):
        from roadwatch import np, whiteout_metrics
        frame = np.zeros((40, 40, 3), np.uint8)
        frame[:10, :20] = 255
        frame[0, :2] = 0
        self.assertEqual(whiteout_metrics(frame, regions=True)["white_cells"], [0, 1])
        frame[0, 2] = 0
        self.assertEqual(whiteout_metrics(frame, regions=True)["white_cells"], [])

    def test_full_warning_takes_precedence(self):
        from roadwatch import np, whiteout_metrics
        frame = np.full((40, 40, 3), 255, np.uint8)
        frame[0, :32] = 0
        result = whiteout_metrics(frame, regions=True)
        self.assertTrue(result["whiteout_suspected"])
        self.assertEqual(result["white_cells"], [])


class StoppedWalkerTests(unittest.TestCase):
    def test_projection_cannot_take_clear_direct_match(self):
        from stop_replay import scene
        for gap in (1, 2, 3):
            for score in (.70, .98):
                direct, other = scene(True, gap, score=score)
                self.assertEqual((direct["track"], direct["event"], direct["gap_frames"]),
                                 (1, "reacquired", gap))
                self.assertEqual((other["track"], other["event"]), (2, "new"))

    def test_only_strong_same_class_evidence_reserves_track(self):
        from stop_replay import scene
        for kwargs in (dict(score=.30), dict(label="car"), dict(shift=-6)):
            rows = scene(True, **kwargs)
            self.assertEqual(rows[-1]["event"], "motion_reacquired")
            self.assertEqual(rows[-1]["track"], 1)
        self.assertEqual(len(scene(True, score=.30)), 1)

    def test_direct_overlap_boundary_and_default(self):
        from stop_replay import scene
        self.assertEqual(scene(True, shift=-5)[0]["track"], 1)
        self.assertEqual(scene(False)[0]["track"], 2)
        self.assertEqual(scene(False, motion=False)[0]["track"], 1)

    def test_reservation_does_not_resolve_ambiguous_projection(self):
        def box(x, score=.9):
            return "person", score, [x, 0, x+20, 40]
        tracker = Tracker(motion_gap=True, prefer_direct=True)
        tracker.update(0, [box(0), box(64)])
        tracker.update(1, [box(8), box(56)])
        rows = tracker.update(4, [box(32), box(8, .70)], .35)
        self.assertEqual([r["event"] for r in rows], ["new", "reacquired"])


class MirrorPersonTests(unittest.TestCase):
    def test_restore_coordinates_and_keep_original_vehicle(self):
        from unittest.mock import Mock
        from roadwatch import np, retry_person
        frame = np.arange(5*9*3, dtype=np.uint8).reshape(5, 9, 3)
        original = frame.copy()
        vehicle = ("car", .51, [0, 1, 6, 5])
        detector = Mock()
        detector.detect.return_value = [
            ("person", .84, [0, 1, 3, 5]), ("person", .45, [7, 0, 9, 4]),
            ("car", .95, [2, 0, 5, 4])]
        result, retried = retry_person(detector, frame, [vehicle])
        self.assertTrue(retried)
        self.assertEqual(result, [("person", .84, [6, 1, 9, 5]), vehicle,
                                  ("person", .45, [0, 0, 2, 4])])
        np.testing.assert_array_equal(detector.detect.call_args.args[0], original[:, ::-1])
        np.testing.assert_array_equal(frame, original)

    def test_existing_weak_person_skips_retry(self):
        from roadwatch import retry_person
        weak = [("person", .21, [0, 0, 4, 6])]
        self.assertEqual(retry_person(None, None, weak), (weak, False))

    def test_empty_retry_cannot_create_nonperson_tracks(self):
        from unittest.mock import Mock
        from roadwatch import np, retry_person
        detector = Mock()
        detector.detect.return_value = [("bicycle", .9, [0, 0, 2, 3])]
        self.assertEqual(retry_person(detector, np.zeros((4, 4, 3), np.uint8), []),
                         ([], True))

    def test_weak_cold_start_retries_without_promoting_weak_box(self):
        from unittest.mock import Mock
        from roadwatch import np, retry_person
        detector = Mock()
        frame = np.zeros((8, 10, 3), np.uint8)
        weak = [("person", .27, [0, 0, 4, 6])]
        for score, expected in [(.31, 0), (.46, 1)]:
            detector.detect.return_value = [("person", score, [6, 0, 10, 6])]
            tracker = Tracker()
            boxes, retried = retry_person(detector, frame, weak, tracker=tracker,
                                          frame=0, threshold=.35)
            self.assertTrue(retried)
            self.assertEqual(boxes, [("person", score, [0, 0, 4, 6])])
            self.assertEqual(len(tracker.update(0, boxes, .35)), expected)

    def test_eligible_weak_match_skips_retry_at_overlap_boundary(self):
        from roadwatch import retry_person
        tracker = Tracker()
        tracker.update(0, [("person", .9, [0, 0, 6, 6])])
        weak = [("person", .21, [2, 0, 8, 6])]
        result = retry_person(None, None, weak, tracker=tracker, frame=1, threshold=.35)
        self.assertEqual(result, (weak, False))
        self.assertEqual(tracker.update(1, weak, .35)[0]["event"], "continued_low")

    def test_stale_distant_wrong_class_and_limited_weak_history(self):
        tracker = Tracker(allow_weak_chains=False)
        box = [0, 0, 4, 6]
        tracker.update(0, [("person", .9, box)])
        self.assertFalse(tracker.can_continue(2, "person", box))
        self.assertFalse(tracker.can_continue(1, "person", [5, 0, 9, 6]))
        self.assertFalse(tracker.can_continue(1, "bicycle", box))
        tracker.update(1, [("person", .27, box)], .35)
        self.assertFalse(tracker.can_continue(2, "person", box))


class BicycleRetryTests(unittest.TestCase):
    def test_shared_pass_maps_both_classes_once(self):
        from unittest.mock import Mock
        from roadwatch import retry_missing, np
        detector = Mock()
        detector.detect.return_value = [
            ("person", .6, [0, 1, 3, 4]), ("bicycle", .8, [2, 3, 7, 6]),
            ("truck", .95, [0, 0, 4, 5])]
        frame = np.zeros((6, 11, 3), np.uint8)
        boxes, retried = retry_missing(detector, frame, [], {"person", "bicycle"})
        detector.detect.assert_called_once()
        self.assertEqual(retried, {"person", "bicycle"})
        self.assertEqual(boxes, [("bicycle", .8, [4, 3, 9, 6]),
                                 ("person", .6, [8, 1, 11, 4])])

    def test_existing_walker_survives_bicycle_retry(self):
        from unittest.mock import Mock
        from roadwatch import retry_missing, np
        detector = Mock()
        detector.detect.return_value = [person, ("bicycle", .8, [0, 0, 4, 5])]
        frame = np.zeros((30, 20, 3), np.uint8)
        boxes, retried = retry_missing(detector, frame, [person], {"person", "bicycle"})
        self.assertEqual(retried, {"bicycle"})
        self.assertEqual(boxes, [person, ("bicycle", .8, [16, 0, 20, 5])])

    def test_usable_weak_bicycle_skips_retry(self):
        from roadwatch import retry_missing
        tracker = Tracker()
        tracker.update(0, [("bicycle", .8, [0, 0, 6, 4])])
        weak = [("bicycle", .25, [1, 0, 7, 4])]
        result = retry_missing(None, None, weak, {"bicycle"}, tracker=tracker,
                               frame=1, threshold=.35)
        self.assertEqual(result, (weak, set()))


class VehiclePairTests(unittest.TestCase):
    car = ("car", .52, [0, 0, 100, 100])
    truck = ("truck", .55, [1, 1, 101, 101])

    def test_history_breaks_close_scores_in_either_order(self):
        tracker = Tracker()
        tracker.update(0, [self.car])
        for pair in ([self.truck, self.car], [self.car, self.truck]):
            kept, log = tracker.resolve_vehicle_pairs(2, pair, .35)
            self.assertEqual(kept, [self.car])
            self.assertEqual(log[0]["label"], "truck")
            self.assertEqual(log[0]["kept_label"], "car")
            self.assertAlmostEqual(log[0]["iou"], 9801/10199)
        self.assertEqual(tracker.resolve_vehicle_pairs(3, pair, .35)[0], [self.truck])

    def test_no_suppression_for_distinct_vehicles_or_other_classes(self):
        detections = [self.car, ("truck", .8, [20, 0, 120, 100]),
                      ("person", .8, self.car[2]), ("bicycle", .7, self.car[2])]
        self.assertEqual(Tracker().resolve_vehicle_pairs(1, detections, .35),
                         (detections, []))

    def test_ambiguous_pairs_and_two_prior_tracks_survive(self):
        pair = [self.car, self.truck]
        tracker = Tracker()
        group = pair + [("car", .65, [2, 1, 102, 101])]
        self.assertEqual(tracker.resolve_vehicle_pairs(0, group, .35), (group, []))
        tracker.update(0, pair)
        self.assertEqual(tracker.resolve_vehicle_pairs(1, pair, .35), (pair, []))

    def test_no_weak_promotion_or_large_score_override(self):
        tracker = Tracker()
        tracker.update(0, [self.car])
        for low, high in [(.34, .36), (.52, .8)]:
            pair = [("car", low, self.car[2]), ("truck", high, self.truck[2])]
            self.assertEqual(tracker.resolve_vehicle_pairs(1, pair, .35)[0], pair[1:])
        self.assertEqual(tracker.resolve_vehicle_pairs(1, pair, .90), (pair, []))


class BicycleTileTests(unittest.TestCase):
    def test_overlap_duplicate_and_source_coordinates(self):
        from unittest.mock import Mock
        from roadwatch import tile_bicycle, np
        detector = Mock()
        detector.detect.side_effect = [
            [("bicycle", .52, [42, 0, 55, 18]), ("car", .98, [2, 0, 22, 9])],
            [("bicycle", .84, [3, 0, 16, 18]), ("bicycle", .27, [22, 3, 32, 15])]]
        rows, retried = tile_bicycle(detector, np.zeros((50, 100, 3), np.uint8),
                                     [person], .35)
        self.assertTrue(retried)
        self.assertEqual(rows, [person, ("bicycle", .84, [43, 0, 56, 18])])

    def test_odd_width_keeps_outer_edges_and_rejects_seams(self):
        from unittest.mock import Mock
        from roadwatch import tile_bicycle, np
        detector = Mock()
        detector.detect.return_value = [("bicycle", .7, [0, 1, 9, 13]),
                                        ("bicycle", .6, [50, 4, 61, 21])]
        rows, _ = tile_bicycle(detector, np.zeros((50, 101, 3), np.uint8), [], .35)
        self.assertEqual(rows, [("bicycle", .7, [0, 1, 9, 13]),
                                ("bicycle", .6, [90, 4, 101, 21])])

    def test_existing_bicycle_or_portrait_skips_work(self):
        from roadwatch import tile_bicycle, np
        weak = [("bicycle", .2, [0, 0, 4, 6])]
        for shape, boxes in [((8, 15, 3), weak), ((15, 8, 3), [])]:
            self.assertEqual(tile_bicycle(None, np.zeros(shape, np.uint8), boxes, .35),
                             (boxes, False))

    def test_weak_bicycle_cannot_block_first_crop_detection(self):
        from unittest.mock import Mock
        from roadwatch import tile_bicycle, np
        tracker = Tracker()
        detector = Mock()
        bike = ("bicycle", .60, [43, 0, 56, 18])
        detector.detect.side_effect = [[], [("bicycle", .60, [3, 0, 16, 18])]]
        image = np.zeros((50, 100, 3), np.uint8)
        weak = ("bicycle", .20, bike[2])
        rows, retried = tile_bicycle(detector, image, [weak, person], .35, tracker=tracker)
        self.assertTrue(retried)
        self.assertEqual(rows, [person, bike])
        tracker.update(0, rows, .35)
        self.assertEqual(tile_bicycle(None, image, [weak], .35, tracker=tracker, frame=1),
                         ([weak], False))

    def test_limited_weak_chain_with_empty_crops_is_no_hit(self):
        from unittest.mock import Mock
        from roadwatch import tile_bicycle, np
        tracker = Tracker(allow_weak_chains=False)
        box = [10, 1, 19, 20]
        weak = [("bicycle", .2, box)]
        tracker.update(0, [("bicycle", .8, box)], .35)
        tracker.update(1, weak, .35)
        detector = Mock()
        detector.detect.return_value = []
        image = np.zeros((50, 100, 3), np.uint8)
        self.assertEqual(tile_bicycle(detector, image, weak, .35, tracker=tracker, frame=2),
                         ([], True))
        self.assertEqual(detector.detect.call_count, 2)


class PersonTileTests(unittest.TestCase):
    def test_person_retry_remaps_box_and_preserves_bicycle(self):
        from unittest.mock import Mock
        from roadwatch import tile_missing, np
        detector = Mock()
        bike = ("bicycle", .8, [4, 2, 56, 42])
        detector.detect.side_effect = [[bike], [("person", .48, [10, 5, 33, 40])]]
        image = np.zeros((50, 100, 3), np.uint8)
        rows, tried = tile_missing(detector, image, [bike], .35, target="person")
        self.assertTrue(tried)
        self.assertEqual(rows, [bike, ("person", .48, [50, 5, 73, 40])])

    def test_person_continuation_skips_crops(self):
        from roadwatch import tile_missing, np
        tracker = Tracker()
        tracker.update(0, [person])
        weak = [("person", .18, person[2])]
        image = np.zeros((50, 100, 3), np.uint8)
        self.assertEqual(tile_missing(None, image, weak, .35, target="person",
                                      tracker=tracker, frame=1), (weak, False))


class WeakCropTests(unittest.TestCase):
    def test_right_crop_continues_only_after_mapping(self):
        from unittest.mock import Mock
        from roadwatch import tile_missing, np
        tracker = Tracker(allow_weak_chains=False)
        tracker.update(0, [("person", .85, [50, 5, 70, 45])], .35)
        detector = Mock()
        detector.detect.side_effect = [[], [("person", .31, [10, 5, 30, 45])]] * 2
        image = np.zeros((50, 100, 3), np.uint8)
        boxes, _ = tile_missing(detector, image, [], .35, target="person", tracker=tracker, frame=1)
        self.assertEqual(boxes, [("person", .31, [50, 5, 70, 45])])
        self.assertEqual(tracker.update(1, boxes, .35)[0]["event"], "continued_low")
        self.assertEqual(tile_missing(detector, image, [], .35, target="person",
                                      tracker=tracker, frame=2), ([], True))

    def test_no_weak_crop_birth_or_transfer(self):
        from unittest.mock import Mock
        from roadwatch import tile_missing, np
        detector = Mock()
        detector.detect.return_value = [("person", .31, [5, 5, 15, 15])]
        for previous in ([], [("person", .8, [5, 25, 15, 45])],
                         [("bicycle", .8, [5, 5, 15, 15])]):
            tracker = Tracker()
            tracker.update(0, previous, .35)
            image = np.zeros((50, 100, 3), np.uint8)
            self.assertEqual(tile_missing(detector, image, [], .35, target="person",
                                          tracker=tracker, frame=1), ([], True))


class LocalShadowTests(unittest.TestCase):
    def test_bright_background_and_shadow(self):
        from roadwatch import lift_shadows, np
        image = np.full((64, 128, 3), 133, np.uint8)
        image[:, 80:] = [6, 8, 10]
        original = image.copy()
        corrected, gain = lift_shadows(image)
        self.assertEqual(gain, 8)
        self.assertEqual(corrected[32, 110].tolist(), [48, 64, 80])
        np.testing.assert_array_equal(corrected[:, :70], image[:, :70])
        np.testing.assert_array_equal(image, original)

    def test_black_and_bright_pixel_in_shadow(self):
        from roadwatch import lift_shadows, np
        image = np.full((48, 48, 3), 8, np.uint8)
        image[12, 12] = 0
        image[20, 20] = [255, 190, 50]
        corrected, _ = lift_shadows(image)
        for i in (12, 20):
            np.testing.assert_array_equal(corrected[i, i], image[i, i])

    def test_flat_black_or_bright_passthrough(self):
        from roadwatch import lift_shadows, np
        for level in (0, 40, 150, 255):
            image = np.full((40, 50, 3), level, np.uint8)
            result, gain = lift_shadows(image)
            self.assertIs(result, image)
            self.assertEqual(gain, 1)


class SkipRepeatTests(unittest.TestCase):
    def test_exact_repeats_age_tracks_without_retries(self):
        import json
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from roadwatch import main, np
        image = np.full((60, 100, 3), 120, np.uint8)
        changed = image.copy()
        changed[0, 0, 0] += 1
        with tempfile.TemporaryDirectory() as tmp, patch("roadwatch.Detector") as detector, \
                patch("roadwatch.cv.VideoCapture") as capture, patch("roadwatch.cv.VideoWriter"), \
                patch("builtins.print"), patch("sys.argv", [
                    "roadwatch.py", "test", "--out", tmp, "--skip-exact-repeats",
                    "--mirror-person", "--tile-person"]):
            capture.return_value.get.return_value = 12
            capture.return_value.read.side_effect = [
                (True, image.copy()), (True, image.copy()), (True, changed), (False, None)]
            detector.return_value.detect.return_value = [person]
            main()
            rows = list(map(json.loads, (Path(tmp)/"events.jsonl").read_text().splitlines()))
            self.assertEqual(detector.return_value.detect.call_count, 2)
            self.assertEqual([r["observation_skipped"] for r in rows], [False, True, False])
            self.assertEqual(rows[1]["detections"], [])
            self.assertFalse(rows[1]["mirror_retry"] or rows[1]["person_tile_retry"])
            self.assertEqual(rows[2]["detections"][0]["gap_frames"], 1)
            self.assertEqual(rows[2]["detections"][0]["track"], 1)

    def test_approximate_comparison_cannot_skip_observations(self):
        from unittest.mock import patch
        from roadwatch import main
        for flags in (["--tolerant-repeat"], ["--repeat-ignore", "0", "0", "1", "1"]):
            with patch("sys.argv", ["roadwatch.py", "--skip-exact-repeats", *flags]), \
                    patch("sys.stderr"), self.assertRaises(SystemExit) as error:
                main()
            self.assertEqual(error.exception.code, 2)


class RepeatRecoveryTests(unittest.TestCase):
    def replay(self, before, count, after):
        from roadwatch import RepeatRecovery
        recovery = RepeatRecovery()
        self.assertEqual(recovery.observe(False, before), {})
        for _ in range(count):
            self.assertEqual(recovery.observe(True, []), {})
        event = recovery.observe(False, after)
        self.assertEqual(recovery.observe(False, after), {})
        self.assertEqual(recovery.unlinked, len(event["unlinked_tracks"]))
        return event

    def test_only_missing_id_reported_once(self):
        person = {"track": 1, "label": "person"}
        bike = {"track": 2, "label": "bicycle"}
        event = self.replay([person, bike], 5, [bike, dict(person, track=3)])
        self.assertEqual(event, {"resumed_after_skips": 5, "unlinked_tracks": [person]})

    def test_short_return_and_empty_scene(self):
        rows = [{"track": 1, "label": "person"}]
        self.assertEqual(self.replay(rows, 3, rows)["unlinked_tracks"], [])
        self.assertEqual(self.replay([], 5, rows)["unlinked_tracks"], [])


class OverlayChangeTests(unittest.TestCase):
    def test_first_tick_reset_and_static_control(self):
        from roadwatch import RepeatMonitor, np
        monitor = RepeatMonitor((0, 0, 2, 1))
        frame = np.zeros((4, 6, 3), np.uint8)
        for tick, scene, expected in [(0, 0, False), (1, 0, True), (1, 0, False),
                                      (2, 1, False), (3, 1, True)]:
            frame[0, 0] = tick
            frame[0, 2] = scene
            self.assertEqual(monitor.observe(frame)["overlay_only_change"], expected)
        self.assertEqual(monitor.overlay_changes, 2)

    def test_tolerant_comparison_cannot_claim_exact_change(self):
        from roadwatch import RepeatMonitor, np
        monitor = RepeatMonitor((0, 0, 1, 1), tolerant=True)
        for v in (0, 1):
            self.assertNotIn("overlay_only_change", monitor.observe(np.full((3, 3, 3), v, np.uint8)))

    def test_perfectly_static_scene_with_ticks_is_ambiguous(self):
        from roadwatch import RepeatMonitor, np
        monitor = RepeatMonitor((0, 0, 1, 1))
        for i in range(6):
            frame = np.zeros((16, 16, 3), np.uint8)
            frame[0, 0] = i
            monitor.observe(frame)
        self.assertEqual(monitor.overlay_changes, 5)


class ReviewTitleTests(unittest.TestCase):
    def test_only_tracker_approved_weak_events_marked(self):
        from roadwatch import review_title
        row = dict(label="person", track=1, score=.278, event="continued_low")
        self.assertEqual(review_title(row), "WEAK person #1  28%")
        self.assertEqual(review_title(dict(row, event="tracked")), "person #1  28%")
