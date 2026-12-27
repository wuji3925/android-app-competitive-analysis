"""Deterministic planning, queue reconciliation and coverage gates for step one."""
from collections import defaultdict, deque
from datetime import datetime
from pathlib import Path

if __package__:
    from . import brief, discovery as d, events, session as s
else:
    import brief
    import discovery as d
    import events
    import session as s

PROOFS = {'entry', 'content', 'preview', 'journey', 'rule'}
CLOSED = (d.FULL, d.NA)
WAITING = (d.HUMAN, d.BLOCK)


def readings(data):
    """Validate the append-only annotation ledger. Never rewrite a device receipt or file."""
    raw = s.index(data['evidence'])
    current, seen = {}, set()
    for record in data.get('corrections', []):
        fields = {'id', 'ref', 'sha256', 'before', 'after', 'reviewer', 'time', 'reason'}
        d.require(isinstance(record, dict) and set(record) == fields and all(
            isinstance(v, str) and v == v.strip() and v for v in record.values()),
            '勘误须提供唯一编号、原图编号及摘要、前后文字、核图者、时间与原因')
        ref = record['ref']
        shot = raw.get(ref, {})
        d.require(record['id'] not in seen and shot.get('kind') == 'screen'
                  and shot.get('sha256') == record['sha256'] and shot.get('facts')
                  and record['before'] == current.get(ref, shot['facts']),
                  '勘误编号重复、版本过期或缺少原始事实卡 ' + ref)
        d.require(record['after'] != record['before'] and len(record['after']) <= 240
                  and datetime.fromisoformat(record['time']).tzinfo is not None,
                  '更正事实需有变更、不超过 240 字且时间带时区 ' + ref)
        seen.add(record['id'])
        current[ref] = record['after']
    return current


def apply(root, patch):
    """Upserts by stable ID. Never replace collections or mutate captured links."""
    with s.writer(root):
        data, changes = s.current(root), d.read(patch)
        d.require(not events.pending(data), '未结事件请先核对后态，禁止覆盖检查点')
        d.require(data.get('event_policy') != 'required' or 'checkpoint' not in changes,
                  '现场检查点随 event 和 frame 自动保存')
        tables = {'checks', 'functions', 'flows', 'tasks', 'pages', 'states', 'entries', 'modules'}
        d.require(set(changes) <= tables | {'coverage_plan', 'checkpoint', 'reviews', 'corrections'},
                  '仅允许登记观察、计划、复查和检查点。原图和跳转请用 frame')
        if 'corrections' in changes:
            d.require(isinstance(changes['corrections'], list), '勘误需要逐条追加')
            data.setdefault('corrections', []).extend(changes['corrections'])
        readings(data)
        for group in sorted(tables & changes.keys()):
            by_id = s.index(data[group])
            d.require(len(s.index(changes[group])) == len(changes[group]), '同一补丁重复编号 ' + group)
            for fields in changes[group]:
                uid = s.label(fields['id'])
                old = by_id.get(uid)
                if old and group in ('functions', 'checks'):
                    if group == 'functions' and 'target' in fields:
                        d.require(old['target'] == fields['target'], '案例验收目标已登记，变更请另开修订 ' + uid)
                    for k in ('feature_id', 'standard', 'alignment'):
                        d.require(not (k in old and k in fields and fields[k] != old[k]),
                                  '稳定业务编号不得改指其他功能 ' + uid)
                if group in ('entries', 'states', 'pages', 'modules'):
                    d.require(old or group in ('entries', 'modules'), '先用 frame 观察 ' + uid)
                    if old and group == 'entries' and 'safety_stop' in old:
                        d.require(all(fields[k] == old.get(k) for k in fields),
                                  '已停用的入口只作留档，禁止改写或重放 ' + uid)
                    if group == 'states' and ('display_name' in fields or 'label_reason' in fields):
                        d.require(all(isinstance(fields.get(k), str) and fields[k].strip()
                                      for k in ('display_name','label_reason')),
                                  '更正检索名称需另写显示名称和依据 ' + uid)
                    reserved = {
                        'entries': {'state', 'kind'}, 'pages': {'name', 'module', 'parents', 'roots'},
                        'states': {'name', 'page'}, 'modules': {'name'}
                    }
                    d.require(not old or not (reserved[group] & fields.keys()), '保留原始结构 ' + uid)
                    if group == 'entries' and not old:
                        fields['kind'] = 'candidate'
                if old and 'review' in fields:
                    fields['review'] = {**old.get('review', {}), **fields['review']}
                s.upsert(data[group], fields)
        if 'coverage_plan' in changes:
            plan = data['coverage_plan']
            for key, items in changes['coverage_plan'].items():
                d.require(key in ('roots', 'contexts', 'journeys', 'states', 'revisit'), '计划类型无效')
                d.require(len(items) == len(s.index(items)), '同一补丁重复计划编号 ' + key)
                for item in items:
                    s.upsert(plan.setdefault(key, []), item)
        if 'checkpoint' in changes:
            state = changes['checkpoint']
            d.require(state['phase'] in ('intent', 'sent', 'verified', 'committed', 'idle'),
                      '未知检查点状态')
            data['checkpoint'].update(state)
        review_ids = set(s.index(data['reviews']))
        for item in changes.get('reviews', []):
            d.require(item['id'] not in review_ids and item['snapshot'] == d.fingerprint(data),
                      '复查编号重复或材料已变')
            d.require(item['reviewer'].strip() and item['time'].strip() and
                      all(type(item[k]) is int and item[k] >= 0 for k in ('ordinary', 'core')) and
                      item['context'].strip() and
                      all(item['notes'].get(k, '').strip() for k in d.RULES['audit']),
                      '缺少复核人、独立上下文、时间或复核记录')
            data['reviews'].append(item)
            review_ids.add(item['id'])
        report = d.audit(data, root)
        summary = assess(data, report)
        s.put(root/'run.json', data)
        return dict(snapshot=report['snapshot'], result=summary['result'],
                    pending=len(summary['queue']), blocked=len(summary['blocked']))


def direct(row):
    return row['status'] == d.FULL and row.get('proof') in ('content', 'preview', 'journey')


def validate_statistic(case, screens):
    """Do not silently upgrade a charge report or an ADAS-only chart to driving statistics."""
    if case.get('standard') != 'STATS' or not direct(case):
        return
    basis = case.get('statistic')
    uid = case['id']
    d.require(isinstance(basis,dict) and basis.get('scope')=='驾驶' and
              all(isinstance(basis.get(k),str) and basis[k].strip() for k in
                  ('period','measure','period_ref','measure_ref')),
              '驾驶统计需独立标明统计对象、周期和全程驾驶指标。充电或仅辅助驾驶需分项 ' + uid)
    refs = {basis['period_ref'],basis['measure_ref']}
    d.require(refs <= set(case['evidence']) and refs <= screens.keys() and
              any(screens[e]['state']==case['state'] for e in refs),
              '驾驶统计的周期和指标须来自本案例且包含终态 ' + uid)
    tokens = ('充电','换电','辅助驾驶','辅助泊车','智驾','自动驾驶','试驾','补能','电费','账单')
    d.require(not any(t in basis['measure'] for t in tokens) and
              not any(t in screens[basis['measure_ref']].get('feature','')
                      for t in ('CHARGE','SWAP','DRIVE_DATA','TEST_DRIVE_REPORT')),
              '统计指标指向其他业务，请拆分为独立观察 ' + uid)


def ratio(n, total):
    return dict(n=n, total=total, percent=(round(n*100/total, 2) if total else None))


def verify_journey(data, plan, target, edges, preset, screens):
    """A named endpoint cannot be satisfied by an intermediate task in the same path."""
    uid = plan['id']
    d.require(plan.get('role') == data['role'] and plan.get('ref') and any(
        r.get('name') == data['role'] and r.get('status') == d.FULL
        for r in data['coverage_plan']['contexts']), '预设旅程需对应身份和显式流程 ref ' + uid)
    last = edges[-1]['evidence'][-1]
    on_path = {edges[0]['evidence'][0]} | {e['evidence'][-1] for e in edges}
    terminal = preset.get('terminal') or plan['candidates']
    cases = [c for c in data['functions'] if direct(c)]
    d.require(last in plan['evidence'] and any(
        c.get('proof') == 'journey' and c.get('standard') in terminal
        and c.get('flow') == target['id'] and last in c['evidence'] for c in cases),
        '预设旅程缺相关案例与终点实证 ' + uid + ' ' + '/'.join(terminal))
    # Multi-part targets must share observations in this traversal, not just in the same app.
    observed = {c.get('standard') for c in cases if any(
        r in on_path and r in screens and screens[r]['state'] == c['state']
        for r in c['evidence'])}
    d.require(set(preset.get('requires', [])) <= observed, '组合终点缺同一路径的分项证据 ' + uid)


def motion_evidence(data, refs, topic, stop):
    """Validate same-page gestures instead of counting two unrelated visits."""
    vertical = topic == '垂直滚动'
    directions = ('up', 'down') if vertical else ('left', 'right')
    if data.get('event_policy') != 'required':
        # Old logs only: recorded scroll/swipe, not inferred from filenames.
        return stop != 'repeat' and any(
            t.get('kind') == ('scroll' if vertical else 'swipe') and len(t['evidence']) == 2
            and set(t['evidence']) <= refs for t in data['transitions'])
    candidates = [e for e in data.get('events', []) if e['kind'] in ('scroll', 'swipe')
                  and e.get('direction') in directions and {e.get('before'), e.get('after')} <= refs]
    if stop != 'repeat':
        return any(e['phase'] == 'observed' for e in candidates)
    return any(a['phase'] == b['phase'] == 'unchanged'
               and a['direction'] == b['direction'] and a['after'] == b['before']
               for a, b in zip(candidates, candidates[1:]))


def plan_examples(data):
    """Generate relevant role and state candidates, not a Cartesian product."""
    if data['profile'] != 'auto':
        return {}
    scenarios = d.read(d.REF / 'automotive/scenarios.json')
    by_role, objects = defaultdict(list), {}
    wanted = set(s.index(data['checks']))
    for item in d.catalog():
        if item['id'] not in wanted:
            continue
        by_role[item['role']].append(item['id'])
        objects[item['object']] = scenarios['states'][item['object']]
    return dict(contexts={r['name']: by_role[r['name']] for r in scenarios['personas']
                          if r['name'] in by_role or not data['scope']}, states=objects,
                journeys=[j for j in scenarios['journeys'] if wanted.intersection(j['path'])])


def template(root, out, page=None):
    """Return an editable work list, never a pre-approved audit."""
    data = s.current(root)
    if page:
        row = s.index(data['pages'])[page]
        review = {k: dict(status='', reason='', evidence=[]) for k in d.RULES['page_checks']
                  if not isinstance(row['review'].get(k), dict)}
        for k in ('垂直滚动', '水平滚动'):
            if k in review:
                review[k].update(stop='', boundary='')
        patch = dict(pages=[dict(id=page, review=review)])
    else:
        plan = {k: list(v) for k, v in data['coverage_plan'].items()}
        roots = plan.setdefault('roots', [])
        for m in data['modules']:
            if m['id'] not in s.index(roots):
                roots.append(dict(id=m['id'], name=m['name'], status=d.TODO, evidence=[]))
        for key in ('states', 'journeys'):
            plan.setdefault(key, [])
        patch = dict(coverage_plan=plan)
    d.save(out, patch)
    return dict(template=str(out), next='核对后填写，删除本次不更新的行，使用 apply 合并')


def assess(data, audit):
    """Publish dispositions and verified goals independently. A review is not coverage."""
    modern = 'contract' in data
    if modern:
        s.validate_scope(data)
    by_id = {k: s.index(data[k]) for k in d.TABLES}
    blocked, queues = [], defaultdict(deque)
    screens = {k: r for k, r in by_id['evidence'].items() if r['kind'] == 'screen'}
    pages, states = by_id['pages'], by_id['states']
    stopped = events.safety_stops(data)
    per_page = defaultdict(set)
    for uid, shot in screens.items():
        per_page[states[shot['state']]['page']].add(uid)

    def add(axis, uid, reason, follow, wait=False, **other):
        item = dict(axis=axis, id=uid, reason=reason, next=follow, **other)
        (blocked if wait else queues[axis]).append(item)

    for item in data.get('events', []):
        if item['phase'] not in events.PENDING and not events.connects(item):
            add('操作', item['id'], item.get('reason') or item.get('result') or '未核实反馈',
                '核实后态与中断原因。不要重放，本次不算成功路径', True)
    for h in data.get('holds', []):
        if not h.get('replaced'):
            add('重截', h['id'], h['reason'], '在同一状态补无系统遮挡的画面', True)
    if data['checkpoint']['phase'] not in ('idle', 'committed'):
        add('续跑', 'checkpoint', '上次动作未确认', '先核实业务后态，不直接重放')
    if not modern:
        add('历史', 'scope', '旧台账没有预先声明的范围或能力预检', '只报告原批结论与缺口', True)
    if modern and (not data['preflight']['text'] or data['preflight']['mode'] == 'import'):
        add('条件', 'mode', '历史导入或模型需辅助', '单列观察范围，现场全覆盖另行验证', True)
    if modern and data['preflight']['mode'] == 'live':
        device = data['preflight']['device']
        all_checked = screens and all(e.get('image_reviewer') or e.get('human_reviewed') is True
                                      for e in screens.values())
        if not device.get('png') or not (data['preflight']['vision'] is True or all_checked):
            add('条件', 'visual', '缺少完整现场图像预检', '核对设备并由能读图的模型或人员复查', True)
    if modern and data['preflight'].get('synthetic'):
        add('条件', 'demo', '合成演练', '不能用于产品结论', True)
    for item in audit['gaps']:
        if item['group'] in ('模块', '图谱', '功能', '流程', '补测', '状态'):
            add(item['group'], item['id'], item['reason'], item['next'], not item['executable'])
    hints = plan_examples(data)
    plan = data.get('coverage_plan', {})
    presets = {}
    if modern and data['profile'] == 'auto' and not data['scope']:
        presets = {'J'+str(i): j for i, j in enumerate(
            d.read(d.REF / 'automotive/scenarios.json')['journeys'], 1)}
    targets = {'roots': '一级导航', 'contexts': '角色条件', 'journeys': '计划旅程', 'states': '计划状态'}
    for key, label in targets.items():
        if not plan.get(key):
            add('计划', key, '未声明' + label, '列出目标与起点，写入 coverage_plan.' + key)
    if modern and data['profile'] == 'auto' and not data['scope']:
        roles = {r.get('name') for r in plan.get('contexts', [])}
        for role in sorted(hints['contexts'].keys() - roles):
            add('角色', role, '行业基线待核对', '列明适用身份或记录限制与依据', candidates=hints['contexts'][role])
    roots = {r['id'] for r in plan.get('roots', [])}
    for uid in sorted(set(by_id['modules']) - roots):
        add('导航', uid, '实见栏目未纳入计划', '登记一级栏目及代表画面')
    counted = {}
    for key, items in plan.items():
        done = total = 0
        for item in items:
            status = item.get('status', d.TODO)
            uid = item['id']
            d.require(status in d.RULES['statuses'], '目标状态错误 ' + uid)
            refs = item.get('evidence', [])
            d.require(set(refs) <= screens.keys(), '目标证据缺失 ' + uid)
            if status == d.NA:
                d.require(item.get('reason') and refs, '排除需证据和理由 ' + uid)
                continue
            total += 1
            if status == d.FULL:
                d.require(refs and item.get('name'), '计划目标缺实际证据或名称 ' + uid)
                if key == 'roots':
                    d.require(uid in by_id['modules'] and any(
                        r in by_id['modules'][uid]['evidence'] and screens[r].get('parent') == '-'
                        and uid in pages[states[screens[r]['state']]['page']].get('roots', []) for r in refs),
                        '计划根节点没有对应实测首页 ' + uid)
                elif key in ('states', 'journeys'):
                    table = 'states' if key == 'states' else 'flows'
                    target = by_id[table].get(item.get('ref', uid))
                    d.require(target and target['status'] == d.FULL and
                              set(target['evidence']).intersection(refs), '计划缺少对应状态或流程 ' + uid)
                    if key == 'journeys' and item.get('candidates'):
                        steps = [by_id['transitions'][k] for k in target['path']]
                        verify_journey(data, item, target, steps, presets.get(uid, {}), screens)
                elif key == 'contexts':
                    d.require(item['name'] == data['role'], '不同身份请在对应批次验证 ' + uid)
                elif key == 'revisit':
                    target = item.get('ref', uid)
                    d.require(target in pages and per_page[target].intersection(refs),
                              '回访须指向实际页面 ' + uid)
                done += 1
            else:
                if status in WAITING:
                    d.require(item.get('reason') and item.get('next'), '待补目标缺少原因与条件 ' + uid)
                add(targets.get(key, '回访'), uid, item.get('reason') or status,
                    item.get('next') or '核实 ' + item.get('name', uid), status in WAITING,
                    role=item.get('role') or (item.get('name') if key == 'contexts' else None),
                    goal=item.get('goal'), candidates=item.get('candidates'))
        counted[key] = ratio(done, total)

    # Deduplicate alternate screenshots by page and keep observed entry candidates, including XML.
    reviewed, checked_cells, samples = 0, 0, []
    for uid, page in pages.items():
        if not modern:
            continue
        if not page.get('regions'):
            add('区域', uid, '未登记页面承载的信息', '按阅读顺序登记 regions，注明首屏与下段')
        missing = []
        for topic in d.RULES['page_checks']:
            cell = page.get('review', {}).get(topic)
            if not isinstance(cell, dict):
                missing.append(topic)
                continue
            status = cell.get('status')
            d.require(status in ('verified', 'na', 'blocked') and cell.get('reason', '').strip(),
                      '页面复查需状态和依据 ' + uid + ' ' + topic)
            refs = set(cell.get('evidence', []))
            d.require(refs and refs <= screens.keys() and refs & per_page[uid],
                      '页面复查证据不符 ' + uid + ' ' + topic)
            if status == 'blocked':
                d.require(cell.get('next'), '受阻复查项缺补测条件')
                add('页面', uid, topic + ' · ' + cell['reason'], cell['next'], True)
                continue
            if status == 'verified' and topic in ('垂直滚动', '水平滚动'):
                if (len(refs & per_page[uid]) < 2 or cell.get('stop') not in ('end', 'repeat', 'sample')
                        or not cell.get('boundary', '').strip()
                        or not motion_evidence(data, refs & per_page[uid], topic, cell['stop'])):
                    missing.append(topic + '（缺同页同向操作、起止帧或边界）')
                    continue
                if cell['stop'] == 'sample':
                    samples.append(dict(page=uid, axis=topic, boundary=cell['boundary']))
            checked_cells += 1
        if missing:
            add('页面', uid, page['name'], '核查 ' + '、'.join(missing), topics=missing)
        if not missing and all(page['review'][t]['status'] != 'blocked' for t in d.RULES['page_checks']):
            reviewed += 1
        if not (page.get('roots') or page.get('parents')):
            add('来源', uid, '结构上级未知', '补上级与到达步骤，断点保留为未知', not modern)
    controls = [r for r in data['entries'] if r.get('kind') and d.is_control(r)]
    for entry in controls:
        if entry['id'] in stopped:
            stop = entry['safety_stop']
            add('风险停止', entry['id'], entry['reason'], entry['next'], True,
                event=stop['event'], seen=stop['seen'], state=entry['state'], evidence=entry['evidence'])
            continue
        if entry.get('unmapped'):
            add('控件来源', entry['id'], '动作未对应独立控件',
                '核实前帧后登记控件名称和 unmapped=false，或另登记漏查控件')
        if entry['status'] not in CLOSED:
            risk = entry.get('risk', 'unknown')
            add('控件', entry['id'], entry['name'], entry.get('next') or '核对可见性、语义与风险',
                entry['status'] in WAITING, risk=risk, state=entry['state'], evidence=entry['evidence'])
    for entry in data['entries']:
        if entry.get('kind') not in s.CONTROL and entry['status'] not in CLOSED:
            add('动作', entry['id'], entry['name'], entry.get('next') or '核对操作结果',
                entry['status'] in WAITING)

    candidates = {r['id']: r for r in d.catalog()} if data['profile'] == 'auto' else {}
    if modern:
        for flow in data['flows']:
            if flow['status'] != d.FULL:
                continue
            edges = [by_id['transitions'][t] for t in flow['path']]
            d.require(not any(e['entry'] in stopped for e in edges),
                      '含已停用入口的路径不能作为完成旅程 ' + flow['id'])
            d.require(all(a['evidence'][-1] == b['evidence'][0] for a, b in zip(edges, edges[1:]))
                      and edges[0]['evidence'][0] in flow['evidence']
                      and edges[-1]['evidence'][-1] in flow['evidence'],
                      '流程需要逐帧连续且包含首尾证据 ' + flow['id'])
    families = defaultdict(list)
    for f in data['functions']:
        families[f.get('standard') or f.get('feature_id') or f['id']].append(f)
        if not modern:
            continue
        s.label(f['feature_id'])
        if f.get('alignment'):
            s.label(f['alignment'])
        d.require(f.get('standard') or f['feature_id'] not in candidates,
                  '独有功能编号与行业项冲突 ' + f['id'])
        if f.get('alternatives'):
            primary = by_id['flows'][f['flow']]
            d.require(all(by_id['flows'][i]['status'] == d.FULL and all(
                by_id['flows'][i][k] == primary[k] for k in ('start', 'end')) for i in f['alternatives']),
                '备选旅程的起点或终点不一致')
        if f['status'] == d.FULL:
            validate_statistic(f, screens)
            d.require(f.get('proof') in PROOFS and f.get('observation', '').strip(),
                      '明确入口、规则、预览、内容或旅程及直接观察 ' + f['id'])
            d.require((f['proof'] == 'journey') == (f['depth'] == 'D3') and
                      (f['proof'] not in ('content', 'preview', 'rule') or f['depth'] >= 'D2')
                      and (f['depth'] != 'D1' or f['proof'] == 'entry'), '证明层级不匹配 ' + f['id'])
            if not f.get('standard'):
                d.require(f.get('domain') and f.get('goal'), '独有功能须声明业务域和目标')
            if f['proof'] == 'journey':
                d.require(by_id['transitions'][by_id['flows'][f['flow']]['path'][-1]]['evidence'][-1]
                          in f['evidence'], '案例必须引用该旅程的实际终态帧')
            if candidates.get(f.get('standard'), {}).get('requires_flow'):
                d.require(f['proof'] == 'journey' and f['target'] == 'D3',
                          '该行业案例须按 D3 实走至终点 ' + f['id'])
    verified, applicable, rule_count, entry_count = 0, 0, 0, 0
    for uid, check in by_id['checks'].items():
        if check['status'] == d.NA:
            d.require(not modern or all(f['status'] == d.NA for f in families[uid]),
                      '行业排除与适用案例矛盾 ' + uid)
            continue
        if modern and check['status'] == d.MISSING:
            d.require(not any(c['status'] in (d.FULL, d.PART) for c in families[uid]),
                      '尚未发现与已有观察矛盾 ' + uid)
            probes = check.get('searched', [])
            hits = [(p['location'].strip(), p['evidence']) for p in probes if p.get('location', '').strip()
                    and p.get('evidence') in screens and p['evidence'] in check['evidence']]
            d.require(len({loc for loc, _ in hits}) >= 2 and
                      len({screens[ref]['state'] for _, ref in hits}) >= 2,
                      '尚未发现需至少两个已查位置及对应画面，条件不足可单列受阻 ' + uid)
        applicable += 1
        matches = [f for f in families[uid] if f['status'] != d.NA]
        if check['status'] == d.FULL and matches and all(direct(f) for f in matches):
            verified += 1
            continue
        if any(f.get('proof') == 'rule' for f in matches):
            rule_count += 1
        if any(f.get('proof') == 'entry' for f in matches):
            entry_count += 1
        item = candidates.get(uid, {})
        reason = check.get('reason') or check['status']
        if check['status'] == d.FULL:
            reason = '已有回答，缺直接业务验证或旧记录未区分依据'
        add('行业', uid, reason, check.get('next') or item.get('accept') or item.get('goal') or check['name'],
            check['status'] in WAITING or (not modern and check['status'] == d.FULL),
            role=item.get('role'), condition=item.get('condition'), risk=item.get('risk'),
            entries=item.get('entries', []), alias=item.get('alias'), name=check['name'])
    for uid, cases in families.items():
        if cases and uid not in by_id['checks'] and not all(direct(f) or f['status'] == d.NA for f in cases):
            add('独有', uid, '尚无完整独有能力证据', '按实际职责验证终点',
                all(f['status'] in WAITING for f in cases))

    if data.get('history'):
        reviewed_old = s.index(plan.get('revisit', []))
        for uid, page in data['history']['pages'].items():
            if data['scope'] and not set(data['scope']).intersection(page['features']):
                continue
            if uid not in pages and uid not in reviewed_old:
                add('回访', uid, page['name'], '上版可见，检查入口变化或登记未复核原因')
    rounds = data['reviews'][-2:]
    independent = audit['converged'] and len({r.get('context') for r in rounds
                                             if r.get('context') and r.get('reviewer') and r.get('time')}) == 2
    if not independent:
        add('复查', 'reviews', '需要两轮独立复查', '按当前快照复查八类遗漏，修正后重新取摘要')
    if not data['functions'] or not screens:
        add('建档', 'cases', '缺少实测功能或截图', '按实际任务登记证据和案例')
    ordered = []
    current_state = data['checkpoint'].get('anchor')
    for key in ('行业', '控件', '角色条件', '计划旅程'):
        queues[key] = deque(sorted(queues[key], key=lambda r: (
            bool(r.get('role')) and r['role'] != data['role'],
            r.get('state') != current_state, r.get('risk') not in ('L0', 'L1', None))))
    # Interleave work from different sources. High-risk items are observation tasks only.
    groups = list(dict.fromkeys(['续跑', '计划', '导航', '控件', '行业', '页面'] + list(queues)))
    while any(queues.values()):
        for key in groups:
            if queues[key]:
                ordered.append(queues[key].popleft())
    if not ordered and not blocked and audit['result'] != '待人工复核':
        add('复查', 'audit', '旧版校验仍有缺口', '核查原始审计表', True)
    metrics = {
        '行业处置': audit['metrics']['行业核查'],
        '行业直接核验': ratio(verified, applicable) if modern else None,
        '业务案例达标': audit['verification'],
        '独立控件核验': ratio(sum(r['status'] == d.FULL and not r.get('unmapped') for r in controls),
                         sum(r['status'] != d.NA for r in controls)) if modern else None,
        '页面复查': ratio(reviewed, len(pages)) if modern else None,
        '逐页检查': ratio(checked_cells, len(pages)*len(d.RULES['page_checks'])) if modern else None,
        **{targets.get(k, k): v for k, v in counted.items()}}
    if data.get('event_policy') == 'required':
        sent = [row for row in data['events'] if row.get('sent')]
        metrics['操作后态有据'] = ratio(sum(row['phase'] in ('observed', 'unchanged') for row in sent),
                                    len(sent))
    return dict(metrics=metrics, events=len(data['transitions']), queue=ordered, blocked=blocked,
                rules=rule_count, entries_only=entry_count, reviews=bool(independent), samples=samples,
                result='阶段快照' if ordered else '部分核验' if blocked else '约定范围待人工验收',
                snapshot=audit['snapshot'])


def frontier(root, limit=None, all_items=False, brief_output=False):
    d.require(not (all_items and brief_output), '完整审计 --all 与队列摘要 --brief 分开使用')
    if limit is None:
        limit = 3 if brief_output else 10
    data = s.current(root)
    audit = d.audit(data, root)
    result = assess(data, audit)
    result['pending_count'] = len(result['queue'])
    result['blocked_count'] = len(result['blocked'])
    result['checkpoint'] = data['checkpoint']
    if all_items:
        result['suggestions'] = plan_examples(data)
    else:
        d.require(limit > 0, 'limit 须大于零')
        result['queue'] = result['queue'][:limit]
        result['blocked'] = result['blocked'][:limit]
    return brief.queue(result, data) if brief_output else result


def commands(sub):
    p = sub.add_parser('template', help='生成当前计划或逐页复核的待填 JSON，填好后 apply')
    p.add_argument('root', type=Path)
    p.add_argument('out', type=Path)
    p.add_argument('--page')
    p.set_defaults(fn=template)
    p = sub.add_parser('start', help='第一步，创建单 App 调查或增量修订')
    p.add_argument('root', type=Path)
    p.add_argument('--ready', type=Path, required=True)
    for key in ('app', 'app-key', 'version', 'role', 'condition', 'run-id'):
        p.add_argument('--'+key, required=True)
    p.add_argument('--platform', default='Android')
    p.add_argument('--package', default='unknown')
    p.add_argument('--profile', choices=['auto', 'general'], default='general')
    p.add_argument('--only', nargs='+')
    p.add_argument('--base', type=Path)
    p.add_argument('--status-band', type=Path, help='可选，已核对的系统状态栏范围，仅同设备同布局有效')
    p.add_argument('--synthetic', action='store_true', help='将自备合成素材标为演练，不能用于实测结论')
    p.set_defaults(fn=s.start)
    p = sub.add_parser('seen', help='只读比对同批原图字节，不推断状态或合并帧')
    p.add_argument('root', type=Path)
    p.add_argument('source', type=Path)
    p.add_argument('--bar-checked', action='store_true')
    p.set_defaults(fn=s.seen, compact=True)
    for name, method, comment in (
            ('snap', s.snapshot, '采集临时帧供人工或视觉复核'),
            ('frame', s.frame, '提交一帧、控件和前后关系'),
            ('hold', s.hold, '记录系统遮挡并要求同状态补拍'),
            ('apply', apply, '合并观察与核查记录'),
            ('recover', s.recover, '恢复中断的本地记录'),
            ('next', frontier, '生成跨模块待办和补证条件')):
        p = sub.add_parser(name, help=comment)
        p.set_defaults(fn=method)
        p.add_argument('root', type=Path)
        if name == 'snap':
            p.add_argument('output', type=Path)
            p.add_argument('--adb')
            p.add_argument('--serial')
            p.add_argument('--safe', action='store_true')
        elif name in ('frame', 'hold'):
            p.add_argument('source', type=Path)
            if name == 'frame':
                p.add_argument('record', type=Path)
                p.add_argument('--reuse', help='复用同批已核画面短事实的 E 编号')
                p.add_argument('--bar-checked', action='store_true')
                p.add_argument('--event', help='已记录 sent 的事件编号')
                p.add_argument('--outcome', choices=events.RESULTS)
                p.add_argument('--receipt', type=Path, help='默认读取截图同目录下的 receipt.json')
                p.add_argument('--xml', type=Path)
                p.add_argument('--hints', type=Path)
                p.add_argument('--visual-ready', type=Path, help='实际核图的辅助视觉模型预检，与 image_reviewer 配对')
            else:
                for key in ('uid', 'page-id', 'state-id', 'system', 'reason'):
                    p.add_argument('--' + key, required=True)
                p.add_argument('--rect')
        elif name == 'apply':
            p.add_argument('patch', type=Path)
        elif name == 'next':
            p.add_argument('--limit', type=int, help='每类返回条数，默认 10，精简时 3')
            p.add_argument('--brief', dest='brief_output', action='store_true',
                           help='紧凑待办、证据和覆盖分子分母，不改变核验范围')
            p.add_argument('--all', dest='all_items', action='store_true')
