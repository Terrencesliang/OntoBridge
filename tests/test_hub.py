import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
from pathlib import Path
import datahub,studio,enterprise,os,json,tempfile,sqlite3
from copy import deepcopy
old=os.getcwd()
with tempfile.TemporaryDirectory() as tmp:
 try:
  os.chdir(tmp)
  enterprise.seed()
  sql=Path('source.sqlite')
  with sqlite3.connect(sql) as c:c.execute('create table test(x text)')
  c.close()
  assert datahub.connect(dict(name='Temp',driver='sqlite',database=str(sql.resolve()),save=True))['count']==1
  assert enterprise.fetch('Temp')==['test']
  s=studio.api('{}',None);m=s['model']
  datahub.pull(m,dict(src='练习库',table='费用',key='单号',cursor='更新序号',name='Test'))
  assert not m['tables']
  m['raw'][0]['source'].update(interval=1,time='2020-01-01T00:00:00')
  m['raw'][0]['rules']={'2':'cents'}
  m['tables'].append(dict(name='Test',base=0,pk=0,cols=['id','cost'],types=['文本','数值'],fields=[[0,0],[0,2]]))
  studio.api(json.dumps(s),None)
  enterprise.change();datahub.tick()
  s=studio.api('{}',None);m=s['model']
  assert m['raw'][0]['source']['stats']==[1,1]
  assert m['tables'][0]['rows'][0][1]=='16'
  assert len(m['tables'][0]['rows'])==3
  assert m['raw'][0]['rows'][0][2]=='1600'
  print('encrypted connection, timer, projection OK')
 finally:os.chdir(old)

