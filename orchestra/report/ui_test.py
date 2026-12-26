from pathlib import Path
import shutil
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=shutil.which("google-chrome"),headless=True,args=["--no-sandbox"])
 for width,height in [(390,850),(1280,940),(320,700)]:
  page = browser.new_page(viewport={"width":width,"height":height})
  errors=[]
  page.on("pageerror",lambda e: errors.append(str(e)))
  page.goto(Path("Orchestra-Results.html").absolute().as_uri())
  assert page.locator(".choice").count()==5
  assert page.locator(".char").first.inner_text()=="n"
  page.screenshot(path=f"preview-{width}.png",full_page=True)
  page.locator("#tight").click()
  assert page.locator(".char").first.inner_text()=="c"
  page.locator("#medium").click()
  page.locator(".choice").first.click()
  assert page.locator("#sample").input_value().endswith("mornin")
  page.locator("#back").click()
  assert page.locator("#sample").input_value().endswith("morni")
  page.fill("#sample","")
  assert page.locator(".choice").count()==0
  page.fill("#sample","The river")
  assert page.locator(".choice").count()==5
  page.click("#reset")
  page.locator("summary").first.click()
  w=page.evaluate('document.body.scrollWidth')
  print(width,w,len(errors),page.locator('.results').count())
  assert w<=width and not errors
  assert not page.locator("table").evaluate_all("tables=>tables.some(t=>t.getBoundingClientRect().right>innerWidth)")
  page.close()
 browser.close()
