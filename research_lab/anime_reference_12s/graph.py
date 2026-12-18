import json,sys
i=int(sys.argv[1])
prompts=[
"Hand-drawn cinematic fantasy anime, preserve the exact woman, face, violet eyes, navy hair, white gold embroidered gown and coastal city. Gentle sea breeze moves individual hair strands and translucent sleeves, a few petals drift, sunlight glitters on the ocean, clouds slowly drift. Very slow camera push in, subtle natural blink, exquisite painted backgrounds, stable anatomy, continuous shot.",
"Hand-drawn cinematic fantasy anime, preserve the same woman, face, navy hair and embroidered gown in the wisteria garden. Her raised hand stays anatomically stable as a petal floats past, hair and fabric sway gently, dappled sunlight flickers on the stream, water ripples. Slow cinematic camera drift, beautiful painted detail, continuous shot.",
"Hand-drawn cinematic fantasy anime, preserve the same woman, face, violet eyes, navy hair and embroidered gown on the nighttime balcony. Gentle breeze moves hair and fabric, stars sparkle, distant meteors glide, lantern light reflects on water. Slow restrained camera push, subtle blink, stable anatomy, continuous shot.",
"Hand-drawn cinematic fantasy anime, preserve the same woman, face, navy hair, embroidered gown and wooden sailboat. The boat glides gently through turquoise water, ripples spread from her fingertips, fabric and hair sway in sea breeze, sparkling sunlight and soft waves. Slow cinematic tracking, stable hands, continuous shot."
]
p=json.dumps(prompts[i],ensure_ascii=False)
print(f'''# version: 0.0.0
fn main() {{
    first_frame = image::load("reference.png")
    vae = load_vae("wan.safetensors", family = "wan2_2_ti2v", params_backend = "cpu", flash_attn_mode = "off")
    text = load_text_encoder("text.gguf", family = "wan2_2_ti2v", t5_path = "text.gguf", backend = "cpu", params_backend = "disk", flash_attn_mode = "off")
    model = load_dit("fastwan.gguf", family = "wan2_2_ti2v", backend = "cpu", params_backend = "disk", flash_attn_mode = "on")
    rng = make_rng("cuda", seed = {417+i})
    video_base = tensor::zeros(latent_shape(vae, width = 448, height = 800, frames = 33))
    pixels = tensor::unsqueeze(image::to_f32(first_frame, channels = 3), axis = 2)
    first_latent = vae_to_dit_latents(vae, vae_encode(vae, pixels, rng = rng))
    base = tensor::replace_slice(video_base, first_latent, axis = 2, start = 0)
    shape = tensor::shape(video_base)
    mask_blank = tensor::full([shape[0], shape[1], shape[2], 1, 1], 1)
    video_mask = tensor::index_fill(mask_blank, axis = 2, indices = [0], value = 0)
    context = encode_prompt(text, {p}, width = 448, height = 800)
    conditioned = predictor(model, context)
    schedule = tensor::vector([1.0, 0.757, 0.522, 0.0])
    noise = tensor::randn_like(base, rng = rng)
    initial = add_noise(conditioned, base, noise, sigma = schedule[0])
    result = sample(initial, schedule, predict = conditioned, method = "lcm", rng = rng, base = base, denoise_mask = video_mask, mask_input = true)
    return {{latent = result}}
}}''')
