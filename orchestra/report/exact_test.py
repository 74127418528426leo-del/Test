"""Validate the standalone reader against the JSON measurements with networking off."""
from pathlib import Path
import json
import shutil
from playwright.sync_api import sync_playwright

doc=json.loads(Path('evidence/strict.json').read_text())
binary=shutil.which('google-chrome') or shutil.which('chromium')
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=binary,headless=True,args=['--no-sandbox'])
    for width,height in [(320,700),(390,850),(1280,900)]:
        context=browser.new_context(viewport={'width':width,'height':height},offline=True)
        page=context.new_page()
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(Path('Orchestra-Exact.html').absolute().as_uri())
        assert page.locator('#mode').input_value()=='bf16'
        page.screenshot(path=f'preview-exact-{width}.png')
        for locator in page.locator('summary').all():locator.click()
        assert page.locator('#run').get_attribute('href').endswith(str(doc['run']))
        for i,row in enumerate(doc['runs']):
            page.select_option('#threads',str(i))
            assert page.locator('#mode option').count()==len(row['results'])
            for mode,r in row['results'].items():
                page.select_option('#mode',mode)
                text=page.locator('#metrics').inner_text()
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
