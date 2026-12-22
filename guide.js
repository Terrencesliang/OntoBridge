const modules=[
 ['工作台',[10],'M3 10L12 3L21 10V21H15V14H9V21H3Z'],
 ['数据中心',[2,3,8],'M3 6C3 1 21 1 21 6S3 11 3 6V18C3 23 21 23 21 18V6M3 12C3 17 21 17 21 12'],
 ['本体建模',[11,4,9,5],'M12 2L22 7L12 12L2 7ZM2 12L12 17L22 12M2 17L12 22L22 17'],
 ['知识图谱',[0,6],'M9 5a3 3 0 1 0 6 0a3 3 0 1 0-6 0M2 18a3 3 0 1 0 6 0a3 3 0 1 0-6 0M16 18a3 3 0 1 0 6 0a3 3 0 1 0-6 0M6 15l5-7m2 0 5 7M8 18H16'],
 ['发布管理',[1],'M12 16V3M7 8L12 3L17 8M3 14V21H21V14'],
 ['系统设置',[7],'M3 6H21M3 12H21M3 18H21M8 4V8M16 10V14M10 16V20']]
const titles=['模型画布','发布范围','连接与同步','导入文件','业务对象','关系定义','记录追溯','账号与权限','原始表与清洗','身份映射','工作台','建模向导']
function navigation(){
 $('sections').innerHTML=modules.map(([name,ids,path])=>'<button class="alt" data-tab="'+ids[0]+'" onclick="jump('+ids[0]+')"><svg viewBox="0 0 24 24"><path d="'+path+'"/></svg>'+name+'</button>').join('')
 dashboard()
}
function selectTab(i){
 let [title,ids]=modules.find(x=>x[1].includes(i))
 $('pageTitle').textContent=i===7?'账号与权限':title
 document.querySelectorAll('#sections button').forEach(b=>b.classList.toggle('current',+b.dataset.tab===ids[0]))
 $('subnav').innerHTML=ids.length===1?'':ids.map(j=>'<button class="'+(i===j?'on':'')+'" onclick="jump('+j+')">'+titles[j]+'</button>').join('')
 if(i===11&&!$('wizard').children.length)stepOne()
}
const tile=(action,title,sub)=>'<button class="tile" onclick="'+action+'"><strong>'+title+'　↗</strong><small>'+sub+'</small></button>'
function dashboard(){
 $('dashboard').innerHTML='<div class="stats">'+[['数据库连接','<b id="sourceCount">…</b>'],['原始表',m.raw.length],['业务对象',m.tables.length],['对象关系',m.edges.length]].map(([name,value])=>'<div><small>'+name+'</small><b>'+value+'</b></div>').join('')+'</div><div class="heading"><b>从哪里开始？</b></div><div class="choices">'+tile('startGuide()','开始建模','第一次使用？用采购订单示例走完 5 步。')+tile('jump(2)','接入数据','连接数据库、导入 Excel 或管理同步。')+'</div><br><div class="heading"><b>业务对象</b><button class="alt" onclick="jump(0)">查看图谱 →</button></div>'+m.tables.map((t,i)=>'<div class="entry"><div><b>'+h(t.name)+'</b><small>'+t.rows.length+' 条数据 · '+t.cols.length+' 个属性</small></div><span class="pill '+(t.published?'ok':'')+'">'+(t.published?'已发布':'未发布')+'</span><button class="alt" onclick="mapping('+i+')">管理</button></div>').join('')
 $('dashboard').insertAdjacentHTML('afterbegin','<div class="stepbox"><b>企业业务图谱 · 模拟数据</b><p>选择业务主题，点击卡片上的实例，沿关系查看来源和去向。</p><div id="topics"></div></div>'),topicButtons($('topics'))
}
let dbNames=[]
async function initSources(){
 dbNames=await request('sources')
 $('sourceCount').textContent=dbNames.length
 $('sourceList').innerHTML=dbNames.map((s,i)=>'<div class="dbline"><div><b>'+h(s)+'</b><small>'+(s==='练习库'?'本地 SQLite · ':'')+m.raw.filter(t=>t.source?.src===s).length+' 张表已接入</small></div><button class="alt" onclick="openDB(false,'+i+')">选择数据表 →</button></div>').join('')
}
function closeDB(){$('dbSetup').hidden=$('dbImport').hidden=true}
async function openDB(add=false,i=0){
 closeDB()
 if(add){$('dbSetup').hidden=false;$('dbSetup').querySelector('details').open=true;return}
 $('dbImport').hidden=false
 $('connect').innerHTML='<select id="source" onchange="tables()">'+choices(dbNames)+'</select><div id="dbtable"></div>'
 $('source').value=dbNames[i];await tables()
}
function jobs(){
 $('jobs').innerHTML='<div class="heading"><b>同步任务</b><button class="alt" onclick="openModel()">刷新状态</button></div>'+m.raw.map((t,i)=>{
 let s=t.source;if(!s)return ''
 return '<article><div class="dbline"><div><b>'+h(t.name)+'</b><small>'+h(s.src)+' · '+h(s.time.replace('T',' '))+' · '+t.rows.length+' 条</small></div><span class="pill">'+(s.error?'同步失败':s.interval?'每 '+s.interval+' 分钟':'手动')+'</span><button onclick="syncNow(m.raw['+i+'].source.id)">增量同步</button></div><details><summary>任务设置与同步详情</summary><p>'+h(s.error||'上次新增 '+s.stats[0]+' 条，更新 '+s.stats[1]+' 条')+' · 增量字段 '+h(s.cursor)+' · 当前值 '+h(s.last??'空')+'</p><select onchange="schedule('+i+',+this.value)">'+[0,1,5,15,60].map(n=>'<option value="'+n+'" '+(n===(s.interval||0)?'selected':'')+'>'+(n?'每 '+n+' 分钟':'仅手动')+'</option>').join('')+'</select><button class="alt" onclick="syncNow(m.raw['+i+'].source.id,true)">全量同步</button>'+(s.src==='练习库'?'<button class="alt" onclick="simulate()">模拟新增和修改</button>':'')+'</details></article>'
 }).join('')
}
let w={}
function startGuide(){stepOne();jump(11)}
function screen(i,content,back='',next=''){
 $('wizard').innerHTML='<div class="steps">'+['接入数据','确认数据','定义对象','建立关系','预览发布'].map((s,j)=>'<span class="'+(j<i?'done':'')+'">'+(j+1)+'　'+s+'</span>').join('')+'</div>'+content+(back?'<div class="foot"><button class="alt" onclick="'+back+'">← 上一步</button>'+next+'</div>':'')
 say('');window.scrollTo(0,0)
}
function stepOne(){
 w={version}
 screen(1,'<h3>选择数据来源</h3><p>想先体验流程？从示例开始。最后一步确认之前，不会新增业务对象。</p><div class="choices">'+tile('sampleOrder()','使用采购订单示例','3 笔模拟采购，尝试按工号关联员工。')+tile("document.getElementById('guideFile').click()",'上传 Excel / CSV','首行为字段名，支持选择工作表。')+tile('chooseTable()','使用已有原始表','从数据中心已导入的表开始。')+tile('jump(2)','连接数据库','选择数据表后，首次导入会回到向导。')+'</div><input type="file" hidden id="guideFile" accept=".xls,.xlsx,.csv" onchange="guideFile(this.files[0])"><div id="pick"></div>')
}
function chooseTable(){
 $('pick').innerHTML=m.raw.length?'<select id="pickRaw">'+opts(rawNames())+'</select><button onclick="chooseRaw(+(document.getElementById(\'pickRaw\').value))">使用这张表</button>':'请先导入数据'
}
function sampleOrder(){
 setupTable('采购订单',['订单号','采购员工号','供应商','金额'],[['PO001','A01','青禾包装','12000'],['PO002','A02','星川材料','8000'],['PO003','A01','云帆印刷','5000']])
}
async function guideFile(f){
 if(!f)return
 let tabs=await api(f,f.name.split('.').pop().toLowerCase())
 $('pick').innerHTML='工作表<select id="which">'+opts(tabs.map(t=>t[0]))+'</select><button id="useTab">使用这张表</button>'
 $('useTab').onclick=()=>{let [n,[cols,...rows]]=tabs[$('which').value];setupTable(n==='CSV'?f.name.slice(0,-4):n,cols,rows)}
 if(tabs.length===1)$('useTab').click()
}
function freeName(n,items){let name=n,i=1;while(items.some(t=>t.name===name))name=n+'_'+(++i);return name}
function setupTable(name,cols,rows){
 if(!rows.length)return say('请至少添加一条数据')
 const unique=cols.map((c,j)=>rows.every(r=>r[j])&&new Set(rows.map(r=>r[j])).size===rows.length)
 let pk=cols.findIndex((c,j)=>unique[j]&&/(id|编号|单号|工号|编码|号$)/i.test(c))
 if(pk<0)pk=Math.max(0,unique.indexOf(true))
 let types=cols.map((c,j)=>j!==pk&&!/(编号|工号|手机|电话|编码|账号|id|号$)/i.test(c)&&rows.every(r=>/^-?(0|[1-9]\d*)(\.\d+)?$/.test(r[j]))?'数值':rows.every(r=>/^\d{4}-\d\d-\d\d$/.test(r[j]))?'日期':'文本')
 w={version,raw:{name:freeName(name,m.raw),cols,rows,types,pk},base:m.raw.length,fresh:true}
 confirmTable()
}
async function chooseRaw(i){
 const clean=(await request('preview',{draft:m})).raw
 w={version,raw:clean[i],base:i,fresh:false};confirmTable()
}
function confirmTable(){
 let t=w.raw
 screen(2,'<div class="stepbox"><h3>核对原始数据</h3><p>'+t.rows.length+' 行 · '+t.cols.length+' 列，预览前 5 行。主键是每行唯一且稳定的编号。</p>表名<input id="wName" value="'+h(t.name)+'" '+(!w.fresh?'disabled':'')+'>主键<select id="wKey" '+(!w.fresh?'disabled':'')+'>'+opts(t.cols,t.pk)+'</select>'+grid(t.cols,t.rows.slice(0,5))+'</div>','stepOne()','<button onclick="validateRaw()">下一步 →</button>')
}
async function validateRaw(){
 let t=w.raw
 t.name=$('wName').value.trim();t.pk=+$('wKey').value;t.types[t.pk]='文本'
 if(w.fresh){let n=structuredClone(m);n.raw.push(t);await request('preview',{draft:n})}
 w.attrs=t.cols.slice();w.enabled=t.cols.map(()=>true);w.name=freeName(t.name,m.tables);w.links=[]
 defineObject()
}
function defineObject(){
 let t=w.raw
 screen(3,'<div class="heading"><b>业务对象名称 <input id="wObj" value="'+h(w.name)+'"></b><button class="alt" onclick="recommend(this)">✧ AI 推荐名称与关系</button></div><p>AI 只接收表名、列名和已有对象的主键名称。取消勾选可排除不需要的列。</p>'+t.cols.map((c,j)=>'<div class="maprow"><label><input type="checkbox" id="use'+j+'" '+(w.enabled[j]?'checked':'')+' '+(j===t.pk?'disabled':'')+'>'+h(c)+'</label> → <input id="attr'+j+'" value="'+h(w.attrs[j])+'"><select id="kind'+j+'">'+opts(types,types.indexOf(t.types[j]))+'</select>'+(j===t.pk?'主键':'')+'</div>').join('')+'<details><summary>这张表只是补充已有对象的字段？</summary><p>先保存原始表，再确认身份匹配，在已有对象的属性映射中选择补充字段。</p><button class="alt" onclick="mergeRaw()">转到身份映射</button></details>','confirmTable()','<button onclick="candidateLinks()">下一步 →</button>')
}
async function mergeRaw(){
 if(w.fresh){let n=structuredClone(m);n.raw.push(w.raw);await openModel(n)}
 let i=w.base;stepOne();jump(9);if($('right')){$('right').value=i;identityFields()}
}
async function recommend(button){
 button.disabled=true;button.textContent='分析中…'
 try{
  let rec=await request('suggest',{name:w.raw.name,cols:w.raw.cols,targets:m.tables.map(t=>[t.name,t.cols[t.pk]])})
  if(!button.isConnected)return
  w.links=rec.links;$('wObj').value=freeName(rec.name,m.tables)
  rec.attrs.forEach((s,i)=>$('attr'+i).value=s)
  say('建议已填入，请核对名称。下一步会显示字段匹配结果。')
 }finally{button.disabled=false;button.textContent='✧ AI 推荐名称与关系'}
}
function ensureVersion(){
 if(w.version!==version)throw Error('数据已更新，请返回第一步重新选择')
}
async function candidateLinks(){
 ensureVersion()
 let t=w.raw,n=structuredClone(m)
 w.name=$('wObj').value.trim()
 let obj={base:w.base,name:w.name,pk:0,fields:[],cols:[],types:[],rows:[],published:false}
 t.cols.forEach((_,j)=>{
  w.attrs[j]=$('attr'+j).value.trim();w.enabled[j]=$('use'+j).checked
  if(!w.enabled[j])return
  if(j===t.pk)obj.pk=obj.cols.length
  obj.fields.push([w.base,j]);obj.cols.push(w.attrs[j]);obj.types.push(types[$('kind'+j).value])
 })
 if(w.fresh)n.raw.push(t)
 n.tables.push(obj)
 let res=await request('preview',{draft:n})
 w.n=n;w.obj=res.tables.at(-1);w.candidates=[]
 for(let [j,other] of m.tables.entries()){
  let ids=new Set(other.rows.map(r=>r[other.pk]))
  obj.fields.forEach(([,k],index)=>{
   let hint=w.links.find(([a,b])=>a===k&&b===j)
   let hit=w.obj.rows.filter(r=>ids.has(r[index])).length
   if(!hint&&(!hit||index===obj.pk))return
   let rel=hint?.[2]||(other.name==='员工'&&t.cols[k].includes('采购')?'采购负责人是':'关联'+other.name)
   w.candidates.push({index,j,rel,hit,ai:!!hint})
  })
 }
 linkScreen()
}
function linkScreen(){
 let o=w.obj
 screen(4,'<h3>确认对象之间的关系</h3><p>仅勾选业务含义正确的关系。匹配率按实际编号计算，未完全匹配的关系需先清洗数据。没有关系也可以继续。</p><div id="candidates"></div><div class="maprow"><select id="manualAttr">'+opts(o.cols)+'</select> → <select id="manualTarget">'+opts(m.tables.map(t=>t.name+' · '+t.cols[t.pk]))+'</select><button class="alt" onclick="manualLink()">添加候选</button></div>','defineObject()','<button onclick="review()">下一步 →</button>')
 drawCandidates()
}
function manualLink(){
 readLinks()
 let j=+$('manualTarget').value,index=+$('manualAttr').value,t=m.tables[j]
 if(!t||w.candidates.some(c=>c.index===index&&c.j===j))return say('目标不存在或关系已列出')
 let keys=new Set(t.rows.map(r=>r[t.pk]))
 w.candidates.push({j,index,hit:w.obj.rows.filter(r=>keys.has(r[index])).length,rel:'关联'+t.name})
 drawCandidates()
}
function drawCandidates(){
 $('candidates').innerHTML=w.candidates.map(({index,j,rel,hit,ai,checked},i)=>{
 let count=w.obj.rows.length,t=m.tables[j]
 return '<div class="entry"><input type="checkbox" id="link'+i+'" '+(checked?'checked':'')+' '+(!count||hit!==count?'disabled':'')+'><div><b>'+h(w.obj.cols[index])+' → '+h(t.name)+' · '+h(t.cols[t.pk])+'</b><small>'+(ai?'AI 推荐':'字段匹配')+'　'+hit+' / '+count+' 条匹配</small></div>关系名<input id="verb'+i+'" value="'+h(rel)+'"></div>'
 }).join('')||'<p>未发现可直接关联的编号。</p>'
}
function readLinks(){w.candidates.forEach((c,i)=>{c.checked=$('link'+i).checked;c.rel=$('verb'+i).value.trim()})}
async function review(){
 ensureVersion();readLinks()
 let n=structuredClone(w.n),o=w.obj,x=n.tables.length-1
 for(let c of w.candidates)if(c.checked)n.edges.push([x,c.index,c.rel,c.j])
 await request('preview',{draft:n});w.final=n
 let paths=n.edges.filter(e=>e[0]===x).map(([,k,label,j])=>'<div class="maprow"><b class="tag">'+h(o.name)+' · '+h(o.cols[k])+'</b> ─ '+h(label)+' → <b class="tag">'+h(m.tables[j].name)+'</b>'+(m.tables[j].published?'':'目标未发布，用户暂不可追溯')+'</div>')
 screen(5,'<div class="stepbox"><h3>'+h(o.name)+'</h3><p>已通过主键、类型和关系检查 · '+o.rows.length+' 条数据 · '+o.cols.length+' 个属性 · '+paths.length+' 条关系</p>'+paths.join('')+grid(o.cols,o.rows.slice(0,5))+'</div><details><summary>发布前测试问答</summary><p>问题和对象结构发送给 DeepSeek，行数据在本地计算。测试可访问未发布对象。</p><input id="trialQ" value="'+h(o.name)+'一共有多少条记录？"><button class="alt" onclick="trial()">测试问答</button><div id="trialOut"></div></details><p>确认发布后，所有登录用户都能查询这些属性和后续更新。不确定时可选择仅保存。</p>','linkScreen()','<div><button class="alt" onclick="finish(false)">仅保存</button><button onclick="finish(true)">确认发布</button></div>')
}
async function trial(){
 $('trialOut').textContent='查询中…'
 try{let r=await request('trial',{draft:w.final,q:$('trialQ').value});$('trialOut').innerHTML=h(r.title)+grid(r.cols,r.rows)}catch(e){$('trialOut').textContent=e.message}
}
async function finish(publish){
 ensureVersion()
 let n=w.final;n.tables.at(-1).published=publish
 await openModel(n);stepOne();jump(10);say(publish?'发布成功，可进入业务问答验证。':'已保存，用户暂时不可见。')
}
