import csv,sqlite3,json,io
from pathlib import Path
from contextlib import closing
root=Path(__file__).resolve().parent
folder=root/'demo_csv'
db=root/'demo.sqlite'
sources=['人事','人事','财务','财务','金蝶','ERP']
names=['部门','员工','报销单','付款单','凭证','采购单']
raw=[
"""部门号,部门名
D1,电商部
D2,市场部
D3,采购部""",
"""工号,姓名,所属部门,状态
A01,张三,D1,在职
A02,李四,D2,离职
A03,王宁,D3,在职
A04,林晓,D2,在职
A05,赵敏,D1,离职""",
"""单号,申请人,费用,金额,审批,日期
BX001,A01,差旅,1500,已审批,2026-06-01
BX002,A02,招待,2000,已审批,2026-06-02
BX003,A01,交通,300,已审批,2026-06-03
BX004,A04,广告,3200,已审批,2026-06-05
BX005,A03,差旅,800,已审批,2026-06-08
BX006,A05,交通,500,已审批,2026-06-09
BX007,A02,办公,400,已驳回,2026-06-10
BX008,A03,办公,600,待审批,2026-06-11""",
"""付款号,报销编号,实付,付款状态
FK01,BX001,1000,成功
FK02,BX001,500,成功
FK03,BX002,700,成功
FK04,BX002,1300,失败
FK05,BX004,3200,成功
FK06,BX005,800,成功
FK07,BX006,500,成功""",
"""凭证号,来源付款,入账金额
J01,FK01,1000
J02,FK02,500
J03,FK03,700
J04,FK06,800
J05,FK07,500""",
"""订单,负责人,供应商,采购额
PO01,A03,青禾包装,12000
PO02,A03,星川材料,8400
PO03,A02,云帆印刷,1600"""]
links=[(1,2,0,'属于'),(2,1,1,'申请人是'),(3,1,2,'支付'),(4,1,3,'对应'),(5,1,1,'负责人是')]
def samples():
 folder.mkdir(exist_ok=True)
 for i,s in enumerate(raw):
  p=folder/(sources[i]+names[i]+'.csv')
  if not p.exists():p.write_text(s,encoding='utf-8-sig')
def build(config=None):
 tables=[]
 for i,s in enumerate(raw):
  with (folder/(sources[i]+names[i]+'.csv')).open(encoding='utf-8-sig') as f:t=list(csv.reader(f))
  if t!=list(csv.reader(io.StringIO(s))):raise ValueError('演示数据已改变')
  tables.append(t)
 cfg=config or dict(labels=names,edges=[list(e) for e in links],threshold=0,complete=True)
 labels,edges=cfg['labels'],cfg['edges']
 if len(labels)!=6 or len(set(labels))!=6 or len(edges)!=5 or type(cfg['complete'])!=bool or type(cfg['threshold'])!=int or not 0<=cfg['threshold']<=999999:raise ValueError()
 for x in labels+[e[3] for e in edges]:
  if not isinstance(x,str) or not x.strip() or len(x)>24:raise ValueError()
 with closing(sqlite3.connect(db)) as c,c:
  c.execute('begin immediate')
  c.execute('create table if not exists model(payload text)')
  c.execute('delete from model')
  c.execute('insert into model values(?)',(json.dumps(cfg),))
  for i,t in enumerate(tables):
   c.execute(f'drop table if exists t{i}')
   c.execute(f'create table t{i}(id text primary key,data text)')
   c.executemany(f'insert into t{i} values(?,?)',[(r[0],json.dumps(r)) for r in t[1:]])
  for (a,k,b,title),(aa,_,bb,_) in zip(edges,links):
   if a!=aa or b!=bb or type(k)!=int or not 0<=k<len(tables[a][0]):raise ValueError()
   ids={r[0] for r in tables[b][1:]}
   if any(r[k] not in ids for r in tables[a][1:]):raise ValueError()
def snapshot():
 with closing(sqlite3.connect(db)) as c:
  c.execute('begin')
  m=json.loads(c.execute('select payload from model').fetchone()[0])
  m['rows']=[[s.splitlines()[0].split(',')]+[json.loads(r[0]) for r in c.execute(f'select data from t{i}')] for i,s in enumerate(raw)]
  return m
samples()
if not db.exists():build()
