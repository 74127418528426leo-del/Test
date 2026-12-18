from pathlib import Path
import cv2 as cv
import sys
i=int(sys.argv[1])
src=Path('research_lab/anime_reference_12s') / f'ref{i+1}.webp.b64'
import base64
Path('reference.webp').write_bytes(base64.b64decode(src.read_text(),validate=True))
im=cv.imread('reference.webp')
assert im is not None
im=cv.resize(im,(448,672),interpolation=cv.INTER_AREA)
im=cv.copyMakeBorder(im,64,64,0,0,cv.BORDER_REFLECT_101)
assert cv.imwrite('reference.png',im)
