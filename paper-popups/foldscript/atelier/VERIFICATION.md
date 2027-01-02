# Workshop verification · 2 January 2027

**Simulation and file checks only. Zero physical prototypes.** This is a record of a local run based on branch `pop-up-cards`, parent `21e4d809eb32a369716fce278c2a26013be31a63`. It is separate from release approval or independent builder review.

## Reproduce the checks

From this folder, follow the [setup instructions](README.md#run-it) and use a clean output directory. The recorded run used Linux, Python 3.12.16, the pinned packages, Mesa EGL, Blender 4.3.2, FFmpeg 7.1.6 and Chromium.

```bash
set -eu
for run in 1 2
do
  python -m unittest discover -s tests -v
  python tests/subjects.py
  python tests/replay.py
done
python atelier.py build --brief examples/regatta.json --browser --out out/regatta
python recheck.py out/regatta --browser --cycles 2
python atelier.py build --brief examples/river.json --mode kit --out out/river
python compare.py out/river out/regatta
```

The two rounds were run in separate work areas. The [clean rebuild log](recheck.json) records the demonstration card. Workstation paths are omitted. Timing depends on hardware and concurrent load.

| Check | Recorded result |
| --- | --- |
| Workshop unit tests | 19 passed each round, including bad data, broken joints, duplicate IDs, duplicate failed options, archive changes and existing-folder protection |
| Earlier V5 tests | 14 passed each round with `node --test tests/*.js` from `../../foldscript-v5` |
| Earlier workshop replay | Two earlier models and 56 PDF pages matched in the baseline run of `python tools/rehearse.py` from `paper-popups` |
| Default subjects | Eight passed the geometry screen in each round. In Bloom had 237 parts. The other seven had 267 each. |
| In Bloom | Both rounds reproduced the geometry fingerprint, vertex bytes, six artwork files and 22 pattern pages rasterized at 72 dpi. All nine deliberate file changes and the 1 mm binding gap were rejected. |
| Shortlist exercise | Invalid subject rejected, 1 mm gap rejected, duplicate skipped, Pearl Palace kit built, one remaining option unused. This queue tested failure handling with deliberately different fixtures. Use artist-approved alternatives of the same subject for real requests. |
| Regatta vs. In Bloom | 38 additional insert parts, 142 shared IDs with changed local contours, 76 additional named adjacency pairs. The two cards use the same mechanical family. |
| Regatta geometry | 275 pieces, 721 opening samples, 498 inter-panel glue lands, 38 feet and 5,500 net connectivity tests. Closed outer margin 8.993 mm in the ideal pose. 55 sampled layers imply 4.4 mm of paper at 0.08 mm before extras. |
| Regatta full build | The viewer ran in Chromium at desktop and phone widths. Blender reopened with six packed images. Frames 1, 120 and 241 passed the position checks. The film decoded all 745 frames. The highest of nine mean channel errors was 2.2227 against a limit of 5. |
| Delivery | 12 cutter SVGs, 24 pattern pages, 16 guide pages including four skins, two pilot pages. The verifier checks the external ZIP against every tracked member when present. |

The failure at film frame 528 and an obstructed underside view were fixed before the final checks. See [what changed](LESSONS.md#workshop-debugging). Preserve failures when repeating the process. Fix the cause and restart the affected rounds. Never rewrite reference hashes just to get a pass.

A locally cached verification checks existing bytes and cannot be counted as new design generation. No universal speed factor has been measured. Material response, real folding force, durability, continuous collision and assembly by hand still require further work.
