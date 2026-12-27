'use strict';
const $ = name => document.getElementById(name);
const source = JSON.parse($('source').textContent);
const {books,topics} = source;
const root = $('view');
const esc = x => String(x ?? '').replace(/[&<>"']/g,c =>
  ({'<':'&lt;','>':'&gt;','&':'&amp;',"'":'&#39;','"':'&quot;'}[c]));
const fmt = n => Number(n).toLocaleString('en-US');
const flat = books.flatMap((b,i) => b.pages.map((p,j) => ({p,b,i,j})));
const grades = {'有实证':['checked','实'],'已见末端':['checked','末'],'局部抽样':['piece','样'],
  '连续重复':['piece','重'],'受阻':['block','阻'],'不适用':['na','免'],'待核':['todo','·']};
const eligible = x => x.stage!=='排除';
const limited = x => x.guard==='禁止自动点按' && eligible(x);
const same = x => x.steps.some(s=>s.within);
const checks = p => p.cells.filter(c=>['checked','piece'].includes(grades[c.grade][0])).length;
const conditions = new Map([
  ['同名异态待核', x=>x.phase==='同名异态待核'],
  ['先核原件', x=>x.stage==='先核原件'], ['停在入口', x=>x.stage==='停在入口'],
  ['禁止自动点按', limited], ['发现非预期影响', x=>Boolean(x.stop)],
  ['有步骤实证', x=>x.steps.length>0], ['同状态编号内变化', same],
  ['缺对应步骤', x=>x.stage==='缺对应步骤'], ['排除项', x=>!eligible(x)]
]);
const normalize = v => String(v??'').normalize('NFKC').toLocaleLowerCase().trim();
const match = (q,...vals) => {
  const exact=/^(?:e\d+|o\d+-\d+|t-e\d+|c-[a-f0-9]{10})$/.test(q);
  return vals.some(x=>exact?normalize(x)===q:normalize(x).includes(q));
};
const controlMatch = (x,q) => match(q,x.id,x.name,x.state,x.risk,x.phase,x.stage,x.reason,
  ...x.refs,...x.attempts.flat(),...x.steps.map(s=>s.id));
const id = (i,j) => 'b='+i+'&p='+j;
let lastFilters='';
const rowId = (i,j) => id(i,j)+(lastFilters?'&back='+encodeURIComponent(lastFilters):'');
const link = (href,label,cls='') => `<a class="${esc(cls)}" href="${esc(href)}">${esc(label)}</a>`;
const target = (b,pid,frame) => b.href+'#'+new URLSearchParams({tab:'pages',id:pid,frame}).toString();
const refs = (b,es) => es.filter(e=>e && Object.hasOwn(b.frames,e)).map(e=>
  link(target(b,b.frames[e],e),e,'ref')).join(' ');
const select = (key,title,opts,v) => `<label>${esc(title)}<select id="${key}"><option value="">全部</option>${opts.map(
  ([k,l])=>`<option value="${esc(k)}"${String(k)===v?' selected':''}>${esc(l)}</option>`).join('')}</select></label>`;
const filterBox = (key,label,hint,value='') => `<label>${esc(label)}<input type="search" id="${key}" autocomplete="off" value="${esc(value)}" placeholder="${esc(hint)}"></label>`;
const tag = g => `<span class="tag ${grades[g][0]}">${esc(g)}</span>`;
const zero = text => `<p class="empty">${esc(text)}</p>`;
const categories = vals => Array.from(vals,v=>[v,v]);
const sum = (rows,fn) => rows.reduce((n,r)=>n+fn(r),0);
const metric = (label,n,note) => `<div><p>${esc(label)}</p><strong>${esc(n)}</strong><small>${esc(note)}</small></div>`;
const marker = (c,i,j,t) => {
  const [cls,code] = grades[c.grade];
  const label = esc(c.topic+' · '+c.grade);
  return `<a class="mark ${cls}" href="#${esc(rowId(i,j))}&amp;t=${t}" aria-label="${label}" title="${label}"><small>${esc(c.topic)}</small>${esc(code)}</a>`;
};
function dataFor(rows){
  const cs = rows.flatMap(r=>r.p.controls);
  return {all:rows.length*topics.length,verified:sum(rows,r=>checks(r.p)),pending:cs.filter(x=>eligible(x)&&!x.steps.length).length,
    restricted:cs.filter(limited).length,observed:cs.filter(x=>x.steps.length).length,total:cs.filter(eligible).length,
    sample:sum(rows,r=>r.p.cells.filter(c=>c.grade==='局部抽样').length),
    repeat:sum(rows,r=>r.p.cells.filter(c=>c.grade==='连续重复').length),
    excluded:cs.filter(x=>!eligible(x)).length,blocked:sum(rows,r=>r.p.cells.filter(c=>c.grade==='受阻').length),
    unknown:sum(rows,r=>r.p.cells.filter(c=>c.grade==='待核').length),
    na:sum(rows,r=>r.p.cells.filter(c=>c.grade==='不适用').length),
    within:cs.filter(same).length,stops:cs.filter(x=>x.stop).length};
}
function summary(rows){
  const q=dataFor(rows);
  return `<div class="metrics">${metric('当前页面',fmt(rows.length),'共 '+fmt(q.all)+' 个交互检查格')}
  ${metric('有页内依据',fmt(q.verified),'含抽样 '+fmt(q.sample)+' 格和重复 '+fmt(q.repeat)+' 格')}
  ${metric('有步骤的控件',fmt(q.observed)+' / '+fmt(q.total),'另列排除项 '+fmt(q.excluded)+' 个')}
  ${metric('禁止自动点按',fmt(q.restricted),'含 '+fmt(q.stops)+' 个影响记录，可能有历史实证')}</div>
  <p class="meta">在当前页面范围内，尚待核对 ${fmt(q.unknown)} 格，受阻 ${fmt(q.blocked)} 格，不适用 ${fmt(q.na)} 格。${fmt(q.within)} 个控件记录了同一状态编号内的反馈。点击页面名或任意格查看证据。</p>`;
}
function board(rows){
  if(!rows.length)return zero('没有符合条件的页面。可放宽筛选或重置。');
  const heads = topics.map((t,n)=>`<th title="有页内依据的页面数"><span>${esc(t)}</span><small>${sum(rows,({p})=>+['checked','piece'].includes(grades[p.cells[n].grade][0]))}</small></th>`).join('');
  const body = rows.map(({b,p,i,j})=>{
    const eligibleCount=p.controls.filter(eligible).length;
    const count=p.controls.filter(x=>x.steps.length).length;
    return `<tr><th scope="row">${link('#'+rowId(i,j),p.title,'pname')}<small>${esc(b.name)}　${esc(b.version)}</small></th>
      <td class="ratio" data-for="有据项">${checks(p)} / ${topics.length}</td>
      ${p.cells.map((c,n)=>`<td class="cell">${marker(c,i,j,n)}</td>`).join('')}
      <td class="ratio" data-for="有步骤的控件">${eligibleCount?count+' / '+eligibleCount:'未登记适用项'}</td></tr>`;
  }).join('');
  return `<div class="scroll"><table id="pages"><thead><tr><th>页面与版本</th><th>有据项</th>${heads}<th>控件实证</th></tr></thead><tbody>${body}</tbody></table></div>`;
}
function list(opts){
  const versions=books.map((b,j)=>[j,b.name+' '+b.version+' · '+b.run]);
  root.innerHTML=`<h1>哪些页面还需要核对？</h1>
  <p>筛选范围按页面计算。表头数字表示有这类依据的页面数。局部抽样只证明这段能滑动，连续重复也可能来自短时加载或内容停滞。空白和受阻均不能推断应用缺少该功能。</p>
  <div class="filters">${select('app','应用与版本',versions,opts.get('app'))}
  ${filterBox('q','页面、控件、事件或画面编号','输入名称或编号',opts.get('q'))}
  ${select('topic','交互检查项',categories(topics),opts.get('topic'))}
  ${select('grade','检查结果',categories(Object.keys(grades)),opts.get('grade'))}
  ${select('condition','所在页含有的控件',categories(conditions.keys()),opts.get('condition'))}
  <button id="reset">重置</button></div>
  <div id="stats" aria-live="polite"></div>
  <div class="legend">${Object.entries(grades).map(([k,v])=>`<span class="tag ${v[0]}">${esc(v[1])}　${esc(k)}</span>`).join('')}</div>
  <div id="grid"></div>
  <details><summary>版本、口径和导出文件</summary><p>“有页内依据”包括局部抽样、连续重复和已见末端，不含不适用。封存库检查数还可能计入有证据的不适用项。控件以原编号为准，匹配有效步骤并核对前后帧。相同标签不共享实证。受限控件包括已有历史操作的记录。</p>
  <p>${link('pages.csv','逐页表')}　${link('controls.csv','全部控件及前后帧')}　${link('manifest.json','来源与文件校验')}</p>
  ${books.map(b=>`<p>${link(b.href,b.name+' '+b.version)}　${esc(b.run)}<small>${esc(b.digest)}</small></p>`).join('')}</details>`;
  const fields=['app','q','topic','grade','condition'];
  function update(remember=true){
    const [app,q,t,g,c]=fields.map(k=>$(k).value);
    const term=normalize(q);
    const filter=conditions.get(c);
    const rows=flat.filter(({p,i})=> (app===''||i===Number(app)) &&
      p.cells.some(x=>(!t||t===x.topic)&&(!g||g===x.grade)) &&
      (!filter||p.controls.some(filter)) &&
      (!term||match(term,p.title,p.id,...p.frames)||p.controls.some(x=>controlMatch(x,term))));
    const kv=new URLSearchParams(fields.filter(k=>$(k).value).map(k=>[k,$(k).value]));
    lastFilters=kv.toString();
    $('stats').innerHTML=summary(rows);
    $('grid').innerHTML=board(rows);
    if(remember){
      history.replaceState(null,'','#'+(kv.toString()||'all'));
    }
  }
  for(const k of fields)$(k).addEventListener(k==='q'?'input':'change',()=>update());
  $('reset').onclick=()=>{fields.forEach(k=>$(k).value='');update();};
  update(false);
}

const outcomes=new Map([['observed','记录到反馈'],['interrupted','中断'],['uncertain','结果待核'],['unchanged','未见变化']]);
function showControl(b,x){
  const can=x.steps.length>0;
  const css=!eligible(x)?'na':x.stop||limited(x)?'block':can?'checked':'todo';
  const proof=x.steps.map(s=>`<p>${esc(s.via)}　${esc(s.event)}　${refs(b,[s.before])} → ${refs(b,[s.after])}
    ${s.within?'<strong>同状态编号，请核实局部变化</strong>':''}</p>`).join('');
  const others=x.attempts.filter(([oid])=>!x.steps.some(s=>s.event===oid));
  return `<article class="control"><div><h3>${esc(x.name)}</h3>
    <small>${esc(x.id)}　${esc(x.risk)}　${esc(x.state)}</small>
    <p><span class="tag ${css}">${esc(x.stage)}</span> ${esc(x.guard)}</p>
    <p class="meta">${esc(x.source)}　·　同名组　${esc(x.phase)}</p></div>
    <div><p>所在画面　${refs(b,x.refs)||'待补'}</p>${proof}
    ${x.stop?`<p class="warning">发现影响　${esc(x.stop.event)}　关联画面 ${refs(b,[x.stop.seen])}。禁止重放，不列为可用步骤。</p>`:''}
    ${others.map(([oid,phase,a,z])=>`<p>单列记录　${esc(oid)}　${esc(outcomes.get(phase)||phase)}　${refs(b,[a,z])}</p>`).join('')}
    ${x.reason?`<p class="meta">${esc(x.reason)}</p>`:''}</div></article>`;
}
function page(opts,b,p,i,j){
  const entries=new URLSearchParams(opts.get('back')||'');
  lastFilters=new URLSearchParams(['app','q','topic','grade','condition'].filter(k=>entries.get(k)).map(k=>[k,entries.get(k)])).toString();
  const term=normalize(entries.get('q'));
  const initial=conditions.has(entries.get('condition'))?entries.get('condition'):'';
  const t=opts.get('t');
  const focus=p.cells.findIndex((_,n)=>String(n)===t);
  const prev=j?link('#'+id(i,j-1),'上一页'):'';
  const next=j+1<b.pages.length?link('#'+id(i,j+1),'下一页'):'';
  root.innerHTML=`<nav>${link('#'+(lastFilters||'all'),lastFilters?'← 返回筛选':'← 全部页面')}<span>${prev}　${j+1} / ${b.pages.length}　${next}</span></nav>
    <h1>${esc(p.title)}</h1><p class="lead">${esc(b.name)}　${esc(b.version)}　/　${esc(b.run)}　/　${esc(p.id)}</p>
    <p>本页有依据的检查为 ${checks(p)} / ${topics.length}。控件中有步骤实证的为 ${p.controls.filter(x=>x.steps.length).length} / ${p.controls.filter(eligible).length}。实际结果和适用范围以原件为准。</p>
    <details><summary>查看本页的 ${p.frames.length} 个画面编号</summary><p>${refs(b,p.frames)}</p></details>
    <section><h2>逐项依据</h2>
    <div class="cards">${p.cells.map((c,n)=>`<a class="choice ${n===focus?'active':''}" href="#${esc(rowId(i,j))}&amp;t=${n}">${esc(c.topic)}${tag(c.grade)}</a>`).join('')}</div>
    <div class="reading" id="reading">${focus<0?'选择上方检查项，查看已见证据、抽样限制及补测条件。':showCell(b,p.cells[focus])}</div></section>
    <section><h2>每个控件的依据</h2>
    <p>“先核原件”不表示可操作。只看已经留下的证据，不重复触发。相同文字在不同状态下需要各自核实。</p>
    <div class="filters detail">${filterBox('needle','搜索当前页','控件、状态或编号')}
    ${select('step','按控件筛选',categories(conditions.keys()),initial)}
    <button id="clear">重置</button></div>
    <p class="meta" id="n" aria-live="polite"></p><div id="controls"></div></section>`;
  function update(){
    const term=normalize($('needle').value);
    const fn=conditions.get($('step').value);
    const items=p.controls.filter(x=>(!fn||fn(x))&&(!term||controlMatch(x,term)));
    $('n').textContent='显示 '+items.length+' / '+p.controls.length+' 个原编号，其中 '+items.filter(x=>!eligible(x)).length+' 个排除项。';
    $('controls').innerHTML=items.map(x=>showControl(b,x)).join('')||zero('没有相应的控件记录。');
  }
  if(term&&p.controls.some(x=>controlMatch(x,term)&&(!initial||conditions.get(initial)(x)))){
    $('needle').value=entries.get('q');
  }
  $('step').onchange=update;
  $('needle').oninput=update;
  $('clear').onclick=()=>{$('step').value='';$('needle').value='';update();};
  update();
}
function showCell(b,c){
  const fallback=c.grade==='待核'?'缺少足够的页内依据。':'';
  const text=[c.reason,c.boundary,c.next].filter(Boolean).map(t=>`<p>${esc(t)}</p>`).join('');
  return `<h3>${esc(c.topic)}　${tag(c.grade)}</h3>${text||esc(fallback)}
    ${c.status==='缺滑动回执'?'<p>原记录缺少匹配的滑动回执，不能据此认可滚动范围。</p>':''}
    ${c.refs.length?`<p>核对画面　${refs(b,c.refs)}</p>`:''}`;
}
function draw(){
  const opts=new URLSearchParams(location.hash.slice(1));
  const raw=opts.get('b'), pg=opts.get('p');
  const v=raw!==null&&pg!==null&&/^\d+$/.test(raw)&&/^\d+$/.test(pg)&&books[Number(raw)]?.pages[Number(pg)];
  if(v)page(opts,books[Number(raw)],v,Number(raw),Number(pg));
  else list(opts);
  if(v&&document.querySelector('.choice.active'))$('reading').scrollIntoView({block:'center'});
  else if(v&&($('step').value||$('needle').value))$('step').scrollIntoView({block:'center'});
  else window.scrollTo(0,0);
}
$('notice').textContent=(books[0].synthetic?'合成演练，不能作为产品证据。':'')+'本表不载入原图。画面链接打开本地资料库，需有权限才能查阅原始内容。';
window.addEventListener('hashchange',draw);
draw();