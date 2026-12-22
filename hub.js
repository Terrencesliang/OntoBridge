const rawNames=()=>m.raw.map(t=>t.name)
async function schedule(i,interval){
 let n=structuredClone(m);n.raw[i].source.interval=interval;await openModel(n)
}
async function connectDB(save){
 let data={save}
 for(let el of $('conn').querySelectorAll('input,select'))data[el.id==='alias'?'name':el.id]=el.value
 let r=await request('connect',data)
 if(save){$('password').value='';await initSources();closeDB()}
 say((save?'连接已保存':'测试成功')+' · '+r.count+' 张表')
}
function refreshHub(){
 $('mapping').innerHTML=''
 $('rawPanel').innerHTML=m.raw.length?'<select id="rawSelect" onchange="showRaw()">'+opts(rawNames())+'</select><div id="rawInfo"></div>':'请先导入原始表或连接数据库。'
 if(m.raw.length)showRaw()
 $('identity').innerHTML=m.raw.length<2?'至少需要两张原始表。':'主表<select id="left" onchange="identityFields()">'+opts(rawNames())+'</select>补充表<select id="right" onchange="identityFields()">'+opts(rawNames(),1)+'</select><div id="identityFields"></div><div id="pairs"></div>'
 if(m.raw.length>=2)identityFields()
}
const transforms=['','trim','upper','mask','cents']
function showRaw(){
 let i=+$('rawSelect').value,t=m.raw[i]
 $('rawInfo').innerHTML='<p>'+t.rows.length+' 条原始记录 · '+t.cols.length+' 列 · 来源 '+h(t.source?.src||'导入数据')+'</p><button onclick="mapping(-1,'+i+')">从本表创建业务对象</button><details open><summary>原始数据 · 前 10 条</summary>'+grid(t.cols,t.rows.slice(0,10))+'</details><hr>主键 <select id="rawKey" '+(t.source?'disabled':'')+'>'+opts(t.cols,t.pk)+'</select><p>保留原值，仅将清洗结果用于建模。已绑定的主键不能直接切换。</p>'+t.cols.map((c,k)=>'<div class="maprow">'+h(c)+'<select id="clean'+k+'">'+opts(['保持原值','去首尾空格','转大写','掩码','分转元'],transforms.indexOf(t.rules?.[k]||''))+'</select></div>').join('')+'<button class="alt" onclick="cleanRaw(false)">预览清洗</button><button onclick="cleanRaw(true)">保存规则</button><div id="cleanPreview"></div>'
}
async function cleanRaw(save){
 let n=structuredClone(m),i=+$('rawSelect').value,t=n.raw[i]
 t.pk=+$('rawKey').value;t.rules=Object.fromEntries(t.cols.map((_,k)=>[k,transforms[$('clean'+k).value]]))
 let result=await request('preview',{draft:n})
 if(save){await openModel(n);$('rawSelect').value=i;showRaw()}
 $('cleanPreview').innerHTML=grid(t.cols,result.raw[i].rows.slice(0,10))
}
let paired=[],sourceRows=[],otherRows=[]
function identityFields(){
 $('pairs').innerHTML=''
 let a=+$('left').value,b=+$('right').value,x=m.raw[a],y=m.raw[b]
 let prev=m.matches.find(r=>r.a===a&&r.b===b)
 $('identityFields').innerHTML=a==b?'请选择不同的表':'匹配字段<select id="lk" onchange="clearPairs()">'+opts(x.cols,prev?.l??x.pk)+'</select> ＝ <select id="rk" onchange="clearPairs()">'+opts(y.cols,prev?.r??y.pk)+'</select><button onclick="compareIds()">预览匹配</button><p>已确认 '+(prev?.pairs.length||0)+' 对。补充表仅按已确认的主键对取值，新增记录需要重新确认。</p>'
}
function clearPairs(){$('pairs').innerHTML=''}
async function compareIds(){
 const a=+$('left').value,b=+$('right').value,l=+$('lk').value,r=+$('rk').value
 let raw=(await request('preview',{draft:m})).raw
 let x=raw[a],y=raw[b]
 const unique=(rows,k)=>{let map=new Map();for(let row of rows)if(row[k])map.set(row[k],map.has(row[k])?null:row);return map}
 let xs=unique(x.rows,l),ys=unique(y.rows,r)
 sourceRows=x.rows;otherRows=y.rows
 let saved=new Map(m.matches.find(link=>link.a==a&&link.b==b)?.pairs||[])
 paired=x.rows.map(row=>[row[x.pk],saved.get(row[x.pk])||(xs.get(row[l])?ys.get(row[l])?.[y.pk]:null)||''])
 $('pairs').innerHTML='<div id="pairList"></div><datalist id="keys">'+choices(y.rows.map(row=>row[y.pk]))+'</datalist><button onclick="acceptIds()">确认并保存匹配</button>'
 drawPairs(0)
}
function drawPairs(page){
 let a=m.raw[$('left').value],b=m.raw[$('right').value],y=new Map(otherRows.map(r=>[r[b.pk],r]))
 $('pairList').innerHTML='<p>已选择 '+paired.filter(p=>p[1]).length+' / '+paired.length+' 对 · 补充表主键可手动改写或清空。确认会保存所有页。</p>'+paired.slice(page,page+20).map(([key,v],j)=>'<div class="maprow">'+h(key)+' · '+h(sourceRows[page+j][+$('lk').value])+' → <input list="keys" placeholder="未匹配" value="'+h(v)+'" onchange="paired['+(page+j)+'][1]=this.value.trim();drawPairs('+page+')"> '+h(y.get(v)?.[+$('rk').value]||'待核对')+'</div>').join('')+(page?'<button onclick="drawPairs('+(page-20)+')">上一页</button>':'')+(page+20<paired.length?'<button onclick="drawPairs('+(page+20)+')">下一页</button>':'')
}
async function acceptIds(){
 let n=structuredClone(m),a=+$('left').value,b=+$('right').value
 n.matches=n.matches.filter(link=>link.a!=a||link.b!=b)
 n.matches.push({a,b,l:+$('lk').value,r:+$('rk').value,pairs:paired.filter(p=>p[1])})
 await openModel(n);$('left').value=a;$('right').value=b;identityFields()
}
let editing,baseIndex
function mapping(i=-1,a=0){
 if(!m.raw.length){jump(3);return}
 editing=i;let t=m.tables[i];baseIndex=t?.base??a
 jump(4)
 let base=m.raw[baseIndex]
 $('mapping').innerHTML='<b>'+(t?'编辑属性映射':'创建业务对象')+'</b><p>主表 <select '+(t?'disabled':'')+' onchange="mapping(-1,+this.value)">'+opts(rawNames(),baseIndex)+'</select> 对象名<input id="objName" value="'+h(t?.name||base.name)+'"></p><p>按列选择来源与类型。要补充其他系统的属性，请先配置身份映射。</p><div id="attrRows"></div><button class="alt" onclick="attr()">＋ 添加属性</button><button class="alt" onclick="saveMap(false)">预览映射</button><button onclick="saveMap(true)">保存对象</button><button class="alt" onclick="document.getElementById(\'mapping\').innerHTML=\'\'">取消</button><div id="mapped"></div>'
 let f=t?.fields||base.cols.map((_,j)=>[baseIndex,j])
 f.forEach(([b,k],j)=>attr(b,k,t?.cols[j]||base.cols[j],t?.types[j]||base.types[j],j===(t||base).pk,j))
}
function attr(b=baseIndex,k=0,name='',type='文本',pk=false,index=-1){
 let row=document.createElement('div');row.className='maprow';row.dataset.old=index;row.dataset.pk=pk?'1':'0'
 let choices=[baseIndex,...m.matches.filter(r=>r.a==baseIndex).map(r=>r.b)]
 row.innerHTML='<input placeholder="业务属性" value="'+h(name)+'"><select>'+opts(types,types.indexOf(type))+'</select> ← <select '+(pk?'disabled':'')+'>'+choices.map(n=>'<option value="'+n+'" '+(b===n?'selected':'')+'>'+h(m.raw[n].name)+'</option>').join('')+'</select><select '+(pk?'disabled':'')+'>'+opts(m.raw[b].cols,k)+'</select>'+(pk?'◆ 主键':'<button class="alt" onclick="this.parentElement.remove()">移除</button>')
 let [,source,col]=row.querySelectorAll('select')
 source.onchange=()=>col.innerHTML=opts(m.raw[source.value].cols)
 $('attrRows').append(row)
}
async function saveMap(save){
 let n=structuredClone(m),rows=[...$('attrRows').children],t={name:$('objName').value.trim(),fields:[],cols:[],rows:[],types:[],base:baseIndex,pk:rows.findIndex(r=>r.dataset.pk==='1'),published:false}
 for(let row of rows){
  let [kind,b,k]=row.querySelectorAll('select')
  t.cols.push(row.querySelector('input').value.trim());t.types.push(types[kind.value]);t.fields.push([+b.value,+k.value])
 }
 for(let e of n.edges)if(e[0]==editing){
  let j=rows.findIndex(r=>+r.dataset.old===e[1])
  if(j<0)return say('属性已用于关系，请先删除关系')
  e[1]=j
 }
 let i=editing<0?n.tables.length:editing
 n.tables[i]=t
 let result=(await request('preview',{draft:n})).tables[i]
 $('mapped').innerHTML='<p>预览前 10 条，未关联的补充属性留空。</p>'+grid(t.cols,result.rows.slice(0,10))
 if(!save)return
 if(m.tables[i]?.published&&!confirm('修改后此对象会暂停发布，请核对后重新发布。'))return
 await openModel(n);say('对象已保存，可前往模型画布建立关系。')
}
function wire(el,i){
 const port=el.querySelector('.port')
 port.onpointerdown=e=>{
  e.stopPropagation();port.setPointerCapture(e.pointerId)
  const hit=f=>document.elementFromPoint(f.clientX,f.clientY)?.closest('[id^="card"]')
  function clear(){document.querySelectorAll('.drop').forEach(x=>x.classList.remove('drop'))}
  port.onpointermove=f=>{clear();hit(f)?.classList.add('drop')}
  port.onpointercancel=clear
  port.onpointerup=f=>{
   clear();let dest=hit(f);if(!dest)return
   $('from').value=i;fields();$('field').value=el.querySelector('select').value
   $('to').value=dest.id.slice(4);check();jump(5);$('rel').focus()
  }
 }
}
