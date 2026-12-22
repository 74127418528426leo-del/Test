from art import *
def main():
 for st in ('glass','copper','terrace','twin','civic','brick','arena'):
  dark,mid,light,gold,glass=PAL[st]
  for k in 'FRC':
   h=RAIL if k=='R' else SPAN
   a=Paint(8.5,h,16,bg=mid)
   if k=='R':
    a.box(0,0,8.5,.65,gold);a.box(0,.7,8.5,3.2,glass)
    for x in (0.2,2.8,5.5,8.1):a.box(x,.55,.22,3.55,light)
    a.poly([(1,.9),(2,.9),(5.2,3.65),(4.2,3.65)],light)
    a.box(0,3.85,8.5,.75,gold)
   else:
    a.box(0,0,8.5,h,light if k=='C' else mid)
    for x in range(12):a.line([(x*.75,0),(x*.75,h)],gold if k=='C' else dark,.08)
    a.box(0,0,8.5,.35,gold)
   a.im.save(A/f'bay-{st}-{k}.png',optimize=True)
if __name__=='__main__':main()
