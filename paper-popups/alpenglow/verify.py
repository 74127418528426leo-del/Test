"""Verify the Aurora kit using the shared paper geometry checks."""
from pathlib import Path
from copy import deepcopy
import json,sys
import fitz
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from check_cards import Mask,test,need,MM
root=Path(__file__).resolve().parent
data=json.loads((root/'model.json').read_text())
masks={k:Mask(root,k,data[0][k]) for k in data[1]}
worst,reach=test('riviera',masks,data)
print(f'Geometry passes at 181 angles. Residual {worst:.3g} mm, reach {reach:g} mm.')
for label,change,expected in [
 ('short link',lambda d:d[3][0].__setitem__(6,21),'span'),
 ('missing wheel link',lambda d:d.__setitem__(3,[v for v in d[3] if v[0]!='9']),'orphan'),
 ('tab over the canopy opening',lambda d:d[3][0].__setitem__(slice(3,6),[108,140,64]),'void or cutout'),
 ('oversize panel',lambda d:d[0]['S'].__setitem__(3,190),'closed edge')]:
    bad=deepcopy(data);change(bad)
    try:test('riviera',masks,bad)
    except ValueError as exc:
        need(str(exc).startswith(expected),f'{label} failed for an unexpected reason {exc}')
        print('Rejected',label)
    else:raise ValueError(f'Accepted {label}')
for file,n,w,h in [('Aurora_Cut_Sheets.pdf',6,792,612),('Aurora_Guide.pdf',21,150*MM,225*MM)]:
    with fitz.open(root/file) as doc:
        need(len(doc)==n,'page count')
        for page in doc:
            need(abs(page.rect.width-w)<.02 and abs(page.rect.height-h)<.02,'page dimensions')
            for b in page.get_text('blocks'):
                need(b[0]>=0 and b[1]>=0 and b[2]<=w+.01 and b[3]<=h+.01,'text outside page')
            if n==6:
                lines=[item for p in page.get_drawings() for item in p['items'] if item[0]=='l']
                need(any(abs(a.x-b.x-72)<.015 and abs(a.y-b.y)<.015 and b.x>230*MM
                         for _,b,a in lines),'one-inch scale bar')
    print(file,n,'pages passed')
