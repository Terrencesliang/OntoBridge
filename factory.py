from datetime import date,timedelta
import random,json
from pathlib import Path
import studio,datahub
def build():
 r=random.Random(314)
 m=dict(tables=[],edges=[])
 def add(name,cols,nums=''):
  c=cols.split()
  t=dict(name=name,cols=c,types=['数值' if x in nums.split() else '日期' if x.endswith('日期') else '文本' for x in c],rows=[],pk=0,published=True)
  m['tables'].append(t)
  def put(*values):
   assert len(values)==len(c)
   t['rows'].append(list(map(str,values)))
  return put
 def d(i):return date(2026,1,1)+timedelta(i)
 dep=add('部门','部门号 部门名')
 emp=add('员工','工号 姓名 部门号 状态')
 for i,n in enumerate('销售部 采购部 生产部 品质部 仓储部 财务部 市场部 人事部'.split()):dep('D'+str(i),n)
 for i in range(120):emp(f'A{i:03}',(['张三','李四','王宁'][i] if i<3 else '模拟员工'+str(i)),'D'+str(i%8),'离职' if i>=110 else '在职')
 def staff(k):return f'A{8*r.randrange(13)+k:03}'
 customer=add('客户','客户号 客户名 区域')
 supplier=add('供应商','供应商号 供应商名 等级')
 for i in range(90):customer('C'+str(i),'零售客户'+str(i),r.choice(['华南','华东','华北','西南']))
 for i in range(24):supplier('S'+str(i),'材料供应商'+str(i),r.choice('ABC'))
 prod=add('产品','产品号 产品名 单价','单价')
 mat=add('物料','物料号 物料名 安全库存','安全库存')
 bom=add('物料清单','清单号 产品号 物料号 单位用量','单位用量')
 for i in range(40):mat('M'+str(i),['瓶身','瓶盖','标签','外盒'][i%4]+str(i//4),300)
 for i in range(20):
  prod('P'+str(i),['洗发水','发膜','精油','护发素'][i%4]+str(i//4+1)+'号',60+i*5)
  for j in range(4):bom('B'+str(i*4+j),'P'+str(i),'M'+str((i%10)*4+j),1)
 wh=add('仓库','仓库号 仓库名 主管工号')
 inv=add('库存','库存号 仓库号 物料号 现存量 锁定量 可用量 库存状态','现存量 锁定量 可用量')
 for i in range(4):
  wh('W'+str(i),['深圳仓','上海仓','广州仓','成都仓'][i],staff(4))
  for j in range(40):
   qty=r.randint(100,2400);locked=r.randint(0,100)
   inv('I'+str(i*40+j),'W'+str(i),'M'+str(j),qty,locked,qty-locked,'低于安全库存' if qty-locked<300 else '正常')
 po=add('采购订单','采购单号 供应商号 采购员工号 物料号 仓库号 采购金额 交货日期 交货状态','采购金额')
 for i in range(480):
  day=r.randrange(195)
  po(f'PO{i:04}','S'+str(i%24),staff(1),'M'+str(i%40),'W'+str((i//40)%4),r.randrange(500,20000),d(day),'待交货' if day>180 else '已延期' if i%9==0 else '已到货')
 sales=add('销售订单','销售单号 客户号 销售员工号 产品号 下单日期 数量 销售金额 状态','数量 销售金额')
 line=add('产线','产线号 产线名 主管工号')
 machine=add('设备','设备号 设备名 产线号')
 for i in range(6):line('L'+str(i),'灌装线'+str(i+1),staff(2))
 for i in range(18):machine('E'+str(i),'灌装机'+str(i+1),'L'+str(i%6))
 work=add('生产工单','工单号 销售单号 产品号 设备号 计划数量 完工数量 进度','计划数量 完工数量')
 qc=add('质检记录','质检号 工单号 质检员工号 结果')
 ship=add('发货单','发货号 销售单号 仓库号 发货日期')
 ar=add('应收账款','应收号 销售单号 应收金额 已收金额 未收金额','应收金额 已收金额 未收金额')
 for i in range(900):
  so=f'SO{i:04}';wo=f'MO{i:04}';p=i%20;day=r.randrange(178);qty=r.randrange(50,500);amount=qty*(60+p*5)
  status='生产中' if day>170 else '待返工' if i%19==0 else '已发货'
  sales(so,'C'+str(i%90),staff(0),'P'+str(p),d(day),qty,amount,status)
  work(wo,so,'P'+str(p),'E'+str(i%18),qty,qty//2 if status=='生产中' else qty,status if status!='已发货' else '已完成')
  if status!='生产中':qc('Q'+str(i),wo,staff(3),'合格' if status=='已发货' else '不合格')
  if status=='已发货':
   ship('SH'+str(i),so,'W'+str(i%4),d(day+7))
   paid=amount if i%5 else amount//2
   ar('AR'+str(i),so,amount,paid,amount-paid)
 exp=add('报销单','报销单号 申请人工号 申请日期 费用类型 金额 审批状态 未付金额 风险','金额 未付金额')
 pay=add('付款单','付款号 报销单号 出纳工号 实付金额 入账状态','实付金额')
 voucher=add('会计凭证','凭证号 付款号 科目 金额','金额')
 for i in range(720):
  person=i%120;amount=r.randrange(60,3600);approved=i%11!=0;due=amount if approved and i%7==0 else 0
  exp('BX'+str(i),f'A{person:03}',d(r.randrange(170)),r.choice(['差旅','办公','招待','交通']),amount,'已审批' if approved else '已驳回',due,'离职未结清' if due and person>=110 else '无')
  if approved and not due:
   pay('FK'+str(i),'BX'+str(i),staff(5),amount,'缺少凭证' if i%17==0 else '已入账')
   if i%17:voucher('J'+str(i),'FK'+str(i),'管理费用',amount)
 owners={t['cols'][0]:j for j,t in enumerate(m['tables'])}
 for j,t in enumerate(m['tables']):
  for k,col in enumerate(t['cols'][1:],1):
   if col.endswith('工号'):m['edges'].append([j,k,col[:-2]+'是',1])
   elif col in owners:m['edges'].append([j,k,'关联'+m['tables'][owners[col]]['name'],owners[col]])
 datahub.project(m)
 return m
if __name__=='__main__':
 studio.DB='factory.sqlite'
 if not Path(studio.DB).exists():
  m=build();studio.api(json.dumps(dict(version=0,model=m)),None)
 else:m=studio.api('{}',None)['model']
 print(len(m['tables']),len(m['edges']),sum(len(t['rows']) for t in m['tables']),len(json.dumps(m)))
