import enterprise,re
from decimal import Decimal
from datetime import date

def explain(m,view,p,q):
 out=enterprise.answer(view,p)
 tables=m['tables'];i=p['table'];base=tables[i];t=view['tables'][i]
 cols=t['cols'];op=p['op'];g=p.get('group',-1) if op!='list' else -1
 rows=t['rows'];used=[]
 filters=[]
 for k,v in p.get('filters',[]):
  rows=[r for r in rows if r[k]==str(v)]
  filters.append(f'{cols[k]} 等于 {v}');used.append(k)
 if g!=-1:used.append(g)
 if op in ('sum','avg'):used.append(p['column'])
 if op=='list':
  used.extend(range(len(cols)))
  chosen=[k for k,c in enumerate(cols) if c.split('.')[-1] in q or ('部门' in q and c.endswith('部门名'))]
  if len(rows)==1:
   chosen=chosen or list(range(min(4,len(cols))))
   facts='，'.join(f"{cols[k].split('.')[-1]}为{rows[0][k] or '空'}" for k in chosen[:5])
   summary=f"{base['name']} {rows[0][base['pk']]}：{facts}。"
  else:summary=f"找到 {len(rows)} 条{base['name']}记录。"
  formula='按条件取明细，每条来源记录展示一次，最多 50 条。'
 else:
  label=out['cols'][1]
  formula={'sum':'按来源记录逐行相加','avg':'各记录数值之和 ÷ 匹配记录数，保留两位小数','count':'逐行计数，不去重'}[op]
  if op!='count':formula=cols[p['column']]+' · '+formula
  if g!=-1:formula='按 '+cols[g]+' 分组，'+formula
  groups=out['rows']
  if g!=-1:
   out['cols'][0]=cols[g].split('.')[-1]
   # Resolve foreign keys after aggregation so equal display names stay separate.
   prefix=t['paths'][g]
   candidates={path for path in t['paths'] if path and path[:-1]==prefix
               and path[-1][1]+(prefix[-1][4] if prefix else 0)==g}
   if prefix and prefix[-1][4]+tables[prefix[-1][3]]['pk']==g:
    candidates={prefix}
   if len(candidates)==1:
    path=next(iter(candidates))
    _,_,_,target,offset=path[-1]
    obj=tables[target]
    used.append(offset+obj['pk'])
    namecol=next((j for j,c in enumerate(obj['cols']) if c.endswith(('姓名','名称','部门名'))),None)
    if namecol is not None:
     labels={r[offset+obj['pk']]:r[offset+namecol] for r in rows}
     for item in groups:
      key=item[0]
      if labels.get(key) and labels[key]!=key:item[0]=f'{labels[key]}（{key}）'
     formula+='。按编号汇总，关联名称仅用于展示。'
  if g==-1 and groups:summary=f"{base['name']}的{label}为 {groups[0][1]}。"
  elif groups:
   n=len({r[g] for r in rows})
   summary=f"共 {n} 组，"+'，'.join(f"{a or '空值'}的{label}为 {b}" for a,b in groups[:3])+('。' if n<=3 else '（仅列前 3 组）。')
   if n>100:formula+=' 只展示前 100 组。'
  else:summary='未找到符合条件的记录。'
 if not rows:summary='未找到符合条件的记录。'
 routes=list(dict.fromkeys(t['paths'][k] for k in used if t['paths'][k]))
 ids={i:0};joins=[]
 for route in routes:
  for a,k,rel,b,offset in route:
   ids.setdefault(b,offset)
   rule=f"{tables[a]['name']}.{tables[a]['cols'][k]} → {tables[b]['name']}.{tables[b]['cols'][tables[b]['pk']]}"
   if rule not in joins:joins.append(rule)
 def node(j,r,off):
  o=tables[j];pk=r[off+o['pk']]
  name=next((r[off+c] for c,x in enumerate(o['cols']) if x.endswith(('姓名','名称','部门名'))),'')
  return [o['name'],pk,name]
 paths=[]
 for r in rows[:10]:
  root=node(i,r,0)
  for route in routes or [()]:
   path=[root]
   for a,k,rel,b,offset in route:path.extend([rel,node(b,r,offset)])
   if path not in paths and len(paths)<15:paths.append(path)
 sources=[]
 for j,off in ids.items():
  o=tables[j];src=o.get('source',{})
  keys=list(dict.fromkeys(r[off+o['pk']] for r in rows))
  sources.append([o['name'],o['cols'][o['pk']],len(keys),keys[:10],src.get('time','')])
 chart='table'
 if op!='list' and len(out['rows'])>1:
  chart='bar'
  if all(re.fullmatch(r'\d{4}-\d{2}(-\d{2})?',r[0]) for r in out['rows']):
   out['rows'].sort(key=lambda r:r[0]);chart='line'
 out.update(summary=summary,chart=chart,paths=paths,sources=sources,formula=formula,filters=filters,joins=joins,total=len(rows))
 return out
