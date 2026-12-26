from pathlib import Path
import tempfile
import unittest

try:
    import torch
except ImportError:
    torch=None


@unittest.skipIf(torch is None, "requires CPU PyTorch")
class Extended(unittest.TestCase):
    def test_fixed_scale_export(self):
        import extended as ex
        torch.manual_seed(88)
        model = ex.recurrent.ByteLSTM(64)
        scale = ex.grid(model)
        params,_ = ex.projected(model,scale,1.)
        out = torch.func.functional_call(model,params,(torch.arange(15)[None],),strict=True)
        out.sum().backward()
        self.assertTrue(all(torch.isfinite(x.grad).all() for x in model.parameters()))
        with tempfile.TemporaryDirectory() as td:
            file=Path(td)/"test.obl"
            ex.checkpoint(model,scale,file)
            self.assertEqual(file.stat().st_size,16697)
