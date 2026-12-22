"""Meridian maker's book and indexed all-in-one PDF."""
from printkit import *
from pathlib import Path
checks=json.loads(Path('Checks.json').read_text())
plans=json.loads(Path('layout.json').read_text())
sheets={k:letter(nm)+'-'+str(t[0]).zfill(2) for nm,pl in plans.items() for k,t in pl.items()}
paper='#FFFCF2';rule='#D5DCD3';sub='#405962';darkteal='#085562';rust='#A63828'
def artbox(n,x,y,w,h):
    src='Preview.jpg' if n=='hero' else 'proofs/'+n+'.jpg'
    z=max(w/5,h/3)
    clip(rectangle(x,y,w,h));g.C.drawImage(src,x+(w-z*5)/2,y+(h-z*3)/2,z*5,z*3);end()
def para(x,y,w,t,size=4.03,c=ink,f='sans',leading=1.39):
    for t1 in t.split('|'):
        row=''
        for word in t1.split():
            if pm.stringWidth((row+' '+word).strip(),f,size)>w:
                txt(x,y,row,size,c,f);row=word;y-=size*leading
            else:row=(row+' '+word).strip()
        txt(x,y,row,size,c,f);y-=size*leading
    return y
def tag(x,y,t,c=teal):txt(x,y,t,3.18,c,'bold')
def step(x,y,w,no,title,t,size=4.02,dy=8):
    dot(x+4,y+1.5,4,teal);txt(x+4,y+.33,str(no),3.4,paper,'bold','mid')
    txt(x+11,y,title,5.1,ink,'bold')
    return para(x,y-dy,w,t,size,sub)
def pg(num,k,title):
    start();rec(0,0,PW,PH,paper)
    txt(13,202,'M E R I D I A N     /     '+k.upper(),3.32,teal,'bold')
    txt(266,202,'MAKER’S BOOK     /     '+str(num).zfill(2),3.15,teal,'mono','end')
    txt(12,185,title,11.3,ink,'title')
    line(13,178.5,266,178.5,rule,.35)
    line(13,14,266,14,rule,.35)
    txt(13,8.2,'THE CLOCKMAKER’S HARBOR     /     PAPER POP-UP WORKSHOP',2.7,teal,'mono')
    txt(266,8.2,'DIGITAL PROTOTYPE    •    DIMENSIONS IN MILLIMETRES',2.7,teal,'mono','end')
def cover():
    start()
    rec(0,0,PW,PH,ink)
    artbox('hero',0,39,PW,150)
    txt(12,196,'Meridian',16.5,cream,'title')
    txt(266,199,'THE CLOCKMAKER’S HARBOR      /      FOLDING CITY     01',3.52,sun,'bold','end')
    txt(13,24,'One spine. Twenty-two rows. A city under a clock.',7.2,cream,'title')
    txt(13,12,'1,133 structural pieces     /     1,008 × 728 mm open     /     Illustrated build and placement atlas',3.94,sun)
    star(251,19,12,gold,8,.22);star(251,19,6,cream,8,.32,.39)
    eop()
def intro():
    pg(2,'Before printing','Start with the west ridge')
    artbox('all',13,99,122,73)
    tag(13,89,'A TABLETOP PROJECT    /    39.7 × 28.7 IN OPEN')
    y=para(13,80,122,'One book fold raises the fleet, arcades and astronomical clock together. The printed hands stay fixed. All renders show the design in simulation.',4.26)
    y=para(13,y-4,122,'The main build uses 73 sheets. Try the two pilot sheets first. A 1 mm sampling grid found up to 13 moving layers at closure, before glue and the covers. Test the paper stack and stop if a fold resists.',4.08,sub)
    tag(147,168,'FIND YOUR PLACE    /    COMPLETE PDF')
    index=[('01–07','Setup and pilot instructions'),('08–29','Row maps, from V back to A'),('30–32','Rear drive, first opening and audit'),('33–34','Pilot sheets only'),('35–50','Base tiles, sky and water'),('51–61','Q    Quays, rows V through N'),('62–73','B    Bridges, rows M through H'),('74–84','T    Towers, rows G through D'),('85–97','O    Observatory, rows C through A'),('98–106','L    Connecting strips 001–685'),('107','Z    Rear supports Z01–Z18')]
    for j,(u,v) in enumerate(index):
        y=157-9.12*j
        txt(147,y,u,3.9,teal,'mono');txt(169,y,v,3.96,ink,'bold' if j in (3,4) else 'sans')
        line(147,y-3,266,y-3,rule,.22)
    tag(147,51,'TOOLS AND STOCK')
    para(147,43,118,'Use small scissors, a blunt scorer, a ruler, removable slips, a thin paper glue and flexible tape. Start with 90–120 gsm moving parts and a 160–200 gsm base. These are trial weights.',3.91,sub)
    eop()
def pilot():
    pg(3,'Pilot    /    part 1','Two leaves and seven moving pieces')
    tag(13,168,'PRINT PILOT SHEETS 1 AND 2 ONLY    /    PAGES 33–34 IN THE COMPLETE PDF')
    para(13,159,123,'Use US Letter landscape, one side, 100% or Actual size. Turn off Fit and borderless enlargement. The top bar must measure 25.4 mm on both sheets.',4.18)
    step(13,132,122,1,'Make a small book','Cut the two 126 × 184 leaves. Place SKY above WATER, with the gold edges touching. Tape the seam on the blank side. Close prints together and reopen.',3.98)
    step(13,93,122,2,'Cut and crease','Write A01, B01 and B02 on the white backs. Keep the gold feet attached. Crease the blue dashes with a blunt edge. Fold each foot up against its own picture. Flex both ends of each strip, then flatten it.',3.98)
    step(13,50,122,3,'Set the two near pieces','Lower B01 and B02 face down, tips toward you. Glue only the blank backs of their folded feet. Align the creases with the pad edges nearest the spine. Let dry.',3.86)
    # Miniature of the actual pilot and actual numbered silhouettes.
    begin(146,27,.376);rec(0,184,126,184,ink);rec(0,0,126,184,teal)
    begin(0,184);pads(True,K[:2],184);end()
    pads(False,[P[k] for k in ('A01','B01','B02')],184);line(0,184,126,184,sun,1.6)
    star(63,287,32,gold,8);txt(63,233,'SKY',10,cream,'title','mid');txt(63,58,'WATER',10,cream,'title','mid');end()
    for k,x in [('A01',201),('B01',247),('B02',257)]:
        begin(x,106,.35);panelpart(P[k],L[:2] if k=='A01' else []);end()
        txt(x+P[k]['w']*.175,98,k,2.95,teal,'mono','mid')
    for j in range(2):
        begin(202+16*j,52,.88);legart(K[j]);end()
        begin(237+16*j,52,.88);stripart(L[j]);end()
    txt(216,45,'Supports',3.4,ink,'bold','mid');txt(250,45,'Links',3.4,ink,'bold','mid')
    para(202,35,64,'The trial uses full-size joints. Save the main kit’s copies.',3.5,teal)
    eop()
    pg(4,'Pilot    /    part 2','Glue only the short ends')
    # Diagram. A closed strip extends from h - tab to h + span + tab.
    rec(13,119,79,52,'#EBEFE9');rec(99,119,80,52,'#EBEFE9');rec(186,119,80,52,'#EBEFE9')
    begin(20,124,1.85);stripart(L[0]);end()
    txt(49,159,'B    blank back',3.65,teal,'bold');txt(49,145,'14 mm free',3.75,ink,'bold');txt(49,129,'A    printed face',3.65,rust,'bold')
    for y,c in [(161,teal),(130,rust)]:line(43,y,48,y,c,.48)
    for x in [109,135]:
        rec(x,129,13,32,ink);rec(x,125,13,4,amber)
        for j in range(3):rec(x+2,132+8*j,9,4,gold)
    rec(108,136,15,4,amber);rec(108,140,15,21,paper,ink,.24);crease(108,140,15);crease(108,157,15)
    txt(153,147,'White',3.6,teal,'bold');txt(153,142,'side up',3.6,teal,'bold')
    txt(138,165,'A01 face up',3.7,ink,'bold','mid')
    line(194,128,258,128,teal,.9)
    for x in [209,237]:line(x,128,x-7,163,ink,1.3);line(x,128,x+10,128,gold,1.6)
    line(204,153,232,153,teal,1.38);line(204,153,206,144,gold,1.65);line(232,153,230,162,'#4598C2',1.65)
    txt(196,144,'A',4,rust,'bold');txt(236,160,'B',4,teal,'bold');txt(223,121,'Open side view',3.45,sub,'bold','mid')
    step(13,108,78,4,'Gold onto gold','Lay A01 face up. Hold 001 with gold A below blue B. Glue the printed gold end. Flip it left to right, keeping B up. Cover the matching gold patch exactly. The crease sits at its upper edge. Repeat for 002 and let dry.',3.93)
    step(99,108,79,5,'Lower A01','Turn the mountain toward you by its foot line. Keep left and right unchanged. Test it flat over B01 and B02. Glue only the blank foot backs and the blank B backs. Press the feet first, then each B. Allow to set.',3.93)
    step(186,108,80,6,'Add Z01 and Z02','On SKY, fold each F against its print. Set the strips print down, T pointing away. Glue only the white F backs to the pads. Let set. Glue the white T backs. Close the book and press both T ends. Dry flat before lifting.',3.93)
    rec(13,21,253,23,ink)
    txt(18,35,'PRESS CENTERS    /    X FROM THE LEFT EDGE, THEN DISTANCE FROM THE SPINE',3.22,sun,'bold')
    txt(18,26,'001   (10.5, 33)         002   (31.5, 47)         Z01   (13.5, 36.5)         Z02   (112.5, 36.5)',3.9,cream,'mono')
    eop()
def foundation():
    pg(5,'Full build    /    preparation','Join sixteen tiles on one spine')
    step(13,167,113,1,'Print and sort','Keep the pilot separate. Check the inch bar on each print batch. Copy every tile ID to the blank side. Trim the one large rectangle on each sheet. Keep the numbered gold areas intact.',4)
    step(13,122,113,2,'Build two flat leaves','Lay out the tiles in their printed orientation. Match the borders. Butt the edges without overlap, hold the corners and tape each join on the blank side. Check both diagonals on each leaf before joining the two halves.',4)
    step(13,73,113,3,'Hinge the full width','Align R2 with F1. Test a fold with temporary tape, then tape the back of the spine end to end. Keep it flexible and straight. Close prints together. Reopen with WATER closest to you. The red horizon runs along the book fold.',4)
    for j,row in enumerate(['R1','R2','F1','F2']):
        for i in range(4):
            x=137+i*32;y=139-j*23.5
            rec(x,y,31.4,22.8,[ink,'#A84F45',teal,darkteal][j])
            txt(x+15.7,y+10,row+'-'+str(i+1),4.3,cream,'mono','mid')
    line(134,115.2,267,115.2,gold,1.43)
    tag(138,166,'SKY    /    BACK LEAF');tag(138,60,'WATER    /    FRONT LEAF')
    para(138,50,126,'Each tile measures 252 × 182. Each leaf measures 1,008 × 364. The spine is the gold line in this diagram. The narrow middle feet of J12, L11 and M11 straddle the central tile seam. Match their two labeled outside feet first.',4,sub)
    eop()
    pg(6,'Assembly method','Build from the harbor back to the ridge')
    for i,(x,nm,title) in enumerate([(13,'canal','01    TRIM'),(99,'port','02    STACK'),(185,'first','03    DRIVE')]):
        artbox(nm,x,117,81,53);tag(x,108,title)
    txts=[
      'Sort each sheet by the IDs on the feet. Mark white backs first. Turn the paper into small scissors. For an enclosed white ×, pinch only the waste, snip an entry and trim to the outline.|Enter each bridge from below. Keep every pier, foot, gold patch and printed window. Cut the strips as whole rectangles.',
      'Work one row at a time, V through A. The map shows each upright above its sheet code. Turn each part so its feet are below the picture. Rehearse it flat, then use the pilot method on pages 3–4.|Support the stack with clean scraps. Lift a slip away before pressing each blue end. Let joints set before covering them.',
      'Dry-fit all outgoing strips on each loose picture before applying glue. The fold-to-fold span is exact. Never shorten it to fit a misplaced foot.|After row A, attach the 18 rear legs as on page 30. Test without force. If a section pulls sideways, reopen only as far as it goes freely and trace the nearest link.']
    for i,x in enumerate((13,99,185)):para(x,99,80,txts[i],3.95,sub,leading=1.4)
    eop()
    pg(7,'Assembly method    /    special spans','Read a row map')
    artbox('clock',13,96,121,74)
    artbox('port',145,96,121,74)
    tag(13,87,'CLOCK    /    C11, B12 AND A05')
    para(13,79,120,'Build the clock face first. Snip the twelve white holes, leaving the numerals and hands intact. Fit B12 behind it with links 050 and 051. Fit A05 behind B12 with 017 and 018. Both rings have real openings.',3.99,sub)
    tag(145,87,'FLAGSHIP    /    U09, T09 AND S09')
    para(145,79,120,'Mount the hull before both sets of sails. Later, M11 carries 591 and 592 over five empty rows to S09. Leave both 84 mm centers free. Press the B ends at x = 431 and 577, each 272 mm from the spine.',3.99,sub)
    rec(13,20,253,24,ink)
    txt(18,35,'FROM is the upright receiving gold A. TO is the earlier upright that takes blue B on its white back.',3.95,cream,'bold')
    txt(18,26,'X is the strip center from the left. H is the A crease above the foot. SPAN is the free length. PRESS is measured from the spine.',3.62,sun)
    eop()

def maps():
    for num,r in enumerate(ROWS[::-1],8):
        rows=[k for k in P if k.startswith(r)]
        ls=[a for a in L if a['src'][0]==r]
        b=P[rows[0]]['b'];hint='Near edge first' if num==8 else 'Fit after row '+ROWS[ROWS.index(r)+1]
        pg(num,'Row maps    /    '+str(num-7).zfill(2)+' of 22',f'Row {r}')
        txt(266,187,hint+'     /     '+str(len(rows))+' uprights     /     '+str(len(ls))+' links     /     Feet at '+str(b)+' mm',4.6,sub,'bold','end')
        cell=253/len(rows)
        for i,k in enumerate(rows):
            x=13+(i+.5)*cell
            p=P[k];sc=min((cell-1.0)/p['w'],29/p['h'])
            if i%2==1:rec(x-cell/2,127,cell,49,'#F1F2E9')
            begin(x-p['w']*sc/2,144,sc);face(p);end()
            txt(x,136,k,3.55,ink,'bold','mid');txt(x,130,sheets[k],3.02,teal,'mono','mid')
        if not ls:
            artbox('canal',13,27,126,88)
            tag(149,105,'FIRST ROW    /    NO OUTGOING STRIPS')
            para(149,94,112,'The gaps are intentional. The flagship sits behind the open center. Find all twelve pieces before gluing.|Fold the gold feet against the print. Test each part face down with the tip toward you. Glue only the white foot backs. Set each crease exactly on its pad edge closest to the spine.|Leave every white panel back clear for the B ends from row U. Dry flat.',4.2,sub)
        else:
            for col in range(2):
                x=13+129*col
                fields=[(3,'LINK'),(16,'SHEET'),(32,'FROM'),(49,'TO'),(64,'X'),(82,'H'),(93,'SPAN'),(108,'PRESS')]
                rec(x,115.7,124,7.2,ink)
                for u,t in fields:txt(x+u,118,t,2.81,cream,'bold')
                n=math.ceil(len(ls)/2)
                for j,z in enumerate(ls[n*col:n*(col+1)]):
                    y=111.88-4.48*j
                    if j%2==0:rec(x,y-1.04,124,4.47,'#E6EEE7')
                    if z['l']!=14:rec(x,y-1.04,124,4.47,amber)
                    vals=[z['id'],sheets[z['id']],z['src'],z['dst'],f"{z['x']+z['w']/2:g}",z['h'],z['l'],P[z['dst']]['b']+z['h']+2]
                    for (u,t),value in zip(fields,vals):
                        txt(x+u,y,str(value),3.12,ink if u!=3 else darkteal,'mono')
        eop()
def finish():
    pg(30,'Rear drive    /    sheet Z-01','Connect the sky to row A')
    artbox('rear',13,96,122,74)
    step(13,85,121,1,'Test both ends dry','Fold each gold F against its print. On the SKY side, lay Z01 to Z18 print down, tips away from you. Match the pad creases 6 mm from the spine. Glue only the white backs of the F ends. Keep each 28 mm arm dry.',3.76)
    step(13,46,121,2,'Catch the tops','After the feet set, coat the white T backs. Close the rear leaf evenly over the stack. Press at each listed X, 36.5 mm from the spine. Let the whole assembly dry flat.',3.76)
    tag(147,164,'REAR LEAF    /    X FROM LEFT EDGE')
    rec(147,148,119,9,ink)
    for j,t in enumerate(['LEG','BEHIND','X','PRESS']):txt(151+j*29,151,t,3.1,cream,'bold')
    for i,z in enumerate(K):
        y=142-6.5*i
        if i%2==0:rec(147,y-1.4,119,6.5,'#E5EEE7')
        for j,t in enumerate([z['id'],z['q'],z['x']+7.5,36.5]):txt(151+j*29,y,str(t),3.62,ink,'mono')
    eop()
    pg(31,'First opening    /    repair','Let the paper set the pace')
    for i,(nm,title) in enumerate([('near','THE FIRST LIFT'),('first','HALFWAY'),('side','THE OPEN CITY')]):
        x=13+i*86;artbox(nm,x,117,81,52);tag(x,108,title)
    for i,t in enumerate([
      'Support the long edge with both hands. Lift it a few degrees, keeping the spine straight. Watch the ridge rise together. Stop at the first hard pull.|If one tower stays down, find the corresponding T end behind it. A loose joint or glue beyond the crease can block the lift.',
      'Inspect each row from the side. If one picture lags, start with the closest upright already standing. Trace its numbered link to the next white back.|Check each press coordinate. Replace a crooked strip from a spare reprint. Free stray glue gently and retest after drying.',
      'Check the long open channel for 591 and 592. Neither should stick to the water or a neighboring foot. Lower the lid slowly and watch the tops clear.|If the pile bulges, leave the book partly open. Try thinner stock and check the spine allowance on a mock-up. Never compress it by force.']):
        para(13+i*86,99,80,t,3.99,sub)
    eop()
    pg(32,'Design record    /    digital prototype','What the count includes')
    tag(13,168,'ONE MOVING PAPER PART PER ID')
    tab=[('Rosewater Lane',8,11,2),('Moonrise',6,9,2),('Aurora Alpine GT',6,9,2),('First Waltz',5,9,2),('Fair Wind',4,9,2),('Switchback',7,8,2),('Earlier six',36,55,12),('Meridian',430,685,18)]
    rec(13,151,127,9,ink)
    for x,t in zip((16,66,89,106,125),['KIT','UPRIGHTS','LINKS','LEGS','ALL']):txt(x,154,t,2.86,cream,'bold')
    for j,(title,u,l,k) in enumerate(tab):
        y=143-j*9
        if j==7:rec(13,y-2,127,9,amber)
        elif j%2==0:rec(13,y-2,127,9,'#E5EEE7')
        for x,t in zip((16,66,89,106,125),[title,u,l,k,u+l+k]):
            txt(x,y,str(t),3.8,ink,'bold' if j>5 else 'sans')
    para(13,66,124,'1,133 ÷ 103 = 11. The count excludes both covers, the trial, integrated feet and tabs, threads, optional trim and all printed decoration. The 685 strips serve 654 different panel pairs. Thirty-one broad pairs have bearers on both sides.',4.03,sub)
    tag(151,168,'CHECKED IN THE DIGITAL MODEL')
    para(151,159,114,'One connected network links every upright to the drive. The geometry checks sample all 181 whole-degree positions from 0° to 180°. The longest closed reach is 348 mm on a 364 mm leaf.|All 1,388 contact rectangles land on solid material. The atlas test checks more than 1.5 million pixel centers. The book has one opening input. The clock and mills have no separate motors.',4.01,sub)
    tag(151,85,'WHAT STILL NEEDS PAPER')
    para(151,75,114,'The model uses thin planes and ideal creases. It cannot establish strength, the stiffness of a meter-long seam, glue buildup or reliable folding. A successful trial checks the joints locally. Only a full paper build can establish how the complete stack behaves.',4.01,sub)
    eop()
def join(out,groups):
    d=fitz.open();toc=[]
    for k,title in groups:
        child=fitz.open(k+'.pdf')
        toc.append([1,title,len(d)+1])
        if k=='Guide':
            for num,t in [(2,'Print index'),(3,'Pilot instructions'),(5,'Base and assembly'),(7,'Reading the maps')]+[(n,'Row '+r) for n,r in enumerate(reversed(ROWS),8)]+[(30,'Rear leg table'),(31,'First lift and repairs'),(32,'Count and limitations')]:
                toc.append([2,t,num])
        elif k!='Pilot':
            for j in range(len(child)):
                tag1=(('R1','R2','F1','F2')[j//4]+'-'+str(1+j%4)) if k=='Base' else letter(k)+'-'+str(j+1).zfill(2)
                toc.append([2,tag1,len(d)+1+j])
        d.insert_pdf(child)
    assert len(d)==107
    d.set_toc(toc);d.set_metadata(dict(title='Meridian | The Clockmaker’s Harbor',author='Paper Pop-up Workshop',subject='Maker’s book, pilot and 73 full-size cutting sheets'))
    d.save(out,deflate=True,garbage=4)
if __name__=='__main__':
    new('Guide.pdf');cover();intro();pilot();foundation();maps();finish();save()
    join('out/Meridian.pdf',[('Guide','Maker’s book'),('Pilot','Pilot • two cutting sheets'),('Base','Base • sixteen tiles'),('Quays','Quays • V to N'),('Bridges','Bridges • M to H'),('Towers','Towers • G to D'),('Observatory','Observatory • C to A'),('Links','Links • 001 to 685'),('Supports','Rear supports • Z01 to Z18')])

