"""Check PDF page size, scale rulers and visible text bounds."""
import fitz,math
from pathlib import Path
p=fitz.open(Path(__file__).with_name('Practice_Sheets.pdf'))
assert len(p)==11
for i,page in enumerate(p):
 assert abs(page.rect.width-792)<.01 and abs(page.rect.height-612)<.01
 found=False
 for d in page.get_drawings():
  for item in d['items']:
   if item[0]=='l':
    a,b=item[1:3]
    if abs(abs(b.x-a.x)-72)<.02 and abs(a.y-b.y)<.02 and a.y>580:found=True
 assert found,('missing 25.4 mm ruler',i+1)
 for block in page.get_text('blocks'):
  x,y,X,Y=block[:4]
  assert x>=0 and y>=0 and X<=792 and Y<=612,(i+1,block[:4])
print('11 US Letter pages, scale bars and text bounds verified')
