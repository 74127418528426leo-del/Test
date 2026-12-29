# FoldScript V6 · Attachment research

**Hold for physical testing.** This is an experimental add-on for the Vault engine. It cannot authorize a card, claim an invention, or count a digital replay as a build. It leaves released designs, the compiler and the original comparison engine untouched. Read [the V5 bench protocol](../foldscript-v5/BENCH.md) and [the Vault reference](../foldscript-vault/README.md) first. The [agent instructions](LUNA.md) specify the handoff.

## A retained alignment mechanism

An assembly jig can put a hinge in the right place and still leave it free to move as glue dries. The proposed part separates the surface that receives the glue from the surface that sets the hinge position.

* Make the original flat hinge pad and a pair of folded in-plane blades as one continuous part. Attach the hinge tab to the top of the pad. Keep the underside free to translate. Bond only a small central island on the spring end to the cover.
* Use the actual dry assembly as the reference. Transfer two permanent bearing faces from each seated pad while the temporary reference is still in place. The two shoulders share the reaction in the model. Bond a low keeper over the spring on separate rails. Leave the pad, neck and return bends clear.
* Preload the island toward the bearing. The front and back bearings can face opposite ways. The selector examines all four directional combinations under signed hinge reactions. Cure fully before removing every external restraint. The installed stops and spring remain on the card.
* Distinguish island error, drift of the permanent stop, and error of the original jig. A spring can return to a misplaced stop. It cannot infer where that stop should have been. No hand-cut precision is assumed or promised.

In local coordinates positive displacement leads away from the stop. The free position is signed island error less preload. The force law is `k (x − free) = F + K max(stop − x, 0)`. An outward load must leave positive return reserve even at contact. The nominal planar stiffness is `E t (w/L)^3` times a retention factor, for two serial guided blades per side and two sides in parallel. Strain, bearing pressure, island shear, slot clearance, and release travel are separate tests. All material values in [shoe.json](shoe.json) are hypotheses. They are deliberately exposed. That file seeds the search. The selected dimensions are in the resulting master.

## Reproduce locally

Use Linux, Python 3.11+, a C++17 compiler, NumPy 2.3.5, SciPy 1.17.0 and mpmath 1.3.0. Keep the sibling Vault directory at the tree pinned by the workflow. Run from this directory. Select the original data archive or a directory containing its candidate-kit, experiments and reference folders. No supplied program is executed.

```sh
python3 -m unittest discover -s tests -v
python3 lab.py benchmark
python3 lab.py audit /private/study.zip /private/run-01 --workers 8
python3 lab.py verify /private/run-01 --receipt "$RECEIPT"
python3 lab.py index /private/run-01 /private/runs.sqlite --receipt "$RECEIPT"
python3 lab.py find /private/runs.sqlite --cohort locked --outcome loss --limit 3
python3 lab.py repair /private/run-01/master.json
python3 lab.py assemble
python3 lab.py template /private/run-01/master.json > /private/blank.json
python3 lab.py measure /private/run-01/master.json /private/observed.json
```

Keep the receipt SHA-256 from the audit response in an independent location. Set RECEIPT to that digest. Verification checks the inventory, paired IDs, counts, contact response, strip vertices, both motion directions, structural totals and the source version. A new run includes new timings. Compare deterministic records separately. The receipt detects accidental edits if anchored externally. Anyone with write access can replace an unanchored receipt or a database. A local database affords search, no independent attestation. Use a fresh directory per run. Add `--quick` consistently for a development subset. An incomplete audit has no receipt.

## Scope of the checks

| Operation | What the result means |
| --- | --- |
| `examples`, `inspect file`, `solve file` | Planar constraint graph with pins, distances, welds, slots, sliders, drives, relative angles and stop inequalities. Each example is a separate input object. Poses use mm and unwrapped radians. Stops are checked after the equality solve. Rank is local. Large systems retain sparse structure and return unresolved when dense rank is skipped. |
| `compare a b` | Connectivity filter that ignores body names. Equal colors can alias. This gives no novelty credit. |
| `sweep --start 24.375 --shift 0.0095` | Outward interval subdivision of two root reinforcements against both cover planes under nominal lengths and independent bounded offsets. Gaps apply only to those bodies. The separate affine rectangle test accepts linear center and angle motion only. Exhausted budgets return unresolved. |
| `audit` | Recompute the original control for each distinct plan. Search ten equal-area laminate layouts and 360 return settings each. Test blade widths at nominal and both error endpoints. Keep every candidate, including the rejects. Output the two root X offsets with the source. Render or manufacture from the V6 master, never from the legacy design alone. |
| `repair` | Repeat the discrete support search with fixed loads, material limits and the current strip layout. An empty feasible set is a valid answer. No silent threshold changes. |
| `assemble` | Enumerate dependency-compatible assembly orders and minimize tool changes. The dependency list includes access before the keeper is attached. Physical tool paths remain untested. |
| `measure` | Compare two separately built pairs, including explicit removal, measurement uncertainty, 25 cycles per foot and paired loading/unloading observations. Estimate a lower stiffness and adverse drag from the first pair. Reserve the second for checking the fit. Re-screen the hypothesis and flag issues. There is no release path. |

### Motion, structure and limitations

The worker reads manufactured dimensions once and derives fitted stations once. During opening and closing only the two pad offsets respond to load. The nominal reaction calculation iterates with the displaced poses and rejects unresolved feedback. Perturbed cases reuse this converged nominal force history. Every surviving case must finish the forward and reverse paths. An independent complex-coordinate model checks the nominal joint positions. The graph checks local rank at selected poses. Stock screening uses the inherited solids and exemptions plus new keeper, rail, stop and spring envelopes. The moving interface uses a separate one-axis test. The remainder of the card uses sampled checks. No complete swept-volume certificate is produced.

A rigid adhesive control receives the two errors directly at its hinge feet. The proposed configuration applies those errors at its two bonding islands. Compare independent stop drift, transfer of the same errors to the stops, the original reinforcement with new shoes, adverse drag, creep and reversed bearing controls before interpreting a gain. Pooled counts include deliberate repeats. The percentage surviving these scenarios has no interpretation as factory yield.

The 405 compression scenarios retain the historical planar beam assumptions. Check the entire distribution, including increases in any link. Restricting the plate to the unpunched land can weaken an arm even at fixed mass. The structural model omits twisting from lateral eccentricity, keeper lift and local adhesive peel. Unequal stop contact, out-of-plane bending, layer slip, fatigue, humidity response, grain, wear, finite crease radii and clamp-induced damage need measurements. Exact closure under a jig cannot establish retained alignment.

### Bench data contract

Record signed offsets away from the spine in mm. Report return error relative to the original fitted pad target and stop shift relative to the dry reference. Use absolute position uncertainty including the instrument and print scale. Start at cycle 0 immediately after removal and record each cycle through 25. For the off-seat measurements, pull in the local outward direction. Measure both loading and unloading at 0.025, 0.050, 0.075 and 0.100 mm. Enter force in N. Use the same assembly ID on both feet of a pair and different builder and assembly IDs across pairs. Do not enter estimates in missing cells. Insufficient resolution is a reason to withhold judgment. The template records reported observations only. Preserve original photos, continuous footage and instrument readings separately and privately.
