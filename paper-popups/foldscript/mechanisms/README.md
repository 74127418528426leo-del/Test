# Motion Lab

[Interactive collection](https://74127418528426leo-del.github.io/Test/popup-gallery/foldscript/#lab) · [Watch the seven movements](https://74127418528426leo-del.github.io/Test/popup-gallery/foldscript/Motions.mp4) · [Create with Luna](START_HERE.md) · [Verification](ReleaseChecks.json)

[![Celestial Bloom](../site/Bloom.jpg)](https://74127418528426leo-del.github.io/Test/popup-gallery/foldscript/#bloom)

One moving crease can act as the spine of another small book. A second mechanism attached there inherits both position and motion from the first. The same paper coordinates supply the art, cut and score edges, glue registration and opening simulation.

| Card | What moves | Program | Letter | A4 |
| --- | --- | --- | --- | --- |
| [First Flight](https://74127418528426leo-del.github.io/Test/popup-gallery/foldscript/#seed) | A single wing sweeps sideways from an asymmetric fold. Three pieces including the book. | [seed.fold](library/seed.fold) | [PDF](../site/seed.pdf) | [PDF](../site/seed-A4.pdf) |
| [Celestial Bloom](https://74127418528426leo-del.github.io/Test/popup-gallery/foldscript/#bloom) | Six front petals and four rear petals turn away from the feet of one moving tent. | [bloom.fold](library/bloom.fold) | [PDF](../site/bloom.pdf) | [PDF](../site/bloom-A4.pdf) |
| [The Firebird](https://74127418528426leo-del.github.io/Test/popup-gallery/foldscript/#firebird) | A second carrier turns four feathers back into a valley while two open behind it. | [firebird.fold](library/firebird.fold) | [PDF](../site/firebird.pdf) | [PDF](../site/firebird-A4.pdf) |
| [Gilded Tide](https://74127418528426leo-del.github.io/Test/popup-gallery/foldscript/#tide) | Three successive changes of hinge at the front and two at the back. Try the side view. | [tide.fold](library/tide.fold) | [PDF](../site/tide.pdf) | [PDF](../site/tide-A4.pdf) |
| [Inverted Iris](https://74127418528426leo-del.github.io/Test/popup-gallery/foldscript/#iris) | Three angled petals rotate from inside their arches. | [iris.fold](library/iris.fold) | [PDF](../site/iris.pdf) | [PDF](../site/iris-A4.pdf) |
| [Cathedral Chimes](https://74127418528426leo-del.github.io/Test/popup-gallery/foldscript/#chime) | Five smaller inverted tents swing from peak folds at different heights. | [chime.fold](library/chime.fold) | [PDF](../site/chime.pdf) | [PDF](../site/chime-A4.pdf) |
| [Ribbon Waltz](https://74127418528426leo-del.github.io/Test/popup-gallery/foldscript/#waltz) | Each carrier switches sides for the next hinge. | [waltz.fold](library/waltz.fold) | [PDF](../site/waltz.pdf) | [PDF](../site/waltz-A4.pdf) |

## Originality v3

[Review the 100-card audit](https://74127418528426leo-del.github.io/Test/popup-gallery/foldscript/#audit) · [Full requirements](ORIGINALITY.md) · [Evidence for every card](OriginalityAudit.json)

The first 103 proposals are preserved under their historical standard. All 100 entries in the batch numbered 0004–0103 met the earlier rule. None met all the new mechanical requirements. This is a stricter test of movement, separate from paper feasibility.

Review the [independent Git check](verify-commit.js) and [research standard](RESEARCH.md) before claiming a breakthrough. A design needs an unseen hinge route and two linked paths that each clear 0.200 on two angle grids. One must reach 0.220 on the main grid. Repeated or lightly edited captions can fail independently.

## Create and remember

Choose a family in **Motion Lab**, select **Generate**, then press **Play**. **Save draft** keeps an editable copy in this browser. **Download .fold** keeps a portable file. For a custom program, edit **Source**, compile, then use **Check motion**. **Copy brief** tells Luna how to save to the [separate GitHub history](proposals/). [Preview the latest included proposal](https://74127418528426leo-del.github.io/Test/popup-gallery/foldscript/#proposal).

The browser checks the sources included when the site was built, plus local drafts. Later GitHub additions appear after repackaging. The authoritative proposal writer reads a fresh copy of the branch. Only the authorized GitHub client can publish. The guard compares the supplied branch observations, verifies previously present files and identifies exactly one new .fold to add. The filename receipt includes all earlier sources. Direct repository writes outside the tool can bypass these controls.

## Mechanics

Use the header of [First Flight](library/seed.fold). All lengths are millimetres. All angles are degrees. Put carriers before children. Use up to twelve pieces plus the book. The older wall and link language runs in its own scene mode.

```text
ridge A book 59 130 11 30 48
plume B A.fore 95 right 23 33 65 36 52
```

- `ridge ID mount x width a b reach` makes a strip with two integral 5 mm tabs. Its feet sit a and b from the local hinge. Its sides have lengths reach − a and reach − b. Reach is the closed apex distance from that hinge. It must exceed a + b by at least 3 mm.
- `plume ID mount x direction alpha beta lambda ray ridge` forms two faceted petals. The anchor angles are alpha and beta. Lambda is the closed angle of the tip measured from the signed spine axis. The sector angles are lambda − alpha and lambda − beta. Use left or right. Ray measures each mounting edge and ridge measures the central fold.
- `book` starts at the base spine. `A.fore` follows foot a, `A.aft` follows foot b and `A.inside` reverses both slopes at the peak. Inside ridges are terminal. The [solver](../src/coupled.js) intersects two rigid-link circles for a ridge, or two circles on a unit sphere for a plume. Each pose inherits its frame from the parent.
- Gold marks receive the blank backs of tabs. Hollow dashed outlines transfer to the reverse against a light. The press map lists each centre relative to its actual hinge. Cut red exterior paths and score blue dashes.

## How a motion qualifies

The [admission checks](../src/motions.js) cover 721 angles from 0° to 180°. Closing follows the same path in reverse. They measure rigidity, fold and pad alignment, support bounds, connectivity, leaf crossings and sampled surface penetration. Intentional glue contact and flat closure are permitted. A conservative convex hull covers side notches. Each printable net must have a single closed perimeter and adequate spacing in both formats.

The [v3 screen](../src/originality.js) requires a new hinge tree and a new pair of jointly visible, linked paths. At least two thirds of passengers and two thirds of their moving paper must qualify. The writer retains the earlier physical and print checks. View all 91 projections in Motion Lab and use the [reviewed GitHub handoff](START_HERE.md). The [generator](../src/invent.js) searches up to 360 layouts. It can exhaust a family and return no result.

**Physical trial pending.** These models assume rigid zero-thickness paper. Sampling can miss interference between positions. Print the three-piece pilot at 100%, measure the 25.4 mm bar and test thin paper. Record glue, paper thickness, first catch angle and three slow opening cycles. Stop at resistance. Check friction, layer buildup and fatigue before relying on the pattern.
