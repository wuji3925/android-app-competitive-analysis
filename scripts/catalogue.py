"""Normalize archived observations without promoting screenshots to verified navigation."""
import csv
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path

if __package__:
    from . import discovery as d, events, fieldwork, screens, session as s
else:
    import discovery as d
    import events
    import fieldwork
    import screens
    import session as s


def signature(data):
    return hashlib.sha256(json.dumps(data, ensure_ascii=False, sort_keys=True,
                                     separators=(',', ':')).encode()).hexdigest()


def legacy_sources(root, data, csv_path=None):
    """Allow archived multi-gallery snapshots. Only join exact IDs, relative paths and hashes."""
    stamps = {}
    rows = {}
    for item in data['evidence']:
        if item['kind'] != 'screen':
            continue
        file = Path(item['file'])
        if 'screenshots' not in file.parts:
            continue
        group = Path(*file.parts[:file.parts.index('screenshots')])
        if group not in stamps and (root/group/'screen-map.csv').is_file():
            stamps[group] = s.index(screens.load(root/group, full=False))
        row = stamps.get(group, {}).get(item['id'])
        if row is not None:
            d.require(group / row['file'] == file and row['sha256'] == item['sha256'],
                      '图库与观察摘要不符 ' + item['id'])
            rows[item['id']] = row
    status = {}
    if csv_path:
        with csv_path.open(encoding='utf-8-sig', newline='') as f:
            for row in csv.DictReader(f):
                uid = row['ID']
                d.require(uid not in status, '行业项重复 ' + uid)
                status[uid] = dict(label=row['本轮'], origin=row['来源'], name=row['候选'],
                                   note=row['观察'], goal=row['核查目标'],
                                   next=row['未覆盖及复测条件'], refs=row['证据'].split())
    return rows, status


def action_kind(action):
    # Conservative adapter for legacy Chinese ledgers. Unknown gestures remain unpriced.
    if re.fullmatch(r'等待|等加载|自动跳转|自动刷新|等待稳定|加载完成', action):
        return 'wait'
    if re.fullmatch(r'再?[上下左右]滑|向[上下左右]滑动|拖(?:移|动)?.+', action):
        return 'scroll'
    if re.fullmatch(r'返回|系统返回|关闭|后退|返回键|返回未提交|收键盘', action):
        return 'back'
    if re.fullmatch(r'下一步|允许本次使用|取消|确定|重置|收起|播放|左箭头|暂不', action):
        return 'open'
    if (re.match(r'点|切换|切到|切回|轻触|选|进入|打开|勾选|展开|查看|关闭|收起', action)
            and not re.search(r'然后|后再|再|→|[+，、]|多次|[两二三四五2-9]次', action)):
        return 'open'
    return 'unknown'


def mapped_graph(data, maps):
    modules = {r['id']: r['name'] for r in data['modules']}
    pages = {r['id']: dict(id=r['id'], name=r['name'], module=r['module'],
                           roots=r.get('roots', []), parents=list(r.get('parents', [])),
                           regions=r.get('regions', []), states=[], evidence=[], features=[],
                           review=[k for k, v in r.get('review', {}).items() if v])
             for r in data['pages']}
    states = {r['id']: dict(page=r['page'], name=r['name'], evidence=[], status=r['status'])
              for r in data['states']}
    for r in data['states']:
        if r.get('display_name'):
            states[r['id']].update(name=r['display_name'], original_name=r['name'],
                                    label_reason=r['label_reason'])
    stopped = events.safety_stops(data)
    for uid, state in states.items():
        pages[state['page']]['states'].append(uid)
    raw = s.index(data['evidence'])
    media, origins = {}, []
    corrections = fieldwork.readings(data)
    holds = s.index(data.get('holds', [])) if 'contract' in data else {}
    retakes = {}
    for uid, item in raw.items():
        if item['kind'] != 'screen':
            continue
        row = maps.get(uid, item)
        sid = item['state']
        state = states[sid]
        p = pages[state['page']]
        state['evidence'].append(uid)
        p['evidence'].append(uid)
        ref = row.get('parent', '-')
        if ref != '-' and ref in raw:
            pid = states[raw[ref]['state']]['page']
            if pid != p['id'] and pid not in p['parents']:
                p['parents'].append(pid)
        if row.get('previous', '-') == '-' and (row.get('parent') == '-' or p['roots']):
            origins.append(sid)
        media[uid] = dict(state=sid, sha256=item['sha256'], file=item['file'],
                          source=item['source'], time=item['time'],
                          **{k: row.get(k, '') for k in ('parent', 'previous', 'feature',
                                                         'branch', 'step', 'action', 'task', 'section')})
        if data.get('event_policy'):
            media[uid].update({k: item[k] for k in ('facts', 'reuse', 'log_ref') if k in item})
        if uid in corrections:
            media[uid]['facts'] = corrections[uid]
        if item.get('event') and data.get('event_policy') == 'required':
            media[uid]['event'] = item['event']
        if item.get('human_reviewed') is True:
            media[uid]['human_reviewed'] = True
        if 'contract' in data and item.get('image_reviewer'):
            media[uid]['image_reviewer'] = item['image_reviewer']
        replacement = item.get('retake')
        if replacement and 'contract' in data:
            hold = holds.get(replacement)
            d.require(hold and hold.get('replaced') == uid and hold['page'] == p['id'] and
                      hold['state'] == sid and item['sha256'] not in
                      (hold['original'], hold.get('masked')), '重截关联异常 ' + uid)
            retakes[replacement] = uid
            # Preserve the link, never the obscured file, its digest or its private annotation.
            media[uid].update(retake=replacement, system=hold['system'])
    d.require(retakes == {i: h['replaced'] for i, h in holds.items() if h.get('replaced')},
              '重截记录缺少关联画面')
    entries = s.index(data['entries'])
    edges = {}
    for edge in data['transitions']:
        entry = entries[edge['entry']]
        src, dst = entry['state'], edge['to']
        refs = edge['evidence']
        before = next((e for e in refs if e in media and media[e]['state'] == src), None)
        after = next((e for e in reversed(refs) if e in media and media[e]['state'] == dst), None)
        d.require(before and after, '边缺少前后画面')
        kind = edge.get('kind') or action_kind(edge['action'])
        previous = media[after]['previous']
        cut = (kind == 'unknown' or before == after or
               bool(previous and previous != before))
        edges[edge['id']] = dict(id=edge['id'], src=src, dst=dst, before=before, after=after,
                                 kind=kind, cost=int(kind not in s.NO_STEP), cut=cut,
                                 action=edge['action'], result=corrections.get(after, edge['result']),
                                 entry=edge['entry'])
        if data.get('event_policy') == 'required':
            edges[edge['id']]['event'] = edge['event']
        if edge['entry'] in stopped:
            edges[edge['id']].update(cut=True, safety_stop=True)
        if data.get('event_policy') == 'declared':
            edges[edge['id']]['log_ref'] = edge['log_ref']
    for page in pages.values():
        d.require(set(page['parents']) <= pages.keys(), '页面上级不存在')
    controls = {uid: dict(name=e['name'], state=e['state'], status=e['status'],
                          evidence=e['evidence'], kind=e.get('kind', 'event'),
                          risk=e.get('risk','unknown'), reason=e.get('reason',''),
                          next=e.get('next',''), unmapped=e.get('unmapped', False))
                for uid, e in entries.items() if e.get('kind') and d.is_control(e)}
    for uid in stopped:
        controls[uid]['safety_stop'] = entries[uid]['safety_stop']
    return dict(modules=modules, pages=pages, states=states, edges=edges, media=media,
                origins=sorted(set(origins)), controls=controls)


def business(data, graph, annotations):
    taxonomy = {x['id']: x for x in d.catalog()} if data['profile'] == 'auto' else {}
    checks = s.index(data['checks'])
    flows = s.index(data['flows'])
    features = {}
    for uid in list(dict.fromkeys([*taxonomy, *checks, *annotations])):
        spec = taxonomy.get(uid, {})
        item = checks.get(uid, {})
        record = annotations.get(uid, {})
        features[uid] = dict(id=uid, standard=uid if spec else None, alignment=item.get('alignment'),
                             domain=spec.get('domain') or item.get('domain', '业务'),
                             name=item.get('name') or spec.get('name') or record.get('name') or uid,
                             goal=spec.get('goal') or item.get('goal') or record.get('goal', ''),
                             aliases=[spec['alias']] if spec.get('alias') else [],
                             status=item.get('status', '范围外'), cases=[], candidates=spec.get('entries', []),
                             reason=item.get('reason', ''), next=item.get('next', ''))
        if item.get('searched'):
            features[uid]['searched'] = item['searched']
        if item.get('status') in (d.NA, d.MISSING, d.HUMAN, d.BLOCK, d.PART):
            # Check-level probes must survive a freeze even when no case was discovered.
            features[uid]['check_evidence'] = [r for r in item.get('evidence', [])
                                             if r in graph['media']]
        if record:
            if record['label'] == '沿用':
                d.require(uid not in checks, '上版引用与本次核查重叠 ' + uid)
                features[uid].update(status='沿用上版', prior=record)
            else:
                d.require(uid in checks and set(record['refs']) <= graph['media'].keys(),
                          '复查项或截图不属于当前批次 ' + uid)
                if record['label'] in ('直达', '规则达标'):
                    d.require(checks[uid]['status'] == d.FULL and
                              set(record['refs']).intersection(checks[uid]['evidence']),
                              '核验标签缺同批次实证 ' + uid)
    for f in data['functions']:
        key = f.get('standard') or f.get('feature_id') or f['id']
        record = annotations.get(key, {})
        proof = f.get('proof') or {'直达': 'content', '规则达标': 'rule'}.get(record.get('label'))
        if not proof:
            proof = 'unclassified' if f['status'] == d.FULL else 'pending'
        verified = f['status'] == d.FULL and proof in ('content', 'preview', 'journey')
        searched_only = f['depth'] == 'D0' or f['status'] in (d.MISSING, d.NA)
        evidence = f.get('evidence', [])
        trace = []
        if f.get('flow') and verified:
            for flow_id in [f['flow'], *f.get('alternatives', [])]:
                flow = flows.get(flow_id)
                if not flow or flow['status'] != d.FULL or flow['end'] != f.get('state'):
                    continue
                for step in flow['path']:
                    edge = graph['edges'][step]
                    trace.extend([edge['before'], edge['after']])
        actual = dict(id=f['id'], name=f['name'], feature_id=f.get('feature_id') or key,
                      depth=f['depth'], target=f['target'], status=f['status'], proof=proof,
                      verified=verified, state=f.get('state'), flow=f.get('flow'),
                      evidence=[] if searched_only else evidence, search_evidence=evidence if searched_only else [],
                      route_evidence=list(dict.fromkeys(trace)), alternatives=f.get('alternatives', []),
                      observation=f.get('observation') or record.get('note') or f.get('reason', ''),
                      next=f.get('next', ''), outcome=f.get('outcome', ''),
                      start_key=f.get('start_key', ''), endpoint=f.get('endpoint', ''))
        if f.get('statistic'):
            actual['statistic'] = f['statistic']
        item = features.setdefault(key, dict(id=key, standard=None,
                                            domain=f.get('domain', '独有功能'), name=f['name'],
                                            goal=f.get('goal', ''), aliases=[], status=f['status'],
                                            cases=[], candidates=[], reason='', next=f.get('next', '')))
        item['cases'].append(actual)
        if f.get('alignment'):
            d.require(not item.get('alignment') or item['alignment'] == f['alignment'],
                      '同一功能存在多套对齐编号 ' + key)
            item['alignment'] = f['alignment']
        if f['name'] not in item['aliases'] and item['name'] != f['name']:
            item['aliases'].append(f['name'])
        for ev in actual['evidence'] + actual['route_evidence']:
            if ev not in graph['media']:
                continue
            page = graph['states'][graph['media'][ev]['state']]['page']
            links = graph['pages'][page]['features']
            if key not in links:
                links.append(key)
    for uid, item in features.items():
        old = data.get('history', {}).get('features', {}).get(uid)
        if old and item['status'] in ('范围外', d.TODO) and not item['cases']:
            prior = data['history']
            item['prior'] = dict(origin=prior['version']+' / '+prior['run_id'], refs=old['refs'],
                                 note=old['name']+' · '+old['status']+'。本批未复核。',
                                 digest=prior['digest'])
        cases = [f for f in item['cases'] if f['status'] != d.NA]
        if item['status'] == d.FULL:
            if cases and all(f['verified'] for f in cases):
                item['status'] = '直接核验'
            elif any(f['proof'] == 'rule' for f in cases):
                item['status'] = '规则说明'
            elif any(f['proof'] == 'entry' for f in cases):
                item['status'] = '仅入口'
            else:
                item['status'] = '依据待分级'
        if item['status'] == d.MISSING and any(f['verified'] for f in cases):
            raise ValueError('核查项与已验证案例矛盾 ' + uid)
    return features


def extra_observations(features, graph, branches, historical, prior_label):
    """Keep additional task notes and older references outside the industry denominator."""
    for source, previous in ((branches, False), (historical, True)):
        if not source:
            continue
        if previous:
            d.require(prior_label and prior_label.strip(), '历史特色入口需要独立来源 --prior-label')
        with source.open(encoding='utf-8-sig', newline='') as f:
            for row in csv.DictReader(f):
                refs = row['证据'].split()
                name = row['功能'] if previous else row['名称']
                text = row['观察及边界'] if previous else row['结果']
                uid = ('HIST-'+signature([row['模块'], name])[:12] if previous else 'EXTRA-'+s.label(row['ID']))
                d.require(uid not in features and name.strip() and text.strip() and refs,
                          '补充记录缺字段或编号重复 ' + uid)
                item = dict(id=uid, name=name, standard=None, aliases=[], cases=[], candidates=[],
                            domain=('历史特色 · '+row['模块'] if previous else '本轮补充分支'),
                            goal='单列观察，不纳入行业候选分母', reason='', next='按原始条件复核')
                if previous:
                    item.update(status='历史记录', prior=dict(origin=prior_label, refs=refs, note=text))
                else:
                    d.require(set(refs) <= graph['media'].keys(), '分支证据不属于当前批次 ' + uid)
                    item.update(status='分支记录', note=text, observed_refs=refs)
                    for ref in refs:
                        page = graph['states'][graph['media'][ref]['state']]['page']
                        links = graph['pages'][page]['features']
                        if uid not in links:
                            links.append(uid)
                features[uid] = item


def build(data, root, app_key=None, condition=None, annotation=None, branches=None,
          historical=None, prior_label=None):
    events.validate(data, closed=True)
    original = d.audit(data, root)
    rollup = fieldwork.assess(data, original)
    modern = bool(data.get('contract'))
    maps, records = ({}, {}) if modern else legacy_sources(root, data, annotation)
    graph = mapped_graph(data, maps)
    features = business(data, graph, records)
    extra_observations(features, graph, branches, historical, prior_label)
    if not modern:
        # Some original ledgers repeat one task in the case, check and retest tables.
        checks = s.index(data['checks'])
        for key in ('queue', 'blocked'):
            rollup[key] = [g for g in rollup[key] if not (
                (g['axis'] in ('功能', '补测') and g['id'] in checks
                 and g['reason'] == checks[g['id']].get('reason') and
                 g['next'] == checks[g['id']].get('next'))
                or g['axis'] in ('计划', '导航'))]
        for module in data['modules']:
            for eid in module.get('evidence', []):
                frame = graph['media'].get(eid)
                if frame and frame.get('parent') == '-':
                    page = graph['pages'][graph['states'][frame['state']]['page']]
                    if page['module'] == module['id'] and module['id'] not in page['roots']:
                        page['roots'].append(module['id'])
    if not modern and records:
        rollup['rules'] = sum(f['status'] == '规则说明' for f in features.values())
        rollup['metrics']['行业直接核验'] = fieldwork.ratio(
            sum(f['status'] == '直接核验' for f in features.values()), len(data['checks']))
        rollup['blocked'] = [g for g in rollup['blocked'] if g['axis'] != '行业'
                             or features[g['id']]['status'] != '直接核验']
        for row in rollup['blocked']:
            if row['axis'] == '行业' and features[row['id']]['status'] == '规则说明':
                row['reason'] = '已核对说明，未直达实际业务'
    flows = [dict(id=f['id'], name=f['name'], start=f.get('start'), end=f.get('end'),
                  path=f.get('path', []), verified=f['status'] == d.FULL)
             for f in data['flows']]
    origin = data.get('run_id') or 'legacy-' + original['snapshot'][:12]
    check = data.get('preflight', {'mode': 'legacy'})
    return dict(schema='app-study/2', app=data['app'], app_key=data.get('app_key') or app_key,
                package=data.get('package', 'unknown'), platform=data.get('platform', 'Android'),
                version=data['version'], run_id=origin, role=data['role'], profile=data['profile'],
                condition=data.get('condition') or condition, legacy=not modern,
                synthetic=bool(check.get('synthetic')),
                acquisition={k: check.get(k) for k in ('mode', 'model', 'harness', 'text', 'vision', 'route')},
                event_policy=data.get('event_policy', 'legacy'), events=data.get('events', []),
                coverage_plan=data.get('coverage_plan', {}), reviews=data.get('reviews', []),
                corrections=data.get('corrections', []), tasks=data.get('tasks', []),
                page_reviews={p['id']: p.get('review', {}) for p in data['pages']},
                scope=data['scope'], source_hash=original['snapshot'], features=features, flows=flows,
                metrics=rollup['metrics'], audit=rollup, **graph)


def baseline(book):
    """Semantic keys exclude timestamps and screenshots, all observations stay in their revision."""
    links = defaultdict(set)
    for edge in book['edges'].values():
        src = book['states'][edge['src']]
        dst = book['states'][edge['dst']]
        links[src['page']].add((src['name'], edge['action'], dst['page'], dst['name'], edge['kind']))
    buttons = defaultdict(set)
    for entry in book['controls'].values():
        buttons[book['states'][entry['state']]['page']].add(entry['name'])
    pages = {}
    for key, page in book['pages'].items():
        meaning = [page['name'], page['module'], sorted(page['parents']), sorted(page['roots']),
                   page['regions'], sorted(links[key]), sorted(buttons[key]),
                   sorted(book['states'][sid]['name'] for sid in page['states'])]
        pages[key] = dict(name=page['name'], fingerprint=signature(meaning), parents=page['parents'],
                          features=page['features'])
    features = {}
    for key, f in book['features'].items():
        if f['status'] in ('范围外', d.TODO):
            continue
        cases = sorted((c['feature_id'], c['name'], c['proof'], c['depth'],
                        book['states'][c['state']]['page'] if c['state'] else '',
                        c['endpoint']) for c in f['cases'])
        refs = list(dict.fromkeys(e for c in f['cases'] for e in c['evidence']))
        features[key] = dict(name=f['name'], status=f['status'], refs=refs[:8],
                             fingerprint=signature([f['name'], f['domain'], f['goal'], f['status'], cases]))
    return dict(app_key=book['app_key'], platform=book['platform'], version=book['version'],
                role=book['role'], condition=book['condition'], run_id=book['run_id'],
                digest=book.get('digest'), pages=pages, features=features, legacy=book['legacy'])


def difference(previous, book):
    if not previous:
        return {}
    latest = baseline(book)
    same = all(previous[k] == latest[k] for k in ('role', 'condition', 'platform', 'app_key'))
    delta = dict(previous=previous['run_id'], previous_version=previous['version'],
                 previous_digest=previous['digest'], comparable=same)
    for group in ('pages', 'features'):
        old, new = previous[group], latest[group]
        buckets = dict(added=[], changed=[], unchanged=[], unverified=[], different_context=[])
        for uid in sorted(old.keys() | new.keys()):
            if uid not in new:
                key = 'unverified'
            elif uid not in old:
                key = 'added'
            elif not same:
                key = 'different_context'
            elif old[uid]['fingerprint'] == new[uid]['fingerprint']:
                key = 'unchanged'
            else:
                key = 'changed'
            buckets[key].append(uid)
        delta[group] = buckets
    affected = set()
    for key in delta['pages']['changed'] + delta['pages']['unverified']:
        affected.update(previous['pages'][key]['features'])
        affected.update(latest['pages'].get(key, {}).get('features', []))
    delta['recheck'] = sorted(affected)
    return delta
