# Bench protocol · From a geometric claim to a measurement

These are experimental side-view gauges. No complete joint hardware or validated card assembly is supplied. For Channel Bridge the main uncertainty is whether the elevated hinge, shared pin and thin guides can coexist, move and fold without assistance.

## First trial for Channel Bridge

1. Export **Design JSON**, **Report**, **Motion CSV**, the selected **Sheet** and the **Blank trial form** for [Channel Bridge](https://74127418528426leo-del.github.io/Test/popup-gallery/foldscript-v4/?study=channel-bridge#bench). Record the source hash and record number. Use a blank log so the predicted readings do not become observations.
2. Print landscape at actual size with all fitting disabled. Measure the 25.4 mm line and record its measured length. Correct scaling before building if it differs by more than your intended tolerance. Record stock thickness, grain direction, layer count, fastening method, guide material and measured clearances.
3. Read the sheet as two different views. The 102 × 55 mm rectangles are plan views of the leaves. The strips below are side-view centre-distance gauges, all 8 mm wide for handling. The actual simulated bands have the x positions and widths printed below the gauges. Do not substitute an 8 mm strip for a 28 mm petal in a clearance test.
4. Start with a separate side-view jig. Mark a stationary base and an opening axis 4 mm above it. Mark the fixed centres H and K at 3 and 1 mm from the hinge line, 0.7 mm above the base. Place the B pivot 19 mm along the rotating leaf. The carriage S follows a horizontal path 0.7 mm above the base with stops at 5 and 46 mm. Align the B–S gauge between those pivots. Check reachable travel before adding the next loop.
5. Test the H–P–S loop with centre distances 22.5 and 19.5 mm. Test K–Q–S with 21.5 and 22.5 mm. Use the upper assembly branch. Compare a second first loop using equal 21 mm arms as a control. Keep separate observations for the altered hardware. A side-view test does not establish three-dimensional clearance.
6. For a spatial fixture, measure x from the left edge along the hinge. The slot runs from x = 47 to 55 mm and extends 22 mm from the spine. The B pin must span that opening. The 5 mm driver is centred at x = 51. Centre the petal bands at x = 22 and 80 mm and the 3.5 mm ties at x = 40 and 62 mm. A continuous raised spine can block the link. Leave the driver lane accessible and document how the hinge and guide are supported. The laboratory does not supply a proven bracket, bearing or carriage. If a change is necessary, describe the deviation and register a separate design where appropriate.
7. Move the cover slowly. Stop at resistance, a buckling link, a pin catching or a branch switch. Do not force the rig or manually move the output to complete the sequence. Record the last reachable sample, first obstruction and any intervention. Film an uninterrupted side view with a ruler and opening-angle reference. Obtain a separate view of the sensitive joint.
8. For a complete trial, measure three or more cycles from 0° to 180° and back in 15° steps including endpoints in each direction. Record both petal angles and the carriage coordinate in the output order of the source. Take additional manual notes near the reversal. The 15° grid alone cannot establish a hundredth-of-a-degree reversal. Record measurement resolution and compare dead travel on opening and closing.
9. Compare the motion with the equal-arm control using the same stock, scale, mounting and measurement procedure. Keep unedited primary evidence. Report uncertainties, failed starts and all attempted builds.

## Trial record

Create a blank form in the studio or run this from the lab directory.

```sh
node lab.js sheet experiments/channel-bridge.json > /tmp/bench-form.json
```

- Use a new lowercase hyphenated ID and title. Keep `format` as `trial/1` and preserve the exact `sourceSHA256`. Supply the builder's approved public attribution, real date in YYYY-MM-DD, stock, thickness in mm, measured scaleBar in mm, adhesive, pin, guide and notes. Do not put personal details or private footage in a public repository.
- Give at least two distinct, permission-cleared HTTPS references under `evidence`, including a photo and an uninterrupted video. The checker never opens these URLs. A person must verify provenance, measurements and reuse rights before relying on them.
- Each row records cycle, direction, book angle and observed values in source order. Use `completed` for three to six complete bidirectional cycles or `stopped` for a partial test. Delete unattempted rows for a stopped run. At least one actual measurement of each channel is required to compute deviations. With less evidence, preserve the failure separately until measured. Never fill gaps with predictions.
- Run `node lab.js check /tmp/bench-form.json`. The comparison reports absolute errors per channel. A submission with incomplete cycles, copied model numbers or duplicate cycles cannot count as a completed run. A passing record is still marked **provenance unverified**.
- Follow [the append protocol](LUNA.md) only with permission to share the specific physical evidence. Independent review of the raw media, build dimensions, tolerances and repeatability is a separate step.
