"""Export lossless, auditable denominators for a verified single-app snapshot."""
from collections import Counter
from datetime import datetime
from pathlib import Path
import tempfile

if __package__:
    from . import discovery as d, knowledge, fieldwork, events
else:
    import discovery as d
    import knowledge
    import fieldwork
    import events


def commands(sub):
    p = sub.add_parser('coverage', help='按冻结摘要展开业务、条件、逐页检查、控件与状态样本')
    p.add_argument('book', type=Path)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--observations', type=Path, help='可选，已复核的具体对象及前后状态记录')
    p.add_argument('--media-root', type=Path)
    p.set_defaults(fn=export)


def business_rows(book):
    auto = book['profile'] == 'auto'
    specs = {x['id']: x for x in d.catalog()} if auto else {}
    scope = set(book['scope'])
    for uid in dict.fromkeys([*specs, *book['features']]):
        spec = specs.get(uid, {})
        row = book['features'].get(uid, {})
        status = row.get('status', '未登记')
        included = (not auto or uid in specs) and (not scope or uid in scope)
        cases = row.get('cases', [])
        active = [c for c in cases if c['status'] != d.NA]
        direct = bool(status == '直接核验' and active and all(c.get('verified')
                      and c.get('proof') in ('content', 'preview', 'journey')
                      and c['status'] == d.FULL and c['depth'] >= c['target']
                      and c['evidence'] for c in active))
        if spec.get('requires_flow'):
            direct &= all(c['depth'] == 'D3' and c.get('route_evidence') for c in active)
        refs = list(dict.fromkeys(r for c in active for r in c['evidence']))
        searched = list(dict.fromkeys([r for c in cases for r in c.get('search_evidence', [])] +
                         [p['evidence'] for p in row.get('searched', [])] +
                         [r for r in row.get('check_evidence', []) if r not in refs]))
        d.require(set(refs+searched) <= book['media'].keys(), '业务证据无对应帧 ' + uid)
        layer = ('独有或补充' if auto and not spec else '范围外' if not included else
                 '旧版引用' if status in ('沿用上版', '历史记录') else '本期分母')
        yield dict(id=uid, domain=row.get('domain') or spec.get('domain'),
                   name=row.get('name') or spec.get('name'), category=layer,
                   status=status, direct=direct, role=spec.get('role'), obj=spec.get('object'),
                   condition=spec.get('condition'), risk=spec.get('risk'),
                   goal=spec.get('accept') or row.get('goal') or spec.get('goal'),
                   paths=spec.get('entries', []), aliases=row.get('aliases', []),
                   cases=[c['id'] for c in cases], evidence=refs, search_only=searched,
                   levels=[c['depth']+'/'+c['target']+' '+c['proof'] for c in cases],
                   text=' / '.join(c.get('observation','') for c in active),
                   reason=row.get('reason') or row.get('prior',{}).get('note',''),
                   next=row.get('next') or ' / '.join(c['next'] for c in active if c.get('next')),
                   probes=[p['location']+'@'+p['evidence'] for p in row.get('searched', [])])


def page_rows(book):
    for uid, page in book['pages'].items():
        for topic in d.RULES['page_checks']:
            cell = book['page_reviews'].get(uid, {}).get(topic)
            if not isinstance(cell, dict):
                cell = {'status': '旧版无结构化记录' if book['legacy'] else '待核'}
            refs = cell.get('evidence', [])
            status = cell.get('status', '待核')
            if status == 'verified' and topic in ('垂直滚动', '水平滚动'):
                own = set(refs).intersection(page['evidence'])
                if not fieldwork.motion_evidence(dict(event_policy=book.get('event_policy'),
                        events=book.get('events', []),
                        transitions=[dict(kind=e['kind'], evidence=[e['before'], e['after']])
                                     for e in book['edges'].values()]), own, topic, cell.get('stop')):
                    status = '缺滑动回执'
            yield [uid, page['name'], topic, status, refs, cell.get('reason', ''),
                   cell.get('stop', ''), cell.get('boundary',''), cell.get('next', '')]


TERM_SETS = {
    '权益': {'宣传值', '适用对象', '单次额度', '周期次数', '限制例外'},
    '权属': {'购买人', '使用人', '适用对象', '期限', '转移或失效'},
    '有效期': {'起算事件', '有效期间', '失效或延期', '提醒条件'},
    '招募': {'开放时段', '资格', '名额', '当前状态'},
    '资源': {'站点合计', '分组口径', '目标规格', '可用与等待'},
    '来源': {'入口语境', '正文类型', '可用范围'},
    '规格': {'候选标识', '选择依据', '结果差异'},
}


def clock_time(value):
    try:
        ts = datetime.fromisoformat(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError('跨时段需完整时间和时区') from exc
    d.require(ts.utcoffset() is not None, '跨时段需完整时间和时区')
    return ts


def window_fields(book, item, refs, trace):
    """Compare actually observed visits on each side of a cutover. Never infer freshness."""
    uid = item['id']
    boundary = clock_time(item.get('boundary_time'))
    stamped = [clock_time(book['media'][k].get('time')) for k in refs]
    d.require(all(t < u for t,u in zip(stamped, stamped[1:])) and stamped[0] < boundary <= stamped[-1],
              '证据时间需严格递增且覆盖时段切换点 ' + uid)
    d.require(trace and all(e['kind'] in ('wait','inspect') and not e['cost'] for e in trace),
              '跨时段静置观察不得包含主动操作或跳转 ' + uid)
    policy = item.get('policy_ref')
    d.require(isinstance(policy,str) and policy in book['media'] and policy not in refs and
              isinstance(item.get('policy'), str) and item['policy'].strip(),
              '跨时段需另附规则原图和适用条件 ' + uid)
    return ['切换点 '+boundary.isoformat(), item['policy']+'@'+policy] + [
        k+' '+t.isoformat() for k,t in zip(refs, stamped)]


def detail_fields(item, refs, mode):
    """Return explicitly anchored qualifiers. Missing terms need an explicit review, never zeros."""
    uid = item['id']
    if mode == '同屏':
        labels = item.get('regions')
        d.require(isinstance(labels, list) and len(labels)==len(refs) and
                  all(isinstance(v,str) and v.strip() for v in labels) and
                  len(set(events.folded(v) for v in labels))==len(labels) and
                  all(events.folded(v) for v in labels) and item.get('resolution','').strip(),
                  '同屏需一一列出不同区域名称和解释边界 ' + uid)
        return [r+' '+label+' '+value for r,label,(_,value) in zip(refs,labels,item['points'])]
    if mode == '异步':
        phases = item.get('phases', {})
        d.require(isinstance(phases, dict) and set(phases) == set(refs) and
                  set(phases.values()) <= {'待载', '过渡', '明确空态', '稳定内容', '异常'} and
                  phases[refs[-1]] in ('明确空态', '稳定内容', '异常'),
                  '异步需逐帧注明状态，末帧不能是占位或待载 ' + uid)
        if '明确空态' in phases.values():
            d.require(isinstance(item.get('empty_marker'), str) and item['empty_marker'].strip(),
                      '明确空态需注明画面中的空态文案或标志 ' + uid)
        return ['%s %s' % (k, phases[k]) for k in refs]
    if mode in TERM_SETS:
        terms = item.get('terms', {})
        required = TERM_SETS[mode]
        d.require(isinstance(terms, dict) and required <= terms.keys() and
                  all(isinstance(k, str) and k.strip() and isinstance(v, str) and v in refs
                      for k, v in terms.items()), mode+'需逐项关联'+'、'.join(sorted(required))+' '+uid)
        return [k+'@'+v for k,v in terms.items()]
    return []


def exit_paths(book, steps, refs, uid):
    """Keep two exit experiments separate. No synthetic path between experiments."""
    d.require(len(refs)==4, '退出对照需两组直接前后帧 ' + uid)
    pair = [steps.get(k) for k in refs[1::2]]
    d.require(all(e and e['before']==k and e['cost']==1 for k,e in zip(refs[::2],pair)),
              '退出对照缺实测单次操作 ' + uid)
    d.require(pair[0]['kind']=='back' and pair[1]['kind'] in ('open','local','tab') and
              any(v in pair[1]['action'] for v in ('关闭','收起','取消','返回','叉','×','完成','知道了')),
              '退出对照先给返回动作，再给有明确标识的界面退出控件 ' + uid)
    d.require(book['states'][pair[0]['src']]['page']==book['states'][pair[1]['src']]['page'],
              '退出对照起点不是同一页面 ' + uid)
    return pair


def anchors(book, source):
    """State values are reviewed annotations, never inferred from pixels or from an empty field."""
    if not source:
        return []
    data = d.read(source)
    d.require(isinstance(data, dict) and data.get('digest') == book['digest'] and
              isinstance(data.get('items'), list), '观察记录与固定版本不符')
    results, ids = [], set()
    steps = {e['after']: e for e in book['edges'].values() if not e['cut']}
    for item in data['items']:
        d.require(isinstance(item, dict) and all(isinstance(item.get(k),str) and item[k].strip()
                  for k in ('id','feature','object','field','context','limit','next')),
                  '状态记录缺编号、对象、条件、字段、限制或复测')
        uid = item['id']
        d.require(uid not in ids and item['feature'] in book['features'], '重复编号或业务不属于本批 ' + uid)
        ids.add(uid)
        mode = item.get('kind')
        d.require(mode in ('回切','保留','改变','异步','冲突','边界','对读','跨时段','同屏','退出对照',
                           *TERM_SETS), '未知核验类型 ' + uid)
        cases = book['features'][item['feature']]['cases']
        allowed = {e for c in cases for e in c['evidence']+c['route_evidence']}
        points = item.get('points')
        d.require(isinstance(points, list) and all(isinstance(r,list) and len(r)==2 and
                  isinstance(r[0], str) for r in points), '读数须为证据编号和对应值 ' + uid)
        refs, values = [r[0] for r in points], [r[1] for r in points]
        d.require(len(refs) >= (3 if mode == '回切' else 2) and
                  len(set(refs)) == (1 if mode=='同屏' else len(refs))
                  and set(refs) <= allowed and set(refs) <= book['media'].keys() and
                  all(isinstance(v, str) and v.strip() for v in values),
                  '状态值缺失、同帧复用或超出该业务证据 ' + uid)
        if mode == '回切':
            d.require(values[0] == values[-1] and len(set(values)) > 1, '回切缺原值或中间变化 ' + uid)
        if mode == '保留':
            d.require(len(set(values)) == 1, '保留的字段发生了变化 ' + uid)
        if mode in ('改变','冲突','异步'):
            d.require(len(set(values)) > 1, '没有两个不同读数 ' + uid)
        trace = exit_paths(book, steps, refs, uid) if mode == '退出对照' else []
        if mode in ('回切','保留','改变','异步','跨时段'):
            for a, b in zip(refs, refs[1:]):
                segment, cursor, visited = [], b, set()
                while cursor != a:
                    d.require(cursor in steps and cursor not in visited,
                              '状态链缺真实连续操作或时间倒置 ' + uid)
                    visited.add(cursor)
                    edge = steps[cursor]
                    segment.append(edge)
                    cursor = edge['before']
                trace.extend(reversed(segment))
            if mode == '异步':
                d.require(all(t['kind'] in ('wait','inspect','redirect') for t in trace),
                          '异步核验之间有用户操作 ' + uid)
            elif mode == '跨时段':
                d.require(isinstance(item.get('policy_ref'),str) and item['policy_ref'] in allowed,
                          '跨时段规则需关联同一业务的本批证据 ' + uid)
            else:
                d.require(any(t['cost'] for t in trace), '字段变化缺主动操作 ' + uid)
        if mode == '冲突':
            d.require(item.get('resolution','').strip(), '冲突需记录采用依据或明确待核 ' + uid)
        qualifiers = (window_fields(book, item, refs, trace) if mode == '跨时段'
                      else detail_fields(item, refs, mode))
        if mode == '退出对照':
            qualifiers = [e['before']+' '+e['action']+' → '+e['after'] for e in trace]
        results.append({**item, 'trace':[t['id'] for t in trace], 'qualifiers': qualifiers})
    return results


def control_audit(book):
    """Screen historical labels, without rewriting prior intent or authorizing future actions."""
    touches = {}
    for row in book.get('events',[]):
        if row.get('entry'):
            touches.setdefault(row['entry'],[]).append(row)
    for uid, x in book['controls'].items():
        actions = touches.get(uid,[])
        reasons = {events.risk_notice(book['media'][k],x['name']) for k in x['evidence']}
        if any(events.transitional(book['media'][k]) for k in x['evidence']):
            reasons.add('含加载画面，等待稳定后重新定位')
        for action in actions:
            review = action.get('review') or {}
            reasons.add(events.risk_notice(book['media'][action['before']], x['name'],
                        review.get('region',''),review.get('visible','')))
        reasons.discard('')
        if x.get('safety_stop'):
            reasons.add('已确认非预期影响，原回执保留，禁止重放')
        if x.get('status') in (d.HUMAN,d.BLOCK,d.NA):
            reasons.add('受阻、需人工操作或已排除')
        if x.get('risk') not in ('L0','L1'):
            reasons.add('既有高风险或未分级')
        yield [uid, x['state'], x['name'], x['status'], x.get('risk'), x['evidence'],
               x.get('reason'), x.get('next'), '禁止自动点按' if reasons else '待现场复核',
               '、'.join(sorted(reasons)), [e['id'] for e in actions]]


def export(book, out, observations=None, media_root=None):
    """Produce sidecars only. No changes to the library or the source ledger."""
    d.require(not out.exists() and book.resolve() not in out.resolve().parents,
              '新建独立输出目录，不可进入冻结包')
    proof = knowledge.verify(book, media_root)
    b = knowledge.load_book(book)
    d.require(not observations or b['storage'] != 'index', '无图索引不能新增核图结论')
    points = anchors(b, observations)
    rows, pages = list(business_rows(b)), list(page_rows(b))
    plans = [[axis, x['id'], x['name'], x['status'], x.get('role'), x.get('goal'), x.get('ref'),
              x.get('evidence', []), x.get('reason'), x.get('next')]
             for axis, items in b['coverage_plan'].items() for x in items]
    controls = list(control_audit(b))
    used = {k for r in rows for k in r['evidence']+r['search_only']}
    used.update(k for r in b['features'].values() for c in r['cases'] for k in c['route_evidence'])
    used.update(k for r in b['features'].values() for k in r.get('observed_refs', []))
    remaining = [k for k in b['media'] if k not in used]
    census = [r for r in rows if r['category'] == '本期分母']
    active = [r for r in census if r['status'] != d.NA]
    gesture = [e for e in b.get('events', []) if e['kind'] in ('swipe','scroll')]
    summary = dict(app=b['app'], run_id=b['run_id'], digest=b['digest'], legacy=b['legacy'],
                   synthetic=b['synthetic'], verified_images=proof['verified_images'],
                   index_only=proof['index_only'], original=b['metrics'], result=b['audit']['result'],
                   categories=dict(Counter(r['category'] for r in rows)),
                   statuses=dict(Counter(r['status'] for r in census)),
                   excluded=[r['id'] for r in census if r['status']==d.NA],
                   direct=fieldwork.ratio(sum(r['direct'] for r in active), len(active)),
                   pages=len(b['pages']), cells=dict(Counter(x[3] for x in pages)),
                   controls=len(controls), blocked_controls=sum(x[8]=='禁止自动点按' for x in controls),
                   samples=len(points), unlinked=len(remaining),
                   plans={k:dict(Counter(x['status'] for x in v)) for k,v in b['coverage_plan'].items()},
                   gestures=len(gesture), timed_gestures=sum('duration_ms' in e for e in gesture),
                   independent=b['audit'].get('reviews',False),
                   note='与业务案例未关联的帧可为包装、返回或中断画面，须回图复核。'
                        '规则、入口、搜索线索与有依据的排除不可折算为直接核验。'
                        '样本记录只检查结构和证据连续性，结论仍需核图。')
    out.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        dest = Path(tmp)/'audit'
        dest.mkdir(mode=0o700)
        def csv(name, fields, values):
            knowledge.csv_file(dest/(name+'.csv'), fields.split(), values)
        csv('business', '编号 业务域 目标 分母 结论 直接核验 参考身份 对象 条件 风险 验收目标 候选入口 别名 案例 事实证据 搜索线索 深度与证明 观察 限制 补测 已查位置',
            (r.values() for r in rows))
        csv('plan','维度 编号 名称 结论 角色 目标 关联 证据 原因 下一步',plans)
        csv('page-checks','页面编号 页面 检查项 状态 证据 观察 停止方式 边界 下一步',pages)
        csv('controls','编号 状态编号 控件 进度 原始风险 证据 原因 下一步 当前限制 复核原因 历史事件',controls)
        csv('unlinked','证据 页面状态 现场标签 动作 观察',
            ([k, v['state'], v['feature'], v['action'], v.get('facts')] for k,v in b['media'].items()
             if k not in used))
        csv('gestures','编号 手势 方向 起止坐标 时长毫秒 前帧 后帧 反馈',
            ([e['id'],e['kind'],e['direction'],e.get('touch'),e.get('duration_ms'),e['before'],
              e.get('after'),e['phase']] for e in gesture))
        csv('samples','编号 业务 对象 条件 字段 类型 读数与证据 连续步骤 采用依据 限制 下一步 限定条件 空态标记',
            ([x['id'],x['feature'],x['object'],x['context'],x['field'],x['kind'],
              ' / '.join(k+' '+v for k,v in x['points']),x['trace'],x.get('resolution'),
              x['limit'],x['next'],x['qualifiers'],x.get('empty_marker')] for x in points))
        d.save(dest/'samples.json',dict(digest=b['digest'],items=points))
        d.save(dest/'summary.json',summary)
        dest.rename(out)
    return dict(out=str(out), digest=b['digest'], direct=summary['direct'],
                pages=len(b['pages']), cells=len(pages),
                unlinked=len(remaining), samples=len(points), result=summary['result'])
