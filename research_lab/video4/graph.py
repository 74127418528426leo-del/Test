"""Build the fixed, reproducible FastWan CPU latent integration benchmark."""
import json
from pathlib import Path
import sys

plan = json.loads(Path(sys.argv[1]).read_text())
assert [plan[k] for k in ('width','height','frames','steps')] == [448,800,33,3]
prompt = json.dumps(plan['prompt'], ensure_ascii=False)
seed = int(plan['seed'])
print(f"""# version: 0.0.0
fn main() {{
    text = load_text_encoder("text.gguf", family = "wan2_2_ti2v", t5_path = "text.gguf", backend = "cpu", params_backend = "disk", flash_attn_mode = "off")
    context = encode_prompt(text, {prompt}, width = 448, height = 800)
    model = load_dit("fastwan.gguf", family = "wan2_2_ti2v", backend = "cpu", params_backend = "disk", flash_attn_mode = "on")
    conditioned = predictor(model, context)
    origin = tensor::zeros([28, 50, 9, 48, 1])
    schedule = tensor::vector([1.0, 0.757, 0.522, 0.0])
    rng = make_rng("cuda", seed = {seed})
    noise = tensor::randn_like(origin, rng = rng)
    initial = add_noise(conditioned, origin, noise, sigma = schedule[0])
    result = sample(initial, schedule, predict = conditioned, method = "lcm", rng = rng)
    return {{latent = result}}
}}""")
