"""Validate the standalone reader against the JSON measurements with networking off."""
from pathlib import Path
import json
import shutil
from playwright.sync_api import sync_playwright

docs=[(k,json.loads(Path('evidence/'+k+'.json').read_text())) for k in ('strict','fusion','bpe','prefix')]
whole_set=[json.loads(Path('evidence/'+k+'.json').read_text()) for k in ('generate','vector')]
rows=[(k,doc,row) for k,doc in docs for row in doc['runs']]
binary=shutil.which('google-chrome') or shutil.which('chromium')
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=binary,headless=True,args=['--no-sandbox'])
    for width,height in [(320,700),(390,850),(1280,900)]:
        context=browser.new_context(viewport={'width':width,'height':height},offline=True)
        page=context.new_page()
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(Path('Orchestra-Exact.html').absolute().as_uri())
        assert page.locator('#mode').input_value()=='prefix'
        for idx,whole in enumerate(whole_set):
            page.select_option('#wholeRun',str(idx))
            assert not page.evaluate("document.documentElement.scrollWidth>innerWidth")
            assert page.locator('#wholeData').get_attribute('href').endswith(('generate','vector')[idx]+'.json')
            assert f"{whole['readers']['whole']['effective_speedup']:.2f}×" in page.locator('#wholeGoal').inner_text()
            assert page.locator('#wholebody tr').count()==1+len(whole['readers'])
            assert page.locator('#generateRun').get_attribute('href').endswith(str(whole['run']))
            for reader in whole['readers'].values():
                assert f"{reader['effective_tokens_s']:.2f}" in page.locator('#wholebody').inner_text()
                assert f"{reader['identical']:,}" in page.locator('#raw').inner_text()
        page.screenshot(path=f'preview-exact-{width}.png')
        for locator in page.locator('summary').all():locator.click()
        assert page.locator('#threads option').count()==len(rows)
        for i,(key,doc,row) in enumerate(rows):
            page.select_option('#threads',str(i))
            assert page.locator('#run').get_attribute('href').endswith(str(doc['run']))
            assert page.locator('#record').get_attribute('href').endswith(key+'.json')
            assert doc['cpu'] in page.locator('#cpu').inner_text()
            assert page.locator('#mode option').count()==len(row['results'])
            for mode,r in row['results'].items():
                page.select_option('#mode',mode)
                text=page.locator('#metrics').inner_text()
                archive=doc['archives'][r['archive']]
                assert archive['sha256'] in page.locator('#hash').inner_text()
                assert f"{archive['size']/1e6:.2f} MB" in text
                assert f"{r['generated_s']:.2f} tokens/s" in text
                assert f"{r['peak_kib']/1024:.2f} MiB" in text
                assert page.locator('#timings tr').count()==8
                assert f"{r['scores']['identical']+r['continuation']['identical']:,}" in page.locator('#proof').inner_text()
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                assert not page.locator("table,article,select,code").evaluate_all(
                    'items=>items.some(t=>t.getBoundingClientRect().right>innerWidth)')
        assert not errors,errors
        print('Validated measurements and layout at',width,'pixels')
        context.close()
    browser.close()
