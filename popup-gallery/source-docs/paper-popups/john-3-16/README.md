# The Gift of Everlasting Life

A John 3:16 paper pop-up with two base leaves and six independently standing panels. The panels carry a pierced heart wreath, a world map, a cross, lilies, and the entire KJV verse on two plaques.

![Digital render of the cut geometry](output/Preview.png)

## Make the card

Print [Cut 1](output/Cut_01.pdf), [Cut 2](output/Cut_02.pdf), [Cut 3](output/Cut_03.pdf) and [Cut 4](output/Cut_04.pdf) on US Letter landscape at 100%. Check the 25.4 mm ruler on every sheet. Follow the [illustrated guide](output/Guide.pdf) for cutting, scoring, embossing and assembly. The 11 sheets include the two base leaves, panels A–F, six links, two K arms, a cross inset, six petals and reverse emboss guides.

[Watch the opening simulation](output/Fold.mp4), shown from 15° to 150°. The card is shown opening to 150°. It can be modeled through 180°, but real closure and friction need a paper trial.

## Verse

“For God so loved the world, that he gave his only begotten Son, that whosoever believeth in him should not perish, but have everlasting life.” John 3:16, KJV.

## What was checked

[Checks](output/Checks.json) record contact, connectivity, bounds and linkage-length checks on the digital model. The simulation uses the same cut contours and vector lettering as the sheets. All major panels rise from the base through the linked mechanism. The cross inset and six petal overlays are hand attached, and the verse is embossed by hand from the reverse guide.

The globe is a flat paper medallion with a stylized map. The cross and lilies are layered paper forms. The two drive-arm contact pads leave visible square shoulders inside the wreath. They preserve the glue area, but interrupt the curved outline. Small openings and careful glue placement require patience. There is no physical prototype or measured test of paper thickness, friction, or closure. Start with a plain-paper trial.

## Rebuild

See [Build notes](BUILD.md) for dependencies, commands, dimensions and the mechanism. Original artwork, font licenses, geometry and scripts are included. Keep the font licenses with redistributed fonts.

## Map source

The globe uses an orthographic projection of [Natural Earth 1:110m land](https://github.com/nvkelso/natural-earth-vector/blob/master/geojson/ne_110m_land.geojson), centered on 25° W, 12° N. Natural Earth data is public domain. The coastline is simplified at the source scale and the cross covers part of the map.

