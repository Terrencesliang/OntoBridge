import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
import reader,qa_auth,tempfile,threading,enterprise
from pathlib import Path
from playwright.sync_api import sync_playwright
with tempfile.TemporaryDirectory() as tmp,sync_playwright() as pw:
 qa_auth.account=Path(tmp)/'account'
 enterprise.plan=lambda v,q:dict(table=20,column=2,group=1,op='sum')
 app=reader.ThreadingHTTPServer(('127.0.0.1',0),reader.Reader)
 threading.Thread(target=app.serve_forever,daemon=True).start()
 browser=pw.chromium.launch(channel='msedge',headless=True)
 p=browser.new_page();p.set_default_timeout(3000);p.on('pageerror',lambda e:print('ERROR',e))
 p.goto('http://127.0.0.1:'+str(app.server_port))
 for k,v in [('username','demo'),('pw','temporary-pass'),('again','temporary-pass')]:p.fill('#'+k,v)
 p.click('#go');p.fill('#q','费用按申请人分组');p.click('#send')
 for i in [0,2,3,1]:p.locator('.actions button').nth(i).click()
 node=p.locator('[data-idx="1"]')
 node.click();p.wait_for_selector('.inspector dl')
 print(p.inner_text('.inspector'))
 a=node.bounding_box();p.mouse.move(a['x']+30,a['y']+25);p.mouse.down();p.mouse.move(a['x']+80,a['y']+25,steps=4);p.mouse.up()
 assert node.bounding_box()['x']>a['x']+40
 old=p.inner_text('.scale');p.click('button[title="放大"]');assert p.inner_text('.scale')!=old
 print('ok')
 browser.close()

