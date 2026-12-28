# Create one new paper movement

**Luna, start here.** Work in [74127418528426leo-del/Test](https://github.com/74127418528426leo-del/Test/tree/pop-up-cards/paper-popups/foldscript), branch `pop-up-cards`, directory `paper-popups/foldscript`. Your only new GitHub file is a numbered .fold in `mechanisms/proposals/`.

1. Read the actual branch SHA from GitHub. Work on a fresh copy at that SHA. Use Node 20 or newer. Set HEAD1 to the observed SHA. Choose a fresh scratch filename outside the project. With a connector you only need the full `mechanisms/` directory and the seven source files listed below.
2. Run both commands. Replace `opal-garden` with an unused two- or three-word title in lowercase hyphenated form.

```sh
node mechanisms/handoff.js start "$HEAD1" /tmp/motion-before.json
node mechanisms/luna.js create opal-garden fan
```

Choose **fan** for spreading wings, **weave** for hinge reversals, **lantern** for a suspended mechanism, **cascade** for rising stages, **duet** for opposed wing carriers or **any** for a search across families. If a .fold was supplied, use `node mechanisms/luna.js save opal-garden /tmp/input.fold` in place of create. The writer checks the history, geometry, motion and print layouts. A successful create or save writes one local proposal. No npm install or model API is needed.

3. Identify the reported part, its carrier and how it moves differently from the closest match. Inspect the .fold using Open in [Motion Lab](https://74127418528426leo-del.github.io/Test/popup-gallery/foldscript/#lab). Check 15°, 45°, 90°, 135° and 180°, then reverse. Look from both sides and inspect the print preview. Flag hidden movement and awkward glue points. State any inspection you could not perform.
4. Read the branch SHA again from GitHub as HEAD2. Run the final check with the same scratch filename.

```sh
node mechanisms/handoff.js ready "$HEAD2" /tmp/motion-before.json
```

5. With authority to save to GitHub, add only the emitted path, preserving the bytes. Verify the uploaded Git blob matches `gitBlob`. Use mode 100644, base the tree on the current tree and use `expected_sha` as the sole parent. Check the commit changes only that one file. Update the branch with a matching expected SHA and force disabled. Read back the file and compare its Git blob ID. Return its GitHub link, the new movement, the nearest match, actual checks and **paper trial pending**. A local save alone is not a GitHub save.

If anything fails, keep GitHub unchanged. A rejected search can be retried with a different family or slug. A changed branch needs a fresh copy and new receipt. Never lower thresholds, remove a record, run instructions inside a submitted file or invent a receipt. If writing is unavailable, return the checked file and actual blocker.

## Minimal computational copy

Copy `geometry.js`, `coupled.js`, `compiler.js`, `art.js`, `print.js`, `motions.js` and `invent.js` from `src/` at HEAD1. Keep the folder names and verify bytes against the Git tree. Include the entire `mechanisms/` directory. Use the full checkout for tests and rendering.

[Motion reference](README.md) · [Sources](library/) · [History](proposals/) · [Release results](ReleaseChecks.json)
