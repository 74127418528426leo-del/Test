from pose import *
import base64,html
binary=lambda b:base64.b64encode(b).decode()
def input_data():
 payload=[];nodes=[]
 v=0
 for name,j,t,q,u in [*pieces(),*boards(),*lively()]:
  xy=np.c_[u,np.ones_like(u)if t=='Edge'else np.zeros_like(u)]
  payload.append(np.c_[q,xy]);nodes.append([name,j,t,v,len(q)])
  v+=len(q)
 for r in data['roofs']:
  q,xy=cape(r);payload.append(np.c_[q,xy]);nodes.append([r['id'],3,'Spire',v,6]);v+=6
 a=np.array(np.vstack(payload),dtype='<f4')
 vv=a.tobytes()
 record=dict(key=key,objects=nodes,count=len(a))
 (root/'panels.json').write_text(json.dumps(record,separators=(',',':')))
 (root/'panels.bin').write_bytes(vv)
 return record,vv
def web():
 rec,b=input_data()
 from book import idx
 rec['sheets']=idx
 rec['where']={}
 for r in beds:
  side='Left'if r['side']<0 else'Right'
  label='flower bank'if r['kind']=='bed'else('lily pad'if r['motif']=='pad'else r['motif']+' butterfly')
  loc=' · '+str(18*r['ch'])+' mm out'if r['kind']=='bed'else ' · '+str(r['h'])+' mm high'
  rec['where'][r['id']]=side+' '+label+loc
 for r in data['roofs']:rec['where'][r['id']]='Roof '+r['id'][:3]+' · '+('far' if r['far']else'near')+' half'
 for r in parts:
  rec['where'][r['id']]=('Link R%02d to R%02d · tick %d'%(r['i'],r['i']+1,r['row']))if r['kind']=='B'else('Left anchor' if r['id']=='L00'else 'Right anchor' if r['id']=='R00'else 'Continuous rib · tick '+str(r['row'])+' on L00')
 rec['vertices']=binary(b)
 rec['tex']={k:binary((root/'art'/(k+'.jpg')).read_bytes())for k in ('Spire','Forms','Flora','Jacket','Colophon','Spread')}
 rec['outline']=np.round(hull(),4).tolist()
 a=(root/'viewer.tpl').read_text().replace('@@DATA@@',json.dumps(rec,separators=(',',':'))).replace('@@SHADERS@@',(root/'shaders.js').read_text()).replace('@@JS@@',(root/'interactive.js').read_text())
 tags=dict(TITLE=cfg['title'],SUBTITLE=cfg['subtitle'],STYLE=cfg['density'].title(),
           FRONT=cfg['foreground'].title(),ROOFS=len(data['roofs']),COUNT=len(idx),LINKS=sum(r['kind']=='B'for r in parts))
 for k,value in tags.items():a=a.replace('@@'+k+'@@',html.escape(str(value)))
 (root/'Card.html').write_text(a)
if __name__=='__main__':
 if (root/'viewer.tpl').exists():web()
 else:input_data()
