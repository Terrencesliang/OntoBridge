from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from pathlib import Path
import threading
lock=threading.Lock()
import json,secrets,hashlib,os
from paths import ROOT, FRONTEND, FIXTURES
os.chdir(ROOT)
import qa_auth
db=Path('model.json')
if not db.exists(): db.write_bytes((FIXTURES/'seed.json').read_bytes())
def rev():return hashlib.sha256(db.read_bytes()).hexdigest()
def valid(d):
 t,r,f=d['types'],d['rels'],d['facts']
 def good(x):return isinstance(x,str) and 0<len(x.strip())<=5000
 return (isinstance(t,list) and t[0]=='产品' and all(map(good,t)) and len(t)==len(set(t))
 and isinstance(r,dict) and all(good(k) and v in t for k,v in r.items())
 and isinstance(f,list) and all(isinstance(row,list) and len(row)==4 and all(map(good,row)) and row[1] in r for row in f)
 and len({tuple(row[:3]) for row in f})==len(f))
import lab,studio
class Handler(BaseHTTPRequestHandler):
 def reply(self,b=b'ok',mime='text/plain'):
  self.send_response(200)
  self.send_header('Content-Type',mime+'; charset=utf-8')
  self.send_header('Cache-Control','no-store')
  self.send_header('X-Frame-Options','DENY')
  self.end_headers()
  self.wfile.write(b)
 def allowed(self):
  user=qa_auth.identity(self)
  if user and user['role']=='admin':return True
  if self.command=='GET' and not user:
   self.send_response(302)
   self.send_header('Location','http://127.0.0.1:18747/login')
   self.send_header('Cache-Control','no-store')
   self.end_headers()
  else:self.send_error(403 if user else 401)
  return False
 def do_GET(self):
  if self.path!='/lab' and not self.allowed():return

  if self.path=='/guide.js':return self.reply((FRONTEND / 'admin' / 'guide.js').read_bytes(),'application/javascript')
  if self.path=='/hub.js':return self.reply((FRONTEND / 'admin' / 'hub.js').read_bytes(),'application/javascript')
  if self.path=='/workspace.js':return self.reply((FRONTEND / 'admin' / 'workspace.js').read_bytes(),'application/javascript')

  if self.path=='/studio':return self.reply((FRONTEND / 'admin' / 'studio.html').read_bytes(),'text/html')
  if self.path=='/sample.xlsx':return self.reply(Path('sample.xlsx').read_bytes(),'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

  if self.path=='/lab':
   self.send_response(302)
   self.send_header('Location','http://127.0.0.1:18747/')
   self.end_headers()
   return
  if self.path in ['/practice','/lab/admin']:return self.reply((FRONTEND / 'examples' / 'lab.html').read_bytes(),'text/html')
  if self.path=='/analysis.js':return self.reply((FRONTEND / 'examples' / 'analysis.js').read_bytes(),'application/javascript')
  if self.path=='/demo':return self.reply(json.dumps(lab.snapshot()).encode(),'application/json')

  if self.path in ['/','/admin']:return self.reply((FRONTEND / 'examples' / 'index.html').read_bytes(),'text/html')
  if self.path=='/model':return self.reply(json.dumps(dict(data=json.loads(db.read_bytes()),rev=rev())).encode(),'application/json')
  self.send_error(404)
 def do_POST(self):
  if not self.allowed():return
  if self.headers.get('X-Studio')!='1':return self.send_error(403)
  if 'X-Space' in self.headers:return self.reply(json.dumps({'error':'平台已合并，请刷新页面'}).encode(),'application/json')
  if self.path=='/signout':
   with qa_auth.lock:qa_auth.sessions.pop(qa_auth.sid(self),None)
   self.send_response(204)
   self.send_header('Set-Cookie','qa_session=; Max-Age=0; Path=/; HttpOnly; SameSite=Strict')
   self.end_headers()
   return
  if self.path=='/accounts':
   try:
    n=int(self.headers['Content-Length'])
    if not 0<n<8192:raise ValueError('输入过长')
    obj=qa_auth.manage(self,json.loads(self.rfile.read(n)))
   except Exception as ex:obj={'error':str(ex) if isinstance(ex,ValueError) else '请求无效'}
   return self.reply(json.dumps(obj).encode(),'application/json')

  if self.path=='/enterprise':
   try:
    n=int(self.headers['Content-Length'])
    if not 0<n<=10000000:raise ValueError('请求太长')
    import enterprise
    req=json.loads(self.rfile.read(n))
    if req.get('action')=='ask':return self.send_error(404)
    result=enterprise.dispatch(req)
   except ValueError as e:result={'error':str(e)}
   except Exception:result={'error':'无法执行，请检查配置和输入'}
   return self.reply(json.dumps(result).encode(),'application/json')

  with lock:self.save()
 def save(self):
  if self.path=='/studio':
   try:
    n=int(self.headers['Content-Length'])
    if not 0<n<=10000000:raise ValueError('文件或模型超过 10 MB')
    result=studio.api(self.rfile.read(n),self.headers.get('X-Format'))
   except ValueError as e:result={'error':str(e)}
   except Exception:result={'error':'文件格式或模型结构无效'}
   return self.reply(json.dumps(result).encode(),'application/json')

  if self.path=='/demo':
   try:
    n=int(self.headers['Content-Length'])
    if not 0<n<10000:raise ValueError()
    lab.build(json.loads(self.rfile.read(n)))
   except Exception:return self.send_error(400)
   return self.reply()

  if self.path!='/model':return self.send_error(403)
  if self.headers.get('X-Revision')!=rev():return self.send_error(409)
  try:
   n=int(self.headers['Content-Length'])
   if not 0<n<5000000:raise ValueError
   d=json.loads(self.rfile.read(n))
   if not valid(d):raise ValueError
  except Exception:return self.send_error(400)
  Path('model.tmp').write_text(json.dumps(d,ensure_ascii=False,indent=1),encoding='utf8')
  Path('model.tmp').replace(db)
  self.reply()
if __name__=='__main__':
 import demo_init
 import reader
 import datahub
 datahub.start()
 reader.start()
 print('Studio 18746 | Reader 18747')
 ThreadingHTTPServer(('127.0.0.1',18746),Handler).serve_forever()

