import unittest
import numpy as np
import torch
from drive import segment_cells, Fusion, instances, plan, scenes, mask_sensor
from migrate import convert


class LabTests(unittest.TestCase):
    def test_masking_preserves_input(self):
        x = torch.ones(128, 3, 4, 4)
        masked = mask_sensor(x, torch.Generator().manual_seed(11))
        self.assertTrue((x == 1).all())
        self.assertTrue((masked == masked[:, :, :1, :1]).all())
        self.assertEqual(set(masked[:, :, 0, 0].sum(1).tolist()), {2., 3.})
        self.assertTrue(((masked == 0).sum((0, 2, 3)) > 0).all())

    def test_migration(self):
        net = Fusion()
        data = {}
        for i, layer in enumerate(net.layers):
            data[f"conv{i}/kernel"] = layer.weight.detach().numpy().transpose(2,3,1,0)
            data[f"conv{i}/bias"] = layer.bias.detach().numpy()
        x = scenes(9, 2)[0]
        torch.testing.assert_close(net(x), convert(data)(x))

    def test_segment_cells(self):
        for end, cells in [
            ((0, 0), [(0, 0)]),
            ((2, 0), [(0, 0), (1, 0), (2, 0)]),
            ((0, -2), [(0, 0), (0, -1), (0, -2)]),
            ((2, 2), [(0, 0), (1, 1), (2, 2)]),
            ((-2, 1), [(0, 0), (-1, 0), (-1, 1), (-2, 1)]),
        ]:
            self.assertEqual(list(segment_cells((0, 0), end)), cells)
            self.assertEqual(list(segment_cells(end, (0, 0))), cells[::-1])

    def test_small_obstacle_between_waypoints(self):
        out = np.zeros((4, 32, 32))
        out[1] = 1
        out[2, 23, 15:18] = 2
        grid, _, objects = instances(out)
        self.assertFalse(objects)
        path = plan(grid, objects, "straight")["path"]
        self.assertEqual(len(path), 4)
        self.assertNotEqual(path[-1][0], 16)
        self.assertTrue(all(grid[y, x] == 1 for a, b in zip([[16, 30]]+path, path)
                            for x, y in segment_cells(a, b)))

    def test_first_segment_and_off_path_controls(self):
        road = np.ones((32, 32))
        road[23, 9:12] = 2
        self.assertEqual(plan(road, [], "straight")["path"][-1], [16, 18])
        for value in (0, 2):
            road[28, 15:18] = value
            self.assertFalse(plan(road, [], "straight")["path"])

    def test_blocked(self):
        self.assertEqual(plan(np.zeros((32,32)), [], "left")["forward_step"], 0)

    def test_route(self):
        road = np.ones((32,32))
        self.assertLess(plan(road, [], "left")["path"][-1][0], 16)
        self.assertGreater(plan(road, [], "right")["path"][-1][0], 16)

    def test_forecast_blocks_first_step(self):
        obj = {"future": [[16,27]]*4}
        self.assertFalse(plan(np.ones((32,32)), [obj], "straight")["path"])

    def test_opposing_corner_contact(self):
        out = np.zeros((4, 32, 32))
        out[2, 10:13, 10:13] = out[2, 13:16, 13:16] = 1
        out[3, 10:13, 10:13] = -1
        out[3, 13:16, 13:16] = 1
        out[2, 20:22, 20:22] = 1
        before, _, merged = instances(out, split_motion=False)
        semantic, ids, objects = instances(out)
        np.testing.assert_array_equal(semantic, before)
        np.testing.assert_array_equal(ids > 0, semantic == 2)
        self.assertEqual(len(merged), 2)
        self.assertEqual(len({o["id"] for o in objects}), 3)
        self.assertEqual(sorted(o["future"][-1] for o in objects),
                         [[11., 7.], [14., 18.], [20.5, 20.5]])

    def test_noise_and_incoherent_motion_stay_together(self):
        out = np.zeros((4, 32, 32))
        out[2, :6, :6] = 1
        out[3] = 1
        for n, speed in [(0, -1), (3, -1), (6, -.2)]:
            out[3, 0, :n] = speed
            self.assertEqual(len(instances(out)[2]), 1)
        out[3, 0, :] = out[3, 5, :] = -1
        self.assertEqual(len(instances(out)[2]), 1)

    def test_stationary_bridge_preserves_cells(self):
        out = np.zeros((4, 32, 32))
        out[2, :5, :3] = 1
        out[3, :2, :3] = .75
        out[3, 3:5, :3] = -.75
        _, ids, objects = instances(out)
        self.assertEqual(len(objects), 2)
        self.assertEqual(np.count_nonzero(ids), 15)

    def test_instances(self):
        out = np.zeros((4,32,32))
        out[2,5:8,5:8] = out[2,12:15,9:12] = 1
        out[3] = .5
        _, _, objects = instances(out)
        self.assertEqual(len(objects), 2)
        self.assertEqual(objects[0]["future"][-1], [6., 8.])


if __name__ == "__main__":
    unittest.main()
