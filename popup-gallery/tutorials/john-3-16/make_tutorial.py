#!/usr/bin/env python3
"""Build the narrated, captioned John 3:16 tutorial from the published kit PDFs.
Requires Pillow, PyMuPDF and ffmpeg with the flite and libx264 filters/codecs.
Usage: python make_tutorial.py --source PATH --output PATH
The source folder must contain Cut_01..04.pdf, Preview.png and Fold_Web.mp4
(the original Fold.mp4 name is also accepted).
"""
from pathlib import Path
import argparse, subprocess, tempfile, wave, math, json
from PIL import Image, ImageDraw, ImageFont, ImageOps
import fitz

W,H=1280,720
NAVY='#172a3b'; DARK='#203b4a'; GOLD='#bb8744'; CREAM='#fbf3e3'
INK='#243745'; TEAL='#216e72'; RED='#93354b'; LIGHT='#e6d6b8'
WHITE='#ffffff'; GREEN='#527753'; BLUE='#39808c'
FONTS=Path('/usr/share/fonts/truetype/dejavu')
def font(n,b=False,serif=False):
 name=('DejaVuSerif' if serif else 'DejaVuSans')+('-Bold' if b else '')+'.ttf'
 return ImageFont.truetype(str(FONTS/name),n)
def cmd(*args):
 subprocess.run([str(x) for x in args],check=True,stdout=subprocess.DEVNULL)
def txt(d,xy,s,n=22,c=INK,b=False,serif=False):
 d.text(xy,s,font=font(n,b,serif),fill=c)
def wrap(s,f,maxw):
 lines=[]; line=''
 for w in s.split():
  test=(line+' '+w).strip()
  if f.getlength(test)>maxw and line: lines.append(line);line=w
  else: line=test
 if line:lines.append(line)
 return lines
def arrow(d,a,b,c=RED,width=3):
 d.line([a,b],fill=c,width=width)
 ang=math.atan2(b[1]-a[1],b[0]-a[0]);r=11
 d.polygon([b,(b[0]-r*math.cos(ang-.45),b[1]-r*math.sin(ang-.45)),(b[0]-r*math.cos(ang+.45),b[1]-r*math.sin(ang+.45))],fill=c)
def dashed(d,a,b,c=TEAL):
 dx,dy=b[0]-a[0],b[1]-a[1];l=math.hypot(dx,dy)
 for i in range(0,int(l),11):
  j=min(i+6,l);d.line([(a[0]+dx*i/l,a[1]+dy*i/l),(a[0]+dx*j/l,a[1]+dy*j/l)],fill=c,width=3)
def box(d,xy,fill=CREAM,outline=GOLD,r=8):
 d.rounded_rectangle(xy,radius=r,fill=fill,outline=outline,width=2)
def pdfpage(src,sheet,rect=None):
 file=src/('Cut_%02d.pdf'% (1 if sheet<=2 else 2 if sheet<=5 else 3 if sheet<=8 else 4))
 first={1:1,2:3,3:6,4:9}[int(file.stem[-2:])]
 with fitz.open(file) as doc:
  p=doc[sheet-first]
  if rect:
   x0,y0,x1,y1=rect; m=72/25.4
   clip=fitz.Rect(x0*m,612-y1*m,x1*m,612-y0*m)
  else:clip=fitz.Rect(25,27,768,578)
  pix=p.get_pixmap(matrix=fitz.Matrix(2,2),clip=clip,alpha=False)
  return Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
BOUNDS={'A':(30.7,30,248.7,166),'B':(96.8,30,195,146),'C':(102,30,177,153),'D':(30.7,30,248.7,112),'E':(22,67,135,119),'F':(144,67,257,119)}
SHEETS={'A':3,'B':4,'C':5,'D':6,'E':7,'F':7}
def panel(src,k):
 return pdfpage(src,SHEETS[k],BOUNDS[k])
def exploded(src):
 im,d=board()
 txt(d,(14,8),'Standing layers  /  exploded view',21,TEAL,True)
 # The panels are separated farther than in the kit so their order is visible.
 ox,oy=130,218
 ax,ay,bx,by,hs=1.48,.21,-.58,.49,1.40
 def project(x,b,h=0):return (ox+ax*x+bx*b,oy+ay*x+by*b-hs*h)
 base=[project(0,0),project(254,0),project(254,184),project(0,184)]
 d.polygon(base,fill=CREAM,outline=GOLD,width=3)
 for b in [12,40,68,96,124]:
  dashed(d,project(0,b),project(254,b),LIGHT)
 for k,b in [('A',12),('B',40),('C',68),('D',96),('E',124),('F',124)]:
  pic=panel(src,k).convert('RGBA')
  # White in the print sheet is the empty space around the die-cut shape.
  px=pic.load()
  for y in range(pic.height):
   for x in range(pic.width):
    r,g,bl,a=px[x,y]
    if min(r,g,bl)>246:px[x,y]=(r,g,bl,0)
  x0,y0,x1,y1=BOUNDS[k]; foot=75 if k in 'EF' else 38
  # Map source pixels into the oblique view of an upright paper panel.
  X=x0-12.7; h=y1-foot; sx=(x1-x0)/pic.width; sh=(y1-y0)/pic.height
  p0=project(X,b,h); p1=project(X+sx,b,h); p2=project(X,b,h-sh)
  a,c=p1[0]-p0[0],p2[0]-p0[0]; e,f=p1[1]-p0[1],p2[1]-p0[1]
  det=a*f-c*e
  inv=(f/det,-c/det,(-f*p0[0]+c*p0[1])/det,-e/det,a/det,(e*p0[0]-a*p0[1])/det)
  layer=pic.transform(im.size,Image.Transform.AFFINE,inv,Image.Resampling.BICUBIC)
  im.paste(layer,(0,0),layer)
 # Labels sit outside the panel artwork.
 for k,b in [('A',12),('B',40),('C',68),('D',96),('E/F',124)]:
  x,y=project(254,b)
  d.line((x,y,578,y),fill=TEAL,width=1)
  txt(d,(582,y-9),k,15,TEAL,True)
 txt(d,(16,375),'Spacing exaggerated for clarity',16,TEAL,True)
 return im
def pastefit(canvas,im,rect):
 x,y,w,h=rect
 im=ImageOps.contain(im.convert('RGB'),(w,h),Image.Resampling.LANCZOS)
 canvas.paste(im,(x+(w-im.width)//2,y+(h-im.height)//2))
def board():
 im=Image.new('RGB',(650,410),WHITE);return im,ImageDraw.Draw(im)
def art(src,kind,phase=0):
 im,d=board()
 if kind=='preview':
  pastefit(im,Image.open(src/'Preview.png'),(0,0,650,410))
 elif kind=='materials':
  txt(d,(22,15),'Prepare your work surface',23,TEAL,True)
  for i,(name,sub) in enumerate([('Cardstock','160–200 gsm'),('Knife + mat','Light passes'),('Ruler + stylus','Score gently'),('Tape + glue','Flexible seam')]):
   x=18+(i%2)*316;y=58+(i//2)*165
   box(d,(x,y,x+292,y+145),CREAM,LIGHT)
   if i==0:
    for q in range(3):d.rectangle((x+20+q*5,y+21+q*5,x+82+q*5,y+85+q*5),fill=['#e5d3af','#f4e8d0',WHITE][q],outline=GOLD,width=2)
   elif i==1:
    d.line((x+20,y+85,x+90,y+20),fill=TEAL,width=10);d.polygon([(x+18,y+88),(x+30,y+65),(x+42,y+76)],fill=INK)
   elif i==2:
    d.rectangle((x+18,y+26,x+98,y+43),fill=LIGHT,outline=GOLD,width=2)
    for q in range(8):d.line((x+24+q*9,y+26,x+24+q*9,y+34),fill=INK,width=1)
    d.line((x+25,y+85,x+92,y+53),fill=TEAL,width=7)
   else:
    d.rounded_rectangle((x+20,y+24,x+58,y+92),radius=8,fill=LIGHT,outline=GOLD,width=2)
    d.polygon([(x+26,y+24),(x+39,y+9),(x+52,y+24)],fill=TEAL)
    d.ellipse((x+65,y+32,x+104,y+71),fill=CREAM,outline=GOLD,width=4)
   txt(d,(x+112,y+36),name,19,INK,True);txt(d,(x+112,y+69),sub,15,TEAL)
 elif kind=='scale':
  pastefit(im,pdfpage(src,1),(8,8,470,390))
  box(d,(440,120,638,277),CREAM,GOLD)
  txt(d,(453,135),'Scale check',18,TEAL,True)
  d.line((460,204,613,204),fill=INK,width=4)
  for x in [460,613]:d.line((x,194,x,214),fill=INK,width=3)
  txt(d,(476,224),'25.4 mm',22,RED,True)
 elif kind=='cut':
  pastefit(im,panel(src,'A'),(12,27,626,350))
  txt(d,(12,4),'A  /  Heart wreath',18,TEAL,True)
  txt(d,(20,382),'Keep the narrow bridges intact',18,RED,True)
 elif kind=='base':
  txt(d,(20,12),'Join the two base leaves',23,TEAL,True)
  box(d,(34,53,616,333),CREAM,GOLD)
  d.line((34,193,616,193),fill=TEAL,width=4)
  txt(d,(213,109),'Rear leaf  /  2',21,INK,True)
  txt(d,(207,260),'Front leaf  /  1',21,INK,True)
  txt(d,(227,172),'Spine edges touch',16,TEAL,True)
  dashed(d,(35,193),(615,193),RED)
  txt(d,(74,352),'Flexible tape on the underside',20,RED,True)
  arrow(d,(510,354),(526,198))
 elif kind=='emboss':
  pastefit(im,pdfpage(src,7,(18,63,259,128)),(10,20,630,168))
  pastefit(im,pdfpage(src,11,(15,70,260,125)),(10,217,630,159))
  txt(d,(12,0),'E and F  /  printed fronts',17,TEAL,True)
  txt(d,(12,191),'Sheet 11  /  mirrored guides for the backs',17,TEAL,True)
 elif kind=='fold':
  txt(d,(20,12),'Score the hinge lines',23,TEAL,True)
  # schematic of foot and panel
  d.polygon([(65,162),(313,162),(313,69),(330,69),(330,180),(65,180)],fill=LIGHT,outline=GOLD)
  dashed(d,(313,153),(313,181),RED)
  txt(d,(40,195),'Foot toward printed face',18,INK,True)
  arrow(d,(200,142),(303,150))
  txt(d,(20,244),'Link  /  two end tabs',21,TEAL,True)
  d.rectangle((85,291,165,326),fill='#ead1a2',outline=INK,width=2)
  d.rectangle((165,291,473,326),fill=LIGHT,outline=INK,width=2)
  d.rectangle((473,291,553,326),fill='#c6e3e2',outline=INK,width=2)
  for x in [165,473]:dashed(d,(x,286),(x,331),RED)
  txt(d,(99,296),'A',19,INK,True);txt(d,(256,296),'Free middle',18,INK,True);txt(d,(504,296),'B',19,INK,True)
  txt(d,(77,347),'5 mm tab',16,RED);txt(d,(457,347),'5 mm tab',16,RED)
 elif kind=='positions':
  txt(d,(18,12),'Front leaf  /  top view',22,TEAL,True)
  box(d,(55,49,600,363),CREAM,GOLD)
  d.line((55,49,600,49),fill=TEAL,width=5);txt(d,(64,55),'Spine',15,TEAL,True)
  for lab,b,col in [('A',8,RED),('B',24,TEAL),('C',40,GOLD),('D',56,GREEN),('E / F',72,'#763b5c')]:
   y=75+b*3.4
   d.line((120,y,537,y),fill=col,width=4)
   txt(d,(62,y-10),lab,17,col,True);txt(d,(545,y-10),str(b),16,col,True)
  txt(d,(104,373),'Distances from spine in mm',17,INK)
 elif kind=='layers':
  im=exploded(src)
 elif kind=='frontlinks' or kind=='centerlinks':
  front=kind=='frontlinks'
  rows=[('5','D → E','48–60','17'),('6','D → F','194–206','17'),('4','C → D','122–132','14')] if front else [('3','B → C','122–132','73'),('1','A → B','108–118','34'),('2','A → B','136–146','34')]
  txt(d,(12,10),'Link placement  /  mm',22,TEAL,True)
  for x,s in [(22,'Link'),(109,'Panels'),(273,'Across x'),(475,'Height')]:txt(d,(x,55),s,17,TEAL,True)
  for i,(n,p,x,h) in enumerate(rows):
   y=91+i*65;box(d,(12,y,636,y+54),CREAM,LIGHT)
   for xx,s in [(34,n),(109,p),(273,x),(495,h)]:txt(d,(xx,y+12),s,21,INK,True)
  txt(d,(18,304),'A tab → front of first panel',18,RED,True)
  txt(d,(18,336),'B tab → back of second panel',18,TEAL,True)
  txt(d,(18,371),'Free span 16 mm  /  keep glue off middle',17,INK)
 elif kind=='drive':
  txt(d,(16,9),'K arms  /  rear leaf to back of A',21,TEAL,True)
  # Side elevation follows the 120-degree view in the printed guide.
  t=2*math.pi/3;s=math.sin(t/2);c=math.cos(t/2)
  ny=-8/60*s;nz=math.sqrt(1-ny*ny);k=s*ny+c*nz;m=s*nz-c*ny
  def side(b,h=0,rear=False):
   if rear:Y=-b*math.cos(t)+h*math.sin(t);Z=b*math.sin(t)+h*math.cos(t)
   else:Y=-(b+h*k);Z=h*m
   return (390+2.0*Y,290-2.0*Z)
  d.line([side(184),side(0),side(184,rear=True)],fill=GOLD,width=5)
  d.line([side(8),side(8,126)],fill=RED,width=5)
  d.line([side(8,rear=True),side(8,60)],fill=TEAL,width=5)
  d.line([side(8,60),side(8,66)],fill=TEAL,width=8)
  txt(d,(24,35),'Side view  /  120° open',17,TEAL,True)
  txt(d,(92,86),'Heart A',18,RED,True);arrow(d,(176,108),side(8,112),RED)
  txt(d,(31,166),'TOP behind A',17,TEAL,True);arrow(d,(173,185),side(8,64),TEAL)
  txt(d,(430,65),'Rear leaf',17,INK,True);arrow(d,(497,90),side(112,rear=True),GOLD)
  txt(d,(432,253),'FOOT',17,TEAL,True);arrow(d,(435,276),side(8,rear=True),TEAL)
  txt(d,(16,360),'8 mm foot  /  60 mm free  /  6 mm top',18,INK,True)
  txt(d,(16,385),'K1 x = 48–60  •  K2 x = 194–206 mm',16,TEAL,True)
 elif kind=='relief':
  pastefit(im,pdfpage(src,10,(15,49,262,174)),(10,18,630,342))
  txt(d,(20,373),'C inset + petals P1–P6',20,TEAL,True)
 elif kind=='test':
  txt(d,(16,12),'Open in small increments',22,TEAL,True)
  for i,ang in enumerate([45,90,120]):
   cx=103+i*214;cy=240;ln=78;a=math.radians(ang)
   d.line((cx-78,cy,cx,cy),fill=GOLD,width=5)
   d.line((cx,cy,cx-ln*math.cos(a),cy-ln*math.sin(a)),fill=GOLD,width=5)
   d.ellipse((cx-4,cy-4,cx+4,cy+4),fill=RED)
   txt(d,(cx-34,258),str(ang)+'°',20,INK,True)
  box(d,(26,316,625,380),CREAM,LIGHT)
  txt(d,(42,333),'Stop if a piece catches. Let glue dry.',20,RED,True)
 return im

# Each sentence is synthesized separately so the on-screen captions follow the speech.
SCENES=[
 ('preview','The finished card',['This is The Gift of Everlasting Life, a folding card based on John three sixteen.','Follow the printable patterns and build the layers in order.','The opening shown here is a digital simulation.']),
 ('materials','Gather your materials',['Use one hundred sixty to two hundred G S M matte cardstock for the parts and a sturdy base.','You will need a cutting mat, craft knife, metal ruler, blunt stylus, flexible tape and paper glue.','Try plain paper first, and test your glue on a scrap.']),
 ('scale','Print at actual size',['Print Cut files one through four in landscape on U S Letter paper.','Set the printer to actual size or one hundred percent, and turn off fit to page.','Measure the scale bar. It must be twenty five point four millimetres long.']),
 ('cut','Cut the standing pieces',['Sheets one and two are the base. Sheets three through six contain the heart, world, cross and lilies.','On the heart wreath, cut the small openings first, using several light passes on a mat.','Cut solid outlines and keep the narrow bridges and pale feet attached. Score dashed lines lightly.']),
 ('base','Join the base',['Place the front and rear leaves side by side with the printed labels facing up.','Bring the spine edges together without overlap.','Tape the seam on the underside with flexible tape. The open base measures two hundred fifty four by three hundred sixty eight millimetres.']),
 ('emboss','Emboss the verse',['Sheet seven holds the left plaque E and the right plaque F. Sheet eleven has the mirrored guides.','Place each plaque face down on a soft mat and align its guide on the back.','Trace the letters lightly with a blunt stylus. Remove the guide and check the front before folding the feet.']),
 ('fold','Prepare the folds',['Score the dashed foot lines and bend the feet toward the printed face of each panel.','Dry fit the feet in their matching boxes on the front leaf.','On sheet eight, score both five millimetre end tabs of each link. Keep the middle straight.','Fold the A tab toward the first panel face and the B tab toward the back of the next panel.']),
 ('positions','Locate the base boxes',['Measure from the spine to each foot line. A is eight millimetres, B is twenty four, and C is forty.','D is fifty six millimetres. The two verse plaques E and F are seventy two millimetres from the spine.','Use the printed boxes for the across page positions. Measure x from the left edge of the trimmed base.']),
 ('layers','Glue the standing layers',['Keep the base open and flat. Glue E and F into their marked boxes first.','Hold each plaque upright as its glue sets. Then install D at both feet, followed by C, B and A.','Let each joint set before moving to the next layer.']),
 ('frontlinks','Connect the front links',['On sheet eight, link five joins D to E, and link six joins D to F. Link four joins C to D.','Glue the A tab to the front face of the first panel and the B tab to the back of the second.','Use the x ranges and heights shown here. Height is measured from the panel foot line. Leave the sixteen millimetre middle free.']),
 ('centerlinks','Connect the center links',['Link three joins B to C at seventy three millimetres high.','Links one and two join A to B at thirty four millimetres high, at the two separate x ranges shown.','Keep the same front and back tab directions. All six links have a sixteen millimetre free span.']),
 ('drive','Install the two drive arms',['On sheet nine, score the ends of K one and K two. The foot is eight millimetres, the top is six, and the middle is sixty.','Glue the feet to their marked boxes on the rear leaf, eight millimetres from the spine.','K one is at x forty eight to sixty. K two is at x one hundred ninety four to two hundred six.','Glue the tops behind A, from sixty to sixty six millimetres above its foot line.']),
 ('relief','Add the cross and lilies',['On sheet ten, glue the cross inset face up onto C, matching the outline.','Glue petals P one through P three to the left lily, and P four through P six to the right.','Glue only the bottom three millimetres of each petal. Lift the free tips slightly and check their clearance.']),
 ('test','Test the opening slowly',['Let all the glue dry. Open and close the card a little at a time.','If it catches, check the feet, the links and the petal tips. Keep glue off the hinges.','If the layers do not rise, check both K arms and their top tabs. Adjust while the glue is still workable.']),
 ('preview','Read the complete verse',['For God so loved the world, that he gave his only begotten Son,','that whosoever believeth in him should not perish, but have everlasting life.','John three sixteen, King James Version. The heart, world and cross reflect the love and gift described in the verse.','Paper thickness can affect closure. Make a plain paper trial before using your best stock.'])
]
ACTIONS=[
 ['Heart, world, cross and lilies','Two verse plaques','Opening pulls the layers up'],
 ['Matte cardstock and sturdy base','Knife, mat, ruler and stylus','Flexible tape and paper glue'],
 ['US Letter, landscape','Actual size / 100%','Check the 25.4 mm bar'],
 ['Sheets 1–2: base leaves','Sheets 3–6: A, B, C and D','Cut openings in A first'],
 ['Front 1 and rear 2 face up','Spine edges touch','Tape underneath'],
 ['Sheet 7: E and F','Sheet 11: reverse guides','Trace from the back'],
 ['Score dashed lines','Feet bend toward printed face','Fold both link tabs'],
 ['A 8 / B 24 / C 40 mm','D 56 / E and F 72 mm','Measure from the spine'],
 ['E and F first','Then D, C, B and A','Let each joint set'],
 ['5: D to E / 6: D to F','4: C to D','Keep the middle free'],
 ['3: B to C at 73 mm','1 and 2: A to B at 34 mm','Match each x range'],
 ['FOOT to the rear leaf','TOP behind the heart A','60 mm free middle'],
 ['Inset goes on C','P1–P3 left / P4–P6 right','Glue bottom 3 mm only'],
 ['Dry before testing','Open in small increments','Check hinges if it catches'],
 ['John 3:16 / KJV','Love, the world and the cross','Test on plain paper first']]
def frame(im,idx,heading,caption):
 out=Image.new('RGB',(W,H),NAVY);d=ImageDraw.Draw(out)
 d.rectangle((0,0,W,5),fill=GOLD)
 txt(d,(35,17),'FOLD & STORY  /  WORKSHOP',17,'#e5ba77',True)
 txt(d,(36,43),'The Gift of Everlasting Life',34,CREAM,False,True)
 txt(d,(1000,30),'JOHN 3:16',17,'#e5ba77',True)
 box(d,(28,104,699,542),CREAM,GOLD,12)
 out.paste(im,(39,118))
 txt(d,(724,119),f'{idx+1:02d} / {len(SCENES):02d}',19,'#e5ba77',True)
 y=158
 for line in wrap(heading,font(29,True),520):
  txt(d,(724,y),line,29,CREAM,True);y+=37
 d.line((724,y+5,1239,y+5),fill=GOLD,width=2)
 y+=22
 for t in ACTIONS[idx]:
  d.ellipse((725,y+8,732,y+15),fill='#e5ba77')
  for line in wrap(t,font(20),475):
   txt(d,(742,y),line,20,'#d5e1e2');y+=27
  y+=9
 d.rectangle((0,559,W,720),fill='#10212f')
 txt(d,(36,569),'NARRATION',14,'#e5ba77',True)
 yy=594
 for line in wrap(caption,font(24),1202):
  txt(d,(36,yy),line,24,WHITE);yy+=30
 d.rectangle((0,713,W,719),fill='#344b59')
 d.rectangle((0,713,int(W*(idx+1)/len(SCENES)),719),fill=GOLD)
 return out
def timestamp(t):
 ms=round(t*1000);return f'{ms//3600000:02d}:{ms//60000%60:02d}:{ms//1000%60:02d}.{ms%1000:03d}'
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
 src=args.source;out=args.output;out.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='gift-tutorial-') as td:
  tmp=Path(td); all_audio=[]; cues=[]; images=[]; clock=0.;rate=16000
  movie=src/'Fold_Web.mp4'
  if not movie.exists():movie=src/'Fold.mp4'
  cmd('ffmpeg','-loglevel','error','-i',movie,'-vf','fps=8','-frames:v','48',tmp/'motion%03d.png')
  motion=sorted(tmp.glob('motion*.png'))
  for idx,(kind,title,sentences) in enumerate(SCENES):
   illustration=art(src,kind)
   for j,s in enumerate(sentences):
    speak=tmp/'s.txt';speak.write_text(s)
    wav=tmp/'s.wav'
    cmd('ffmpeg','-y','-loglevel','error','-f','lavfi','-i',f'flite=textfile={speak}:voice=slt','-ar',rate,'-ac','1',wav)
    with wave.open(str(wav),'rb') as w: data=w.readframes(w.getnframes())
    data=b'\0\0'*(rate//8)+data+b'\0\0'*(rate//3)
    duration=len(data)/(2*rate);all_audio.append(data)
    cues.append((clock,clock+duration,s));clock+=duration
    pic=frame(illustration,idx,title,s)
    # The opening uses frames from the original fold simulation.
    if idx in (0,13) and j==0 and motion:
     t=0.;k=0
     while t<min(duration,6):
      m=pic.copy();v=Image.open(motion[min(k,len(motion)-1)])
      panelim=Image.new('RGB',(650,410),CREAM);pastefit(panelim,v,(0,0,650,410));m.paste(panelim,(39,118))
      p=tmp/f'frame{len(images):04d}.png';m.save(p);step=min(.125,min(duration,6)-t);images.append((p,step));t+=step;k+=1
     if duration>t:
      p=tmp/f'frame{len(images):04d}.png';pic.save(p);images.append((p,duration-t))
    else:
     p=tmp/f'frame{len(images):04d}.png';pic.save(p);images.append((p,duration))
  audio=tmp/'narration.wav'
  with wave.open(str(audio),'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(rate);w.writeframes(b''.join(all_audio))
  listing=tmp/'frames.txt'
  listing.write_text(''.join(f"file '{p}'\nduration {dur:.6f}\n" for p,dur in images)+f"file '{images[-1][0]}'\n")
  cmd('ffmpeg','-y','-loglevel','error','-f','concat','-safe','0','-i',listing,'-i',audio,'-t',f'{clock:.3f}','-vf','fps=24,format=yuv420p','-c:v','libx264','-profile:v','baseline','-level:v','3.1','-preset','veryfast','-crf','23','-tune','stillimage','-c:a','aac','-b:a','96k','-movflags','+faststart',out/'Step_by_Step.mp4')
  (out/'Step_by_Step.vtt').write_text('WEBVTT\n\n'+''.join(f'{timestamp(a)} --> {timestamp(b)}\n{s}\n\n' for a,b,s in cues))
  chapters=[]; n=0
  for _,title,lines in SCENES:
   chapters.append({'title':title,'seconds':round(cues[n][0],3),'text':' '.join(lines)})
   n+=len(lines)
  (out/'Chapters.json').write_text(json.dumps(chapters,indent=2)+'\n')
  (out/'Transcript.md').write_text('# The Gift of Everlasting Life — assembly tutorial\n\n'+''.join(f'## {i+1}. {title}\n\n'+ ' '.join(lines)+'\n\n' for i,(_,title,lines) in enumerate(SCENES)))
  print(f'Built {len(SCENES)} sections, {clock:.1f} seconds')
if __name__=='__main__':main()
