# Reproduce both kits

All paths here start in the `paper-popups` folder on branch `pop-up-cards`. Keep the two design directories together. The printed kits and guides are already built. Only someone regenerating, testing or modifying the design needs these tools.

## A. Run the baseline before editing

Use a working copy of the public branch in a clean directory. An existing checkout can start at step 2. Do not switch a checkout that contains someone else's unfinished changes.

1. For a small checkout on a system with Git, fetch the project folder only.

```sh
git clone --filter=blob:none --no-checkout --single-branch --branch pop-up-cards https://github.com/74127418528426leo-del/Test.git pop-up-work
cd pop-up-work
git sparse-checkout init --cone
git sparse-checkout set paper-popups
git checkout pop-up-cards
git log -1 --oneline
git status --short
cd paper-popups
```

2. Use Python 3.12 and the supplied dependency versions. On a POSIX system, keep the environment outside the project.

```sh
python3.12 -m venv ../.paper-env
. ../.paper-env/bin/activate
python -m pip install -r requirements.txt
python tools/rehearse.py
```

3. The last line should report **56 matching pages and both model files matching**. The program checks the engineering tables, then copies only the supplied fonts, Python files and existing guide photographs into a temporary directory. It rebuilds each cut PDF, its texture plates, its JSON model and its illustrated guide. It tests the fresh data and compares both the model values and decoded PDF pixels at 72 dpi against the release. It removes the temporary directory afterward.
4. If the result differs, read the first reported page or joint. Reproduce with the pinned renderer and fonts. Do not update a reference file just to make that comparison pass. The rehearsal uses the supplied guide JPEGs. The 3D stills and videos require the additional steps below.
5. Read [the error log](CHECKS.md) before changing any mechanism. Record the original measurement, desired effect, proposed replacement and affected files. Start a new folder or worktree for a new card. A new design needs its own tested measurements and expected outputs.

## B. Understand the file dependencies

| Entry | What it owns | What depends on it |
| --- | --- | --- |
| `fonts/*` | Actual font files with individual license texts | Both cut PDFs and guides |
| `rosewater/garden.py` | Millimetre drawing helpers, artwork, masks, layout, practice card and garden data | The garden, both guides and the shared drawing functions used in the car |
| `rosewater/book.py` | Guide maps, assembly text and cut diagrams | Rosewater guide |
| `riviera/riviera.py` | Moonrise artwork, outlines, nine links, two body planes, placement, textures | Both Moonrise PDFs and its model |
| `riviera/guide.py` | 21-page manual, five placement maps, instructions and checks | Moonrise guide |
| Each `model.json` | Export of the geometry variables, in mm | That folder's Blender script and the tests |
| Each `render.py` | Paper surfaces, moving joint geometry, lighting, camera poses, texture orientation | Still images and motion frames |
| Each `book/*.jpg` | Finished renders embedded at fixed locations and aspect ratios | Guide pages, preview |
| `tools/check_cards.py` | Geometry, contact masks, faulty cases, practice and PDF checks | A direct check of existing regenerated files |
| `tools/check_tables.py` | The documented row and connection tables | The clean rehearsal |
| `tools/timeline.py` | Opening frames, detail holds, reverse motion, compression | Playable videos |
| `tools/restore_original.py` | Ordered reconstruction of the archived Rosewater video | Exact recovery independent of Blender |

The source of a measurement is the design generator. A hand edit to `model.json` vanishes on the next rebuild. The renderers assume a 254 × 184 mm page, 12 mm K offset, 45 mm free K arm and the tab sizes of their own designs. Changing any of those requires an explicit audit of the scripts and tests as well as the guide.

## C. Rebuild in an inspectable scratch directory

These commands use a POSIX shell. Run them from `paper-popups` with the same activated Python. They copy the editable sources and existing guide stills. The scratch path is printed so it can be opened for review. System utilities used for the additional steps include Blender 4.3.2 with Cycles, ImageMagick with the `convert` and `montage` commands, Poppler and FFmpeg with libx264. The clean rehearsal does not need these utilities.

```sh
work=$(mktemp -d)
printf '%s\n' "$work"
cp -R fonts tools docs "$work/"
for d in rosewater riviera
do
  mkdir -p "$work/$d/out" "$work/$d/proof"
  cp "$d"/*.py "$work/$d/"
  cp -R "$d/book" "$work/$d/"
done
cd "$work"
(cd rosewater && python garden.py && python book.py && python verify.py)
(cd riviera && python riviera.py && python guide.py)
python tools/check_cards.py
python tools/check_tables.py
```

The old `rosewater/verify.py` offers a quick secondary check. The shared tests are broader. Neither command is a physical test. The first run produces `tex/` and `model.json`. A blank or missing texture usually means a generator failed, the wrong directory is active or a font is missing. Resolve that cause before opening Blender.

## D. Recreate the stills from the actual print shapes

Use a three-to-two aspect ratio. Each set takes multiple renders. For a framing check first use 4 samples at 900 × 600 and only the hero shot. Then render the final set. These commands run inside the previous scratch path.

```sh
(
  cd rosewater || exit 1
  blender -b -t 8 --python-exit-code 1 -P render.py -- 32 1620 1080 hero display tree bridge house rear reveal > still.log 2>&1 || exit 1
  for s in hero display tree bridge house rear reveal
  do
    convert "out/$s.png" -quality 89 "book/$s.jpg" || exit 1
  done
  cp book/hero.jpg Rosewater_Preview.jpg
  python book.py
)
(
  cd riviera || exit 1
  blender -b -t 8 --python-exit-code 1 -P render.py -- 22 1500 1000 hero full dashboard wheel leg side first bay > still.log 2>&1 || exit 1
  for s in hero full dashboard wheel leg side first bay
  do
    convert "out/$s.png" -quality 86 "book/$s.jpg" || exit 1
  done
  cp book/hero.jpg Moonrise_Preview.jpg
  python guide.py
)
```

In each case the three arguments after the separator are samples, width and height. Then come camera names. Watch the log for an exception and confirm every requested PNG exists. Replacing only the preview leaves stale guide illustrations. Rebuild the guide after any new stills. A rerender can vary with Blender, image encoders, hardware and sampling. Use the archived JPEGs for the exact PDF baseline.

**Look at the model from both sides.** The front leaf rests on the table. Check the legs behind the driven panels. Open both bridge arches and verify there is a visible span between the rail planes. For the convertible, inspect the gap around the windshield, both extra wheels and all three horizontal surfaces. If the print is upside down, check winding and the V coordinate of the foot texture before altering the patterns. The unused backs of panels should be paper colored. The renderer suppresses construction marks, approximates glued patches and uses alpha masks for cut profiles. The folded leaf angles are illustrative.

## E. Regenerate folding videos

Start with the stills from D, empty sequence folders, and no preexisting output movies in this scratch directory. The script creates symbolic links to the frame images. It will refuse to overwrite an existing movie or mix in an old sequence.

```sh
(
  cd rosewater || exit 1
  blender -b -t 8 --python-exit-code 1 -P render.py -- 5 1080 720 movie > movie.log 2>&1 || exit 1
  python ../tools/timeline.py rosewater
)
(
  cd riviera || exit 1
  blender -b -t 8 --python-exit-code 1 -P render.py -- 5 1080 720 movie > movie.log 2>&1 || exit 1
  python ../tools/timeline.py riviera
)
for movie in rosewater/Rosewater_Web.mp4 riviera/Moonrise_Fold.mp4
do
  ffprobe -v error -show_entries stream=codec_name,pix_fmt,nb_frames,width,height,duration "$movie"
  ffmpeg -v error -xerror -i "$movie" -f null -
done
```

The renderer uses a minimum display angle of 3 degrees to avoid coincident layers on screen. The numerical sweep includes exact closure. Rosewater opens over 84 rendered frames. Moonrise has 97, with an additional camera move as the pages reach full opening. Detail holds and the reversed sequence complete the films. The timeline uses 20 frames per second. One clip has 293 frames and the other 373. There is no soundtrack.

**Recover the original Rosewater master.** From the release directory, run `python tools/restore_original.py`. It joins four numbered archival parts, checks the total byte count and SHA-256, and refuses to overwrite different content. Copying one part or renaming it to MP4 will not produce the film. The web version is ready to play as supplied.

## F. Inspect the paper files before release

```sh
for d in rosewater riviera
do
  for pdf in "$d"/*.pdf
  do
    name=$(basename "$pdf" .pdf)
    pdftoppm -png -r 95 "$pdf" "$d/proof/$name"
  done
  montage "$d"/proof/*.png -tile 4x -geometry 310x410+4+4 "$d/overview.jpg"
done
python tools/check_cards.py
python tools/check_tables.py
```

Read every page. Zoom in on narrow gaps at 200–300%. Check scale marks, page numbers, colored tabs and cut contours. Review the front and back of each joint. Compare the projected maps with the silhouettes. Test slow opening and closing. Save the new checks with the proposed change, including what remains untested. Keep source, guide assets and reviewable deliverables together. Do not publish temporary frames, caches, working logs, environment paths, account data or unrelated files.
