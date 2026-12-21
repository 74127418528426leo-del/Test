import json,fitz,numpy as np
bounds,feet,off,ties,legs=json.load(open('model.json'))
def coverage(k,a,b,y,z):
 x,_,w,h=bounds[k];pix=fitz.Pixmap('tex/'+k+'.png')
 m=np.frombuffer(pix.samples,dtype='uint8').reshape(pix.height,pix.width,-1)[:,:,-1]
 pp=m[round((1-(z-.2)/h)*pix.height):round((1-(y+.2)/h)*pix.height),round((a+.2-x)/w*pix.width):round((b-.2-x)/w*pix.width)]
 return (pp>127).mean()
for n,k,j,a,b,h,l in ties:
 t=5 if n in '567' else 7
 print(n,k,j,coverage(k,a,b,h-t,h),coverage(j,a,b,h,h+t))
for a,b,k in legs:print(k,coverage(k,a,b,45,52))
for k in feet:
 for a,b in feet[k]:print(k,coverage(k,a,b,0,.9))
