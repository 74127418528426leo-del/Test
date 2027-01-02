# FoldScript Atelier

**Build a two-page, cover-driven paper sculpture from one design brief.** Start with the [next-card instructions](NEXT_CARD.md), [working examples](examples/), [brief format](BRIEFS.md), [failure and repair log](LESSONS.md) or [verification record](VERIFICATION.md).

![The Sky Regatta. A striped balloon rises above a navy city of split spires, with boats, iridescent butterflies and gold stars on both pages.](previews/regatta.jpg)

*The Sky Regatta* · 275 insert pieces · 24 split towers · 160 cross-panels · 38 moving bank connectors. The image is a Blender render of the card model. The actual folding behavior of paper, glue and tape still needs a bench test.

## Ask for one complete card

> Use [FoldScript Atelier](NEXT_CARD.md) on the pop-up-cards branch. Make a new, intricate, all-angle book for **[your subject]** in a single response. Match In Bloom's depth and richness on both pages. Give it a distinctive 3D silhouette, a coordinated reveal, a beautiful closed cover and a personal greeting. Run and check the full kit. Show me the result, including the film, viewer, build files and anything that still needs a physical trial.

The AI translates a creative request into a small JSON brief. The compiler builds the parts, art, motion, instructions, viewer, film and Blender scene. Its offline keyword shortcut covers eight subjects. Use your own ring sections or several volumes for a new sculpture. The tool uses one family of book mechanisms. It does not solve arbitrary linkage synthesis.

| In Bloom · 237 | The Pearl Palace · 267 |
| --- | --- |
| [![The reference tree and two flowering riverbanks](previews/river.jpg)](examples/river.json) | [![A seven-volume palace composition](previews/pearl.jpg)](examples/pearl.json) |
| [Winter's First Light · 267](examples/winter.json) | [The Porcelain Fountain · 251](examples/custom.json) |
| [![A stepped fir with evergreen foreground](previews/winter.jpg)](examples/winter.json) | [![A custom tiered fountain](previews/fountain.jpg)](examples/custom.json) |

## Run it

Work from `paper-popups/foldscript/atelier` on branch `pop-up-cards`. Use Python 3.12 and the pinned packages. The tested Linux setup provides EGL with Mesa, Blender 4.3.2 on PATH, FFmpeg with libx264, ffprobe and Chromium. The Python lock is for that environment. If Chromium is already installed, set `CHROMIUM` to its absolute path and skip its installation.

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m playwright install chromium
python atelier.py doctor --browser
python atelier.py build --brief examples/regatta.json --browser --out out/regatta
python atelier.py verify out/regatta
```

With dependencies installed, a single command builds the entire set. Choose a **fresh directory** for every different design. The doctor probes the Python packages and EGL, checks the program names and reports missing prerequisites. The browser test and Blender reopen happen during the build.

```bash
python atelier.py build --prompt 'Grand winter scene "First Snow" with pines in aurora' --browser --out out/snow
```

For an inexpensive first look use `plan` or `--mode kit`. The latter still needs EGL. Omit `--browser` only when the interactive smoke test is unavailable and record the omission.

```bash
python atelier.py plan --brief examples/pearl.json
python atelier.py build --brief examples/river.json --out out/river --mode kit
python compare.py out/river out/regatta
```

Repeat a command with `--reuse` to check and reopen a matching local build. The design, engine sources, mode, browser request and recorded Python environment must match. It rechecks file hashes and the ZIP digest. It does not rerender the film, rerun mechanics or verify unchanged external binaries. A changed input requires a fresh build. Do not edit generated files to repair a design.

### Try more than one design

Supply up to 32 briefs in artistic preference order. The default study runs cover generation, geometry, attachments, closure and the 721-pose check with no EGL, Blender or film. JSON lines and `shortlist.json` include dimensions, repair counts and failure guidance. This is a preliminary screen. Only use the build path for deliverables.

```bash
python shortlist.py examples/pearl.json examples/custom.json --out out/study
python shortlist.py idea-a.json idea-b.json --build --browser --out out/choice
```

The second command takes your own files. It runs the ordinary full pipeline until one option passes. Each option receives a clean folder. Identical normalized briefs are skipped. A failed packaging, browser or rendering stage halts the queue so the same environment error does not consume every candidate. The first passing option still needs human or AI review for appearance.

## What comes out

| File | Use |
| --- | --- |
| `Card.html`, `Card.png`, `Views.jpg` | Open locally in a WebGL 2 browser. Orbit, play, scrub, zoom and tap a part to find its sheet. Review 12 inspection views. |
| `Card.mp4`, `Card.blend`, `Studio.png` | Full mode adds a 745-frame opening, orbit and closing film, editable animated Blender scene with packed artwork, and studio render. The two animations have different timing and use the same angle-driven geometry. |
| `Trial.pdf`, `Guide.pdf`, `Patterns.pdf`, `cutter/` | Two pilot builds, 16-page guide including skins, double-sided paper nets and millimetre cut/score paths. Review the three proof sheets before printing. |
| `design.json`, `garden.json`, `assembly.json`, `print.json` | Normalized brief, master geometry, attachment graph and part-to-pattern index. The historical filename garden.json is shared across subjects. |
| `check.json`, `audit.json`, `repairs.json`, `review.json` | Sweeps, second geometric calculation, logged repairs, page inventory and film samples. |
| `Kit.zip`, `Kit.sha256` | Deliver the archive and keep the digest. The archive includes source, art, fonts, instructions, evidence, `manifest.json` and a blank `trials.csv`. Verify an unpacked kit with the trusted checkout. Keep actual measurements separately. |

A failed build stage leaves a log and `failure.json`. Inspect the first failure, change the source and rebuild in a clean location. Bad briefs and missing dependencies can fail before creating the output folder.

## What the checks establish

The geometry uses two 193 × 204 mm boards, crossing ribs, linked strips on both pages and paired roof halves. The cover angle drives the entire pose. Two implementations check geometry at 721 positions from 0° through 180°. Tests cover edge lengths, page containment, mounting areas, fold directions, graph reachability, the roof construction, part addresses and net connectivity at 20 inward offsets. The closed layer count is sampled on a 0.5 mm grid. Some details can vanish under erosion even if a net stays connected.

**Evidence level · simulated prototype.** Finite-thickness contact between moving parts, continuous collision, adhesive buildup, crease torque, load, wear and independent reproduction remain open. Even a good layer estimate can understate the needed gap. Enter measured stock and a known gap when available. Start with the two US Letter pilots at 100% and stop at the first catch. Follow [the test protocol](LESSONS.md#paper-trial) before scaling up.

## Recheck a finished kit

```bash
python recheck.py out/regatta --browser --cycles 2
```

Use a trusted checkout matching the engine revision. Each pass verifies the manifest, checks every member against the ZIP and receipt when present, and starts a fresh build of the geometry, artwork, viewer and paper files in a temporary directory. It compares all SVGs and the part index, all PDF text, and the printed patterns, pilots and four skins at 72 dpi. It reruns the independent motion audit and decodes the full film when present. Use `--browser` to exercise the rebuilt HTML. The check needs the same Python dependencies and EGL. Include FFmpeg and ffprobe for a full kit.

It stops on the first error. Preserve that result, correct the underlying cause, rebuild in a new folder, and start the two passes again. Do not retry unchanged deterministic errors until a lucky pass. A successful recheck confirms the named conditions. It does not rerender the full film, compare every illustration pixel, validate an arbitrary third-party archive or reopen Blender. The full build already includes a Blender reopen and a nine-frame comparison. Keep the evidence from both.

## Maintain the reference

```bash
python -m unittest discover -s tests -v
python tests/subjects.py
python tests/replay.py
```

The subject sweep checks all eight default geometries. The integration test rebuilds In Bloom in a temporary directory, verifies its geometry fingerprint, vertex stream, six artwork files and the pixels of 22 pattern pages at 72 dpi. It reopens the archive, injects nine file changes individually and tries an infeasible book gap. Examine a changed rendering before updating any trusted values. File digests detect drift relative to a trusted record. For independent review, rebuild from a known commit and compare results.

This is a separate Python workshop alongside [FoldScript Studio](../README.md). Existing .fold programs, historical audits and the collection remain separate. Mechanical research still follows [the project instructions](../../AGENTS.md). Fonts are distributed with their licenses in [engine/fonts](engine/fonts/).
