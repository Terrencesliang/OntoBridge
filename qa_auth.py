import hashlib,json,secrets,time,threading
from pathlib import Path
from http.cookies import SimpleCookie
cookie_name='qa_session'
account=Path('reader-account.json')
sessions={}
fails=[]
lock=threading.RLock()
def sid(handler):
 cookies=SimpleCookie(handler.headers.get('Cookie',''))
 return cookies[cookie_name].value if cookie_name in cookies else ''
def users():
 if not account.exists():return {}
 d=json.loads(account.read_text(encoding='utf8'))
 if 'accounts' in d:return d['accounts']
 return {d['name']:dict(d,role='admin')}
def persist(items):
 tmp=account.with_suffix('.tmp')
 tmp.write_text(json.dumps(dict(accounts=items)),encoding='utf8')
 tmp.replace(account)
def identity(h):
 with lock:
  name,expires=sessions.get(sid(h),('',0))
  if expires<=time.monotonic():return None
  info=users().get(name)
  if info:return dict(name=name,role=info['role'])
def active(h):return bool(identity(h))
def manage(h,req):
 with lock:
  me=identity(h)
  if not me or me['role']!='admin':raise ValueError('权限不足')
  db=users()
  action=req.get('action','list')
  if action!='list':
   name=req['name'].strip()
   role=req.get('role','reader')
   if not 1<=len(name)<=48 or role not in ('admin','reader') or name==me['name']:raise ValueError('账号或角色无效，不能修改自己的权限')
   if action=='create':
    if name in db:raise ValueError('账号已存在')
    pw=req['password']
    if not 8<=len(pw)<=256 or not pw.strip():raise ValueError('密码需要 8 至 256 位')
    salt=secrets.token_hex(16)
    db[name]=dict(name=name,salt=salt,digest=hashlib.pbkdf2_hmac('sha256',pw.encode(),bytes.fromhex(salt),600000).hex(),role=role)
   elif action=='role' and name in db:db[name]['role']=role
   elif action=='remove' and name in db:del db[name]
   else:raise ValueError('账号已变化，请刷新')
   persist(db)
   for token,(owner,_) in list(sessions.items()):
    if owner==name:del sessions[token]
  return dict(me=me['name'],accounts=[[x,a['role']] for x,a in db.items()])
def authenticate(h):
 with lock:
  now=time.monotonic()
  for k in list(sessions):
   if sessions[k][1]<=now:del sessions[k]
  if h.path=='/logout':
   sessions.pop(sid(h),None)
   h.session_cookie=cookie_name+'=; Max-Age=0; Path=/; HttpOnly; SameSite=Strict'
   return h.send({})
  try:
   n=int(h.headers['Content-Length'])
   if not 0<n<4096:raise ValueError()
   obj=json.loads(h.rfile.read(n));name=obj['name'].strip();pw=obj['password']
   if not 1<=len(name)<=48 or not 8<=len(pw)<=256 or not pw.strip():raise ValueError()
  except Exception:return h.send({'error':'请填写账号，密码长度为 8 至 256 位'},code=400)
  fails[:]=[x for x in fails if now-x<60]
  if len(fails)>=8:return h.send({'error':'尝试过于频繁，请稍后再试'},code=429)
  setup=h.path=='/setup'
  if setup==account.exists():return h.send({'error':'账号状态已变更，请刷新页面'},code=409)
  info={'name':name,'salt':secrets.token_hex(16)} if setup else users().get(name,dict(salt='00'*16,digest='',name=''))
  digest=hashlib.pbkdf2_hmac('sha256',pw.encode(),bytes.fromhex(info['salt']),600000).hex()
  if setup:
   info['digest']=digest
   persist({name:dict(info,role='admin')})
  elif not secrets.compare_digest(digest,info['digest']) or info['name']!=name:
   fails.append(now)
   return h.send({'error':'账号或密码不正确'},code=401)
  token=secrets.token_urlsafe(32)
  sessions.pop(sid(h),None)
  sessions[token]=(name,now+28800)
  h.session_cookie=cookie_name+'='+token+'; Path=/; HttpOnly; SameSite=Strict; Max-Age=28800'
  return h.send({})
