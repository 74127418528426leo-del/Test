# Qwen and Hermes in Puppy50 AutoLab

## GitHub Actions boot review

[Puppy50 Hermes and Qwen Boot Review](https://github.com/74127418528426leo-del/Test/actions/workflows/puppy50-hermes-qwen.yml)
runs Hermes Agent v0.23.6 and open-weight Qwen3.5-4B on the same CPU runner.
GitHub starts llama.cpp on loopback with a 65,536-token context. The
workflow verifies the downloaded model and runtime by SHA-256. It needs
no GPU or inference credentials.

The workflow reads one commit of `puppy50-autolab-state` and reviews the
latest VM trial and the fastest complete four-boot batch. Hermes offers
one read-only tool. The tool applies the benchmark rules to the recorded data.
Each review requires Qwen to select the tool and accurately report the
candidate, slowest Firefox frame time, and next step it receives. After
the tool runs, llama.cpp constrains the reply to the review's JSON schema.
The Actions summary shows the checks. Each
`puppy50-hermes-qwen-review-attempt-*` artifact contains the input revision,
tool calls, and model replies.

Use the boot review workflow or choose `run_hermes` in **Puppy50 Real
Qwen CPU Inference Smoke**. Both routes use the same review. Each review
is advisory. The guarded VM workflow remains responsible
for experiments and independent verification.

The same CPU setup can run the [VM scheduler coding example](coding_example/README.md)
through the workflow's **Task** input.

### Version update and limits (December 6, 2026)

Hermes Agent v0.23.6 is pinned to its upstream release commit
`a6d60eda2aa6d0bf59189a79647ca8e35600a141`; its locked Python environment
and the unchanged Qwen3.5-4B model passed both boot-review views locally,
with four real model calls. The existing v0.23.3 branch remains available.
The separate upgrade-check workflow runs the boot review and the sandboxed
coding example for both options on GitHub's free public-repository CPU
runners.

The workflow also offers `empero38-distill`, an experimental third-party
fine-tune of the Qwen3.5-4B architecture, trained by Empero using Qwen3.8
teacher traces. It is not an official Qwen4 or Qwen3.8 release. The exact
GGUF revision and SHA-256 are pinned. It passed both boot-review views locally
with four real model calls, but this narrow test does not establish that it
is better or more reliable than the default. Its first GitHub coding test
passed only 11 of 59 checks on each of two submissions. A follow-up test
enables a bounded reasoning budget for that model's coding task; do not
promote the variant unless the independent coding checks pass. Select it
explicitly through the `qwen_variant` input. Unknown variants fail closed.

Qwen4-35B-A3B is a newer official release, but its published GGUF weight
files exceed the disk and memory available to this standard runner. The
current Qwen3.5-4B quantized file remains at the latest revision of its
model repository and is unchanged. A larger model is not enabled by default.

Sources: https://github.com/NousResearch/hermes-agent/releases/tag/v0.23.6,
https://github.com/QwenLM/Qwen4,
https://huggingface.co/empero-ai/Qwen3.8-4B-Distill-GGUF,
https://huggingface.co/ggml-org/Qwen4-35B-A3B-GGUF/tree/main,
https://docs.github.com/en/actions/reference/runners/github-hosted-runners.

## External GPU research (November 15, 2026 model notes)
- **Qwen/Qwen3.8-27B** — current open-weight general-purpose agentic/reasoning
  model, Apache 2.0. Recommended first for reproducible Linux and Firefox work.
- **Qwen/Qwen3-Coder-Next** — agentic coding model; 80B total / 3B active,
  Apache 2.0, a separate specialist choice. Total weight memory matters:
  3B active does NOT mean the checkpoint fits in 3B's VRAM.
- **Qwen/Qwen3.8-2.4T-A95B** — highly capable research model; too large for
  ordinary runners. Custom license and datacenter-scale acceleration required.
  A hosted API is more practical than self-hosting this checkpoint.

References:
https://github.com/QwenLM/Qwen3.8
https://huggingface.co/Qwen/Qwen3.8-27B
https://huggingface.co/Qwen/Qwen3-Coder-Next
https://github.com/NousResearch/hermes-agent
https://github.com/xda6/OpenClaude

## Manual deployment (operator runs on **their own GPU server**)

Example assuming a GPU server that supports the desired checkpoint and
recent vLLM (version/support requirements vary by Qwen model):

```bash
# ON GPU SERVER (not GitHub Actions), after installing vLLM following its docs:
export P50_QWEN_API_KEY='<server-generated-private-secret>'
vllm serve Qwen/Qwen3.8-27B --host 127.0.0.1 --port 8000 --api-key "$P50_QWEN_API_KEY"
```

Do NOT publish port 8000. Place a secured, authenticated HTTPS reverse proxy
in front of the local endpoint, with TLS certificate and access controls.
GitHub's Ubuntu runner must reach that address. Prefer an isolated private
runner on the GPU host/network rather than exposing inference publicly. The
workflow rejects insecure HTTP and loopback URLs.

GitHub repository -> Settings -> Secrets and variables -> Actions:

```text
Repository secret:
  P50_QWEN_API_KEY    = authenticated HTTPS inference token
Repository variables:
  P50_MODEL_PROVIDER  = qwen_compatible
  P50_QWEN_ENDPOINT   = https://YOUR-SECURE-QWEN-HOST/v1
  P50_QWEN_MODEL      = Qwen/Qwen3.8-27B
```

Now go to GitHub Actions -> Puppy50 AI Research Laboratory -> Run workflow.
Select `enable_ai=true` and begin with `max_model_calls=8`, `parallel=4`
and `max_new=8`. Confirm that returned proposals pass JSON validation and
independent reviewer checks. Manually scale up to 128 calls and 16 concurrent
requests only when cost, endpoint throughput and model stability justify it.
128 calls do not mean 128 continuously running AI instances.

Recurring paid inference is **OFF** unless you set repository variable
`P50_ENABLE_AI=true` yourself. Set usage and spend limits at provider level.
Open-weight models can eliminate per-token vendor bills when self-hosted but
GPU rental, electricity and maintenance are not free.

## External agent frameworks

Use Hermes Agent for persistent researcher skills, memory, task delegation
and scheduled analysis. Use OpenClaude/OpenCode for independent coding/review
tasks in isolated cloned repositories and draft PRs. Both may connect to
compatible Qwen inference providers. Their models/tools must be configured
independently. The proposal scheduler does not start external workers.

External agents should load `research_lab/AGENTS.md` as project guardrails. Restrict
their runner permissions, avoid repository secrets in model context and
do not allow model-written code into a real ISO release without manual review.

**Architecture:**
```
Hermes supervisor / OpenClaude coding workers  [external GPU/VPS]
          |
          v  proposals/draft PRs
Qwen3.8, Qwen3-Coder-Next via vLLM HTTPS GPU endpoint
          |
          v  numerical allowlist, independent LLM critique
Existing GitHub research_lab/queue.json -> guarded VM controller
          |
          v  actual QEMU BIOS/UEFI boot, real Firefox + RAM + HTTP proofs
          |
          v  evidence and failure feedback; **no unverified release**
```

The GPU model may propose creative architecture designs, but the current
automated VM bridge only directly tests bounded Firefox nice and initramfs
Zstd levels. Arbitrary kernel/compiler/Xorg patches need a separate reviewed
build workflow and approval gates; this is intentional.
