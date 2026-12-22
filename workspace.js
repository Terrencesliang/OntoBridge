async function request(action,data={}){
 let res=await fetch('/enterprise',{method:'POST',headers:{'X-Studio':'1'},body:JSON.stringify({version,action,...data})})
 if(!res.ok)throw Error('登录过期或无权访问')
 let body=await res.json()
 if(body.error)throw Error(body.error)
 return body
}
let currentTab=10
function refreshWorkspace(){
 let blocks=[...document.querySelectorAll('#desk>section')]
 navigation();refreshHub()
 $('publish').innerHTML=m.tables.map((t,i)=>'<label><input type="checkbox" id="pub'+i+'" '+(t.published?'checked':'')+'>'+h(t.name)+'　</label>').join('')
 jump(currentTab,false);drawMap();jobs()
 initSources()
}
function jump(i,scroll=true){
 currentTab=i
 const pages=document.querySelectorAll('#desk>section')
 pages.forEach((page,j)=>page.hidden=j!==i)
 selectTab(i)
 if(scroll){say('');window.scrollTo(0,0)}
}
const subjects=[
 ['采购与库存','采购订单 供应商 物料 库存 仓库 员工'],
 ['生产与质检','质检记录 生产工单 设备 产品 销售订单 产线'],
 ['销售与回款','客户 销售订单 应收账款 员工 发货单 仓库'],
 ['费用与凭证','部门 员工 报销单 会计凭证 付款单 费用'],
 ['产品与用料','产品 物料清单 物料 库存 仓库'],
 ['全部对象','']]
let subject=0
function topicButtons(el){el.innerHTML=subjects.map(([name],j)=>'<button class="'+(subject===j?'':'alt')+'" onclick="subject='+j+';jump(0);drawMap()">'+name+'</button>').join('')}
function drawMap(reset=false){
 $('topicMenu')?.remove()
 let a=m.tables,positions=JSON.parse(localStorage.getItem('graph-layout-unified')||'{}'),height=Math.max(300,Math.ceil(a.length/3)*190)
 $('neighborhood').innerHTML=''
 if(!a.length){$('canvas').innerHTML='<p>工作区还是空的。先导入练习库，或通过「创建对象」加载样表。</p><button onclick="jump(2)">接入数据库</button><button class="alt" onclick="jump(4)">创建对象</button>';return}
 let topicMode=true
 let ids=topicMode&&subjects[subject][1]?subjects[subject][1].split(' ').map(n=>a.findIndex(t=>t.name===n)).filter(i=>i>=0):a.map((_,i)=>i)
 if(!ids.length)ids=a.map((_,i)=>i)
 height=Math.max(300,Math.ceil(ids.length/3)*190)
 if(topicMode)positions=JSON.parse(localStorage.getItem('topic-'+subject)||'{}')
 let xy=a.map((t,i)=>!reset&&positions[t.name]||[22+ids.indexOf(i)%3*342,40+Math.floor(ids.indexOf(i)/3)*190])
 $('canvas').innerHTML='<button class="alt" onclick="drawMap(true)">自动排列</button><div style="width:940px;background:radial-gradient(#cfdfda 1px,transparent 1px) 0 0/18px 18px #f4f9f8;position:relative;height:'+height+'px"><svg id="lines" width="940" height="'+height+'"></svg>'+a.map((t,i)=>'<div id="card'+i+'" style="position:absolute;cursor:move;touch-action:none;user-select:none;width:212px;padding:12px;background:white;border:1px solid #93b9ae;border-radius:12px;box-shadow:0 5px 12px #123e3912;white-space:nowrap;overflow:hidden;text-overflow:ellipsis"><b>'+h(t.name)+'</b> · '+t.rows.length+' 条<br><small>◆ '+h(t.cols[t.pk])+' · '+t.cols.length+' 属性</small><br><button onclick="visit('+i+',0)">实例</button><button class="alt" onclick="beginLink('+i+')">关系</button><br><select aria-label="来源属性">'+opts(t.cols)+'</select><button class="port" title="拖到目标对象主键">● →</button></div>').join('')+'</div>'
 if(topicMode){
  $('canvas').insertAdjacentHTML('beforebegin','<div id="topicMenu"></div>')
  topicButtons($('topicMenu'))
  a.forEach((_,i)=>$('card'+i).hidden=!ids.includes(i))
 }
 function paint(){
 xy.forEach(([x,y],i)=>{let el=$('card'+i);el.style.left=x+'px';el.style.top=y+'px'})
 $('lines').innerHTML=m.edges.map(([i,k,r,j],n)=>{
 if(!ids.includes(i)||!ids.includes(j))return ''
 let [x,y]=xy[i],[u,v]=xy[j];x+=105;u+=105;y+=60;v+=60
 let mid=(x+u)/2,cy=(y+v)/2,dx=u-x,dy=v-y
 let bend=i==j?140:Math.abs(dx)>450?-150:0
 let theta=Math.atan2(dy,dx)*180/Math.PI
 return '<path d="M '+x+' '+y+' Q '+(mid+(i==j?260:0))+' '+(cy+bend)+' '+u+' '+v+'" stroke="#267864" stroke-width="2" fill="none"/><g transform="translate('+(mid+(i==j?131:0))+' '+(cy+bend/2)+')"><path d="M-7 -5 L7 0 L-7 5Z" fill="#267864" transform="rotate('+theta+')"/><text text-anchor="middle" y="-10" font-size="13" fill="#124639">'+h(r)+'</text></g>'
 }).join('')
 }
 paint()
 function storePositions(){a.forEach((t,i)=>positions[t.name]=xy[i]);localStorage.setItem(topicMode?'topic-'+subject:'graph-layout-unified',JSON.stringify(positions))}
 if(reset)storePositions()
 a.forEach((t,i)=>{
 let el=$('card'+i);wire(el,i)
 el.onpointerdown=e=>{
 if(e.target.closest('button,select'))return
 if(!ids.includes(i)||!ids.includes(j))return ''
 let [x,y]=xy[i];el.setPointerCapture(e.pointerId)
 el.onpointermove=f=>{xy[i]=[Math.max(0,Math.min(725,x+f.clientX-e.clientX)),Math.max(0,Math.min(height-144,y+f.clientY-e.clientY))];paint()}
 el.onlostpointercapture=()=>{el.onpointermove=null;storePositions()}
 }
 })
 visit(ids[0],0)
}
function beginLink(i){$('from').value=i;fields();jump(5);$('rel').focus()}
function visit(i,n){
 let t=m.tables[i],row=t.rows[n]
 if(!row){$('neighborhood').textContent='空表';return}
 let rows=[]
 for(let [a,k,l,b] of m.edges){
 let x=m.tables[a],y=m.tables[b]
 if(a==i)y.rows.forEach((r,j)=>{if(row[k]==r[y.pk])rows.push([l+' → ',b,j])})
 if(b==i)x.rows.forEach((r,j)=>{if(row[t.pk]==r[k])rows.push(['← '+l,a,j])})
 }
 $('neighborhood').innerHTML='<article><b>'+h(t.name)+'</b><select onchange="visit('+i+',+this.value)">'+opts(t.rows.map(r=>r[t.pk]),n)+'</select>直接关联 '+rows.length+' 条（最多显示 100 条）</article>'+grid(t.cols,[row])+rows.slice(0,100).map(([r,b,j])=>{let o=m.tables[b];return '<button class="alt" onclick="visit('+b+','+j+')">'+h(r)+'　'+h(o.name)+' · '+h(o.rows[j][o.pk])+'</button>'}).join('')
}
async function publishModel(){
 let n=structuredClone(m)
 n.tables.forEach((t,i)=>t.published=$('pub'+i).checked)
 await openModel(n)
 say('问答发布范围已更新')
}
const choices=(items)=>items.map(s=>'<option>'+h(s)+'</option>').join('')
async function tables(){
 $('dbtable').innerHTML=''
 let names=await request('tables',{src:$('source').value})
 if(!names.length)return say('当前库没有可读表')
 $('dbtable').innerHTML='<select id="dbName" onchange="columns()">'+choices(names)+'</select><span id="params"></span>'
 await columns()
}
async function columns(){
 $('params').innerHTML=''
 let name=$('dbName').value,cols=await request('cols',{src:$('source').value,table:name})
 $('params').innerHTML='主键<select id="primary">'+choices(cols)+'</select>增量字段<select id="cursor">'+choices(cols)+'</select>原始表名<input id="dest" value="'+h(name)+'"><button onclick="syncNow()">首次导入</button>'
 $('cursor').selectedIndex=cols.length-1
}
async function syncNow(id,full=false){
 if(full&&!confirm('全量同步会用来源表替换本地记录，包含删除。继续吗？'))return
 let data=id?{id,full}:{src:$('source').value,table:$('dbName').value,key:$('primary').value,cursor:$('cursor').value,name:$('dest').value.trim()}
 say('读取中…');await request('sync',data);await openModel();closeDB()
 if(!id){startGuide();chooseRaw(m.raw.length-1);return}
 say('已同步到原始表，已有映射自动更新。')
}
async function simulate(){await request('change');say('练习库已新增一笔、更新一笔。点击增量同步查看结果。')}
async function accounts(data={}){
 const res=await fetch('/accounts',{method:'POST',headers:{'X-Studio':'1'},body:JSON.stringify(data)})
 if(!res.ok){location.replace('http://127.0.0.1:18747/');return}
 const x=await res.json()
 if(x.error){say(x.error);return}
 $('current').textContent=x.me+' · 管理员'
 $('members').replaceChildren()
 for(let [name,role] of x.accounts){
  let row=document.createElement('article'),label=document.createElement('b')
  label.textContent=name+(name===x.me?'（我）':'')
  row.append(label,role==='admin'?'管理员':'普通用户')
  if(name!==x.me)for(let action of ['role','remove']){
   let button=document.createElement('button');button.className='alt'
   button.textContent=action==='remove'?'删除账号':role==='admin'?'改为普通用户':'设为管理员'
   button.onclick=()=>{if(confirm(name+' · '+button.textContent+'？该账号需重新登录。'))accounts({action,name,role:role==='admin'?'reader':'admin'})}
   row.append(button)
  }
  $('members').append(row)
 }
 if(data.action){$('addUser').reset();say('账号设置已更新')}
}
$('addUser').onsubmit=e=>{
 e.preventDefault()
 accounts({action:'create',name:$('newName').value,password:$('newPass').value,role:$('newRole').value})
}
async function signOut(){
 await fetch('/signout',{method:'POST',headers:{'X-Studio':'1'}})
 location.replace('http://127.0.0.1:18747/login')
}
window.addEventListener('pageshow',e=>{if(e.persisted)location.reload()})
openModel().then(()=>accounts()).catch(err=>say(err.message))
