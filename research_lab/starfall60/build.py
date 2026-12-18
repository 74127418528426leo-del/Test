import base64
import json
import sys
from pathlib import Path
import cv2 as cv
import numpy as np

ROOT=Path('research_lab/starfall60')
WORK=Path('work')
MOTIONS=[
 'sunset water glitters, clouds drift, hair and silk sway in a sea breeze',
 'wisteria petals drift, stream ripples, hair and gown flutter gently',
 'crystal atlas glows, tiny light motes turn above the map, hair sways',
 'airship sails ripple, ropes sway, clouds pass behind the harbor',
 'clouds drift between floating islands, coats and hair sway',
 'waterfalls flow down emerald cliffs, distant clouds glide',
 'lanterns flicker warmly, hanging silk sways, characters remain recognizable',
 'moonlit leaves and fireflies drift, hair and fabric sway',
 'ancient gateway runes glow softly, flowing fabric moves in a breeze',
 'crystal reflections shimmer on the cavern pool, small motes drift',
 'clear water ripples around the boat, reflections shimmer',
 'storm clouds roll slowly, wind moves hair and sails, restrained camera motion',
 'clouds drift around the floating palace, waterfalls flow',
 'celestial map glows, stars turn slowly, robes sway',
 'sky fissures glow, clouds drift, hair moves gently',
 'palace light flickers across the hall, flowing robes sway',
 'stars trace a slow arc, fabric flutters, observatory light glows',
 'stellar waves shimmer across the sky, clouds move gently',
 'meteors streak in the distance, city lights shimmer',
 'sunrise glitters, hair and clothing move gently in the breeze',
]
def prepare(i):
 WORK.mkdir(exist_ok=True)
 raw=base64.b64decode((ROOT/f'ref{i:02}.jpg.b64').read_bytes(),validate=True)
 im=cv.imdecode(np.frombuffer(raw,np.uint8),cv.IMREAD_COLOR)
 assert im is not None
 h,w=im.shape[:2]
 W,H=(800,448) if w/h>1.25 else ((448,800) if w/h<.8 else (640,704))
 scale=min(W/w,H/h)
 nw,nh=round(w*scale),round(h*scale)
 im=cv.resize(im,(nw,nh),interpolation=cv.INTER_LANCZOS4)
 l=(W-nw)//2;t=(H-nh)//2
 im=cv.copyMakeBorder(im,t,H-nh-t,l,W-nw-l,cv.BORDER_REFLECT_101)
 assert im.shape[:2]==(H,W)
 cv.imwrite(str(WORK/'reference.png'),im)
 (WORK/'meta.json').write_text(json.dumps(dict(W=W,H=H,x=l,y=t,w=nw,h=nh)))
 prompt=json.dumps('Cinematic hand-drawn fantasy anime, preserve the exact reference composition, character faces, costumes and painted cel-shaded style. '+MOTIONS[i]+'. Gentle slow camera movement, stable anatomy, coherent motion, detailed background, continuous shot.',ensure_ascii=False)
 dgl=f'''# version: 0.0.0
fn main() {{
    first_frame = image::load("reference.png")
    vae = load_vae("wan.safetensors", family = "wan2_2_ti2v", params_backend = "cpu", flash_attn_mode = "off")
    text = load_text_encoder("text.gguf", family = "wan2_2_ti2v", t5_path = "text.gguf", backend = "cpu", params_backend = "disk", flash_attn_mode = "off")
    model = load_dit("fastwan.gguf", family = "wan2_2_ti2v", backend = "cpu", params_backend = "disk", flash_attn_mode = "on")
    rng = make_rng("cuda", seed = {417+i})
    video_base = tensor::zeros(latent_shape(vae, width = {W}, height = {H}, frames = 33))
    pixels = tensor::unsqueeze(image::to_f32(first_frame, channels = 3), axis = 2)
    first_latent = vae_to_dit_latents(vae, vae_encode(vae, pixels, rng = rng))
    base = tensor::replace_slice(video_base, first_latent, axis = 2, start = 0)
    shape = tensor::shape(video_base)
    mask_blank = tensor::full([shape[0], shape[1], shape[2], 1, 1], 1)
    video_mask = tensor::index_fill(mask_blank, axis = 2, indices = [0], value = 0)
    context = encode_prompt(text, {prompt}, width = {W}, height = {H})
    conditioned = predictor(model, context)
    schedule = tensor::vector([1.0, 0.757, 0.522, 0.0])
    noise = tensor::randn_like(base, rng = rng)
    initial = add_noise(conditioned, base, noise, sigma = schedule[0])
    result = sample(initial, schedule, predict = conditioned, method = "lcm", rng = rng, base = base, denoise_mask = video_mask, mask_input = true)
    return {{latent = result}}
}}'''
 (WORK/'sample.dgl').write_text(dgl)

def decode():
 from decoders import ASSETS,taehv,preview
 from projection import apply
 m=json.loads((WORK/'meta.json').read_text())
 z=np.load(WORK/'scene.npy',allow_pickle=False)
 assert z.size==48*9*(m['H']//16)*(m['W']//16) and np.isfinite(z).all()
 import torch
 z=torch.from_numpy(z.reshape(1,48,9,m['H']//16,m['W']//16))
 net=taehv.TAEHV(str(ASSETS/'taew2_2_super.safetensors')).eval().requires_grad_(False)
 apply(net,Path('research_lab/video4/weights/super.npz'))
 frames=preview(net,z)
 assert frames.shape==(33,m['H'],m['W'],3)
 ref=cv.cvtColor(cv.imread(str(WORK/'reference.png')),cv.COLOR_BGR2RGB)
 dest=WORK/'frames';dest.mkdir(exist_ok=True)
 x,y,w,h=(m[k] for k in ('x','y','w','h'))
 for n,frame in enumerate(frames[:30]):
  if n==0: frame=ref
  crop=frame[y:y+h,x:x+w]
  assert cv.imwrite(str(dest/f'{n:03}.png'),cv.cvtColor(crop,cv.COLOR_RGB2BGR))

if sys.argv[1]=='prepare': prepare(int(sys.argv[2]))
elif sys.argv[1]=='decode': decode()
else: raise ValueError('unknown operation')
