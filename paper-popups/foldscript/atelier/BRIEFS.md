# Brief format · version 1

A brief contains data only. One JSON object, up to 32 KiB. A subject is required. Unknown fields fail. Use `python atelier.py plan --brief concept.json` to see the resolved defaults without generating the artwork. Change the original brief while iterating. For example, a resolved `colors` field overrides a later change to `palette`.

```json
{
  "subject": "balloon",
  "title": "The Sky Regatta",
  "subtitle": "A festival at dusk",
  "greeting": ["Wherever you go,", "carry the light."],
  "palette": "midnight",
  "border": "celestial",
  "density": "grand",
  "foreground": "boats",
  "min_parts": 237
}
```

This uses ten paired tower sites. [The denser example](examples/regatta.json) specifies twelve.

## Controls

| Field | Meaning |
| --- | --- |
| `version` | Optional integer 1. |
| `subject` | `garden`, `balloon`, `fir`, `bell`, `observatory`, `lantern`, `rocket`, `lighthouse`, `custom` or `sculpture`. |
| `title`, `subtitle`, `greeting` | Up to 32, 25 and two lines of 30 Latin characters respectively. Use short lines. The cover typesetter also checks actual width. |
| `palette` | `river`, `aurora`, `midnight`, `porcelain` or `carmine`. |
| `colors` | Optional eight six-digit RGB hex strings without #. Dark ground, primary, secondary, foliage, reflection, gold, pale gold and highlight, in that order. Highlight to ground contrast must reach 4.5. Accents such as balloon panels can have independent colors. |
| `foreground` | `swans`, `boats` or `pines`. These change the cut silhouettes at the front. |
| `border` | `lotus`, `crystal` or `celestial`. Affects bank motifs and hinged pads. |
| `density` | `selective` omits some low cross-panels. `grand` fills the available stations and adds parapets. In Bloom uses selective. |
| `min_parts` | Integer from 0 to 275. Fails if the actual insert has fewer parts. Use a real coverage or story goal alongside the number. |
| `stock_mm` | Assumed thickness of a single insert sheet, 0.04–0.4 mm. Default 0.08 mm. Enter a measured value when available. |
| `gap_mm` | Optional measured gap available for the insert, 0.1–25 mm. The build stops if the sampled paper estimate reaches or exceeds it. This is a rejection test only. |
| `tower_heights_mm` or `skyline` | Ten heights on the default sites or a list of 1–12 paired sites. Use one field only. |
| `profile` or `volumes` | Required for `custom` or `sculpture`, respectively. Omit both for preset subjects. |

## Shape a new subject

**Rotational profile.** In [the fountain](examples/custom.json) each pair gives height and radius in millimetres. Use 4–40 knots from height 0 through at most 103. Increase height by at least 1 mm per step. The top must reach 42 mm and the largest radius must reach 16 mm. Radii range from 1.4 to 31. A tiered crown needs broad shoulders and enough paper at its neck. A narrow cap high above the last full section can disappear between slices.

**Multiple volumes.** In [the palace](examples/pearl.json) each solid has a `tone` index 0–7 and 2–30 `rings`. Use 1–32 solids. Every ring gives `[z, u, v, radius_u, radius_v]` in millimetres in the open lattice. The local horizontal axes follow the two families of ribs. The height and both ellipse centers can change between rings. Off-axis or unequal sections also receive a reflected partner under exchange of u and v. Do not describe the same reflection twice.

- Within each solid, heights rise by at least 1 mm and stay between 0 and 102. Start the composition on the deck and reach at least 42 mm.
- Both radii must be at least 1.5. In each axis the absolute offset plus its radius must stay within 31.
- The five central cuts in each direction are spaced by 8√2 mm. The plan checks that each solid reaches a slicing plane and the set reaches at least three planes. Check the resulting silhouettes. Thin detail between planes may be lost.
- Raised sections can acquire real support stems. Inspect `repairs.json` and the edge views. An openwork sculpture is made from intersecting paper sections. It has voids and visible cut edges.

## Change the skyline

A row of `skyline` is `[i, j, span, total_height_mm]`. One row places a pair at (i,j) and (j,i). Height is 24–94 mm. Walls take 68% and roof rise takes 32%. Span is one or two cells. The compiler requires integer i from 8 to 17 minus span, j at least zero, and j plus span no greater than either i or the length of rib i plus span as indexed in [design.py](engine/design.py). Avoid overlap and shared walls. Use the examples as starting sites.

A valid plan still needs supporting wall tops and a clear roof volume. A `ROOF_SUPPORT` error names the first failing sites. Check the building against nearby artwork. Adjust its location or wall height and rebuild. Never tape the split peak shut.

## One-line shortcut

```bash
python atelier.py plan --prompt 'Grand lighthouse "Home Again" with boats in porcelain'
```

This is an offline keyword matcher. The first double-quoted phrase supplies a title. Remaining words can select a subject, palette, foreground, border and density. Some words are ignored. A garden word can be background to a second theme. An unknown or ambiguous main subject may fail. Check the resolved plan and use the JSON route for compound requests, a specified message or a new sculpture. The free-language interpreter in a new chat is the assistant using [NEXT_CARD.md](NEXT_CARD.md).

## Evidence and extension

`compare.py` requires two completed build folders. It reports changed areas of corresponding paper bodies by ID, added and removed IDs, changes in named adjacency and differences in sampled overlap. The comparison is local to the coordinate system of each part. A renumbering can change the report. It gives no verdict on originality, appearance or buildability.

The current maximum uses 18 ribs, one opposing anchor, 160 hinged transverse sections, 48 roof halves, 10 outer strips and 38 connectors. A larger mechanism needs another round of geometry, closure, printing and assembly work. Do not increase a constant and presume success.
