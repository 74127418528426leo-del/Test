# Still Waters · Psalm 23:2

An illustrated paper landscape about rest and guidance. Two serrated mountain V-folds frame a fir grove, a nested double-arched bridge, a folded verse shelter and a reed concertina. A hand-operated underside crank moves a boat along the river. The meadow flowers are raised by hand and the stone cairn is removable.

> He maketh me to lie down in green pastures: he leadeth me beside the still waters.  
> Psalm 23:2, King James Version

## See and make

- [Hero view of the actual modeled pieces](output/Still_Waters_Hero.jpg)
- [Fully open view](output/Still_Waters_180.jpg) and [opening simulation](output/Still_Waters_Opening.mp4)
- [13 actual-size cutting sheets](output/Still_Waters_Cut_Sheets.pdf)
- [Seven-page illustrated maker guide](output/Still_Waters_Guide.pdf)
- [Digital checks](output/Checks.json) and [engineering notes](BUILD.md)

Print US Letter landscape at 100% and measure the 25.4 mm bar. Read the guide before cutting. The first two sheets form the base. Use light paper for the first trial, flexible tape at the spine and a small punch for the optional crank fasteners. The reverse liners on sheets 10–12 add thickness.

The preview is an idealized rendering of the cut geometry with the optional liners, flowers and cairn. The opening video shows the driven parts with the hand-set pieces removed. No physical card has been assembled or tested.

## Rebuild

Python 3, NumPy, Pillow, ReportLab and PyMuPDF are required. FFmpeg is needed only for the video.

~~~sh
python3 -m pip install -r requirements.txt
bash rebuild.sh
~~~

The build writes the still views first, then the print sheets and guide, then the verification record. Video generation is optional with bash rebuild.sh --movie. Fonts and their licenses are in [fonts](fonts/). Generated frame files go to tmp/frames.

## Sources

The verse follows the [KJV text of Psalm 23:2](https://www.biblegateway.com/passage/?search=Psalm%2023%3A2&version=KJV). The fold vocabulary builds on the [Pioneers study](../pioneers-study/README.md). The scene, drawings, nets and geometry are original to this kit.

