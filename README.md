# Galilee 7 · Starfall

**Testing motion options**

[Live jobs and clips](https://github.com/74127418528426leo-del/Test/actions/runs/50833089599) · [Method](https://github.com/74127418528426leo-del/Test/tree/5ea933f46fd7ceeb9a1fc0918cd541503a4cb966/research_lab/galilee6) · [Raw results](state.json)

[Latest live measurements](https://github.com/74127418528426leo-del/Test/blob/galilee6-live/live.json)

![Score and elapsed time](./chart-0.svg)

## Motion forecasts

| Render | Predicted px | Actual px | Error px |
|---|---:|---:|---:|
| Compass · stage 1 | 0.719 | Pending | — |
| Boat · stage 1 | 2.417 | Pending | — |
| Embrace · stage 1 | 3.045 | Pending | — |

Predictions use 5–6 archived clips per scene plus completed search attempts. They estimate local movement on a 288-pixel-wide grid. No points are awarded for predictions.

## Physical interaction checks

Waiting for native frames.

The controller looks for gold across a face, a growing prop, a paddle near the bow, obstructed water and overlapping head tracks. Warnings veto a candidate. Human review is still needed.

Updated 21 Dec 2026 at 15:22 UTC. The chart changes after each batch. Open live jobs for the running clock and any errors.

Next jobs in this plan — Compass, Boat, Embrace

## Scene results

The confirmed mean uses the original seeds. A candidate only replaces its reference after beating a new matched control. The orange line tracks provisional search results, including any that later fail verification.

| Scene | Start | Search | Verification |
|---|---:|---:|---|
| Compass | 71.96 | 71.96 | — |
| Boat | 58.27 | 58.27 | — |
| Embrace | 68.14 | 68.14 | — |

Compass started with a weak local motion warning. Every new candidate must pass that check.

## Render log

No new renders have been scored yet.

## How to read this test

V-JEPA 2 favored correct order over shuffled frames on 3/3 references. A frozen image can be predictable. Separate tests check movement, repeated frames, blur, head tracking, cuts and local action.

Scores summarize automated checks. They cannot certify visual perfection. The three-second clips use 33 generated frames at 11 fps. Review the native clips in the matching run artifacts before judging the faces, contact or water.

The test stops after at most two searches and one verification batch. Rejected configurations and incomplete jobs earn no gain.
