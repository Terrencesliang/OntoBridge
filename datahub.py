import json,uuid,time,threading,datetime
from pathlib import Path
from copy import deepcopy
from studio import validate,require

def upgrade(m):
 if 'raw' in m:return
 m.update(raw=[],matches=[])
 for i,t in enumerate(m['tables']):
  m['raw'].append({k:deepcopy(v) for k,v in t.items() if k not in ('published',)})
  t.update(base=i,fields=[[i,j] for j in range(len(t['cols']))])

def clean(x,rule):
 if rule=='trim':return x.strip()
 if rule=='upper':return x.strip().upper()
 if rule=='mask':return x[:3]+'****'+x[-4:] if len(x)>7 else '****' if x else ''
 if rule=='cents' and x:
  from decimal import Decimal
  try:return format(Decimal(x)/100,'f')
  except Exception:raise ValueError('分转元需要数值')
 return x

def project(m):
 upgrade(m)
 raw=m['raw']
 check=[]
 for t in raw:
  rules=t.get('rules',{})
  check.append(dict(t,rows=[[clean(v,rules.get(str(k))) for k,v in enumerate(row)] for row in t['rows']]))
 validate(dict(tables=check,edges=[]))
 def index(t):return {r[t['pk']]:r for r in t['rows']}
 ids=[index(t) for t in check]
 links={}
 for link in m['matches']:
  a,b=link['a'],link['b']
  require(a!=b and (a,b) not in links,'重复身份映射')
  pairs=dict(link['pairs'])
  require(len(link['pairs'])==len(pairs)==len(set(pairs.values())),'身份匹配必须一对一')
  require(all(x in ids[a] and y in ids[b] for x,y in pairs.items()),'身份映射引用了不存在的主键，请先解除关联')
  links[a,b]=pairs
 for t in m['tables']:
  a=t['base'];base=check[a]
  require(len(t['fields'])==len(t['cols']) and t['fields'][t['pk']]==[a,base['pk']],'对象主键必须绑定主表主键')
  for b,k in t['fields']:
   require(0<=b<len(check) and 0<=k<len(check[b]['cols']) and (a==b or (a,b) in links),'请先确认身份映射')
  t['rows']=[]
  for key,row in ids[a].items():
   vals=[]
   for b,k in t['fields']:
    other=row if b==a else ids[b].get(links[a,b].get(key))
    vals.append(other[k] if other else '')
   t['rows'].append(vals)
  if 'source' in base:t['source']=base['source']
  else:t.pop('source',None)
 validate(m)
 return check

vault=Path('connections.bin')
def connections():
 vault=Path("connections.bin")
 if not vault.exists():return {}
 import win32crypt
 return json.loads(win32crypt.CryptUnprotectData(vault.read_bytes(),None,None,None,0)[1])

def connect(req):
 import win32crypt,enterprise
 from sqlalchemy import URL
 name=req['name'].strip()
 require(name and name not in enterprise.sources(),'连接名为空或已存在')
 driver=req['driver']
 require(driver in ['mysql+pymysql','postgresql+psycopg','mssql+pyodbc','sqlite'],'未知数据库类型')
 if driver=='sqlite':
  p=Path(req['database']).resolve()
  require(p.is_file() and p.suffix.lower() in ('.db','.sqlite','.sqlite3') and p.parent!=Path.cwd(),'请使用工作区以外的 SQLite 数据库')
  url='sqlite:///'+p.as_posix()
 else:
  port=int(req['port']) if req.get('port') else None
  options={'driver':'ODBC Driver 18 for SQL Server'} if driver.startswith('mssql') else {}
  url=URL.create(driver,username=req['user'],password=req['password'],host=req['host'],port=port,database=req['database'],query=options).render_as_string(hide_password=False)
 try:tables=enterprise.fetch(name,override=url)
 except Exception:raise ValueError('连接失败，请检查账号、驱动和地址')
 if req.get('save'):
  vault=Path('connections.bin')
  items=connections();items[name]=url
  tmp=vault.with_suffix('.tmp')
  tmp.write_bytes(win32crypt.CryptProtectData(json.dumps(items).encode(),None,None,None,None,0))
  tmp.replace(vault)
 return {'count':len(tables)}

def pull(m,req):
 import enterprise
 upgrade(m)
 cfg=enterprise.sync(dict(tables=m['raw'],edges=[]),req)
 cfg.pop('error',None)
 project(m)
 return cfg

def tick():
 import studio
 s=studio.api('{}',None);m=s['model']
 for t in m.get('raw',[]):
  cfg=t.get('source',{});delay=cfg.get('interval',0)
  if not delay:continue
  stamp=datetime.datetime.fromisoformat(cfg['time']).timestamp()
  if time.time()-max(stamp,cfg.get('attempt',0))<int(delay)*60:continue
  draft=deepcopy(m)
  try:
   pull(draft,dict(id=cfg['id']))
   s['model']=draft
  except Exception:
   cfg.update(error='同步失败，保留上次数据，请手动重试',attempt=time.time())
  studio.api(json.dumps(s),None)
  break

def start():
 import studio
 state=studio.api('{}',None)
 if 'raw' not in state['model']:
  upgrade(state['model']);studio.api(json.dumps(state),None)
 def loop():
  while True:
   time.sleep(30)
   try:tick()
   except Exception:continue
 threading.Thread(target=loop,daemon=True).start()
