"""Run with PyTorch CPU installed."""
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

if find_spec("torch"):
    import torch
    from compact import ByteLM, load, save, quant_view
    from train import allocate


@unittest.skipUnless(find_spec("torch"), "requires PyTorch CPU")
class ArchitectureTests(unittest.TestCase):
    def setUp(self):
        torch.manual_seed(11)
        self.net = ByteLM(True)
        self.x = torch.randint(0, 256, (3, 33))

    def test_causal(self):
        y = self.x.clone()
        y[:, 19:] = (y[:, 19:]+7) % 256
        torch.testing.assert_close(self.net(self.x)[:, :19], self.net(y)[:, :19])

    def test_sharing(self):
        dense = ByteLM(False)
        self.assertLess(sum(p.numel() for p in self.net.parameters()), sum(p.numel() for p in dense.parameters()))
        for model in [dense, self.net]:
            calls = []
            hooks = [b.register_forward_hook(lambda m, x, y: calls.append(id(m))) for b in model.blocks]
            model(self.x)
            for h in hooks:
                h.remove()
            self.assertEqual(len(calls), 4)
            self.assertEqual(len(set(calls)), 1 if model.shared else 4)

    def test_quantized_gradient_and_reload(self):
        before = {k: p.detach().clone() for k, p in self.net.named_parameters()}
        plan = allocate(self.net, self.x)
        fake = torch.func.functional_call(self.net, quant_view(self.net, plan), (self.x,), strict=True)
        fake.square().mean().backward()
        for k, p in self.net.named_parameters():
            self.assertTrue(p.grad.isfinite().all())
            self.assertGreater(p.grad.abs().max().item(), 0.)
            torch.testing.assert_close(before[k], p, rtol=0, atol=0)
        with TemporaryDirectory() as folder:
            path = Path(folder)/"temp.ob"
            save(self.net, path, plan)
            torch.testing.assert_close(load(path)(self.x), fake)
