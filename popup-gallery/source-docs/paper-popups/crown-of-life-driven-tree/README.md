# Crown of Life · driven tree

A two-leaf city inspired by Revelation 22:2. This revision removes the three old V-fold canopies and the hand-fitted sculpture from the active card. The replacement has one crown, two hinged wings, a main driver and two pinned links. Opening the leaves drives the crown and wings. Closing reverses the motion in the ideal model.

![Open card](output/Crown_of_Life_Hero.jpg)

![Driven tree detail](output/Tree_Detail.jpg)

## View and build

- [Opening, 360° orbit and closing](output/Crown_of_Life_360.mp4)
- [Tree-only 360° orbit](output/Tree_360.mp4)
- [20-page actual-size cutting patterns](output/Crown_of_Life_Print_Patterns.pdf)
- [Optional reverse ink](output/Crown_of_Life_Reverse_Print.pdf)
- [Eight-page illustrated guide](output/Driven_Tree_Guide.pdf)
- [SVG cut paths](output/Crown_of_Life_Cut_Paths.zip)
- [Digital checks](output/Checks.json)
- [Engineering notes](BUILD.md)

Print at 100% on landscape US Letter. Check the 20 mm scale. The open card is 520 × 360 mm. Use the guide to tape the feet and wing hinges and to fit the two swiveling links. The links stay installed during opening and closing. Test the tree on a scrap base first.

The animation is an ideal digital model. Full physical assembly, pin travel, paper thickness and reliable closure remain untested. Loose swivels are important. A tight brad can bind.

## Meaning

The city evokes the New Jerusalem of Revelation 21. The river along the spine represents the water of life flowing from God and the Lamb’s throne in Revelation 22:1. The crown and wings extend across the river to evoke the tree of life on either side. Twelve colored fruit marks suggest the recurring abundance of the twelve kinds of fruit. The leaves evoke healing for the nations. These are artistic choices. The passage does not prescribe a folding mechanism or the colors of the fruit.

Read [Revelation 22:1–5](https://www.biblegateway.com/passage/?search=Revelation%2022%3A1-5&version=KJV) and [Revelation 21:9–27](https://www.biblegateway.com/passage/?search=Revelation%2021%3A9-27&version=KJV).

## Rebuild

Install Python 3 with `requirements.txt`, g++ and FFmpeg with libx264. Run `bash rebuild.sh` in this directory. The print nets and animation share the geometry in `driven_tree.py` and `model.py`. Playfair Display is provided under `assets/OFL.txt`.

