# Galilee 6 · Starfall

**Compass diagnostic complete**

One full render checks whether the early preview underestimated movement. This diagnostic cannot change the confirmed score.

[Latest live measurements](https://github.com/74127418528426leo-del/Test/blob/galilee6-live/live.json)

[Live jobs and clips](https://github.com/74127418528426leo-del/Test/actions/runs/50776052832) · [Method](https://github.com/74127418528426leo-del/Test/tree/c84a563a669de6379a3ad5e84a194a756557710b/research_lab/galilee6) · [Raw results](state.json)

![Score and elapsed time](./chart-1.svg)

Updated 21 Dec 2026 at 10:29 UTC. The chart changes after each batch. Open live jobs for the running clock and any errors.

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
| v6-1-Compass | 0 | 74.88 | diagnostic only · pass |

## How to read this test

V-JEPA 2 favored correct order over shuffled frames on 3/3 references. A frozen image can be predictable. Separate tests check movement, repeated frames, blur, head tracking, cuts and local action.

Scores summarize automated checks. They cannot certify visual perfection. The three-second clips use 33 generated frames at 11 fps. Review the native clips in the matching run artifacts before judging the faces, contact or water.

The test stops after at most two searches and one verification batch. Rejected configurations and incomplete jobs earn no gain.
