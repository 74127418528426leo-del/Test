# Galilee 6 · Starfall

**No qualifying candidate**

[Live jobs and clips](https://github.com/74127418528426leo-del/Test/actions/runs/50736042421) · [Method](https://github.com/74127418528426leo-del/Test/tree/80dbf69c926e9e6882836ed5dc71b0c8095bd4a5/research_lab/galilee6) · [Raw results](state.json)

![Score and elapsed time](./chart-2.svg)

Updated 21 Dec 2026 at 07:36 UTC. The chart changes after each batch. Open live jobs for the running clock and any errors.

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
| v6-1-Compass | 3 | — | all previews rejected |
| v6-1-Boat | 3 | 63.77 | lost head regions |
| v6-1-Embrace | 3 | 63.32 | weaker local movement |
| v6-2-Compass | 2 | — | all previews rejected |
| v6-2-Boat | 2 | — | all previews rejected |
| v6-2-Embrace | 2 | 64.30 | motion regression |

## How to read this test

V-JEPA 2 favored correct order over shuffled frames on 3/3 references. A frozen image can be predictable. Separate tests check movement, repeated frames, blur, head tracking, cuts and local action.

Scores summarize automated checks. They cannot certify visual perfection. The three-second clips use 33 generated frames at 11 fps. Review the native clips in the matching run artifacts before judging the faces, contact or water.

The test stops after at most two searches and one verification batch. Rejected configurations and incomplete jobs earn no gain.
