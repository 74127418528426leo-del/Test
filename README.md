# Galilee 6 · Starfall

**No qualifying candidate**

[Live jobs and clips](https://github.com/74127418528426leo-del/Test/actions/runs/50821418865) · [Method](https://github.com/74127418528426leo-del/Test/tree/3742e38d4bd8bdc971428d17237f78786c5aa743/research_lab/galilee6) · [Raw results](state.json)

[Latest live measurements](https://github.com/74127418528426leo-del/Test/blob/galilee6-live/live.json)

![Score and elapsed time](./chart-1.svg)

## Motion forecast

**Compass · draft 1**  ·  0.239 px in the preview · **0.907 px predicted** · 0.65 px required.

The observed scaling factors give 0.735–0.987 px. This range comes from four examples and has no guaranteed coverage.

The prediction covers local movement only. It cannot establish hand contact, object shape or overall quality.

Reused 15 saved previews. One previously unrendered option gets a full test. A pass triggers a matched comparison on a fresh seed.

**Measured 0.744 px** · absolute prediction error 0.164 px.

[Original forecast](https://github.com/74127418528426leo-del/Test/actions/runs/50821418865) · See galilee6-plan-0 for the record made before rendering.

Updated 21 Dec 2026 at 14:59 UTC. The chart changes after each batch. Open live jobs for the running clock and any errors.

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
| v6-1-Compass | 0 | 72.36 | gain under 1 point |

## How to read this test

V-JEPA 2 favored correct order over shuffled frames on 3/3 references. A frozen image can be predictable. Separate tests check movement, repeated frames, blur, head tracking, cuts and local action.

Scores summarize automated checks. They cannot certify visual perfection. The three-second clips use 33 generated frames at 11 fps. Review the native clips in the matching run artifacts before judging the faces, contact or water.

The test stops after at most two searches and one verification batch. Rejected configurations and incomplete jobs earn no gain.
