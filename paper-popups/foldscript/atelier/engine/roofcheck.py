from pose import *
def verify():
 failures=[]
 groups={}
 for t in range(18):
  for mode in ('U','V'):
   gs=[face(p['body'])for p in parts if p['row']==t and (p['kind']=='U')==(mode=='U')]
   groups[t,mode]=union_all(gs).buffer(.001)
 for r in data['roofs'][::4]:
  a,b,n,h=r['a'],r['b'],r['n'],r['wall']
  for i,j in [(a,b),(b,a)]:
   for t in range(n+1):
    for mode in ['U','V']:
     g=groups[j+t,mode]
     hit=g.intersection(box(i*L+.04,0,(i+n)*L-.04,105))
     if t==0 or t==n:
      if not g.buffer(.04).covers(box(i*L+.14,h-2,(i+n)*L-.14,h-.02)):failures.append(('gap',r['id'],i,j,t,mode))
     if hit.bounds[3]>h+.05:failures.append(('tall',r['id'],i,j,t,mode,round(hit.bounds[3],1),h))
 return failures
if __name__=='__main__':print(verify())

