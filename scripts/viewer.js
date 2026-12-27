'use strict';
const b = JSON.parse(document.querySelector('#book').textContent);
const $ = id => document.getElementById(id);
const all = Object.values;
const esc = value => String(value ?? '').replace(/[&<>"']/g, c =>
  ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[c]));
const uniq = a => [...new Set(a)];
const pageOf = state => b.pages[b.states[state]?.page];
const pageName = id => b.pages[id]?.name || id;
const stateName = id => pageOf(id)?.name + ' · ' + b.states[id]?.name;
const tag = (t, type='tag') => `<span class="${type}">${esc(t)}</span>`;
const empty = t => `<p class="empty">${esc(t)}</p>`;
const link = (tab, id, text, frame='', cls='link') =>
  `<button class="${cls}" data-go="${tab}" data-id="${esc(id)}" data-frame="${esc(frame)}">${esc(text)}</button>`;
const pLink = pid => link('pages', pid, pageName(pid));
const fLink = fid => link('features', fid, b.features[fid]?.name || fid);
const evLink = id => b.media[id] ? link('pages', b.states[b.media[id].state].page, id, id, 'tag') : esc(id);
const box = (title, body) => `<div class="rule"><h3>${esc(title)}</h3>${body}</div>`;
const group = (title, content, count, open=false) => `<details class="folder" ${open?'open':''}><summary>${esc(title)}<small>${count}</small></summary>${content}</details>`;
const refs = ids => `<div class="pills">${ids.map(evLink).join('')}</div>`;
const button = (to, text) => link('route', to, text, '', 'cta');
const names = (ids, show) => `<div class="pills">${ids.map(show).join('')}</div>`;
const pages = all(b.pages), features = all(b.features), edges = all(b.edges);
let showOriginals = Boolean(b.synthetic);
const receipts = new Map((b.events || []).map(e=>[e.id,e]));
function receiptInfo(id) {
  const row = receipts.get(id);
  if (!row) return '';
  const stop = b.controls[row.entry]?.safety_stop;
  const outcome = {observed:'已核对后态',unchanged:'未观察到变化',uncertain:'结果待核',interrupted:'已中断'};
  const who = {human:'人工',driver:'执行端',system:'系统或等待'};
  const title = [id,who[row.via],outcome[row.phase]].filter(Boolean).join(' · ');
  return (stop ? tag('已停用，禁止重放 · '+b.controls[row.entry].reason, 'tag flag') : '') + group(title,`<p>预期 ${esc(row.expected)}</p><p>实见 ${esc(row.result || row.reason)}</p>
    <small>记录 ${esc(row.plan)}<br>发出 ${esc(row.sent || '未确认')}<br>采集 ${esc(row.captured || '缺失')}</small>`,row.entry || row.kind);
}
const children = new Map(), incoming = new Map(), outgoing = new Map(), after = new Map();
for (const p of pages) {children.set(p.id, []); incoming.set(p.id, []); outgoing.set(p.id, []);}
for (const p of pages) for (const parent of p.parents) children.get(parent)?.push(p.id);
for (const e of edges) {
  outgoing.get(pageOf(e.src).id).push(e);
  incoming.get(pageOf(e.dst).id).push(e);
  if (e.after) after.set(e.after, after.has(e.after) ? null : e);
}
const tabs = ['pages','features','route','audit'];
let view, selected, imageId, query = '';
$('version').innerHTML = `<b>${esc(b.platform)}　${esc(b.version)}</b><br><small>${esc(b.run_id)}</small>`;
$('context').innerHTML = [b.synthetic?'合成演练':'',b.role, b.condition, pages.length+' 页', edges.length+' 条操作',
  all(b.media).length+' 帧', b.audit.result + (b.legacy?' · 历史回放':'')].filter(Boolean).map(v=>`<span>${esc(v)}</span>`).join('');
$('stamp').textContent = '本地档案 · ' + b.digest.slice(0,12);
function go(tab, id='', frame='') {
  const hash = new URLSearchParams({tab, id, frame}).toString();
  if (location.hash.slice(1) === hash) render(); else location.hash = hash;
}
function navList() {
  const match = parts => parts.join(' ').toLowerCase().includes(query.toLowerCase());
  const item = (x, hint, isAlias=false) => `<button class="item ${x.id===selected?'active':''}" data-go="${view}" data-id="${esc(x.id)}">
    <span>${isAlias?'↗ ':''}${esc(x.name)}</span><small>${esc(hint)}</small></button>`;
  if (view === 'features') {
    const domains = new Map();
    for (const f of features) {
      if (!match([f.id,f.name,f.goal,f.domain,f.status,...f.aliases])) continue;
      if (!domains.has(f.domain)) domains.set(f.domain, []);
      domains.get(f.domain).push(f);
    }
    return [...domains].map(([name,items]) => group(name,items.map(f=>item(f,f.status)).join(''),
      items.length,query || items.some(f=>f.id===selected))).join('') || empty('没有匹配的业务');
  }
  const drawn = new Set();
  function branch(pid, mod) {
    const node = b.pages[pid];
    if (drawn.has(pid) || node.module!==mod) return item(node,'同页',true);
    drawn.add(pid);
    const kids = children.get(pid);
    return item(node,node.id) + (kids.length?`<div class="nest">${kids.map(k=>branch(k,mod)).join('')}</div>`:'');
  }
  return Object.entries(b.modules).sort((a,z)=>a[1].localeCompare(z[1])).map(([mod,title])=>{
    const nodes = pages.filter(p=>p.module===mod && match([p.name,p.id,title,...p.regions,...p.states.map(id=>b.states[id].name),...p.evidence]));
    if (!nodes.length) return '';
    let content = '';
    if (query) content = nodes.map(n=>item(n,n.id)).join('');
    else {
      content = nodes.filter(x=>x.roots.length).map(x=>branch(x.id,mod)).join('');
      const unresolved = nodes.filter(n=>!drawn.has(n.id) && !n.parents.some(k=>b.pages[k].module===mod));
      if (unresolved.length) content += '<p class="meta">跨栏入口或上级待核</p>' + unresolved.map(x=>branch(x.id,mod)).join('');
      for (const n of nodes) if (!drawn.has(n.id)) content += branch(n.id,mod);
    }
    return group(title,content,nodes.length,query || nodes.some(n=>n.id===selected));
  }).join('') || empty('没有匹配页面');
}
function sidebar() {
  return `<aside class="left"><h3>${view==='pages'?'按 App 导航查找':'按业务目标查找'}</h3>
  <input id="filter" type="search" aria-label="筛选目录" placeholder="输入名称、编号或状态" value="${esc(query)}">
  <div id="tree">${navList()}</div></aside>`;
}
function picture(p, eid) {
  const shot = b.media[eid];
  if (!shot) return empty('未记录原图');
  const file = shot.file && !/^(?:[a-z]+:|[\\/])/i.test(shot.file) ?
    shot.file.split('/').map(encodeURIComponent).join('/') : '';
  const n = p.evidence.indexOf(eid);
  const adjacent = (i, label) => p.evidence[i] ? link('pages',p.id,label,p.evidence[i]) : '';
  const privacy = !file || b.synthetic ? '' : showOriginals ?
    '<button class="link" data-privacy="off">隐藏本页及后续原图</button>' :
    '<p>原图可能包含账号、地点和联系方式。请在私密环境下查看。</p><button class="cta" data-privacy="on">本次打开期间显示原图</button>';
  return `${privacy}${file && !showOriginals ? '' : `<div class="cover">${file?`<a href="${file}" target="_blank" rel="noopener"><img src="${file}" alt="${esc(p.name+' '+eid)}"></a>`:
    empty('无图索引，凭编号回查授权原件')}</div>`}
    <div class="row space">${adjacent(n-1,'‹ 上一帧')}<b>${esc(eid)} · ${esc(b.states[shot.state].name)}　${n+1}/${p.evidence.length}</b>${adjacent(n+1,'下一帧 ›')}</div>
    <p class="meta">${esc([shot.section,shot.task,shot.branch,shot.step].filter(Boolean).join(' / '))}</p>
    <p class="meta">${esc(shot.time)} · ${esc(shot.source)}</p>
    ${shot.retake?tag((shot.system==='dialog'?'系统弹窗':'系统通知')+'消失后重截 · '+shot.retake):''}
    ${shot.human_reviewed?tag('已登记人工核图'):''}
    ${shot.image_reviewer?tag('视觉核对 · '+shot.image_reviewer):''}
    <div class="row wrap compact">本次动作 ${shot.previous && shot.previous!=='-'?evLink(shot.previous):'起点或中断'} → ${esc(shot.action || '未登记')} → ${esc(eid)}</div>
    ${shot.reuse?`<p class="meta">同画面事实 · ${evLink(shot.reuse)}</p>`:''}
    ${(shot.facts||b.media[shot.reuse]?.facts)?`<p>${esc(shot.facts||b.media[shot.reuse]?.facts)}</p>`:''}
    ${shot.log_ref?tag('原采集记录 · '+shot.log_ref):''}
    ${receiptInfo(shot.event)}
    <details><summary>本页全部画面</summary>${refs(p.evidence)}</details>`;
}
function edgeList(list) {
  if (!list.length) return empty('暂无此类操作记录');
  return list.map(e=>`<div class="listrow compact">${evLink(e.before)}　${esc(e.action)} → ${evLink(e.after)}
    <p>${pLink(pageOf(e.src).id)} → ${pLink(pageOf(e.dst).id)}</p>
    <small>${esc(e.result)} · ${e.event?'回执 '+esc(e.event)+' · ':''}${e.safety_stop?'影响留档，禁止重放':e.cut?'待核步数':e.cost+' 步'}</small></div>`).join('');
}
function pageView() {
  const p = b.pages[selected];
  if (!p) return sidebar()+'<section class="wide">'+empty('尚无实证页面。可切换到业务功能查看待验证项。')+'</section>';
  const eid = p.evidence.includes(imageId)?imageId:p.evidence[0];
  const buttons = all(b.controls).filter(c=>p.states.includes(c.state));
  return sidebar()+`<section>
    <div class="kicker">${esc(b.modules[p.module])}　/　${esc(p.id)}</div>
    <div class="title"><h2>${esc(p.name)}</h2>${button('P:'+p.id,'查询到此页的路径')}</div>
    ${p.regions.length?names(p.regions,tagText=>tag(tagText)):''}
    ${picture(p,eid)}
    ${Object.keys(b.page_reviews[p.id]||{}).length?group(b.legacy?'原批次页面记录':'逐项复核',
      Object.entries(b.page_reviews[p.id]).map(([topic,val])=>`<p><b>${esc(topic)}</b>　${esc(val?.reason||val)}</p>`).join(''),
      Object.keys(b.page_reviews[p.id]).length):''}</section><aside class="right">
    <h3>结构上级</h3>${p.parents.length?names(p.parents,pLink):empty(p.roots.length?'已登记为一级入口':'上级未核，保留断点')}
    ${box('直接下级 · '+children.get(p.id).length,children.get(p.id).length?names(children.get(p.id),pLink):empty('暂未记录下级页面'))}
    ${box('相关业务',p.features.length?names(p.features,fLink):empty('尚未归类'))}
    ${box('页面状态',names(p.states,id=>link('pages',p.id,b.states[id].name,b.states[id].evidence[0],'tag')))}
    ${buttons.length?box('控件与处置',buttons.map(c=>`<p>${esc(c.name)}　${tag(c.status)}</p>`).join('')):''}
    ${group('进入及页内操作',edgeList(incoming.get(p.id)),incoming.get(p.id).length,true)}
    ${group('从本页出发',edgeList(outgoing.get(p.id)),outgoing.get(p.id).length)}
    </aside>`;
}
function featureView() {
  const f = b.features[selected];
  if (!f) return sidebar()+'<section class="wide">'+empty('暂无业务目录')+'</section>';
  const pids = uniq([...(f.observed_refs||[]),...f.cases.flatMap(c=>[...c.route_evidence,...c.evidence])]
    .map(id=>pageOf(b.media[id]?.state)?.id).filter(Boolean));
  const cards = f.cases.map(c=>`<div class="rule"><div class="row wrap"><b>${esc(c.name)}</b>${tag(c.depth+' / 目标 '+c.target)}
    ${tag(({entry:'仅入口',rule:'规则',content:'正文',journey:'旅程',preview:'预览'})[c.proof]||c.status)}</div>
    <p>${esc(c.observation || '未登记观察')}</p>
    ${c.state?`<p>关联页面　${pLink(pageOf(c.state).id)} · ${esc(b.states[c.state].name)}</p>`:''}
    ${c.next?`<p class="meta">${esc(c.next)}</p>`:''}${refs(c.evidence)}
    ${c.route_evidence.length?group('沿线证据',refs(c.route_evidence),c.route_evidence.length):''}
    ${c.search_evidence.length?group('排查位置，未见目标',refs(c.search_evidence),c.search_evidence.length):''}</div>`).join('');
  return sidebar()+`<section><div class="kicker">${esc(f.domain)}　/　${esc(f.id)}</div>
   <div class="title"><h2>${esc(f.name)}</h2>${tag(f.status,f.status==='直接核验'?'pill':'tag flag')}</div>
   <p>${esc(f.goal)}</p>${cards||(f.note?`<p>${esc(f.note)}</p>${refs(f.observed_refs)}`:empty(f.reason || '当前版本没有已验证的实测案例。缺少证据不等于产品缺失。'))}
   ${f.prior?box('沿用来源',`<p>${esc(f.prior.origin)}</p><p>${esc(f.prior.note)}</p><p>${esc(f.prior.refs.join(' '))}</p>`):''}
   ${f.next?box('补证条件',`<p>${esc(f.next)}</p>`):''}
   </section><aside class="right"><h3>实测页面</h3>${pids.length?names(pids,pLink):empty('未关联本批截图')}
   ${box('操作路径',f.cases.some(c=>c.verified)?button('F:'+f.id,'查看到达步骤'):empty('只有入口或规则时不计算业务步数'))}
   ${box('候选查找位置',names(f.candidates,text=>tag(text))+'<p class="meta">供下一轮反查。仅以实测画面确认位置。</p>')}
   </aside>`;
}

function values(key) {
  if (!key) return b.origins;
  const ref = key.slice(2);
  if (key.startsWith('P:')) return b.pages[ref]?.states||[];
  if (key.startsWith('F:')) return (b.features[ref]?.cases||[]).filter(c=>c.verified&&c.state).map(c=>c.state);
  return Object.hasOwn(b.states,ref)?[ref]:[];
}
function options(end=false) {
  const opt = (key, name) => `<option value="${esc(key)}">${esc(name)} · ${esc(key)}</option>`;
  return (end?'':'<option value="">已登记起点</option>')+
    '<optgroup label="页面">'+pages.map(p=>opt('P:'+p.id,p.name)).join('')+'</optgroup>'+
    '<optgroup label="业务">'+features.filter(f=>f.cases.some(c=>c.verified)).map(f=>opt('F:'+f.id,f.name)).join('')+'</optgroup>'+
    '<optgroup label="精确状态">'+Object.keys(b.states).map(id=>opt('S:'+id,stateName(id))).join('')+'</optgroup>';
}
const weight = path=>path.reduce((n,e)=>n+e.cost,0);
function pathCard(title, path, exact=true) {
  if (!path) return `<div class="lane"><h3>${title}</h3>${empty('没有连续实走证据')}</div>`;
  const continuous = path.every((e,i)=>!i||path[i-1].after===e.before);
  const points = path.map((e,i)=>`<div class="seq"><b>${i+1}</b><div>${esc(e.action)} · ${pLink(pageOf(e.dst).id)}
    <div class="meta">${esc(b.states[e.dst].name)}　${evLink(e.after)} ${e.event?esc(e.event):''} ${e.cost?'':'· 不计步'}</div></div></div>`).join('');
  return `<div class="lane"><div class="row space"><h3>${title}</h3>${tag((exact?'':'至少 ')+weight(path)+' 步','pill')}</div>
    <small>${continuous?'实录连续':'逐边有证据，拼接路径需实走确认'}</small>
    ${path.length?`<p>起点 · ${esc(stateName(path[0].src))}　${evLink(path[0].before)}</p>`:'起点已在目标'}
    ${points}</div>`;
}
function showRoutes() {
  const starts = new Set(values($('start').value)), goals = new Set(values($('end').value));
  const result = $('route-results'), usable = edges.filter(e=>!e.cut && !goals.has(e.src) && e.src!==e.dst)
    .sort((x,y)=>x.id<y.id?-1:x.id>y.id?1:0);
  if (!starts.size || !goals.size) {result.innerHTML = empty('请指定已有记录的起点与终点'); return;}
  const adj = new Map(), inverse = new Map();
  for (const e of usable) {
    if (!adj.has(e.src)) adj.set(e.src,[]);
    if (!inverse.has(e.dst)) inverse.set(e.dst,[]);
    adj.get(e.src).push(e);
    inverse.get(e.dst).push(e.src);
  }
  const reachable = new Set(goals);
  for (const v of reachable) for (const prev of inverse.get(v)||[]) reachable.add(prev);
  const queue = [...starts].filter(s=>reachable.has(s)).map(v=>[0,v,[]]);
  const done = new Set();
  let short=null, long=null, low=null, high=null;
  while (queue.length) {
    queue.sort((a,z)=>z[0]-a[0]||z[2].length-a[2].length);
    const [cost,v,path] = queue.pop();
    if (done.has(v)) continue;
    done.add(v);
    if (goals.has(v)) {short=path;break;}
    for (const e of adj.get(v)||[]) if (reachable.has(e.dst) && !done.has(e.dst)) queue.push([cost+e.cost,e.dst,[...path,e]]);
  }
  if (!short) {result.innerHTML=empty('未找到同条件下可计步的连续路线。请选择更精确的起点，或补采缺失的跳转。');return;}
  long=short;
  if (!short.length) low=high=[];
  for (const last of edges) {
    if (last.cut || !goals.has(last.dst)) continue;
    const path=[], seen=new Set();
    let e=last;
    while(e && !e.cut && !seen.has(e.id)) {
      seen.add(e.id); path.push(e);
      if (starts.has(e.src)) {
        path.reverse();
        if (!low || weight(path)<weight(low)) low=path;
        if (!high || weight(path)>weight(high)) high=path;
        break;
      }
      if (goals.has(e.src)) break;
      const prev=after.get(e.before);
      if (!prev||prev.dst!==e.src) break;
      e=prev;
    }
  }
  // Take the linear longest-path pass on acyclic corridors before enumerating cycles.
  const forward = new Set([...starts].filter(s=>reachable.has(s)).sort());
  const degree = new Map();
  for (const v of forward) {
    if (!degree.has(v)) degree.set(v,0);
    for(const e of adj.get(v)||[]) if(reachable.has(e.dst)) {
      forward.add(e.dst);
      degree.set(e.dst,(degree.get(e.dst)||0)+1);
    }
  }
  const order=[...forward].filter(v=>!degree.get(v)).sort();
  for (const v of order) for(const e of adj.get(v)||[]) if(forward.has(e.dst)) {
    degree.set(e.dst,degree.get(e.dst)-1);
    if (!degree.get(e.dst)) order.push(e.dst);
  }
  let budget=50000, best=weight(short);
  const acyclic=order.length===forward.size;
  if (acyclic) {
    const dist=new Map([...starts].map(s=>[s,0])), prev=new Map();
    for(const v of order) for(const e of adj.get(v)||[]) if(forward.has(e.dst)) {
      const cost=dist.get(v)+e.cost;
      if (cost>(dist.get(e.dst)??-1)) {dist.set(e.dst,cost);prev.set(e.dst,e);}
    }
    for (const goal of [...goals].sort()) if(dist.get(goal)>best) {
      let v=goal;
      best=dist.get(goal);long=[];
      while(prev.has(v)) {const e=prev.get(v);long.push(e);v=e.src;}
      long.reverse();
    }
  }
  for (const source of acyclic?[]:[...starts].sort()) {
    if (!reachable.has(source)||budget<0) continue;
    const seen=new Set([source]), stack=[{v:source,n:0,cost:0}], path=[];
    while (stack.length && budget>=0) {
      const top=stack[stack.length-1], e=(adj.get(top.v)||[])[top.n++];
      if (!e) {stack.pop();path.pop();seen.delete(top.v);continue;}
      if (!reachable.has(e.dst)||e.src===e.dst) continue;
      if (--budget<0) break;
      if (seen.has(e.dst)) continue;
      const cost=top.cost+e.cost;
      if (goals.has(e.dst)) {
        if (cost>best) {best=cost;long=[...path,e];}
      } else {seen.add(e.dst);path.push(e);stack.push({v:e.dst,n:0,cost});}
    }
  }
  result.innerHTML=`<div class="twocol">${pathCard('实走最短',low)}${pathCard('实走最长',high)}
    ${pathCard('图上最短',short)}${pathCard(budget<0?'图上最长已知下界':'图上最长 · 不重复状态',long,budget>=0)}</div>`;
}
function routeView() {
  const list=b.flows.filter(f=>f.verified).map(f=>`<button class="item" data-flow="${esc(f.id)}">${esc(f.name)}<small>${f.path.length} 条记录</small></button>`).join('');
  return `<aside class="left"><h3>已登记旅程</h3>${list||empty('可手动选择起终点')}</aside>
  <section class="wide"><h2>到达目标需要几步</h2><p class="meta">固定当前版本与角色。选择页面包含其所有已知状态，精确复现请选状态。</p>
  <div class="twocol"><label>起点<select id="start">${options()}</select></label><label>目标<select id="end">${options(true)}</select></label></div>
  <p class="meta">等待、自动跳转和只读观察计零。未知动作、断点不参与极值。实走按前后帧连续、首次到达计算，图上最长排除重复状态。有环时最多展开 50,000 条边。</p>
  <div id="route-results"></div><div id="flow-trace"></div></section>`;
}
function chooseFlow(id) {
  const f=b.flows.find(item=>item.id===id);
  if(!f)return;
  $('start').value='S:'+f.start; $('end').value='S:'+f.end; showRoutes();
  $('flow-trace').innerHTML=box(f.name+' · 原始步骤（含待核动作）',edgeList(f.path.map(k=>b.edges[k])));
}
function auditView() {
  const metrics=Object.entries(b.metrics).map(([name,m])=>`<div class="metric"><span class="meta">${esc(name)}</span>
   <strong>${m?.total?m.n+' / '+m.total:'—'}</strong>${m?.total?`<progress max="${m.total}" value="${m.n}"></progress>`:m?'<small>无可用分母</small>':'<small>未按新口径复核</small>'}</div>`).join('');
  const delta=b.changes?.previous ? `<p>对照 ${esc(b.changes.previous_version)} · ${esc(b.changes.previous)}　${b.changes.comparable?'相同条件':'条件不同，不能推断产品改版'}</p>`+
    ['pages','features'].map(g=>`<p>${g==='pages'?'页面':'业务'}　${Object.entries(b.changes[g]).map(([k,ids])=>tag(({added:'本轮新见',changed:'记录变化',unchanged:'复核一致',unverified:'未复核',different_context:'条件不同'})[k]+' '+ids.length)).join(' ')}</p>`).join(''):'本批没有关联旧版本。';
  return `<section class="full"><div class="title"><h2>${esc(b.audit.result)}</h2>${tag(b.audit.reviews?'两轮复查已登记':'独立复查待核','tag flag')}</div>
   <p>已处置包括有明确原因的受阻项。规则答案与直接看到业务内容分别记录。页面复查按 16 项有证据的检查计算。</p>
   <p>${b.scope.length?'专题范围 · '+b.scope.length+' 项候选':b.profile==='auto'?'全量汽车候选':'按本批实际范围'}　·　规则 ${b.audit.rules} 项　·　仅入口 ${b.audit.entries_only} 项　·　抽样边界 ${b.audit.samples.length} 处</p>
  ${b.legacy?empty('原批次保存 '+b.reviews.length+' 份复查记录。本次仅按新字段回放，缺少结构化信息的部分未重新验收。'):''}
  <div class="grid">${metrics}</div>${box('与上一版的变化',delta)}
  <div class="rule"><h3>补测与复查</h3><input type="search" aria-label="筛选缺口" id="gap-filter" placeholder="搜索任务、原因或条件"><div id="gaps"></div></div></section>`;
}
function showGaps() {
  const needle=$('gap-filter').value.toLowerCase();
  $('gaps').innerHTML=['queue','blocked'].map(key=>{
    const list=b.audit[key].filter(r=>[r.id,r.name,r.axis,r.reason,r.next].join(' ').toLowerCase().includes(needle));
    return group(key==='queue'?'待处理':'受条件限制',list.map(r=>`<div class="listrow">
      ${tag(r.axis)}　${Object.hasOwn(b.features,r.id)?fLink(r.id):Object.hasOwn(b.pages,r.id)?pLink(r.id):esc(r.id)}
      <p>${esc(r.reason)}</p><span class="meta">${esc(r.next)}</span></div>`).join(''),list.length,true);
  }).join('');
}
function render(){
  const params=new URLSearchParams(location.hash.slice(1));
  const tab=params.get('tab');
  if (view!==tab) query='';
  view=tabs.includes(tab)?tab:'pages';
  selected=params.get('id'); imageId=params.get('frame');
  if (view==='pages'&&!Object.hasOwn(b.pages,selected)) selected=pages[0]?.id;
  if (view==='features'&&!Object.hasOwn(b.features,selected)) selected=(features.find(f=>f.cases.length)||features[0])?.id;
  document.querySelectorAll('[data-tab]').forEach(btn=>btn.setAttribute('aria-selected',String(btn.dataset.tab===view)));
  $('main').innerHTML=({pages:pageView,features:featureView,route:routeView,audit:auditView})[view]();
  if ($('filter')) $('filter').oninput=e=>{query=e.target.value;$('tree').innerHTML=navList();};
  if (view==='route'){
    if (selected) {
      $('end').value=selected;
      if (selected.startsWith('F:')) {
        const ids=(b.features[selected.slice(2)]?.cases||[]).filter(c=>c.verified).map(c=>c.flow);
        const matches=uniq(b.flows.filter(f=>ids.includes(f.id)&&f.verified).map(f=>f.start));
        if (matches.length===1) $('start').value='S:'+matches[0];
      }
    }
    $('start').onchange=$('end').onchange=()=>{$('flow-trace').innerHTML='';showRoutes();};
    if (!selected&&b.flows.some(f=>f.verified)) chooseFlow(b.flows.find(f=>f.verified).id);
    else showRoutes();
  }
  if (view==='audit') {$('gap-filter').oninput=showGaps;showGaps();}
  const active=document.querySelector('.item.active');
  if(active)active.scrollIntoView({block:'nearest'});
  if(innerWidth<761 && selected && tab) document.querySelector('section')?.scrollIntoView();
}
document.addEventListener('click',e=>{
  const t=e.target.closest('button')?.dataset;
  if(!t)return;
  if (t.privacy) {showOriginals=t.privacy==='on';render();}
  else if (t.tab) go(t.tab);
  else if (t.go) go(t.go,t.id,t.frame||'');
  else if (t.flow) chooseFlow(t.flow);
});
window.addEventListener('hashchange',render);
render();
