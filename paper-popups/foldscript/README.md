# FoldScript Studio

## Atelier · 3D paper sculptures across two pages

[Start a new card](atelier/NEXT_CARD.md) · [Build from one brief](atelier/) · [Repair history](atelier/LESSONS.md)

The separate Atelier workshop preserves the In Bloom geometry and adds custom solids, crossing ribs, articulated banks and paired roofs. Use its Python tools for a dense, illustrated paper book. Continue below for the original Studio language.

[Open the studio](https://74127418528426leo-del.github.io/Test/popup-gallery/foldscript/) · [Watch the fold and 360° view](site/Harbor.mp4) · [Read the engineering notes](ENGINEERING.md) · [Review the numerical checks](Checks.json)

[![Moonlit Harbor, viewed from the front left with the book open flat](site/Preview.jpg)](https://74127418528426leo-del.github.io/Test/popup-gallery/foldscript/)

FoldScript 1 turns a short text program into a hinged paper model. Change a wall, recompile, and the cut edge, fold positions, moving faces, glue map and assembly instructions all change together. The book has one opening angle from 0° to 180°.

## Motion Lab · new paper mechanisms

[Explore seven cards](https://74127418528426leo-del.github.io/Test/popup-gallery/foldscript/#lab) · [Create a motion](https://74127418528426leo-del.github.io/Test/popup-gallery/foldscript/#create) · [Instructions for Luna](mechanisms/START_HERE.md) · [Programs and printable kits](mechanisms/README.md) · [Watch all seven](https://74127418528426leo-del.github.io/Test/popup-gallery/foldscript/Motions.mp4)

One crease can carry another hinge. Start with the three-piece First Flight, then watch ten petals move together in Celestial Bloom. The [Originality v3 standard](mechanisms/ORIGINALITY.md) requires two distinct, visible movements in a new hinge relationship. [Review the 100 earlier proposals](https://74127418528426leo-del.github.io/Test/popup-gallery/foldscript/#audit) to see which checks each passed.

[![Celestial Bloom](site/Bloom.jpg)](mechanisms/README.md)

## Make a paper trial

| Kit | US Letter | A4 | Print first |
| --- | --- | --- | --- |
| First light | [Pilot.pdf](site/Pilot.pdf) | [Pilot-A4.pdf](site/Pilot-A4.pdf) | Page 1 has all six pieces. Read pages 2–5 on screen. |
| Moonlit Harbor | [Harbor.pdf](site/Harbor.pdf) | [Harbor-A4.pdf](site/Harbor-A4.pdf) | Pages 1–3 have all twelve pieces. Read pages 4–7 on screen. |

Print single-sided, landscape, actual size. Measure the bar before cutting. It must be 25.4 mm. Try ordinary paper, scissors, a pencil, a ruler, a blunt scoring tool and a little glue. Cut the red exterior edges. Score the blue dashes. The striped tabs stay attached. Gold patches mark glue positions. The final page includes a trial record.

**Physical assembly is pending.** The release checks the ideal geometry. A maker still needs to establish how easily the folds start, how the layers stack and how long the glued joints last. Stop on resistance.

## Use the studio

1. Pick **Harbor**, **Alpine**, **City**, **Chapel** or **Practice kit**. Use the pencil to change the printed title and caption. The last compiled program is kept in local browser storage where available. Save a .fold copy before clearing site data.
2. Drag the model, use the arrow keys, pinch or zoom, and look underneath. The link button highlights the drive strips, links and tabs in orange. Press Play for a full cycle or move the angle slider by hand.
3. Try the local design assistant with *A jade mountain scene with two layers, 60 mm tall* or *Una iglesia al amanecer sin alas*. Put a custom title in double quotes. It recognizes a small English and Spanish vocabulary for these four scene families. The [classifier and search](src/designer.js) run on the device. No account, API key, paid model or external script is required.
4. Choose **Edit dimensions** to tune the geometry without typing code. Moving a wall automatically resizes its links. **Source** also lets you edit custom outlines and change the structure. **Compile** keeps the last valid model active if a check fails. **Checks** displays the folded margin, open height and path to the driving leaf. Run the finer 721-position sweep before printing.
5. **Export** saves the program, a still, the geometry report or a browser recording in a supported format. Keep the recording window open and in the foreground. The supplied 16-second MP4 includes an additional orbit at full opening. A browser recording follows the chosen view.
6. **Print & build** previews every pattern and guide page. The original kits have ready-made PDFs. For an edited design choose **Print / PDF**, landscape, 100%, no extra margins and no headers. The page SVG contains the complete illustration. The cut / score SVG contains only the red cut segments and blue score segments in named groups. Assign scoring to blue before a machine trial. Check the imported scale on scrap.

[Harbor](examples/harbor.fold) · [Alpine](examples/alpine.fold) · [City](examples/city.fold) · [Chapel](examples/chapel.fold) · [Practice](examples/pilot.fold)

## Write a card

A minimal example with a custom roof profile, two parallel panels, one link, one drive and one independent V-fold follows. The ridge and panels respond to the same book angle.

```text
foldscript 1
card "First light" 114 74
ink alpine dawn
caption "Practice fold"
wall A 40 70 8 60 sky
outline A 0,32 35,60 70,32
wall B 40 70 25 34 ridge
drive K A 24 5 67 16
link L A B 12 17 4 65 20
vfold V 4 right 26 38 23 62 5
motion 8
```

Use one instruction per line. Start comments with # outside quotes. Coordinates are millimetres unless indicated. Use an uppercase initial and up to two more uppercase letters or digits for a unique part ID. Text in double quotes may include spaces. Use at most two decimal places for dimensions.

| Instruction | Arguments in order | Meaning |
| --- | --- | --- |
| foldscript | 1 | Language version, first line |
| card | "title" width depth | One base leaf, 95–253 mm wide by 50–89 mm deep |
| ink | theme palette | harbor, alpine, city or chapel with midnight, dawn, jade or violet |
| caption | "text" | Up to 52 characters below a title of up to 32 characters |
| wall | ID x width offset height profile | Upright panel with an integral 6 mm foot. x is the left edge. Offset starts at the spine. |
| outline | wallID x,height x,height … | Optional replacement top edge in local mm. Start at 0, end at wall width and reach the stated peak. Increase x by at least 0.5 mm. |
| drive | ID wallID rise tab x width | Rear strip connecting the rear leaf to the first wall. Rise is the fold-to-fold length. |
| link | ID fromID toID height span tab x width | Strip across adjacent walls with equal-height hinges. Span equals the difference between offsets. |
| vfold | ID x direction ray ridge α γ tab | Root on spine, left or right along spine. α is the base ray angle and γ the half-angle of the flat pattern, both in degrees. |
| motion | seconds | Duration of one opening and closing cycle from 4 to 40 seconds |

Profiles are sky, coast, fleet, ridge, grove, town, chapel and arch. An outline changes the actual cut, preserving the selected printed motif underneath. The x origin for pads and strips is the trimmed base's left edge with the title toward you. Foot offsets increase toward you. Use the same dimensions on both ends of a strip.

The language supports one connected chain of parallel panels and separate symmetric V-folds. Printed details within the panels are ink. The outer edges are cut. The compiler restricts overlapping moving regions, internal holes, extra free joints and arbitrary intersecting structures. To add a new mechanism, supply its actual net, face transforms, contact checks, assembly sequence and failure tests together.

## Build from source

Keep the sibling `../fonts/dm-sans` folder from this branch. The HTML includes those fonts and their SIL Open Font License. The vector sheets use DejaVu Sans and DejaVu Serif. The studio itself runs by opening [site/index.html](site/index.html) in a modern browser. Keep its PDF and MP4 neighbors for the ready-made downloads.

The command-line build used Node 24, Sharp 0.35.6, Python 3.12, PyMuPDF 1.26.6, Inkscape 1.4 and FFmpeg with libx264. Run commands in this folder in a scratch checkout. The core tests have no npm dependencies.

```sh
npm test
npm install
python3 -m pip install PyMuPDF==1.26.6
npm run build
npm run movie
npm run patterns
npm run reel
python3 tests/check_release.py
```

To manufacture a separate program, choose a new output directory. This exports the validated source, check results, vector pages, separate cutting and scoring paths, a print PDF and a preview. The movie command uses the same program.

```sh
node tools/release.js examples/alpine.fold trial-alpine A4
node tools/movie.js examples/alpine.fold trial-alpine/Opening.mp4
```

Run `npm run studio` to rebuild only the HTML. To publish a revision, keep the generated site files together in the gallery's foldscript folder. Reuse the checked Git blobs from this branch. The working examples and release source remain here.
