"""Distill the full VAE into the tiny decoder's last convolution.

Only the final RGB projection is fitted. The delta can be undone by loading
the original checkpoint. The full decoder remains a separate unmodified path.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

from decoders import ASSETS, load_probe, preview, psnr, taehv, tiny_model, to_pixels


def fingerprint(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def score(candidate, reference):
    def brightness(x):
        return x.astype(np.float32) @ np.array([.299, .587, .114], np.float32)
    p, y = brightness(candidate), brightness(reference)
    return dict(rgb_psnr_db=psnr(candidate, reference),
                y_psnr_db=psnr(p, y),
                temporal_mae=float(abs(np.diff(p-y,axis=0)).mean()),
                rgb_mae=float(abs(candidate.astype(np.float32)-reference).mean()))


@torch.inference_mode()
def features(model, z):
    x = taehv.apply_model_with_memblocks_parallel(
        model.decoder[:-1], z.transpose(1,2), show_progress_bar=False)
    return x[0, model.frames_to_trim:]


def decode_layer(x, weight, bias):
    y = F.conv2d(x, weight, bias, padding=1)
    return to_pixels(F.pixel_shuffle(y, 2))


def equations(x, y, layer):
    # Subsample each frame instead of materializing one large im2col matrix.
    # The normal equations fit an additive correction to the pretrained kernel.
    generator = torch.Generator().manual_seed(487)
    cols = layer.weight[0].numel() + 1
    gram = torch.zeros(cols, cols, dtype=torch.float64)
    cross = torch.zeros(cols, layer.out_channels, dtype=torch.float64)
    for block, target in zip(x, y):
        expected = F.pixel_unshuffle(torch.from_numpy(target.copy()).permute(2,0,1).float()/255, 2)
        residual = expected-layer(block[None])[0]
        pos = torch.randperm(block.shape[1]*block.shape[2],generator=generator)[:4800]
        patch = F.unfold(block[None], kernel_size=3, padding=1)[0,:,pos]
        a = torch.cat([patch.double(),torch.ones(1,len(pos),dtype=torch.float64)])
        b = residual.flatten(1)[:,pos].double()
        gram.addmm_(a, a.T)
        cross.addmm_(a, b.T)
    return gram, cross


@torch.inference_mode()
def distill(z, teacher, out, fit_end, val_end, model):
    layer = model.decoder[-1]
    weight, bias = layer.weight.clone(), layer.bias.clone()
    assert weight.shape == (12,64,3,3)
    x = features(model,z)
    assert len(teacher) == len(x) and 1 < fit_end < val_end < len(teacher)-1
    unchanged = decode_layer(x, weight, bias)
    gram,cross = equations(x[:fit_end],teacher[:fit_end],layer)
    norm = gram.diag().mean()
    val = slice(fit_end, val_end)
    test = slice(val_end, None)
    candidates = []
    # Validate calibration against the full decoder, including temporal error.
    for lam in (0., .03, .1, .3, 1., 3., 10., 30.):
        if lam:
            delta = torch.linalg.solve(gram+lam*norm*torch.eye(len(gram),dtype=gram.dtype),cross).T.float()
            dw, db = delta[:,:-1].reshape_as(weight), delta[:,-1]
        else:
            dw, db = torch.zeros_like(weight),torch.zeros_like(bias)
        check = score(decode_layer(x[val], weight+dw, bias+db), teacher[val])
        rank = check['rgb_psnr_db']-.11*check['temporal_mae']
        candidates.append(dict(penalty=lam,**check))
        if len(candidates)==1 or rank > best:
            best, selected = rank, (lam,dw.clone(),db.clone())
    lam,dw,db = selected
    layer.weight.add_(dw)
    layer.bias.add_(db)
    improved = decode_layer(x, layer.weight, layer.bias)
    assert np.isfinite(improved).all()
    np.savez(out/'projection.npz',delta_weight=dw.numpy(),delta_bias=db.numpy())
    info = dict(fit_end_exclusive=fit_end, validation_end_exclusive=val_end,
                frame_count=len(x),selected_penalty=lam,validation=candidates,
                projection_parameters=dw.numel()+db.numel(),
                changed=int(dw.count_nonzero()+db.count_nonzero()),
                before=score(unchanged[test], teacher[test]),after=score(improved[test], teacher[test]),
                delta_sha256=fingerprint(out/'projection.npz'))
    return info,unchanged,improved


@torch.inference_mode()
def apply(model, path):
    layer=model.decoder[-1]
    with np.load(path,allow_pickle=False) as data:
        for param, key in [(layer.weight,'delta_weight'),(layer.bias,'delta_bias')]:
            value=torch.from_numpy(data[key])
            if value.shape != param.shape or not torch.isfinite(value).all():
                raise ValueError('invalid projection delta')
            param.add_(value)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('probe',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('--super', action='store_true')
    args=parser.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    z=torch.from_numpy(np.load(args.probe/'calibration.npy',allow_pickle=False))
    teacher=np.load(args.probe/'reference.npy',allow_pickle=False)
    def get():
        if args.super:
            return taehv.TAEHV(str(ASSETS/'taew2_2_super.safetensors')).eval().requires_grad_(False)
        return tiny_model()
    info,base,adapted=distill(z,teacher,args.out,13,18,get())
    net=get()
    apply(net,args.out/'projection.npz')
    replay=preview(net,z)
    assert np.abs(replay.astype(float)-adapted).max() <= 1
    truth=load_probe(Path('research_lab/video_example/Galilee_FastWan.mp4'))
    info['against_source']={label:score(clip[18:],truth[18:]) for label,clip in
                            [('tiny',base),('adapted',adapted),('full',teacher)]}
    print(json.dumps(info,indent=2))
    (args.out/'projection.json').write_text(json.dumps(info, indent=2)+'\n')


if __name__=='__main__':
    main()
