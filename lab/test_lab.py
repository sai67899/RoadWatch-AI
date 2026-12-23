import unittest
import numpy as np
import torch
from drive import Fusion, instances, plan, scenes, mask_sensor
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

    def test_blocked(self):
        self.assertEqual(plan(np.zeros((32,32)), [], "left")["forward_step"], 0)

    def test_route(self):
        road = np.ones((32,32))
        self.assertLess(plan(road, [], "left")["path"][-1][0], 16)
        self.assertGreater(plan(road, [], "right")["path"][-1][0], 16)

    def test_forecast_blocks_first_step(self):
        obj = {"future": [[16,27]]*4}
        self.assertFalse(plan(np.ones((32,32)), [obj], "straight")["path"])

    def test_instances(self):
        out = np.zeros((4,32,32))
        out[2,5:8,5:8] = out[2,12:15,9:12] = 1
        out[3] = .5
        _, _, objects = instances(out)
        self.assertEqual(len(objects), 2)
        self.assertEqual(objects[0]["future"][-1], [6., 8.])


if __name__ == "__main__":
    unittest.main()
