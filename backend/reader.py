from paths import FRONTEND
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from pathlib import Path
import secrets,json,sqlite3,threading
from contextlib import closing
import enterprise,studio
import qa_auth
import hmac
graph_secret=secrets.token_bytes(32)
def ticket(handler,v,name,pk):
 data=json.dumps([qa_auth.sid(handler),v,name,pk]).encode()
 return hmac.digest(graph_secret,data,'sha256').hex()
def published():
 with closing(sqlite3.connect(Path(studio.DB).resolve().as_uri()+'?mode=ro',uri=True)) as c:
  row=c.execute('select version,body from workspace where id=1').fetchone()
 if not row:raise ValueError('暂无已发布数据')
 v,s=row
 m=json.loads(s)
 ids={i:t for i,t in enumerate(m['tables']) if t.get('published') is True}
 ix={j:i for i,j in enumerate(ids)}
 return v,dict(tables=list(ids.values()),edges=[[ix[a],k,r,ix[b]] for a,k,r,b in m['edges'] if a in ids and b in ids])
class Reader(BaseHTTPRequestHandler):
 def send(self,data,kind='application/json',code=200):
  self.send_response(code)
  self.send_header('Content-Type',kind+'; charset=utf-8')
  self.send_header('Cache-Control','no-store')
  self.send_header('X-Frame-Options','DENY')
  if hasattr(self,'session_cookie'):self.send_header('Set-Cookie',self.session_cookie)
  self.end_headers()
  self.wfile.write(data if isinstance(data,bytes) else json.dumps(data).encode())
 def do_GET(self):
  if self.path not in ('/','/login'):return self.send_error(404)
  logged=qa_auth.active(self)
  if logged!=(self.path=='/'):
   self.send_response(302)
   self.send_header('Location','/' if logged else '/login')
   self.send_header('Cache-Control','no-store')
   self.end_headers()
   return
  if logged:return self.send((FRONTEND / 'chat' / 'chat.html').read_bytes(),'text/html')
  return self.send((FRONTEND / 'chat' / 'login.html').read_text(encoding='utf-8-sig').replace('IS_SETUP',str(not qa_auth.account.exists()).lower()).encode(),'text/html')
 def do_POST(self):
  if self.headers.get('X-QA')!='1':return self.send({'error':'请求无效'},code=403)
  if self.path in ('/login','/setup','/logout'):return qa_auth.authenticate(self)
  if self.path not in ('/ask','/session','/record'):return self.send_error(404)
  if not qa_auth.active(self):return self.send({'error':'请重新登录'},code=401)
  try:
   v,m=published()
   if self.path=='/session':return self.send(dict(user=qa_auth.identity(self),version=v,names=[t['name'] for t in m['tables']]))
   if not m['tables']:raise ValueError('管理员尚未发布对象')
   n=int(self.headers['Content-Length'])
   if not 0<n<24000:raise ValueError('问题过长')
   req=json.loads(self.rfile.read(n))
   if self.path=='/record':
    if req['version']!=v:raise ValueError('模型已更新，请重新提问。')
    name,pk=req['node']
    if not hmac.compare_digest(req['ticket'],ticket(self,v,name,pk)):return self.send({'error':'此记录不在当前回答中'},code=403)
    for obj in m['tables']:
     if obj['name']==name:
      for row in obj['rows']:
       if row[obj['pk']]==pk:return self.send(dict(cols=obj['cols'],row=row))
    return self.send({'error':'记录已不可用'},code=404)
   qs=req['questions']
   if not isinstance(qs,list) or not 1<=len(qs)<=4 or not all(isinstance(q,str) and 0<len(q)<=500 for q in qs):raise ValueError('问题格式无效')
   view=enterprise.joined(m)
   plan=enterprise.plan(view,'以下是按时间排序的问题，只回答最后一问，若为追问则沿用前文条件：'+json.dumps(qs,ensure_ascii=False))
   from explain import explain
   out=explain(m,view,plan,qs[-1])
   t=m['tables'][plan['table']]
   if published()[0]!=v:raise ValueError('模型已更新，请重新提问')
   out['tickets']=[[ticket(self,v,node[0],node[1]) for node in path[::2]] for path in out['paths']]
   self.send(dict(**out,version=v,source=t['name'],updated=t.get('source',{}).get('time'),op=plan['op']))
  except ValueError as exc:self.send(dict(error=str(exc)))
  except Exception:self.send(dict(error='无法完成查询，请换一种问法或检查已发布模型。'))
def start():
 app=ThreadingHTTPServer(('127.0.0.1',18747),Reader)
 threading.Thread(target=app.serve_forever,daemon=True).start()
