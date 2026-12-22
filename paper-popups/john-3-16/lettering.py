"""Vector outlines for the embossed verse, matched to the printed baselines."""
from design import *
from artwork import text_lines,font,S,FONT
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen
class Flatten(BasePen):
 def __init__(self,g):super().__init__(g);self.rings=[];self.current=[]
 def _moveTo(self,p):self.current=[p]
 def _lineTo(self,p):self.current.append(p)
 def _curveToOne(self,a,b,c):
  p=self._getCurrentPoint()
  for i in range(1,9):
   t=i/8;u=1-t
   self.current.append(tuple(u**3*p[j]+3*u*u*t*a[j]+3*u*t*t*b[j]+t**3*c[j] for j in (0,1)))
 def _qCurveToOne(self,a,b):
  p=self._getCurrentPoint()
  for i in range(1,9):
   t=i/8;u=1-t
   self.current.append(tuple(u*u*p[j]+2*u*t*a[j]+t*t*b[j] for j in (0,1)))
 def _closePath(self):
  if len(self.current)>2:self.rings.append(self.current)
  self.current=[]
 def _endPath(self):self._closePath()
def main():
 tt=TTFont(FONT);gs=tt.getGlyphSet();cmap=tt.getBestCmap();units=tt['head'].unitsPerEm
 f=font(5.15);scale=f.size/(S*units);result={};cache={}
 def glyph(ch):
  if ch in cache:return cache[ch]
  pen=Flatten(gs);gs[cmap[ord(ch)]].draw(pen)
  if not pen.rings:return []
  def signed(r):return sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(r,r[1:]+r[:1]))/2
  # TrueType outlines can overlap, including nested contours with the same
  # winding. Union those contours before cutting the oppositely wound holes.
  orientation=1 if signed(max(pen.rings,key=lambda r:abs(signed(r))))>0 else -1
  positive=[poly(r) for r in pen.rings if signed(r)*orientation>0]
  negative=[poly(r) for r in pen.rings if signed(r)*orientation<0]
  g=positive[0]
  for p in positive[1:]:g=g.plus(p)
  for p in negative:g=g.minus(p)
  cache[ch]=g.polys(.25);return cache[ch]
 for k,cx in [('E',66),('F',188)]:
  pieces=[]
  for h,text in zip((32,23,14),text_lines(k)):
   start=cx-f.getlength(text)/(2*S)
   for i,ch in enumerate(text):
    x=start+(f.getlength(text[:i+1])-f.getlength(ch))/S
    for group in glyph(ch):
     pieces.append([[(x+a*scale,h+b*scale) for a,b in r] for r in group])
  result[k]=pieces
 (ROOT/'letters.json').write_text(json.dumps(result,separators=(',',':')))
 print('Embossed glyph groups', {k:len(v) for k,v in result.items()})
if __name__=='__main__':main()
