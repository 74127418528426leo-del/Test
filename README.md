# Galilee 7 · Starfall

**No qualifying candidate**

[Live jobs and clips](https://github.com/74127418528426leo-del/Test/actions/runs/50833089599) · [Method](https://github.com/74127418528426leo-del/Test/tree/5ea933f46fd7ceeb9a1fc0918cd541503a4cb966/research_lab/galilee6) · [Raw results](state.json)

[Latest live measurements](https://github.com/74127418528426leo-del/Test/blob/galilee6-live/live.json)

![Score and elapsed time](./chart-2.svg)

## Motion forecasts

| Render | Predicted px | Actual px | Error px |
|---|---:|---:|---:|
| v6-1-Compass | 0.719 | 0.114 | 0.605 |
| v6-1-Boat | 2.417 | 0.344 | 2.073 |
| v6-1-Embrace | 3.045 | 2.771 | 0.274 |
| v6-2-Compass | 0.632 | 0.231 | 0.401 |
| v6-2-Boat | 2.676 | 0.587 | 2.089 |
| v6-2-Embrace | 3.006 | 3.403 | 0.397 |

Predictions use 5–6 archived clips per scene plus completed search attempts. They estimate local movement on a 288-pixel-wide grid. No points are awarded for predictions.

## Physical interaction checks

| Render | Original test | Added visual checks |
|---|---|---|
| v6-1-Compass | weak local action | compass gesture unconfirmed |
| v6-1-Boat | weak local action | rear paddle unconfirmed |
| v6-1-Embrace | gain under 1 point | No warnings |
| v6-2-Compass | weak local action | compass gesture unconfirmed |
| v6-2-Boat | weak local action | possible paddle near bow |
| v6-2-Embrace | detail regression | No warnings |

The controller looks for gold across a face, a growing prop, a paddle near the bow, obstructed water and overlapping head tracks. Warnings veto a candidate. Human review is still needed.

Updated 21 Dec 2026 at 17:29 UTC. The chart changes after each batch. Open live jobs for the running clock and any errors.

This run has ended.

## Scene results

The confirmed mean uses the original seeds. A candidate only replaces its reference after beating a new matched control. The orange line tracks provisional search results, including any that later fail verification.

| Scene | Start | Search | Verification |
|---|---:|---:|---|
| Compass | 71.96 | 71.96 | — |
| Boat | 58.27 | 58.27 | — |
| Embrace | 68.14 | 68.14 | — |

Compass started with a weak local motion warning. Every new candidate must pass that check.

## Render log

| Artifact | Drafts | Score | Decision |
|---|---:|---:|---|
| v6-1-Compass | 0 | 71.83 | compass gesture unconfirmed |
| v6-1-Boat | 0 | 52.36 | rear paddle unconfirmed |
| v6-1-Embrace | 0 | 66.95 | gain under 1 point |
| v6-2-Compass | 0 | 72.11 | compass gesture unconfirmed |
| v6-2-Boat | 0 | 68.84 | possible paddle near bow |
| v6-2-Embrace | 0 | 55.29 | detail regression |

## How to read this test

V-JEPA 2 favored correct order over shuffled frames on 3/3 references. A frozen image can be predictable. Separate tests check movement, repeated frames, blur, head tracking, cuts and local action.

Scores summarize automated checks. They cannot certify visual perfection. The three-second clips use 33 generated frames at 11 fps. Review the native clips in the matching run artifacts before judging the faces, contact or water.

The test stops after at most two searches and one verification batch. Rejected configurations and incomplete jobs earn no gain.
