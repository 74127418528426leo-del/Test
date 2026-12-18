"""Optional bounded shot adaptation. Freeze all selections before scoring the tail."""
import gc
import json
from pathlib import Path
import sys
import time

import cv2 as cv
import numpy as np
import torch

root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root/'video3'))
from models import detail_model, motion_model, load, luma, save
from precision import compare, make_examples, refiner, patch, predict, objective
from evaluate import context, degrade, detail_data, measure
from tuning.finish import anchor
from train import detail_patch, update
from render import digest


def load_frozen():
    objects = [detail_model(), motion_model(), refiner()]
    for net, name in zip(objects,['detail','motion','refiner']):
        load(net,root/'video3/weights'/f'{name}.npz')
    return objects


def check_detail(seq,detail):
    target, source = degrade(seq)
    pred = [anchor(y,*context(source,i),detail) for i,y in enumerate(source)]
    return measure(pred,target)


def quality(metrics):
    return metrics['ssim']+.035*metrics['psnr_db']-.003*metrics['edge_mae']


def schedule(net,steps,rate):
    opt = torch.optim.AdamW(net.parameters(), lr=rate, weight_decay=.0001)
    return opt,torch.optim.lr_scheduler.CosineAnnealingLR(opt,steps,eta_min=rate/20)


def fine_detail(train,val,model,out):
    check = check_detail(val,model)
    trials = [dict(steps=0,**check)]
    top, selected = quality(check),0
    save(model,out)
    data = [(x,torch.from_numpy(y.astype(np.float32)-b)[None]/32)
            for x,y,b in detail_data(train)]
    model.train()
    opt,lr = schedule(model,800,.00021)
    for step in range(1,801):
        x,y = map(torch.stack, zip(*(detail_patch(data) for _ in range(12))))
        e=(model(x)-y)[:,:,10:-10,10:-10]
        loss=e.square().mean()+.04*e.abs().mean()
        for axis in (2,3):
            loss=loss+.025*e.diff(dim=axis).abs().mean()
        update(model,opt,lr,loss)
        if step in (200,400,600,800):
            check=check_detail(val,model)
            trials.append(dict(steps=step,**check))
            if quality(check)>top:
                top,selected=quality(check),step
                save(model,out)
    load(model,out)
    print('detail selection',selected,trials,flush=True)
    return dict(selected=selected,validation=trials)


def fine_motion(train,val,detail,motion,net,out):
    # Only the residual refinement head is updated in this stage. Keep the
    # six-warp fusion model fixed to avoid fitting the trajectory of this boat.
    validation = list(make_examples(val,detail,motion))
    data = list(make_examples(train,detail,motion))
    check = compare(validation,net,1.)
    trials = [dict(steps=0,**check)]
    top,selected=objective(check),0
    save(net,out)
    opt,lr=schedule(net,800,.00028)
    net.train()
    for step in range(1,801):
        x,y=map(torch.stack,zip(*(patch(data) for _ in range(12))))
        p=(y[:,0:1]+predict(net,x))[:,:,6:-6,6:-6]
        target=y[:,1:2,6:-6,6:-6]
        e=p-target
        loss=e.abs().mean()+.45*e.square().mean()
        for dim in (2,3):
            dp,dt=p.diff(dim=dim),target.diff(dim=dim)
            texture=(dp.abs().mean((2,3))-dt.abs().mean((2,3))).abs().mean()
            loss=loss+.1*(dp-dt).abs().mean()+.28*texture
        update(net,opt,lr,loss)
        if step%200==0:
            check=compare(validation,net,1.)
            trials.append(dict(steps=step,**check))
            if objective(check)>top and check['psnr_db']>=trials[0]['psnr_db']-.05:
                top,selected=objective(check),step
                save(net,out)
    load(net,out)
    print('final selection',selected,trials,flush=True)
    return dict(selected=selected,validation=trials)


def test(seq,nets):
    detail,motion,net=nets
    return dict(detail=check_detail(seq,detail),
                combined=compare(list(make_examples(seq,detail,motion)),net,1.))


def main():
    src,out=map(Path,sys.argv[1:])
    out.mkdir(exist_ok=True,parents=True)
    assert digest(src)==json.loads((src.parent/'decode.json').read_text())['teacher_sha256']
    rgb=np.load(src,allow_pickle=False)
    assert rgb.dtype==np.uint8 and rgb.shape==(33,800,448,3)
    seq=[cv.cvtColor(y,cv.COLOR_RGB2GRAY) for y in rgb]
    train,val,tail=seq[:17],seq[17:25],seq[25:]
    detail,motion,head=load_frozen()
    d=fine_detail(train,val,detail,out/'detail.npz')
    r=fine_motion(train,val,detail,motion,head,out/'refiner.npz')
    gc.collect()
    metrics=dict(source_sha256=digest(src),train=[1,17],validation=[18,25],test=[26,33],
                 detail_selection=d,refiner_selection=r,
                 heldout={'v3':test(tail,load_frozen()),'v4':test(tail,[detail,motion,head])})
    print(json.dumps(metrics['heldout'],indent=2),flush=True)
    (out/'adaptation.json').write_text(json.dumps(metrics,indent=2)+'\n')


if __name__=='__main__':
    main()
