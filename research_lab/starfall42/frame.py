import json,sys,cv2 as cv
m=json.load(open('work/meta.json'))
x,y,w,h=[m[k] for k in ('x','y','w','h')]
a=cv.imread('work/reference.png')[y:y+h,x:x+w]
# Controlled cuts to a tighter framing of the same original illustration.
scale=[1,1.04,1.12,1.14,1.03,1.06,1.10,1.15,1.02,1][int(sys.argv[1])]
dx,dy=round(w*(1-1/scale)/2),round(h*(1-1/scale)/2)
a=cv.resize(a[dy:h-dy,dx:w-dx],(w,h),interpolation=cv.INTER_LANCZOS4)
assert cv.imwrite('work/reference.png',cv.copyMakeBorder(a,y,m['H']-h-y,x,m['W']-w-x,cv.BORDER_REFLECT_101))
