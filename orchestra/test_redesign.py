from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
if find_spec("torch"):
    import torch
    import compact
    import redesign
    import recurrent


@unittest.skipUnless(find_spec("torch"), "requires PyTorch CPU")
class RecurrentTests(unittest.TestCase):
    def test_causal_and_reloaded(self):
        torch.manual_seed(403)
        rows = torch.randint(0, 256, (3, 33))
        with TemporaryDirectory() as tmp:
            for width in (64, 128):
                net = recurrent.ByteLSTM(width).eval()
                later = rows.clone()
                later[:, 13:] = 0
                torch.testing.assert_close(net(rows)[:, :13], net(later)[:, :13])
                plan = redesign.allocation(net, rows, width == 64)
                logits = torch.func.functional_call(net, compact.quant_view(net, plan), (rows,), strict=True)
                logits.square().mean().backward()
                for p in net.parameters():
                    self.assertGreater(p.grad.norm().item(), 0.)
                path = Path(tmp)/"mini.obl"
                recurrent.save(net, path, plan)
                self.assertLessEqual(path.stat().st_size, 17281 if width == 64 else 96442)
                torch.testing.assert_close(recurrent.load(path)(rows), logits, rtol=0., atol=.003)
