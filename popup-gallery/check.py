#!/usr/bin/env python3
"""Validate the generated gallery and its media references before publishing."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit,unquote
import json,posixpath
root=Path(__file__).resolve().parent
cat=json.loads((root/'catalog.json').read_text())
virtual={'media/'+c['slug']+'/'+f['name'] for c in cat for f in c['media']}
class Links(HTMLParser):
 def __init__(self):super().__init__();self.links=[]
 def handle_starttag(self,t,attrs):
  for k,v in attrs:
   if k in ('href','src','poster') and v:self.links.append(v)
errors=[]
for p in root.rglob('*.html'):
 if 'source-docs' in p.parts:continue
 parser=Links();parser.feed(p.read_text())
 for v in parser.links:
  u=urlsplit(v)
  if u.scheme or u.netloc or not u.path or u.path.startswith('/'):continue
  target=posixpath.normpath(posixpath.join(p.relative_to(root).parent.as_posix(),unquote(u.path)))
  if target not in virtual and not (root/target).is_file():
   errors.append((p.relative_to(root).as_posix(),v,target))
for c in cat:
 assert (root/'cards'/c['slug']/'index.html').exists()
 if c['video']:assert any(f['path']==c['video'] for f in c['media'])
 if c['guide']:assert any(f['path']==c['guide'] for f in c['media'])
print('Entries:',len(cat),'Media references:',len(virtual),'Broken local links:',len(errors))
for e in errors[:30]:print(*e)
if errors:raise SystemExit(1)
