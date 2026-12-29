# Luna · Fast research pass

Copy the following prompt into the research chat.

> Continue my FoldScript project in 74127418528426leo-del/Test, branch pop-up-cards. Read paper-popups/AGENTS.md, the V5 research and bench rules, and paper-popups/foldscript-fast/README.md. Confirm the live branch SHA. Leave all issued engines, settings, approvals, print files, workflows and public pages intact. Work in scratch.
>
> First reproduce the required V5 checks. In paper-popups/foldscript-fast run `node --test tests/*.test.cjs` and `node sprint.cjs`. Keep the scratch folder named in the output. Reuse that evidence within the same run for unchanged inputs. If the full checkout is unavailable, use the single fast.cjs file for binding research and identify missing checks explicitly.
>
> Investigate the first closed collision in stress.json. With link index 0 baseY reduced by 0.05 mm and link lengths held fixed, check the rear cover against the end of B. Reproduce all 20 dimensional errors and record both the 10 stop failures and the 18 cases with solid collisions. Keep the continuous wall, 3.8 mm rail and tight slot as negative controls. Run `node calibrate.cjs`. The ideal paired correction failed 20 of 32 sweeps with ±0.01 mm residual link error. Design a physical repair with a measured tolerance budget. Do not move the stop or enlarge the book unless you disclose the tradeoff and retest the complete mechanism. Retain both covers, every link, bearing, attachment and actual working clearance. Inspect the 0.50 mm side gap and the break in the spine from edge views.
>
> For the Orchard, use an editable copy of grid.json to coordinate several moving layers. State the desired visible motion first. Test which driver creates it by disconnecting or locking that driver in a separate control. Use the independent lane search only where its geometric assumptions apply. Recheck the best result on the whole card, at the eight material corners and with the official V5 rules. Every changed station needs new printed attachment marks. The original kit cannot serve a modified card.
>
> Report only the strongest candidate, the closest comparison, the first physical risk, failures retained, actual timings, the measured effect and the next bench test. Record coarse draws, dense replays, connected designs, new primitives, physical builds and certified inventions separately. A parameter sweep adds zero inventions. Do not publish or edit protected code to obtain a pass.

## Minimal scratch controls

| Task | Command |
| --- | --- |
| One combined pass | `node sprint.cjs` |
| Compact run | `node sprint.cjs small.json` with `{"draws":500,"keep":1}` |
| Source parameters | `node fast.cjs template` |
| One pose | `node fast.cjs pose 0.1` |
| Existing binding | `node fast.cjs check` |
| Check the stop correction, paired pivot fit and residual error | `node calibrate.cjs` |
| Binding perturbations | `node fast.cjs stress` |
| Editable binding | `node fast.cjs check variant.json` |
| Full binding cycle | `node fast.cjs replay variant.json` |
| Coarse search plus dense finalists | `node fast.cjs search 10000 3 variant.json` |
| Coordinated V5 attachment search | `node grid.cjs grid.json` |

A binding input is a plain JSON object containing only settings from the template. For instance, `{"fullSpine":true}` restores the missing wall as a failing control. Link rows hold base Y, base Z, rear Y and rear depth. The nominal link length comes from the 4 mm closed gap plus the length offset. Stress mode holds the resulting manufactured length fixed during a hole perturbation. Inspect all error fields. Successful execution means the computation finished. It grants no approval.

For an inexpensive checkout, the combined session needs the four CJS modules and grid.json from this folder, plus orchard.json, src/model.js and src/gate.js at the original sibling foldscript-v5 path. No film, fonts, historical images or media renders are needed inside the numerical search loop. Full publication checks still apply to releases.
