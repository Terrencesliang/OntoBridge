function analyse(m){
 const t=m.rows.map(a=>a.slice(1)),[ds,es,bs,ps,js,os]=t
 const parent=(i,r)=>{let [a,k,b]=m.edges[i];return t[b].find(x=>x[0]===r[k])}
 const sum=(a,fn)=>a.reduce((s,r)=>s+Number(fn(r)),0)
 const bills=bs.filter(b=>b[4]=='已审批').map(b=>{
 let e=parent(1,b),d=parent(0,e),p=ps.filter(x=>x[3]=='成功'&&parent(2,x)==b)
 let paid=sum(p,x=>x[2]),due=b[3]-paid
 return {b,e,d,p,paid,due,flag:m.complete&&e[3]=='离职'&&due>m.threshold}
 })
 const totals=ds.map(d=>[d[1],sum(bills.filter(x=>x.d==d),x=>x.b[3])]).sort((a,b)=>b[1]-a[1])
 const detail=x=>[x.e[1],x.d[1],x.b[0],x.b[3],x.p.map(p=>p[0]).join(' + ')||'无',x.paid,x.due]
 const result=(title,a)=>[title,['员工','部门','单号','审批额','成功付款单','已付','差额'],a.map(detail)]
 function ask(q){
 let emp=es.find(e=>q.includes(e[1])),a=bills.filter(x=>!emp||x.e==emp)
 if(/去年|上月|今天|今年|本月|上个月|\d月|20\d\d/.test(q))return ['仅收录 2026 年 6 月快照，请去掉时间条件查询样本。',[],[]]
 if(/采购|供应商/.test(q)){
 let rows=os.filter(r=>!emp||parent(4,r)==emp)
 return ['采购合计 '+sum(rows,r=>r[3])+' 元',['订单','负责人','供应商','金额'],rows.map(r=>[r[0],parent(4,r)[1],r[2],r[3]])]}
 if(/未入账|没有入账|未找到凭证|未记账/.test(q)){
 let rows=a.flatMap(x=>x.p.filter(p=>!js.some(j=>parent(3,j)==p)).map(p=>[x.e[1],x.b[0],p[0],p[2]]))
 return ['成功付款中未匹配凭证的有 '+rows.length+' 笔',['员工','报销单','付款单','金额'],rows]}
 if(emp&&/部门/.test(q))return [emp[1]+'属于'+parent(0,emp)[1],['工号','姓名','部门号','状态'],[emp]]
 if(/离职|未结清|未付清/.test(q)){
 if(!m.complete)return ['付款同步未完成，暂不判断未结清风险。',[],[]]
 let r=a.filter(x=>/离职/.test(q)?x.flag:x.due>m.threshold)
 return result('超过阈值的报销单 '+r.length+' 张，差额 '+sum(r,x=>x.due)+' 元',r)}
 if(/部门/.test(q))return [totals[0][0]+'最高，'+totals[0][1]+' 元',['部门','已审批报销额'],totals]
 if(/报销|付款/.test(q)&&(emp||/全部|合计|所有/.test(q)))return result((emp?.[1]||'全部员工')+'已审批 '+sum(a,x=>x.b[3])+' 元，成功付款 '+sum(a,x=>x.paid)+' 元',a)
 return ['未识别问题，请点选下方示例。',[],[]]
 }
 return {ask,bills,parent,t}
}
