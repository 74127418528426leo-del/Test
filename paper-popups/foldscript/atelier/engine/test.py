from pathlib import Path
from playwright.sync_api import sync_playwright
import os,json
p=Path(__file__).resolve().parent
with sync_playwright()as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM'),args=['--no-sandbox','--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader'])
 a=b.new_page(viewport=dict(width=1050,height=845));err=[]
 a.on('pageerror',lambda e:print('error',e,flush=True)or err.append(e))
 a.on('console',lambda e:print(e.text[:200],flush=True)if e.type=='error'else None)
 a.goto((p/'Card.html').as_uri());a.wait_for_function('window.bookReady||$("err").textContent')
 assert a.evaluate('window.bookReady')
 a.screenshot(path=str(p/'tmp/web.jpg'))
 model=json.loads((p/'garden.json').read_text())
 codes={r['id']for r in model['parts']+model['roofs']+model['banks']['parts']}
 options=a.locator('#locate option').evaluate_all('nodes=>nodes.map(n=>n.value)')
 assert len(options)==1+len(codes) and set(options)==codes|{''}
 a.locator('#locate').select_option('DB1')
 assert 'butterfly' in a.locator('#piece').inner_text()
 a.locator('#locate').select_option('')
 for pos in [(490,198),(470,231),(440,245),(514,258)]:
  a.locator('#view').click(position={'x':pos[0],'y':pos[1]})
  if a.locator('#locate').input_value():break
 print('picked',a.locator('#piece').inner_text())
 assert a.locator('#locate').input_value()
 a.locator('#home').click()
 for t in (180,142,90,28,0.25,0):
  a.locator('#slider').fill(str(t));a.evaluate("draw()");assert a.evaluate("gl.getError()===0") and a.locator('#degrees').text_content()==str(t)+'°'
 for id in ('home','side','backside','bird','peak','sky','halo','flowers','spin','spin','play','play','shut','home'):
  a.locator('#'+id).click()
  print(id,flush=True)
 a.locator('#flowers').click();a.evaluate('draw()');a.screenshot(path=str(p/'tmp/beds.jpg'))
 a.locator('#slider').fill('107');a.evaluate('draw()');a.screenshot(path=str(p/'tmp/beds-fold.jpg'))
 a.locator('#home').click()
 a.set_viewport_size(dict(width=390,height=810));a.evaluate('draw()');a.screenshot(path=str(p/'tmp/phone.jpg'))
 assert not err and a.evaluate('document.body.scrollWidth<=390 && gl.getError()===0')
 print('PASS');b.close()
