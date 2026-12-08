# Qwen and Hermes in Puppy50 AutoLab

## Agent pipeline

The [Puppy50 agent pipeline](https://github.com/74127418528426leo-del/Test/actions/workflows/puppy50-agent-pipeline.yml)
has seven scopes. `full` starts engineering and image rendering at the same
time. `engineering` runs the boot review and coding challenge on one runner
with one pinned Qwen download and one inference server. `image` goes straight
to Qwen-Image-2.1-Turbo on the public ZeroGPU Space.

| Scope | Work performed | Verified outputs |
| --- | --- | --- |
| `full` | Engineering plus GPU rendering in parallel | Boot and code reports, PNG, combined receipt |
| `engineering` | Hermes and Qwen review the AutoLab snapshot and generate the example scheduler | Two boot views checked against the source data, Docker grader results |
| `image` | Render a prepared public prompt with the GPU | PNG, dimensions, seed, request and verification times, SHA-256 |
| `facts` | Compute latest and best boot facts from the recorded snapshot | Exact values with zero inference calls |
| `boot-review` | Run a prepared review with the qualified small Qwen when available | Two validated views and the selected model |
| `boot-benchmark` | Compare the two boot-review modes on one runner | Matching boot facts, Qwen calls, and review durations |
| `inkling-review` | Compute the boot facts and run Inkling 2 Mini against the same recorded snapshot and three holdouts | Validated decisions, duration per case, and pinned model and runtime digests |

ChatGPT or a human can prepare a public prompt and inspect the resulting
reports. The runner can use that prompt directly or render the checked-in
Puppy50 scene. The text model stays on the GitHub runner. The image request
uses a quota-limited public service and sends only the image prompt and render
settings. The seed in the receipt can reproduce the same input settings.

Hermes retrieves the two boot views before asking Qwen to review them. The
prepared review request exposes no tools to Qwen. If the paired reply
fails verification, Hermes asks for individual reviews with the read-only
tool. Coding uses Hermes's interactive project tool. If the first submission
fails the isolated 59-check grader, Hermes passes the feedback to one
bounded repair attempt.

`pipeline.json` records job outcomes, model bytes, text requests, the coding
score, and GPU time. A provider quota refusal gets a failure receipt with the
reason. It leaves both the engineering evidence and the actual image
outcome visible.

Matching pushes to `puppy50-agent-pipeline-20261207` exercise the full draft
on GitHub. The manual scopes use `workflow_dispatch` once the workflow is
present on the default branch. The pipeline runs on standard public GitHub
runners and sends one image request to the pinned free GPU Space.

Matching pushes to `puppy50-agent-pipeline-benchmark` compare the two boot
review modes on a single runner. They share the verified model, AutoLab
snapshot, and disabled prompt cache. The benchmark requires both boot
reviews to pass with matching facts. `benchmark.json` contains the resulting
request counts and durations. Coding is verified in the regular full and
engineering scopes.

### Independent Inkling review

The `inkling_review` workflow input adds Inkling to `full`, `engineering`,
or `boot-review`. It starts after the primary engineering stage has selected
its AutoLab commit. `inkling-review` uses the deterministic facts stage to
select that commit without loading Qwen, and a matching push to
`puppy50-inkling-ad-iq2-m` exercises this scope on GitHub.

Inkling gets the recorded boot observations and decision rules. Each of its
two decisions must match the independently calculated next step. The
pipeline records the candidate and time directly from the measured data.
Times from incomplete batches stay in the receipt. The measurement gate
requires more evidence for those views. A case with two incomplete views
uses that gate directly and skips inference.
The receipt records the verdict for the current snapshot and three cases
covering incomplete measurements, the five-second threshold and functional
checks, and independent replication. The main pipeline receipt includes
Inkling's verdict only when it is requested.

This isolates the 8.67 GB AtomicChat AD-IQ2_M weights on a standard CPU runner.
The model and llama.cpp archive are checked against the digests in
`inkling-runtime.json` before the loopback server starts. Cases requiring
inference start with one bounded request with a 4,096-token context. A
disagreeing complete view gets one isolated retry. The receipt records
the initial reply and each retry. Hermes and Qwen handle engineering and
tested code, and the image stage uses Qwen Image.

The [verified boot benchmark](https://github.com/74127418528426leo-del/Test/actions/runs/47817031018/artifacts/16058177153)
reported the same latest and best boot facts in both modes. Review time
fell from 100.40 to 46.93 seconds, a 53.3% reduction on that runner.
Qwen requests fell from two to one.

The [first full run](https://github.com/74127418528426leo-del/Test/actions/runs/47806545720)
used Hermes Agent v0.23.6 and Qwen3.6-35B-A3B. It downloaded and verified
11,522,702,304 bytes of model weights once. Running the older boot-review
and coding jobs separately required two copies of those weights. The paired
boot review passed both views using two Qwen calls. The first coding
submission passed all 59 checks using two more calls. The separate GPU job
produced a verified 1,216 × 896 PNG with zero text-model calls. The GPU
request took 10.71 seconds, and the render stage took 11.24 seconds through
PNG verification. The [run receipt](https://github.com/74127418528426leo-del/Test/actions/runs/47806545720/artifacts/16054625584)
records the exact times and image checksum.

An experiment prepared both boot and coding evidence. In the
[same-runner comparison](https://github.com/74127418528426leo-del/Test/actions/runs/47811155634/artifacts/16055299319),
the one-call coding answer generated 1,296 tokens, up from 449 with
interactive coding. Preparing just the boot evidence preserved the
measured review savings and let coding use the verified tool-driven route.

The [full run with the selected routes](https://github.com/74127418528426leo-del/Test/actions/runs/47815205180)
passed both boot views in one Qwen call and all 59 coding checks in the
first submission using two calls. Both tasks shared one verified model
download. The free GPU provided a fresh 1,216 × 896 PNG with an
8.77-second request and 9.64 seconds through render and verification.
The [run receipt](https://github.com/74127418528426leo-del/Test/actions/runs/47815205180/artifacts/16056828596)
includes the selected routes, result counts, and image checksum.

The coding brief identifies the sandbox's forbidden statements, and the
grader names the specific statement it rejects. In the
[latest full run](https://github.com/74127418528426leo-del/Test/actions/runs/47818210571),
the first coding submission passed 29 checks. Hermes used the grader's
feedback in one repair, which passed all 59 checks. Coding used four Qwen
calls across both submissions, and the paired boot review passed in one.
The 1,216 × 896 PNG took 8.72 seconds for the GPU request and 9.69 seconds
through verification. The [combined receipt](https://github.com/74127418528426leo-del/Test/actions/runs/47818210571/artifacts/16059742780)
records the timings and final image checksum.

## Closed-loop draft

The pipeline derives one numeric Zstd hypothesis from both verified review
views and the recorded evidence. It links the proposal to its review run,
AutoLab revision, recently measured control, and earlier supporting runs.
An operator reviews the proposal before committing its approval as
`research_lab/reviewed_experiment_approval.json` on the reviewed VM branch.
The guarded workflow revalidates the proposal and uses the existing
AutoLab ISO builder. Both ISOs contain the same uncompressed initramfs
payload, Firefox priority, and prefetch depth. The paired test runs four
cold boots per ISO on the same runner.

The draft ledger records each VM attempt. A complete matched outcome
requires the browser frame, RAM, eject, and guest HTTP evidence. The
next review reads that outcome by comparison identity. A faster matched
result calls for independent replication. Mixed evidence calls for
reviewing the tradeoff or testing another factor. The five-second VM
target keeps its two independent runs requirement.

The run ledger and verified engineering checkpoints are small, immutable
JSON records on `puppy50-agent-ledger-20261207`. Review keys include the
AutoLab snapshot. Coding keys include the exact brief, grader, and task
code. Both bind the pinned runtime, weights and model. Each verified
stage is recoverable independently. A restored success skips model setup
when all requested CPU work has completed. Counters show new requests
and preserve the original run IDs for reused evidence.

The image cache revalidates PNG format, dimensions, SHA-256, prompt,
seed, and model revision. A retry retains its seed. An unrelated fresh
run gets a new seed. Provide an explicit seed for replay across runs.
The GitHub Actions cache holds PNG bytes, with a fresh request on a
cache miss. Durable run receipts retain the image checksum and outcome.
Choose `reuse: false` during a manual run to execute fresh work.

The model qualification runs a recorded snapshot and three holdout cases
through the pinned Qwen3.5-4B with exactly one call each. The router uses
its passing receipt for that prepared boot-review capability. Automatic
full engineering uses the verified Qwen3.6 coding route. Failed engineering
validation produces an escalation receipt for Codex to review on demand.

The Android integration consumes a sanitized receipt from the private
GitHub worker. The existing benchmark supplies worker-reported throughput.
The draft worker can independently digest an exact pipeline receipt, and
Puppy50 checks both its digest and request identity before it accepts that
proof. The phone executes a submitted job when its Termux worker runs.

### Verified pilot results

- The isolated Zstd experiment preserved a shared initramfs payload and
  exercised both ISOs on one host. The first attempt stopped at a UEFI
  post-eject browser HTTP gate. The retry passed all eight functional
  boot checks. Level 2 averaged 0.458 seconds slower than level 4 across
  the matched Firefox frames. Its slowest frame was 11.10 seconds.
  [VM outcome](https://github.com/74127418528426leo-del/Test/actions/runs/47837782113/artifacts/16079214753)
- The full workflow passed the isolated 59-check coding grader. Its
  replay restored the review, coding proof, and identical PNG with zero
  model bytes downloaded and zero inference or GPU requests.
  [Replay receipt](https://github.com/74127418528426leo-del/Test/actions/runs/47866281702/artifacts/16081401854)
- The Android worker checked the exact 1,219-byte facts receipt. Its
  reply matched the request ID and independently calculated SHA-256.
  [Verified facts run](https://github.com/74127418528426leo-del/Test/actions/runs/47866286965)

## GitHub Actions boot review

[Puppy50 Hermes and Qwen Boot Review](https://github.com/74127418528426leo-del/Test/actions/workflows/puppy50-hermes-qwen.yml)
runs Hermes Agent v0.23.6 and Qwen3.6-35B-A3B on the same CPU runner.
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
`puppy50-hermes-qwen-boot-review-attempt-*` artifact contains the input revision,
tool calls, and model replies.

Use the boot review workflow or choose `run_hermes` in **Puppy50 Real
Qwen CPU Inference Smoke**. Both routes use the same review. Each review
is advisory. The guarded VM workflow remains responsible
for experiments and independent verification.

The same CPU setup can run the [VM scheduler coding example](coding_example/README.md)
through the workflow's **Task** input.

### Version update and limits (December 7, 2026)

Hermes v0.23.6 uses the lockfile from the pinned upstream release commit.
The default is Unsloth's 11.5 GB `UD-IQ2_M` quantization of the official
Qwen3.6-35B-A3B model. It passed both boot reviews and all 59 tests in the
sandboxed coding challenge on two fresh standard GitHub CPU runners per task.
[First run](https://github.com/74127418528426leo-del/Test/actions/runs/47759125630)
and [default configuration repeat](https://github.com/74127418528426leo-del/Test/actions/runs/47759888291).
Select `Qwen3.5-4B` through the workflow's **Qwen model to run** input when
a smaller download matters.

The compressed Qwen3.8-27B model loaded and exceeded the boot review's
six-minute limit. The same run reproduced a coding failure with Qwen3.5-4B
under both Hermes releases. [Comparison run](https://github.com/74127418528426leo-del/Test/actions/runs/47758065701).

Even the published Q2_K build of Qwen4-35B-A3B has about 28 GB of weights,
above the standard runner's 16 GB of RAM. The CPU workflow uses the tested
11.5 GB Qwen3.6 build.

Sources: https://github.com/NousResearch/hermes-agent/releases/tag/v0.23.6,
https://github.com/QwenLM/Qwen4,
https://huggingface.co/Qwen/Qwen3.6-35B-A3B,
https://huggingface.co/unsloth/Qwen3.6-35B-A3B-GGUF,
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
