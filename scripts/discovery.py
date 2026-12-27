"""Offline discovery workspace. Never executes an action on a device."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

REF = Path(__file__).resolve().parents[1] / 'references'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def save(path, data):
    with path.open('x', encoding='utf-8') as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
        file.write('\n')


RULES = read(REF / 'discovery-rules.json')
FULL, PART, BLOCK, HUMAN, MISSING, NA, FAILED, TODO = RULES['statuses']
GROUPS = ('modules', 'entries', 'checks', 'flows', 'states', 'functions', 'tasks')
TABLES = GROUPS + ('pages', 'transitions', 'evidence')
UNAVAILABLE = (BLOCK, HUMAN)
LABELS = dict(zip(GROUPS, '模块 入口 行业 流程 状态 功能 补测'.split()))
CONTROL = {'open', 'tab', 'local', 'swipe', 'external', 'candidate'}


def is_control(row):
    """An observed gesture is not an independently identified control."""
    return (row.get('kind', 'candidate') in CONTROL and
            not (row.get('kind') == 'swipe' and row.get('unmapped')
                 and row['id'].startswith('A-')))


def catalog():
    data = read(REF / 'automotive/functions.json')
    for domain in data['domains']:
        for item in domain['items']:
            yield dict(domain=domain['name'], entries=domain['entries'],
                       origin=domain['origin']) | item


def require(test, detail):
    if not test:
        raise ValueError(detail)


def plan(app, version, role, profile, ids=()):
    items = list(catalog()) if profile == 'auto' else []
    ids = set(ids)
    require(not ids.difference(i['id'] for i in items), '未知检查项或行业不匹配')
    checks = [dict(id=i['id'], name=i['name'], status=TODO, evidence=[])
              for i in items if not ids or i['id'] in ids]
    return {**{key: [] for key in TABLES}, 'schema': 1, 'app': app,
            'version': version, 'role': role, 'profile': profile,
            'scope': sorted(ids), 'checks': checks, 'reviews': [],
            'checkpoint': {'phase': 'idle', 'anchor': '', 'path': [], 'next': ''}}


def gate(action, risk):
    # Only named read operations and local previews can pass this advisory check.
    return (risk == 'L0' and action in {'view', 'scroll', 'back'}) or (
        risk == 'L1' and action in {'local_filter', 'local_preview', 'local_tab'})


def fingerprint(data):
    body = {k: v for k, v in data.items() if k not in ('reviews', 'checkpoint')}
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()


def audit(data, root):
    require(data['schema'] == 1 and data['profile'] in ('auto', 'general'), '未知格式')
    for key in ('app', 'version', 'role'):
        require(str(data[key] or '').strip(), '缺少 ' + key)
    db = {}
    for key in TABLES:
        db[key] = {}
        for row in data[key]:
            uid = row['id']
            require(isinstance(uid, str) and uid.strip() and uid not in db[key],
                    f'{key} 编号缺失或重复 {uid}')
            db[key][uid] = row
    known = {}
    if data['profile'] == 'auto':
        known = {item['id']: item for item in catalog()}
        required = set(data['scope']) or known.keys()
        require(required <= known.keys() and required <= db['checks'].keys(), '行业基线缺项')
    root = root.resolve()
    pages, states, entries = db['pages'], db['states'], db['entries']
    shots = set()
    for uid, ev in db['evidence'].items():
        rel = Path(ev['file'])
        path = (root / rel).resolve()
        require(not rel.is_absolute() and '..' not in rel.parts and root in path.parents
                and path.is_file() and path.stat().st_size, '证据越界或缺失 ' + uid)
        raw = path.read_bytes()
        require(hashlib.sha256(raw).hexdigest() == ev['sha256'], '证据摘要不符 ' + uid)
        require(ev['source'] and ev['time'], '缺少来源或时间 ' + uid)
        if ev['kind'] == 'screen':
            require((raw.startswith(b'\x89PNG\r\n\x1a\n') and b'IHDR' in raw[:20]
                     and b'IEND' in raw[-16:]) or
                    (raw.startswith(b'\xff\xd8\xff') and raw.endswith(b'\xff\xd9')),
                    '截图格式不符 ' + uid)
            require(ev['state'] in states, '截图缺少状态 ' + uid)
            shots.add(uid)

    if (root / 'screen-map.csv').exists() or (shots and data.get('screen_map')):
        if __package__:
            from .screens import load
        else:
            from screens import load
        rows = load(root, full=False)
        require({r['id'] for r in rows} == shots, '截图路径表与证据编号不一致')
        for r in rows:
            ev = db['evidence'][r['id']]
            require(all(ev[k] == r[k] for k in ('file', 'sha256')), '截图映射不符 '+r['id'])

    gaps = []
    def gap(group, uid, reason, next_step, executable=True):
        gaps.append(dict(group=group, id=uid, reason=reason, next=next_step,
                         executable=executable))

    for uid, page in pages.items():
        require(page['name'] and page['module'] in db['modules'], '页面缺少所属模块 ' + uid)
        for check in RULES['page_checks']:
            note = page.get('review', {}).get(check, '')
            if isinstance(note, dict):
                note = note.get('reason', '') if note.get('status') in ('verified', 'na') else ''
            if not note.strip():
                gap('页面', uid, check, '核查并登记证据或不适用原因')
        if not any(s['page'] == uid for s in states.values()):
            gap('图谱', uid, '无页面状态', '登记默认状态')
    for uid, state in states.items():
        require(state['page'] in pages, '状态缺页面 ' + uid)
    for uid, entry in entries.items():
        require(entry['state'] in states, '入口缺少源状态 ' + uid)
        if entry['status'] == FULL:
            require(any(e in shots and db['evidence'][e]['state'] == entry['state']
                        for e in entry.get('evidence', [])), '入口缺来源截图 ' + uid)
    edges = db['transitions']
    for uid, edge in edges.items():
        require(edge['entry'] in entries and edge['to'] in states, '跳转断点 ' + uid)
        start = entries[edge['entry']]['state']
        refs = edge['evidence']
        require(refs and set(refs) <= shots and
                {start, edge['to']} <= {db['evidence'][e]['state'] for e in refs}
                and edge['action'] and edge['result'], '跳转缺前后态证据 ' + uid)

    sources = {e['state'] for e in entries.values()}
    for sid, state in states.items():
        if state['status'] == FULL and sid not in sources and not state.get('terminal_reason'):
            gap('图谱', sid, '没有后续入口', '复查遗漏或在 terminal_reason 说明终点')
    for key in GROUPS:
        for uid, row in db[key].items():
            status = row['status']
            require(row['name'] and status in RULES['statuses'], '名称或核查状态无效 ' + uid)
            refs = row.get('evidence', [])
            require(isinstance(refs, list) and set(refs) <= db['evidence'].keys(),
                    '证据引用悬空 ' + uid)
            images = shots.intersection(refs)
            if status in (FULL, PART, NA):
                require(refs, '核查结论缺证据 ' + uid)
            if status == NA:
                require(row.get('reason'), '排除项缺依据 ' + uid)
            elif status != FULL:
                gap(LABELS[key], uid, row.get('reason') or status,
                    row.get('next') or '核查 ' + row['name'], status not in UNAVAILABLE)
                if status != TODO:
                    require(row.get('reason') and row.get('next'), '缺原因或补测条件 ' + uid)
            if key == 'functions':
                unseen = (row['depth'] == 'D0' and not row.get('state') and
                          status not in (FULL, PART) and not row.get('goal_met'))
                require((unseen or row.get('state') in states) and
                        (not row.get('standard') or row['standard'] in db['checks']),
                        '功能缺目标状态或标准项 ' + uid)
                require(row['depth'] in ('D0', 'D1', 'D2', 'D3') and
                        row['target'] in ('D1', 'D2', 'D3'), '功能深度无效 ' + uid)
            if status != FULL:
                continue
            if key == 'entries':
                require(any(t['entry'] == uid for t in edges.values()), '入口未验证动作 ' + uid)
            if key == 'modules':
                require(any(p['module'] == uid for p in pages.values()), '模块无页面 ' + uid)
            if key == 'checks':
                matched = [f for f in db['functions'].values()
                           if f.get('standard') == uid and f['status'] != NA]
                require(matched and all(f['status'] == FULL for f in matched),
                        '行业项缺对应核验案例或仍有待核验条件 ' + uid)
                if known.get(uid, {}).get('requires_flow'):
                    require(any(f['depth'] == 'D3' for f in matched),
                            '行业项缺实测终点案例 ' + uid)
            if key in ('states', 'functions'):
                target = uid if key == 'states' else row['state']
                require(any(db['evidence'][e]['state'] == target for e in images),
                        '缺目标状态截图 ' + uid)
            if key == 'functions':
                require(row['depth'] >= row['target'] and row.get('goal_met') is True
                        and states[row['state']]['status'] == FULL, '未达功能目标 ' + uid)
                if row['depth'] == 'D3':
                    flow = db['flows'].get(row.get('flow'))
                    require(flow and flow['status'] == FULL and flow['end'] == row['state'],
                            '终点案例缺实测流程 ' + uid)
            if key == 'flows':
                cursor = row['start']
                require(row['path'] and cursor in states, '流程缺实测路径 ' + uid)
                for step in row['path']:
                    require(step in edges and entries[edges[step]['entry']]['state'] == cursor,
                            '流程不连续 ' + uid)
                    cursor = edges[step]['to']
                require(cursor == row['end'] and states[cursor]['status'] == FULL,
                        '流程未到终点 ' + uid)

    metrics = {}
    def metric(label, key, include=lambda r: True, passed=lambda r: r['status'] == FULL):
        rows = [r for r in data[key] if include(r)]
        n = sum(passed(r) for r in rows)
        total = len(rows)
        metrics[label] = dict(n=n, total=total, percent=round(100*n/total, 2) if total else None,
                              target=RULES['targets'][label])
    metric('一级模块', 'modules')
    # A historical ledger may describe events rather than an interface inventory.
    # New runs count controls separately from Back, waiting and capture events.
    metric('页面入口', 'entries', is_control)
    metric('行业核查', 'checks', passed=lambda r: r['status'] not in (TODO, FAILED))
    for label, key in [('可执行核心流程', 'flows'), ('可验证状态', 'states')]:
        metric(label, key, lambda r: r['status'] not in (*UNAVAILABLE, NA))
    metric('确认功能截图', 'functions', lambda r: r['status'] == FULL,
           lambda r: bool(shots.intersection(r['evidence'])))
    cases = [f for f in data['functions'] if f['status'] != NA]
    verification = dict(n=sum(f['status'] == FULL for f in cases), total=len(cases))
    digest = fingerprint(data)
    reviews = data['reviews'][-2:]
    converged = (len(reviews) == 2 and len({r['id'] for r in reviews}) == 2 and all(
        r['snapshot'] == digest and r['core'] == 0 and
        0 <= r['ordinary'] < RULES['ordinary_below'] and
        all(r['notes'].get(a, '').strip() for a in RULES['audit']) for r in reviews))
    if not cases:
        gap('功能', 'cases', '没有适用的目标案例', '检查计划与案例关联', False)
    if not converged:
        gap('审计', 'review', '缺少两轮收敛复查', '按八个维度独立复核当前快照')
    if data['checkpoint']['phase'] not in ('idle', 'committed'):
        gap('续跑', 'checkpoint', '存在未决动作', '核实后态，禁止盲重放', False)
    for label, item in metrics.items():
        if label == '行业核查' and data['profile'] == 'general' and not data['checks']:
            continue
        if not item['total'] or item['n'] * 100 < item['target'] * item['total']:
            gap('覆盖', label, '无分母或未达参考目标', '复核范围与缺口', False)
    verdict = ('阶段快照' if any(g['executable'] for g in gaps)
               else '部分核验' if gaps else '待人工复核')
    return dict(snapshot=digest, metrics=metrics, verification=verification, gaps=gaps, converged=converged,
                result=verdict)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    init = sub.add_parser('init')
    init.add_argument('workspace', type=Path)
    init.add_argument('--app', required=True)
    init.add_argument('--role', default='unknown')
    init.add_argument('--version', default='unknown-version')
    init.add_argument('--profile', choices=['general', 'auto'], default='general')
    init.add_argument('--only', nargs='+')
    guard = sub.add_parser('guard')
    guard.add_argument('action')
    guard.add_argument('risk')
    for cmd in ('audit', 'export', 'page'):
        subparser = sub.add_parser(cmd)
        subparser.add_argument('workspace', type=Path)
        if cmd == 'export':
            subparser.add_argument('folder')
            subparser.add_argument('--xlsx', action='store_true')
        if cmd == 'page':
            subparser.add_argument('id')
            subparser.add_argument('module')
            subparser.add_argument('name')
    args = parser.parse_args()
    if args.command == 'guard':
        if gate(args.action, args.risk):
            print('可进入现场条件复核')
            return 0
        print('停止自动操作')
        return 3
    root = args.workspace
    file = root / 'run.json'
    if args.command == 'init':
        data = plan(args.app, args.version, args.role, args.profile, args.only or [])
        root.mkdir(parents=True, exist_ok=False, mode=0o700)
        data['screen_map'] = True
        save(file, data)
        print(file, len(data['checks']))
        return 0
    data = read(file)
    if args.command == 'page':
        require(args.id not in {p['id'] for p in data['pages']}, '页面 ID 重复')
        require(args.module in {m['id'] for m in data['modules']}, '先登记模块')
        data['pages'].append(dict(id=args.id, module=args.module, name=args.name,
                                  review=dict.fromkeys(RULES['page_checks'], '')))
        temp = root / 'run.json.new'
        save(temp, data)
        temp.replace(file)
        return 0
    report = audit(data, root)
    if args.command == 'export':
        from explorer import export
        export(data, report, root, args.folder, args.xlsx)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (ValueError, KeyError, TypeError, AttributeError, OSError, ImportError) as error:
        sys.exit(f'无法处理记录 — {error}')
