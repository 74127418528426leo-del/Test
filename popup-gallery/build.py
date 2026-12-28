#!/usr/bin/env python3
"""Build the static Fold & Story gallery. Requires Python 3 and pandoc."""
from pathlib import Path
from urllib.parse import quote, urlsplit, urlunsplit, unquote
from html import escape
from html.parser import HTMLParser
import json, posixpath, subprocess

ROOT=Path(__file__).resolve().parent
CAT=json.loads((ROOT/'catalog.json').read_text())
REPO='74127418528426leo-del/Test'
REF='6fcaa38b88c66e79d355957245894e96eded6c22'
E=escape
def urlpath(p): return quote(str(p),safe='/')
def write(p,s):
 p=ROOT/p
 p.parent.mkdir(parents=True,exist_ok=True)
 p.write_text(s,encoding='utf-8')
def media(c,p):
 return 'media/'+c['slug']+'/'+next((f['name'] for f in c['media'] if f['path']==p),posixpath.basename(p))
def notes(c,p):
 return 'notes/'+c['slug']+'/'+posixpath.basename(p).replace('.md','.html')
media_map={}
doc_map={}
for c in CAT:
 for f in c['media']: media_map.setdefault(f['path'],media(c,f['path']))
 for p in c['docpaths']: doc_map.setdefault(p,notes(c,p))
def rel(target, page): return urlpath(posixpath.relpath(target,posixpath.dirname(page) or '.'))
def srcurl(p,raw=False):
 return ('https://raw.githubusercontent.com/' if raw else 'https://github.com/')+REPO+('/' if raw else '/blob/')+REF+'/'+urlpath(p)
def link(href,page,label,cls='',extra=''):
 return '<a'+(' class="'+cls+'"' if cls else '')+' href="'+E(href,quote=True)+'" '+extra+'>'+E(label)+'</a>'
logo='''<svg class="logo" viewBox="0 0 44 44" aria-hidden="true"><path d="M4 31 21 38 40 29 23 22Z M4 31V15L22 22 40 13v16M22 22v16M22 22V8l8 4v6"/><path class="spark" d="m11 5 1.3 4.2L16.5 11l-4.2 1.5L11 17l-1.5-4.5L5 11l4.5-1.8Z"/></svg>'''
def header(page):
 home=rel('index.html',page); guide=rel('making-guide.html',page)
 return f'''<a class="skip" href="#main">Skip to content</a><header class="top"><div class="wrap nav"><a class="brand" href="{home}">{logo}<span>Fold <i>&amp;</i> Story<small>Paper pop-up atelier</small></span></a><nav aria-label="Main navigation"><a href="{home}#collection">Collection</a><a href="{guide}">Making guide</a><a href="https://github.com/{REPO}/tree/{REF}/paper-popups">GitHub ↗</a></nav></div></header>'''
def footer(page):
 return f'''<footer><div class="wrap foot"><div><b>Fold &amp; Story</b><p>A digital collection of paper engineering projects.</p></div><div>{link(rel('index.html',page),page,'Collection')} · {link(rel('making-guide.html',page),page,'Making guide')} · <a href="https://github.com/{REPO}/tree/{REF}/paper-popups">Source archive ↗</a></div></div></footer>'''
def shell(page,title,body,desc='A gallery of printable paper pop-up cards and folding simulations.'):
 return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="description" content="{E(desc,quote=True)}"><title>{E(title)} · Fold &amp; Story</title><link rel="icon" href="{rel('mark.svg',page)}" type="image/svg+xml"><link rel="stylesheet" href="{rel('site.css',page)}"><script defer src="{rel('site.js',page)}"></script></head><body>{header(page)}<main id="main">{body}</main>{footer(page)}</body></html>'''
def pic(c,page,cls='',eager=False):
 if c['preview']:
  return f'<img class="{cls}" src="{rel(media(c,c["preview"]),page)}" alt="{E(c["title"])} paper model" loading="{"eager" if eager else "lazy"}">'
 return f'<img class="{cls}" src="{rel("workshop.svg",page)}" alt="Illustration of folding mechanisms">'
def card(c,page):
 return f'''<article class="tile" data-category="{E(c['category'])}" data-search="{E((c['title']+' '+c['category']+' '+c['description']).lower(),quote=True)}"><a class="tile-link" href="{rel('cards/'+c['slug']+'/index.html',page)}"><div class="tile-image">{pic(c,page)}</div><div class="tile-body"><span class="tag">{E(c['category'])}</span><h3>{E(c['title'])}</h3><p>{E(c['description'])}</p><span class="tile-action">Explore kit <span aria-hidden="true">↗</span></span></div></a></article>'''
def label(f):
 n=posixpath.basename(f)
 return n.rsplit('.',1)[0].replace('_',' ').replace('-',' ')
def assetlink(c,f,page,title=None,cls='',extra=''):
 return link(rel(media(c,f),page),page,title or label(f),cls,extra)
class Rewrite(HTMLParser):
 def __init__(self,origin,page):
  super().__init__(convert_charrefs=False);self.origin=origin;self.page=page;self.out=[];self.block=0
 def transform(self,v,image=False):
  u=urlsplit(v)
  if u.scheme or u.netloc or not u.path or u.path.startswith('/'):return v
  path=posixpath.normpath(posixpath.join(posixpath.dirname(self.origin),unquote(u.path)))
  if path in media_map: dst=rel(media_map[path],self.page)
  elif path in doc_map: dst=rel(doc_map[path],self.page)
  else: dst=srcurl(path,raw=image)
  return urlunsplit((*urlsplit(dst)[:3],u.query,u.fragment))
 def handle_starttag(self,t,attrs):
  if t in ('script','style','iframe','object'):self.block+=1;return
  if self.block:return
  allowed={'a','img','p','div','span','h1','h2','h3','h4','h5','h6','ul','ol','li','strong','em','b','i','code','pre','blockquote','table','thead','tbody','tr','th','td','hr','br','details','summary','sup','sub','dl','dt','dd','section'}
  if t not in allowed:return
  a=[]
  for k,v in attrs:
   if v is None:continue
   if k in ('href','src') and t in ('a','img'):
    v=self.transform(v,t=='img')
    if urlsplit(v).scheme not in ('','https','http','mailto'):continue
   elif k not in ('id','alt','title','colspan','rowspan'):continue
   a.append(' '+k+'="'+E(v,quote=True)+'"')
  if t=='img':a.append(' loading="lazy"')
  self.out.append('<'+t+''.join(a)+'>')
 def handle_endtag(self,t):
  if t in ('script','style','iframe','object') and self.block:self.block-=1;return
  if not self.block and t in {'a','p','div','span','h1','h2','h3','h4','h5','h6','ul','ol','li','strong','em','b','i','code','pre','blockquote','table','thead','tbody','tr','th','td','details','summary','sup','sub','dl','dt','dd','section'}:self.out.append('</'+t+'>')
 def handle_data(self,d):
  if not self.block:self.out.append(E(d,quote=False))
 def handle_entityref(self,n):
  if not self.block:self.out.append('&'+n+';')
 def handle_charref(self,n):
  if not self.block:self.out.append('&#'+n+';')
def build():
 page='index.html';feature=CAT[0]
 cats=['All','Scripture','Cities & places','Transport','Romance','Earlier editions','Workshop']
 filters=''.join(f'<button type="button" data-filter="{E(x,quote=True)}" aria-pressed="{str(x=="All").lower()}">{E(x)}</button>' for x in cats)
 body=f'''<section class="hero"><div class="wrap hero-grid"><div class="hero-copy"><p class="eyebrow light">The paper pop-up collection</p><h1>Stories that rise<br>from paper.</h1><p class="lead">Explore paper scenes with illustrated patterns or create a new mechanism in <a href="foldscript/index.html#lab" style="color:inherit;text-decoration:underline;text-underline-offset:4px">Motion Lab ↗</a>. Open <a href="foldscript-v5/index.html" style="color:inherit;text-decoration:underline;text-underline-offset:4px">The Orchard of Light · V5 ↗</a> or visit the <a href="foldscript-v4/index.html" style="color:inherit;text-decoration:underline;text-underline-offset:4px">V4 archive ↗</a>.</p><div class="actions">{link('#collection',page,'Browse the collection','btn gold')}{link('foldscript/index.html',page,'Open FoldScript Studio ↗','btn outline')}</div></div><a class="hero-art" href="cards/bethlehem-night/index.html">{pic(feature,page,eager=True)}<span class="feature-label"><b>Featured</b> The Birth in Bethlehem</span></a></div></section>
 <section class="wrap collection" id="collection"><div class="section-head"><div><p class="eyebrow">The archive</p><h2>Explore the collection</h2></div><p class="muted">Print files · Guides · Motion studies</p></div><div class="tools"><div class="filters" aria-label="Filter by collection">{filters}</div><label class="search"><span class="sr">Search kits</span><input type="search" id="search" placeholder="Search kits…"></label></div><p id="result-count" class="result" aria-live="polite">{len(CAT)} entries</p><div class="tiles">{''.join(card(c,page) for c in CAT)}</div><p id="empty" hidden>No kits match your search. Try another term or filter.</p></section>'''
 write(page,shell(page,'Paper Pop-Up Gallery',body))
 for c in CAT:
  page='cards/'+c['slug']+'/index.html'
  guides=[f for f in c['media'] if f['name'].lower().endswith('.pdf') and ('guide' in f['name'].lower())]
  pdfs=[f for f in c['media'] if f['name'].lower().endswith('.pdf') and f['path']!=c['guide'] and f not in guides]
  vids=[f for f in c['media'] if f['name'].lower().endswith('.mp4') and f['path']!=c['video']]
  extras=[f for f in c['media'] if f['name'].lower().endswith(('.zip','.csv','.html'))]
  readme=next((p for p in c['docpaths'] if p.endswith('/README.md')),None)
  source=f'https://github.com/{REPO}/tree/{REF}/'+urlpath(c['source'])
  primary=assetlink(c,c['guide'],page,'Open illustrated guide','btn gold','target="_blank" rel="noopener"') if c['guide'] else (link(rel(notes(c,next(p for p in c['docpaths'] if p.endswith('/Guide.md'))),page),page,'Open practice guide','btn gold'))
  video=''
  if c['video']:
   video=f'''<section class="panel"><h2>Watch the fold</h2><video controls playsinline preload="none" poster="{rel(media(c,c['preview']),page)}" src="{rel(media(c,c['video']),page)}">Your browser does not support video. {assetlink(c,c['video'],page,'Open the video')}</video><p class="muted">Digital motion study. Physical testing varies by kit.</p>{''.join('<p>'+assetlink(c,f['path'],page,'Additional video · '+label(f['path']))+'</p>' for f in vids)}</section>'''
   if c['slug']=='john-3-16':
    video=f'''<section class="panel"><h2>Watch the fold</h2><video controls playsinline preload="metadata" poster="{rel(media(c,c['preview']),page)}"><source src="{rel(media(c,c['video']),page)}" type="video/mp4">Your browser does not support video.</video><p>{assetlink(c,c['video'],page,'Open compatible MP4','btn dark-outline','target="_blank" rel="noopener"')}</p><p class="muted">Digital motion study. Physical testing varies by kit.</p></section>'''
  else:
   video='<section class="panel"><h2>Watch the source tutorial</h2><p>This is a practice workbook. The referenced tutorial is available on YouTube.</p><a href="https://www.youtube.com/watch?v=ygD5HWYFy44">Open tutorial ↗</a></section>'
  if c['slug']=='john-3-16':
   tutor='media/john-3-16/Step_by_Step.mp4'
   captions='media/john-3-16/Step_by_Step.vtt'
   chapterpage='tutorials/john-3-16/index.html'
   video=f'''<section class="panel"><h2>Step-by-step assembly</h2><p>Follow the narrated 15-part tutorial with diagrams and on-screen captions.</p><video controls playsinline preload="metadata" poster="{rel(media(c,c['preview']),page)}"><source src="{rel(tutor,page)}" type="video/mp4"><track kind="captions" src="{rel(captions,page)}" srclang="en" label="English"></video><p>{link(rel(tutor,page),page,'Open tutorial MP4','btn dark-outline','target="_blank" rel="noopener"')} {link(rel(chapterpage,page),page,'Chapters and transcript','btn dark-outline')}</p><p class="muted">Digital assembly diagrams. Make a plain-paper trial to check closure.</p></section>''' + video
  def listfiles(fs):
   return '<ul class="file-list">'+''.join('<li>'+assetlink(c,f['path'],page,label(f['path']),'','target="_blank" rel="noopener"')+' <small>'+str(max(1,round(f['size']/1024)))+' KB</small></li>' for f in fs)+'</ul>'
  noteitems=''.join('<li>'+link(rel(notes(c,p),page),page,posixpath.basename(p).replace('.md','').replace('_',' '))+'</li>' for p in c['docpaths'])
  body=f'''<div class="wrap detail"><div class="crumb">{link(rel('index.html',page)+'#collection',page,'← Collection')}</div><section class="detail-hero"><div><span class="tag">{E(c['category'])}</span><h1>{E(c['title'])}</h1><p class="lead">{E(c['description'])}</p><div class="actions">{primary}{link(source,page,'Source folder ↗','btn dark-outline')}</div></div><div class="detail-art">{pic(c,page,eager=True)}</div></section><div class="detail-grid"><div>{video}<section class="panel"><h2>Making notes</h2><p>Read the original instructions and engineering notes for this edition.</p><ul class="file-list">{noteitems}</ul></section></div><aside><section class="panel"><h2>Print &amp; build</h2><p>Check the scale bar and paper settings in the guide before printing.</p>{listfiles(pdfs+guides)}{('<h3>Additional files</h3>'+listfiles(extras)) if extras else ''}</section></aside></div></div>'''
  write(page,shell(page,c['title'],body,c['description']))
  for p in c['docpaths']:
   page=notes(c,p)
   source_text=(ROOT/'source-docs'/p).read_text()
   html=subprocess.run(['pandoc','-f','gfm','-t','html'],input=source_text,text=True,capture_output=True,check=True).stdout
   rw=Rewrite(p,page);rw.feed(html)
   body=f'<article class="wrap prose"><div class="crumb">{link(rel("cards/"+c["slug"]+"/index.html",page),page,"← "+c["title"])}</div><p class="eyebrow">Original making notes</p>'+''.join(rw.out)+f'<p class="source-link">{link(srcurl(p),page,"View original on GitHub ↗")}</p></article>'
   write(page,shell(page,c['title']+' · '+posixpath.basename(p),body))
 page='tutorials/john-3-16/index.html'
 chapters=json.loads((ROOT/'media/john-3-16/Chapters.json').read_text())
 items=''
 for ch in chapters:
  t=ch['seconds'];stamp=f'{int(t)//60}:{int(t)%60:02d}'
  items+=f'<li><h2><button type="button" class="chapter-seek" data-seek="{t}">{stamp} · {E(ch["title"])}</button></h2><p>{E(ch["text"])}</p></li>'
 body=f'''<article class="wrap prose"><div class="crumb">{link(rel("cards/john-3-16/index.html",page),page,"← The Gift of Everlasting Life")}</div><p class="eyebrow">Assembly workshop</p><h1>Video chapters and transcript</h1><video id="tutorial-video" controls playsinline preload="metadata" src="{rel("media/john-3-16/Step_by_Step.mp4",page)}"><track kind="captions" src="{rel("media/john-3-16/Step_by_Step.vtt",page)}" srclang="en" label="English"></video><p class="notice">The diagrams and fold motion are digital. Test the kit in plain paper before using cardstock.</p><ol class="steps">{items}</ol><script>document.querySelectorAll("[data-seek]").forEach(b=>b.addEventListener("click",()=>{{const v=document.getElementById("tutorial-video");v.currentTime=Number(b.dataset.seek);v.scrollIntoView({{behavior:"smooth",block:"center"}});v.play().catch(()=>{{}});}}));</script></article>'''
 write(page,shell(page,'John 3:16 assembly tutorial',body))
 page='making-guide.html'
 body='''<article class="wrap prose"><p class="eyebrow">Getting started</p><h1>Making a paper pop-up</h1><p class="lead">Start with a kit’s own guide. Each design has its own scale, materials and fold sequence.</p><ol class="steps"><li><h2>Choose a kit</h2><p>Open its page to watch the digital fold and read its illustrated instructions. Larger builds may include a pilot sheet.</p></li><li><h2>Check the print scale</h2><p>Use the paper size and actual-size setting specified in the guide. Measure the calibration bar before cutting. Disable fit-to-page scaling.</p></li><li><h2>Score, cut and sort</h2><p>Follow the guide’s line legend. Score folds before cutting, keep the tabs attached and label the pieces. Use a cutting mat when working with a craft knife.</p></li><li><h2>Assemble and test</h2><p>Dry-fit joints, glue in the order shown, and allow them to dry. Open slowly. Some editions include hand-fitted pieces that must be removed before closing.</p></li></ol><p class="notice">The animations are digital simulations. Physical closure and paper behavior require a real test.</p><p><a class="btn gold" href="index.html#collection">Browse kits</a></p></article>'''
 write(page,shell(page,'Making guide',body))
if __name__=='__main__':build()
