"""Synthetic moving grid for codec and timing tests only."""
import numpy as np,json
m=json.load(open('work/meta.json'))
y,x=np.indices((m['h'],m['w']))
a=np.uint8(np.stack([x%256,y%256,((x//32+y//32)%2)*180],2))
np.save('work/rgb.npy',np.stack([np.roll(a,i,1) for i in range(31)]))
