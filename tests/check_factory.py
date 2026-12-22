import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
import server,reader,qa_auth,threading,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
with tempfile.TemporaryDirectory() as tmp,sync_playwright() as pw:
 qa_auth.account=Path(tmp)/'test'
 def start(handler):
  a=server.ThreadingHTTPServer(('127.0.0.1',0),handler)
  threading.Thread(target=a.serve_forever,daemon=True).start()
  return 'http://127.0.0.1:'+str(a.server_port)
 a,b=start(server.Handler),start(reader.Reader)
 browser=pw.chromium.launch(channel='msedge',headless=True)
 p=browser.new_page()
 p.set_default_timeout(4000)
 p.on('pageerror',lambda e:print('ERROR',e))
 p.goto(b)
 for k,v in [('username','demo'),('pw','temporary-pass'),('again','temporary-pass')]:p.fill('#'+k,v)
 p.click('#go');p.wait_for_selector('#avatar');p.goto(a+'/studio')
 p.wait_for_selector('#dashboard .entry')
 assert p.locator('#spacePicker').count()==0
 assert p.locator('#dashboard .entry').count()==21
 p.click('#topics button')
 for i in range(6):
  p.locator('#topicMenu button').nth(i).click()
  print(p.locator('[id^="card"]:visible').count())
 p.goto(b+'/#factory')
 p.wait_for_selector('#ideas button')
 assert p.locator('#spacePicker').count()==0
 assert '费用' in p.inner_text('#scope') and '生产工单' in p.inner_text('#scope')
 print('QA OK')
 browser.close()
