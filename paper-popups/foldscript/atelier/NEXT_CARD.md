# Make the next book

## Paste this into a new chat

> Use FoldScript Atelier at https://github.com/74127418528426leo-del/Test/tree/pop-up-cards/paper-popups/foldscript/atelier and follow NEXT_CARD.md. Make **[subject, occasion and optional words]** as one exquisite, working-design pop-up prototype. Match or surpass the 237-piece In Bloom in depth, craft and visual richness. Design a new silhouette and reveal across both pages. Show me its front, side, back, opening and closure. Build, inspect, fix and deliver the full viewer, film, editable scene and printable kit in this response. Report what changed, what passed and what still needs paper testing. Use your judgment on artistic choices.

## When you are the builder

Work in a fresh private folder. Read [the project handoff](../../AGENTS.md) for release policy and [lessons](LESSONS.md) before construction. Keep issued cards, audited fixtures and other people's changes intact. Only publish a user's card or measurements when asked. Record the branch and commit used.

1. **Get the complete workshop.** Use a local checkout, a supplied workshop ZIP, or the GitHub folder. Use the branch `pop-up-cards`, including the fonts, licenses, JPEGs and viewer templates. Install [dependencies](README.md#run-it) once. If fetching through a connector, resolve the branch once, get that exact tree and verify the downloaded files against their Git blob IDs. Do not mix branches. Prefer the small workshop folder to downloading every film in the repository.
2. **Compose before building.** Translate the user's words into a [data-only brief](BRIEFS.md). Choose a recognizable outline and a reason the scene opens. Choose a tall focal form, two unequal secondary heights, a foreground story, repeated edge motifs and a shared highlight color. Give the eye a quiet space and leave both greeting lines readable. Sketch how the side and rear will read. If the main subject cannot be recognized without its title, redesign it.
3. **Choose the right construction.** Use [river](examples/river.json) for the exact reference. For new geometry, start with [several volumes](examples/pearl.json), [a profile](examples/custom.json) or [a dense skyline](examples/regatta.json). Change the contour, proportions, bank treatment, skyline and color story to suit the subject. A new title or palette alone counts as a variant. Keep the depth apparent from the spine and fore edge. Use real cut surfaces for important forms. Mark printed detail honestly. Avoid counting printed windows, speckles and flowers as separate moving pieces.
4. **Try the full build.** Save the brief as `concept.json` outside the engine. Inspect the resolved plan, including default words, before committing to film time. Pick a new output path. Keep `min_parts` at 237 or above for an In Bloom scale request unless the user prefers a simpler build. A count alone says little about the art. Enter measured caliper and gap only if known. Treat any assumed material values as estimates.
5. **Repair and rerun internally.** Read the failing stage and part IDs. Use the [failure table](LESSONS.md), change one cause in the brief or engine, and rebuild in a fresh folder. Preserve the failed folder for comparison. Never relax an assertion, invent a measurement or copy a prior render to meet a deadline. For risky new silhouettes, iterate first with `--mode kit`. Finish with a full build using the same resolved brief and check its model key. Verify unzipped delivery files again. Require two consecutive clean rechecks before reporting that the loop passed. If one fails, preserve the cause, repair it and restart both passes. A setup or physical limitation is a result to report.
6. **Judge the art.** Inspect the actual studio image, all of Views.jpg, desktop and phone captures in the work area, every proof montage and film frames during opening, side orbit, detail and closure. Enlarge uncertain pages. Check for exposed parts, blank reverse faces, side collapse, overly dense centers, empty corners, hidden greetings, gaps, unprinted detail, wrong labels, cropped text and color contrast. Improve the design and repeat until the intended object reads. Keep negative results.
7. **Return the result in one reply.** Lead with the hero render or film, then the interactive HTML and full ZIP. Include the pilots and printable files separately if useful. State the model ID, moving insert count, sampled margin, layer estimate, first unresolved risk and physical evidence level. Identify explicit deviations from the request. Never call a digital result physically validated.

```bash
# From the atelier folder after setup
python atelier.py doctor --browser
python atelier.py plan --brief concept.json
python atelier.py build --brief concept.json --browser --out out/first
python atelier.py verify out/first
python recheck.py out/first --browser --cycles 2
```

For a difficult design, prepare two or three **faithful interpretations of the same request**. Keep the intended subject, measured constraints and quality requirements in every option. Instead of the single build command, run `python shortlist.py idea-a.json idea-b.json --build --browser --out out/choice`. Inspect the selected option in `shortlist.json` and its actual proofs. A cheaper geometry-only study is available without `--build --browser`. Never substitute a passing example for the user's requested card.

### If the user asks for something beyond this family

The compiler sections the main sculpture in two directions and retains a bilateral skyline and bank system. It supports openwork, including thin paper silhouettes on the banks. It cannot guarantee solid closed shells, asymmetrical animals, moving limbs or independent reversals. A different hinge topology needs a research pass. Say what can be delivered and name the approximation. Preserve the requested subject. Do not silently select the nearest preset.

For a new skin or foreground, extend `engine/sculpt.py` or `engine/banks.py` and the validated fields together. For a larger book, jointly redesign the stations, part addressing, clearances, UV packing, page layout, assembly order, camera bounds, offline tests and pilots. For a different mechanism, start with a small falsifiable paper module and the [research rules](../../AGENTS.md). Add its paper nets and physical attachment graph, the forward pose and an independent calculation, then introduce it to the viewer, Blender, motion and guide. Re-run the original reference and all new failure cases. Keep research separate until the evidence supports a release.

### Three prompts for art direction

- **Winter's First Light** · A pine rises above ice-blue towers. Let the brightest points migrate from the closed cover to the tree and out to the corners as the pages open. Keep the rear crown distinct from the spires.
- **The Pearl Palace** · A white dome framed by four slender minarets emerges over sapphire water. Use a descending roofline and low boats to keep the center readable at eye level.
- **The Sky Regatta** · A vermilion balloon rises over a procession of gold sails. Carry the stars in its fabric out into the wings and corner rosettes. Preserve the bright band of sky around the balloon.

A prompt can initiate this workflow in one turn. The AI still needs the files, tools and time to execute, inspect and correct it. A paper build remains a separate experiment.
