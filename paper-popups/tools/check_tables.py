"""Cross-check the two handoff tables against the model files, including press coordinates."""
from check_cards import CARDS,ROOT,need
import json

def check_tables():
    doc=(ROOT/'docs'/'ENGINEERING.md').read_text()
    for name,section in zip(CARDS,(5,6)):
        bounds,feet,off,links,legs=json.loads((ROOT/name/'model.json').read_text())
        block=doc.split('## '+str(section)+'. ')[1].split('## ')[0]
        rows=[[v.strip() for v in line.strip('|').split('|')] for line in block.splitlines() if line.startswith('| ')]
        panels=[r for r in rows if len(r)==5 and r[2].isdigit()]
        strips=[r for r in rows if len(r)==8 and r[0].isdigit()]
        need(len(panels)==len(feet) and len(strips)==len(links),'missing table rows')
        need({p[1][0] for p in panels}==set(feet),'wrong panels')
        for _,piece,b,intervals,H in panels:
            k=piece[0]
            expected=' and '.join(f'{x}–{y}' for x,y in feet[k])
            need((int(b),intervals,int(H))==(off[k],expected,bounds[k][3]),f'{name} panel {k}')
        for row,(n,k,j,x,y,h,l,*_) in zip(strips,links):
            t=6 if name=='riviera' else (5 if n in ('5','6','7') else 7)
            want=[n,f'{k} to {j}',f'{x}–{y}',str(h),str(l),str(t),f'{y-x} × {l+2*t}',f'{off[j]+h+t/2:g}']
            need(row==want,f'{name} link {n}. Got {row}. Expected {want}')
        print(f'{name}: checked {len(panels)} panel rows and {len(strips)} link rows in ENGINEERING.md')

if __name__=='__main__':check_tables()
