from pathlib import Path
import json,copy,openpyxl
import factory as generator,studio,lab,datahub,enterprise

def initialize():
 sample=lab.snapshot()['rows']
 if not Path('sample.xlsx').exists():
  wb=openpyxl.Workbook()
  wb.remove(wb.active)
  for name,data in zip(lab.names[:3],sample[:3]):
   sheet=wb.create_sheet(name)
   for row in data:sheet.append(row)
  wb.save('sample.xlsx')
 if Path(studio.DB).exists():return
 enterprise.seed()
 base=dict(tables=[],edges=[])
 for name,(cols,*rows) in zip(lab.names[:3],sample[:3]):
  base['tables'].append(dict(name=name,cols=cols,rows=rows,pk=0,types=['文本']*len(cols)))
 enterprise.sync(base,dict(src='练习库',table='费用',name='费用',key='单号',cursor='更新序号'))
 base['tables'][3].update(published=True)
 base['tables'][3]['types'][2]='数值'
 datahub.upgrade(base)
 factory=generator.build()
 m=copy.deepcopy(factory)
 def extend(i,cols,rows):
  r=m['raw'][i];t=m['tables'][i]
  start=len(r['cols'])
  r['cols']+=cols;r['types']+=['文本']*len(cols)
  t['cols']+=cols;t['types']+=['文本']*len(cols)
  t['fields']+=[[i,start+j] for j in range(len(cols))]
  r['rows']=rows
 deps={n:k for k,n in m['raw'][0]['rows']}
 maps={k:deps.get(n,'D8') for k,n in base['raw'][0]['rows']}
 assert maps=={'D1':'D8','D2':'D6','D3':'D1'}
 rev={y:x for x,y in maps.items()}
 extend(0,['数据来源','基础部门号'],[[k,n,'制造与基础' if k in rev else '制造',rev.get(k,'')] for k,n in m['raw'][0]['rows']]+[['D8','电商部','基础','D1']])
 extend(1,['数据来源','原部门号'],[r+['制造',r[2]] for r in m['raw'][1]['rows']]+[[k,n,maps[d],s,'基础',d] for k,n,d,s in base['raw'][1]['rows']])
 extend(17,['数据来源'],[r+['制造'] for r in m['raw'][17]['rows']]+[[k,e,d,cat,val,status,'','待核对付款' if status=='已审批' else '不适用','基础'] for k,e,cat,val,status,d in base['raw'][2]['rows']])
 m['raw'].append(base['raw'][3])
 t=base['tables'][3];t['base']=20;t['fields']=[[20,k] for _,k in t['fields']]
 m['tables'].append(t);m['edges'].append([20,1,'申请人是',1])
 datahub.project(m)
 assert sum(len(t['rows']) for t in m['tables'])==7163
 for i,old in enumerate(factory['tables']):
  assert [r[:len(old['cols'])] for r in m['tables'][i]['rows'][:len(old['rows'])]]==old['rows']
 studio.api(json.dumps(dict(version=0,model=m)),None)

initialize()
