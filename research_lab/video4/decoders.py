"""Load pinned Wan and TAEHV code with verified safetensors on CPU only."""
import gc
import os
import sys
import time
from pathlib import Path

import cv2 as cv
import numpy as np
import torch
from safetensors.torch import load_file

ASSETS = Path(os.environ['DECODER_ASSETS'])
sys.path.insert(0, str(ASSETS))
import wan_vae
import taehv

torch.set_num_threads(4)
torch.set_num_interop_threads(1)
cv.setNumThreads(2)
torch.manual_seed(407)
flags = set(Path('/proc/cpuinfo').read_text().split('flags',1)[-1].split('\n')[0].split())
USE_BF16 = 'avx512_bf16' in flags or 'amx_bf16' in flags
print('CPU fast BF16', USE_BF16, flush=True)


def safe_vae(pretrained_path, **kwargs):
    with torch.device('meta'):
        net = wan_vae.WanVAE_(**kwargs)
    state = load_file(str(pretrained_path), device='cpu')
    print('VAE parameters', sum(t.numel() for t in state.values()), list(state)[:3], flush=True)
    net.load_state_dict(state, strict=True, assign=True)
    return net


def load_full():
    # Use the upstream 48-channel mean/std and architecture, without pickle.
    wan_vae._video_vae = safe_vae
    wrapper = wan_vae.Wan2_2_VAE(vae_pth=ASSETS/'wan.safetensors', device='cpu')
    model = wrapper.model.eval().float()
    torch.nn.utils.convert_conv3d_weight_memory_format(model, torch.channels_last_3d)
    torch.nn.utils.convert_conv2d_weight_memory_format(model, torch.channels_last)
    return model, wrapper.scale


def to_pixels(x):
    return x.float().clamp(0,1).mul(255).round().byte().permute(0,2,3,1).contiguous().numpy()


def load_probe(source, count=25):
    reader = cv.VideoCapture(str(source))
    images = []
    for _ in range(count):
        good, frame = reader.read()
        if not good:
            raise RuntimeError('missing source frame')
        images.append(cv.cvtColor(frame, cv.COLOR_BGR2RGB))
    reader.release()
    return np.stack(images)


def read_latent(path):
    a = np.load(path, allow_pickle=False)
    if a.size != 48*9*50*28 or a.dtype != np.float32:
        raise ValueError((a.shape, a.dtype))
    a = a.reshape(1,48,9,50,28)
    if not np.isfinite(a).all() or not .04 < a.std() < 8:
        raise ValueError('invalid diffusion latent')
    return torch.from_numpy(a)


@torch.inference_mode()
def full_decode(path):
    net, scale = load_full()
    reference = None
    with torch.autocast('cpu', enabled=USE_BF16, dtype=torch.bfloat16):
        if path.suffix == '.mp4':
            reference = load_probe(path)
            data = torch.from_numpy(reference).permute(3,0,1,2)[None].float()/127.5-1
            start = time.monotonic()
            z = net.encode(data, scale).float()
            print('Encoder seconds', time.monotonic()-start, flush=True)
        else:
            z = read_latent(path)
        print('latent', list(z.shape),float(z.mean()),float(z.std()), flush=True)
        del net.encoder, net.conv1
        net.encoder = torch.nn.Identity()
        gc.collect()
        start = time.monotonic()
        def progress(mod, args, out):
            print('chunk', tuple(out.shape), round(time.monotonic()-start,1), flush=True)
        net.decoder.register_forward_hook(progress)
        x = net.decode(z, scale).float()
        seconds = time.monotonic()-start
        if not torch.isfinite(x).all():
            raise RuntimeError('invalid decoded values')
        decoded = to_pixels((x[0].transpose(0,1)+1)/2)
    if decoded.shape != (4*z.shape[2]-3, z.shape[3]*16, z.shape[4]*16, 3):
        raise RuntimeError('VAE shape mismatch')
    return z, decoded, seconds, reference


def tiny_model():
    return taehv.TAEHV(checkpoint_path=str(ASSETS/'taew2_2.safetensors')).eval().requires_grad_(False)


@torch.inference_mode()
def preview(model, z):
    x = model.decode_video(z.transpose(1,2), parallel=True, show_progress_bar=False)
    return to_pixels(x[0])


def psnr(x,y):
    err = x.astype(np.float32)-y.astype(np.float32)
    return float(-10*np.log10(max(np.square(err).mean(), 1.e-8)/255**2))
