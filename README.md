# Galilee · Starfall CPU lab

**Paired test complete**

[Open live jobs and videos](https://github.com/74127418528426leo-del/Test/actions/runs/50629441096) · [Test definitions](https://github.com/74127418528426leo-del/Test/tree/1252291837bb44386878e03243d4b6a92994a11d/research_lab/galilee_rsi) · [Raw results](state.json)

![Score history by elapsed time](chart-4.svg)

Updated 20 Dec 2026 · 16:33 UTC. Elapsed time includes queues. Refresh after each batch. Live job status takes precedence if a run stops.

## Measured progress

Relative gain compares the best search mean with V4.3. A score of 100 means all automated targets were reached. Acting, anatomy, identity and contact still need visual inspection.

| Stage | Elapsed | Score | Points | Gain |
| --- | --- | --- | --- | --- |
| Baseline | 0m | 64.53 | +0.00 | +0.00% |
| Search 1 | 53m | 66.12 | +1.59 | +2.46% |
| Search 2 | 1h 47m | 66.12 | +1.59 | +2.46% |
| Search 3 | 2h 29m | 66.12 | +1.59 | +2.46% |
| Verify | 3h 22m | 66.12 | +1.59 | +2.46% |

## Search results

| Scene | V4.3 | Best | Gain | Candidate |
| --- | --- | --- | --- | --- |
| Compass | 71.96 | 71.96 | +0.0% | V4.3 |
| Boat | 58.27 | 58.27 | +0.0% | V4.3 |
| Embrace | 63.37 | 68.14 | +7.5% | take-1-Embrace |

Scores below are instrument readings on the selected clips. Head tracking measures local point stability. Water motion measures regional flow. Both can miss visible mistakes.

| Test | Compass | Boat | Embrace |
| --- | --- | --- | --- |
| Line stability | 87.4 | 79.8 | 61.8 |
| Detail | 91.5 | 68.6 | 94.8 |
| Head tracks | 100.0 | 12.2 | 92.3 |
| Motion | 17.2 | 91.3 | 94.5 |
| Continuity | 81.6 | 54.9 | 46.7 |
| Timing | 100.0 | 57.7 | 73.0 |
| Palette | 26.0 | 1.7 | 14.0 |
| Water motion | — | 100.0 | — |

**Compass warning** · weak local action. The original remains until a candidate clears the guardrails.

## Independent seed check

| Scene | Control | Candidate | Verdict |
| --- | --- | --- | --- |
| Embrace | 63.946 | 74.184 | pass |

After discarding unconfirmed changes, the selected settings score **66.12/100** on the original seeds (+2.46%). A single paired check cannot establish general quality.

## Every attempt

| Video artifact | Seed | Score | Decision |
| --- | --- | --- | --- |
| take-1-Compass | 1239 | 70.816 | weak local action |
| take-1-Boat | 124 | 58.445 | gain below 1 point |
| take-1-Embrace | 7134 | 68.143 | pass |
| take-2-Compass | 1239 | 69.462 | weak local action |
| take-2-Boat | 124 | 62.864 | less local action |
| take-2-Embrace | 7134 | 65.804 | gain below 1 point |
| take-3-Compass | 1239 | 69.888 | weak local action |
| take-3-Boat | 124 | 64.251 | less local action |
| take-3-Embrace | 7134 | 69.113 | gain below 1 point |
| take-4-Embrace-control | 9160 | 63.946 | paired test |
| take-4-Embrace-challenger | 9160 | 74.184 | paired test |

Missing results count as failures. The chart retains earlier best scores when an attempt fails or regresses.

## How to read this run

Began 20 Dec 2026 · 13:10 UTC · [Original renders](https://github.com/74127418528426leo-del/Test/actions/runs/50598818388) · [Source](https://github.com/74127418528426leo-del/Test/commit/1252291837bb44386878e03243d4b6a92994a11d)

The lab tunes prompts and sampling schedules with fixed FastWan weights. It can run three search batches and one paired verification batch. It stops sooner on repeated batch failures. No paid inference or chat session is required.

Open [Actions](https://github.com/74127418528426leo-del/Test/actions/runs/50629441096) to inspect logs, cancel an active run or download the native three-second MP4 artifacts while available (14 days, sign-in may be required). The report preserves measurements and configurations.
