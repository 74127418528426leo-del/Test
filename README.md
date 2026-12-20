# Galilee · Starfall CPU lab

**Search batch 1 of 3 queued or running**

[Open live jobs and videos](https://github.com/74127418528426leo-del/Test/actions/runs/50629441096) · [Test definitions](https://github.com/74127418528426leo-del/Test/tree/1252291837bb44386878e03243d4b6a92994a11d/research_lab/galilee_rsi) · [Raw results](state.json)

![Score history by elapsed time](chart-0.svg)

Updated 20 Dec 2026 · 13:10 UTC. Elapsed time includes queues. Refresh after each batch. Live job status takes precedence if a run stops.

## Measured progress

Relative gain compares the best search mean with V4.3. A score of 100 means all automated targets were reached. Acting, anatomy, identity and contact still need visual inspection.

| Stage | Elapsed | Score | Points | Gain |
| --- | --- | --- | --- | --- |
| Baseline | 0m | 64.53 | +0.00 | +0.00% |

**Next tests**

- Compass · Motion · seed 1239
- Boat · Head tracks · seed 124
- Embrace · Continuity · seed 7134

## Search results

| Scene | V4.3 | Best | Gain | Candidate |
| --- | --- | --- | --- | --- |
| Compass | 71.96 | 71.96 | +0.0% | V4.3 |
| Boat | 58.27 | 58.27 | +0.0% | V4.3 |
| Embrace | 63.37 | 63.37 | +0.0% | V4.3 |

Scores below are instrument readings on the selected clips. Head tracking measures local point stability. Water motion measures regional flow. Both can miss visible mistakes.

| Test | Compass | Boat | Embrace |
| --- | --- | --- | --- |
| Line stability | 87.4 | 79.8 | 54.3 |
| Detail | 91.5 | 68.6 | 91.7 |
| Head tracks | 100.0 | 12.2 | 97.0 |
| Motion | 17.2 | 91.3 | 94.5 |
| Continuity | 81.6 | 54.9 | 40.8 |
| Timing | 100.0 | 57.7 | 55.0 |
| Palette | 26.0 | 1.7 | 10.3 |
| Water motion | — | 100.0 | — |

**Compass warning** · weak local action. The original remains until a candidate clears the guardrails.

## Independent seed check

No confirmed improvement yet. Only settings that also beat V4.3 on a new seed earn a pass.

## How to read this run

Began 20 Dec 2026 · 13:10 UTC · [Original renders](https://github.com/74127418528426leo-del/Test/actions/runs/50598818388) · [Source](https://github.com/74127418528426leo-del/Test/commit/1252291837bb44386878e03243d4b6a92994a11d)

The lab tunes prompts and sampling schedules with fixed FastWan weights. It can run three search batches and one paired verification batch. It stops sooner on repeated batch failures. No paid inference or chat session is required.

Open [Actions](https://github.com/74127418528426leo-del/Test/actions/runs/50629441096) to inspect logs, cancel an active run or download the native three-second MP4 artifacts while available (14 days, sign-in may be required). The report preserves measurements and configurations.
