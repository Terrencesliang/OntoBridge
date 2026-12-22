import os,json,sqlite3,urllib.request,datetime,uuid
from pathlib import Path
from contextlib import closing
from decimal import Decimal
from studio import require,validate
def sources():
 p=Path('sources.json')
 from datahub import connections
 return {**connections(),'练习库':'sqlite:///'+str(Path('practice.sqlite')),**(json.loads(p.read_text(encoding='utf-8-sig')) if p.exists() else {})}
def seed():
 with closing(sqlite3.connect(Path('practice.sqlite'))) as c,c:
  c.execute('create table if not exists 费用(单号 text primary key,申请人 text,金额 int,更新序号 int)')
  if not c.execute('select count(*) from 费用').fetchone()[0]:
   c.executemany('insert into 费用 values(?,?,?,?)',[('F1','A01',1500,1),('F2','A02',700,2)])
def change():
 with closing(sqlite3.connect(Path('practice.sqlite'))) as c,c:
  n=c.execute('select max(更新序号) from 费用').fetchone()[0]+1
  c.execute("update 费用 set 金额=金额+100,更新序号=? where 单号='F1'",(n,))
  c.execute('insert into 费用 values(?,?,?,?)',('F'+str(n),'A03',200,n+1))
def fetch(src,name=None,col=None,last=None,override=None):
 from sqlalchemy import create_engine,inspect,Table,MetaData,select
 from sqlalchemy.pool import NullPool
 url=override or sources()[src]
 require(url.split(':')[0] in ['sqlite','postgresql+psycopg','mysql+pymysql','mssql+pyodbc'],'不支持的驱动')
 if url.startswith('sqlite:'):require(Path(url.split('///',1)[1]).is_file(),'数据库文件不存在')
 engine=create_engine(url,poolclass=NullPool,hide_parameters=True)
 with engine.connect() as c:
  inspector=inspect(c)
  names=inspector.get_table_names()
  if name is None:return names
  require(name in names,'未找到表')
  t=Table(name,MetaData(),autoload_with=c,resolve_fks=False)
  if col is None:return list(t.c.keys())
  q=select(t).order_by(t.c[col])
  if last is not None:q=q.where(t.c[col]>=last)
  data=c.execute(q.limit(20001)).fetchall()
  require(len(data)<=20000,'单次超过两万行，请缩小来源表')
  return list(t.c.keys()),[['' if x is None else str(x) for x in r] for r in data]
def sync(m,req):
 full=req.get('full',False)
 if 'id' in req:
  t=next(t for t in m['tables'] if t.get('source',{}).get('id')==req['id'])
  cfg=t['source']
 else:
  cfg={k:req[k] for k in ('src','table','cursor','key')}
  cfg['id']=uuid.uuid4().hex
  t=None
 cols,rows=fetch(cfg['src'],cfg['table'],cfg['cursor'],None if full else cfg.get('last'))
 pk=cols.index(cfg['key']);cursor=cols.index(cfg['cursor'])
 if t is None:
  cfg['cols']=cols
  t=dict(name=req['name'],cols=cols,types=['文本']*len(cols),pk=pk,rows=[],source=cfg)
  m['tables'].append(t)
 require(cols==cfg['cols'] and t['pk']==pk,'表结构或主键已改变')
 require(all(r[pk] and r[cursor] for r in rows) and len({r[pk] for r in rows})==len(rows),'主键重复或更新字段为空')
 old={r[pk]:r for r in t['rows']}
 cfg['stats']=[sum(r[pk] not in old for r in rows),sum(r[pk] in old and old[r[pk]]!=r for r in rows)]
 if full:old.clear()
 old.update({r[pk]:r for r in rows})
 t['rows']=list(old.values())
 if rows:cfg['last']=rows[-1][cursor]
 elif full:cfg.pop('last',None)
 cfg['time']=datetime.datetime.now().isoformat(timespec='seconds')
 validate(m)
 return cfg
def plan(m,q):
 schema=[(t['name'],t['cols']) for t in m['tables']]
 body={'model':os.getenv('BOSS_AGENT_LLM_MODEL','deepseek-chat'),'messages':[{'role':'system','content':'只输出JSON。根据问题选择对象及操作。格式 {"table":0,"op":"list","column":0,"filters":[],"group":-1}。索引从0开始。op支持list/count/sum/avg。column是求和或平均的属性下标。filters是[字段下标,精确值字符串]的数组。group是分组列或-1。带路径的列是已关联好的属性，可以分组或筛选，优先选择问题中明确提及的对象。无法表达的问题返回 {"op":"unsupported"}。不要猜测数据。'},{'role':'user','content':json.dumps([schema,q],ensure_ascii=False)}],'response_format':{'type':'json_object'},'stream':False}
 key=os.getenv('DEEPSEEK_API_KEY')
 require(key,'请设置 DEEPSEEK_API_KEY 后重启')
 try:
  r=urllib.request.Request('https://api.deepseek.com/chat/completions',json.dumps(body).encode(),{'Authorization':'Bearer '+key,'Content-Type':'application/json'})
  with urllib.request.urlopen(r,timeout=45) as resp:return json.loads(json.load(resp)['choices'][0]['message']['content'])
 except Exception:raise ValueError('AI 服务未返回有效查询，请检查网络、模型名称与额度')
def answer(m,p):
 op=p['op']
 require(op in ['count','sum','avg','list'],'请使用单对象明细、计数、求和或平均值问题')
 i=p['table'];require(0<=i<len(m['tables']),'对象无效')
 t=m['tables'][i];cols=t['cols'];rows=t['rows'];note=[t['name']]
 def field(k):
  require(type(k)==int and 0<=k<len(cols),'字段无效')
  return cols[k]
 for k,v in p.get('filters',[]):
  note.append(field(k)+' = '+str(v));rows=[r for r in rows if r[k]==str(v)]
 if op=='list':return dict(title=' · '.join(note)+f'，共 {len(rows)} 条，最多展示 50 条',cols=cols,rows=rows[:50])
 g=p.get('group',-1);groups={}
 if g!=-1:note.append('按 '+field(g)+' 分组')
 for r in rows:groups.setdefault('全部' if g==-1 else r[g],[]).append(r)
 label='记录数'
 if op!='count':
  k=p['column'];label=field(k)+('合计' if op=='sum' else '平均值')
 def calc(rs):
  if op=='count':return len(rs)
  try:
   if any(r[k]=='' for r in rs):raise ValueError('有未核实的金额')
   value=sum(Decimal(r[k]) for r in rs)
   if not value.is_finite():raise ValueError
   return str(value if op=='sum' else round(value/len(rs),2))
  except Exception:raise ValueError('该列包含空值或非数值，无法计算')
 return dict(title=' · '.join(note)+f'，匹配 {len(rows)} 条',cols=['分组',label],rows=[[k1,calc(rs)] for k1,rs in groups.items()][:100])
def dispatch(req):
 import studio
 action=req['action']
 if action=='suggest':
  from suggestions import suggest
  return suggest(req)
 if action=='trial':
  from datahub import project
  m=req['draft'];project(m)
  view=joined(m)
  return answer(view,plan(view,req['q'][:500]))
 if action=='connect':
  from datahub import connect
  return connect(req)
 if action=='preview':
  from datahub import project
  draft=req['draft'];cleaned=project(draft)
  return dict(raw=cleaned,tables=draft['tables'])
 if action=='sources':
  seed();return list(sources())
 if action=='change':change();return {'ok':True}
 if action in ('tables','cols','sync'):
  try:
   if action!='sync':return fetch(req['src'],req.get('table'))
   state=studio.api('{}',None)
   require(state['version']==req['version'],'版本已变化，请刷新')
   import datahub
   datahub.pull(state['model'],req) if 'raw' in state['model'] else sync(state['model'],req)
   return studio.api(json.dumps(state),None)
  except ValueError:raise
  except Exception:raise ValueError('连接或读取失败，请检查只读账号、驱动和字段')
 if action=='ask':
  state=studio.api('{}',None)
  require(state['version']==req['version'],'版本已变化，请刷新')
  view=joined(state['model'])
  return answer(view,plan(view,req['q'][:500]))
 raise ValueError('未知操作')
def joined(m):
 # Each edge references a unique primary key. Joins preserve the number of source records.
 result=[]
 for i,t in enumerate(m['tables']):
  cols=t['cols'][:]
  rows=[r[:] for r in t['rows']]
  paths=[()]*len(cols)
  todo=[(i,t['rows'],'',{i},())]
  while todo:
   n,base,prefix,seen,trail=todo.pop(0)
   for a,k,rel,b in m['edges']:
    if a!=n or b in seen:continue
    target=m['tables'][b]
    if len(cols)+len(target['cols'])>120 or len(rows)*(len(cols)+len(target['cols']))>500000:continue
    index={r[target['pk']]:r for r in target['rows']}
    mapped=[index[r[k]] for r in base]
    path=prefix+rel+'/'+target['name']+'.'
    route=trail+((n,k,rel,b,len(cols)),)
    paths.extend([route]*len(target["cols"]))
    cols.extend(path+c for c in target['cols'])
    for r,v in zip(rows,mapped):r.extend(v)
    if len(seen)<2:todo.append((b,mapped,path,seen|{b},route))
  result.append(dict(name=t['name'],cols=cols,rows=rows,paths=paths))
 return {'tables':result}
