"""Local self-supervised luminance restoration. No external model downloads."""
import cv2 as cv, numpy as np, subprocess,sys
cv.setNumThreads(3)
def features(y):
 a=cv.GaussianBlur(y,(5,5),.9)
 b=cv.GaussianBlur(y,(11,11),2)
 return np.stack([y-a,a-b,y-cv.GaussianBlur(y,(3,3),.6)],-1)
def train(y):
 h,w=y.shape
 x=cv.resize(cv.resize(y,(w//2,h//2),interpolation=cv.INTER_AREA),(w,h),interpolation=cv.INTER_LANCZOS4)
 f=features(x).reshape(-1,3)[::11].astype(float)
 t=(y-x).ravel()[::11].astype(float)
 return np.linalg.solve(f.T@f+np.eye(3)*len(f)*.45,f.T@t)
def correct(y,coef):
 # Positive gain is limited by the local range, including on thin lines.
 a=features(y)
 residual=cv.transform(a,coef.astype(np.float32)[None])
 lo,hi=cv.erode(y,np.ones((5,5),np.uint8)),cv.dilate(y,np.ones((5,5),np.uint8))
 gain=np.clip((hi-lo-3)/14,0,1)
 return np.clip(y+np.clip(residual,-14,14)*gain,lo,hi)
def render(src,dest):
 cap=cv.VideoCapture(src);assert cap.isOpened()
 w,h,fps,n=[int(cap.get(i)) for i in (3,4,5,7)]
 assert (w,h,fps,n)==(1080,1920,30,90)
 def gray(img):return cv.cvtColor(img,cv.COLOR_BGR2GRAY).astype(np.float32)
 co=[]
 for i in [0,15,30,45,60]:
  cap.set(1,i);co.append(train(gray(cap.read()[1])))
 c=np.median(co,0);print('coefficients',c,flush=True)
 cap.set(1,75);t=gray(cap.read()[1])
 x=cv.resize(cv.resize(t,(w//2,h//2),interpolation=cv.INTER_AREA),(w,h),interpolation=cv.INTER_LANCZOS4)
 print('held out synthetic 2x PSNR',cv.PSNR(t,x),cv.PSNR(t,correct(x,c)),flush=True)
 cap.set(1,0)
 cmd=f'ffmpeg -v error -y -f rawvideo -pix_fmt bgr24 -s {w*2}x{h*2} -r {fps} -i - -an -vf scale=out_color_matrix=bt709,format=yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:v libx264 -preset veryfast -crf 14 -threads 4 -movflags +faststart'.split()+[dest]
 enc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
 for i in range(n):
  ok,img=cap.read();assert ok
  y=gray(img)
  delta=correct(y,c)-y
  # Contrast at the original generation scale, bounded against ringing.
  broad=y-cv.GaussianBlur(y,(0,0),2.4)
  mask=np.ones((7,7),np.uint8)
  delta=np.clip(delta+.54*np.clip(broad,-24,24),cv.erode(y,mask)-y,cv.dilate(y,mask)-y)
  sharp=cv.add(img,cv.merge([delta]*3),dtype=cv.CV_8U)
  up=cv.resize(sharp,(2*w,2*h),interpolation=cv.INTER_LANCZOS4)
  enc.stdin.write(up.tobytes())
 enc.stdin.close();assert enc.wait()==0
if __name__=='__main__':render(*sys.argv[1:])
