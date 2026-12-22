import io,csv,json,sqlite3,zipfile
from contextlib import closing
from decimal import Decimal
from datetime import date
DB='studio.sqlite'
def require(ok,msg):
 if not ok:raise ValueError(msg)
def parse(data,ext):
 f=io.BytesIO(data)
 if ext=='xlsx':
  import openpyxl
  with zipfile.ZipFile(f) as z:require(sum(i.file_size for i in z.infolist())<40000000,'解压后文件过大')
  w=openpyxl.load_workbook(f,read_only=True,data_only=True)
  sheets=((s.title,s.values) for s in w.worksheets)
 elif ext=='xls':
  import xlrd
  w=xlrd.open_workbook(file_contents=data)
  def rows(s):
   for i in range(s.nrows):
    yield [xlrd.xldate_as_datetime(c.value,w.datemode) if c.ctype==3 else c.value for c in s.row(i)]
  sheets=((s.name,rows(s)) for s in w.sheets())
 elif ext=='csv':
  try:t=data.decode('utf-8-sig')
  except UnicodeDecodeError:t=data.decode('gb18030')
  sheets=[('CSV',csv.reader(io.StringIO(t)))]
 else:raise ValueError('请选择 xlsx、xls 或 csv')
 out=[];count=0
 for name,rows in sheets:
  table=[]
  for row in rows:
   count+=len(row)
   require(count<=120000,'每次最多读取 12 万个单元格')
   vals=['' if v is None else str(int(v) if isinstance(v,float) and v.is_integer() else v) for v in row]
   if any(vals):table.append(vals)
  if table:
   width=max(len(r) for r in table)
   while width and not any(len(r)>=width and r[width-1] for r in table):width-=1
   out.append([name,[(r+['']*width)[:width] for r in table]])
 require(out,'未发现数据')
 return out
def validate(m):
 names=set()
 for t in m['tables']:
  n,c,p,r=t['name'],t['cols'],t['pk'],t['rows']
  require(n.strip() and n not in names,'对象名为空或重复');names.add(n)
  require(c and len(c)==len(set(c)) and all(x.strip() for x in c),'属性名为空或重复')
  require(0<=p<len(c) and len(t['types'])==len(c),'请选择主键和类型')
  ids=set()
  for i,row in enumerate(r,2):
   require(len(row)==len(c) and row[p] and row[p] not in ids,f'{n} 第 {i} 行主键为空或重复')
   ids.add(row[p])
   for k,(x,kind) in enumerate(zip(row,t['types'])):
    if not x:continue
    try:
     if kind=='数值':require(Decimal(x).is_finite(),'')
     elif kind=='日期':date.fromisoformat(x.split(' ')[0])
     else:require(kind=='文本','')
    except Exception:raise ValueError(f'{n} 第 {i} 行 {c[k]} 类型不符')
 seen=set()
 for a,k,label,b in m['edges']:
  x,y=m['tables'][a],m['tables'][b]
  require(min(a,b,k)>=0 and k<len(x['cols']) and label.strip() and (a,k,label,b) not in seen,'关系无效或重复')
  seen.add((a,k,label,b))
  ids={r[y['pk']] for r in y['rows']}
  require(ids and x['rows'] and all(r[k] in ids for r in x['rows']),'有记录未匹配目标主键')
def api(data,ext):
 if ext:return parse(data,ext)
 req=json.loads(data)
 with closing(sqlite3.connect(DB)) as c,c:
  c.execute('create table if not exists workspace(id integer primary key,version integer,body text)')
  c.execute('begin immediate')
  v,s=c.execute('select version,body from workspace where id=1').fetchone() or (0,'{"tables":[],"edges":[]}')
  if 'model' in req:
   require(req['version']==v,'其他页面已经更新，请刷新后再编辑')
   import datahub
   if 'raw' in json.loads(s):require('raw' in req['model'],'工作区已升级，请刷新')
   if 'raw' in req['model']:datahub.project(req['model'])
   validate(req['model']);s=json.dumps(req['model'],ensure_ascii=False);v+=1
   c.execute('replace into workspace values(1,?,?)',(v,s))
  return dict(version=v,model=json.loads(s))

