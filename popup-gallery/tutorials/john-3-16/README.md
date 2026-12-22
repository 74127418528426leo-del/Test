# The Gift of Everlasting Life — video tutorial

The tutorial uses the published John 3:16 cutting sheets and illustrated guide. Its diagrams are digital illustrations, with an opening excerpt from the original fold simulation. A physical prototype has not been tested. Make a plain-paper trial before using heavy cardstock.

## Watch and make

Open the card page in the gallery. Download Cut_01.pdf through Cut_04.pdf and Guide.pdf from its Print & Build section. Print the cuts on US Letter landscape at 100%, check the 25.4 mm scale bar, and follow the numbered video chapters.

## Rebuild the tutorial

Install Python 3, Pillow, PyMuPDF, DejaVu fonts, and FFmpeg with flite, libx264 and AAC support. From the repository root run

```sh
python3 popup-gallery/tutorials/john-3-16/make_tutorial.py \
  --source popup-gallery/media/john-3-16 \
  --output popup-gallery/media/john-3-16
```

The source folder needs the four cut PDFs, Preview.png and Fold_Web.mp4, which are already in the gallery media folder. The build creates the MP4, WebVTT captions, chapter data and transcript. The video uses synthetic English narration and burned-in captions. The MP4 is H.264/AAC with a fast-start index for mobile playback.
