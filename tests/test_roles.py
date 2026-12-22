import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
import server,reader,qa_auth,tempfile,json,threading,http.cookiejar,urllib.request as u
from pathlib import Path
with tempfile.TemporaryDirectory() as tmp:
 qa_auth.account=Path(tmp)/'test'
 def start(handler):
  app=server.ThreadingHTTPServer(('127.0.0.1',0),handler)
  threading.Thread(target=app.serve_forever,daemon=True).start()
  return 'http://127.0.0.1:'+str(app.server_port)
 a,b=start(server.Handler),start(reader.Reader)
 def client():return u.build_opener(u.HTTPCookieProcessor(http.cookiejar.CookieJar()))
 x,y=client(),client()
 def call(c,url,d=None,status=200):
  try:r=c.open(u.Request(url,None if d is None else json.dumps(d).encode(),{'X-Studio':'1','X-QA':'1'}))
  except u.HTTPError as ex:r=ex
  assert r.status==status,(url,r.status,status)
  if d is not None and status==200:return json.load(r)
 one=dict(name='one',password='demo12345');two=dict(name='two',password='demo12345')
 call(x,b+'/setup',one)
 assert call(x,b+'/session',{})['user']['role']=='admin'
 call(x,a+'/studio');assert 'model' in call(x,a+'/studio',{})
 call(x,a+'/accounts',dict(action='create',**two))
 call(y,b+'/login',two)
 assert call(y,b+'/session',{})['user']['role']=='reader'
 call(y,a+'/studio',None,403)
 for path in ['/studio','/accounts','/enterprise','/demo','/model']:call(y,a+path,{},403)
 call(x,a+'/accounts',dict(action='role',name='two',role='admin'))
 call(y,b+'/session',{},401)
 call(y,b+'/login',two);call(y,a+'/studio')
 call(y,a+'/signout',{},204);call(y,b+'/session',{},401)
 print('SSO OK')
