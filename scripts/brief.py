"""Small per-task projections. Always compute the full audit and paths first."""
from pathlib import Path

if __package__:
    from . import discovery as d
else:
    import discovery as d


def queue(result, data):
    """No change to ordering, risk, evidence, outstanding counts or review fingerprint."""
    out = {k: result[k] for k in ('snapshot', 'result', 'checkpoint', 'pending_count', 'blocked_count')}
    out['scope'] = {k: data[k] for k in ('app_key', 'version', 'run_id', 'role', 'condition')}
    out['metrics'] = {k: [v['n'], v['total']] if v else None for k, v in result['metrics'].items()}
    for key in ('queue', 'blocked'):
        out[key] = []
        for item in result[key]:
            row = {k: v for k, v in item.items() if v is not None and v != []}
            if row.get('topics'):
                # One copy of each repeated checklist. Keep details like missing scroll boundaries.
                topics = row.pop('topics')
                if row['next'] == '核查 ' + '、'.join(topics):
                    del row['next']
                groups = out.setdefault('checklists', {})
                ref = next((i for i, t in groups.items() if t == topics), str(len(groups)+1))
                groups[ref] = topics
                row['checklist'] = ref
            out[key].append(row)
    return out


def route(result):
    """Pooled paths are lossless, including waits, first-hit semantics and evidence pairs."""
    if 'reason' in result:
        return result
    keys = ('shortest_observed', 'longest_observed', 'shortest', 'longest_simple')
    out = {k: v for k, v in result.items() if k not in keys}
    out['paths'] = paths = {}
    for key in keys:
        path = result[key]
        if path is None:
            out[key] = None
            continue
        uid = next((k for k, v in paths.items() if v == path), 'r'+str(len(paths)+1))
        paths[uid] = path
        out[key] = uid
    return out


def observed(result):
    """Read off measured steps and ordered evidence IDs without any route reconstruction by an LLM."""
    if 'reason' in result:
        return result
    out = {k: result[k] for k in ('app', 'version', 'revision', 'role', 'condition',
                                  'source', 'target', 'steps')}
    out['scope'] = '仅已记录的连续样本，首次到达为止。空值表示没有连续实走证据'
    if result.get('recorded_only'):
        out.update(recorded_only=True, synthetic=result['synthetic'])
    for key in ('shortest_observed', 'longest_observed'):
        path = result[key]
        out[key] = None
        if path is not None:
            seq = path['sequence']
            refs = [seq[0]['evidence'][0], *[e['evidence'][1] for e in seq]] if seq else []
            out[key] = dict(count=path['count'], evidence=refs,
                            actions=[e['action'] for e in seq if e['cost']])
            if seq and all('event' in e for e in seq):
                out[key]['events'] = [e['event'] for e in seq]
    return out


def find(result):
    # Only suppress empty optional fields. Preserve counts, status and truncation.
    def compact(item):
        if isinstance(item, list):
            return [compact(v) for v in item]
        if not isinstance(item, dict):
            return item
        return {k: compact(v) for k, v in item.items() if v is not None and v not in ('', [], {})}
    out = compact(result)
    out.setdefault('results', [])
    return out


def focus(report, feature, pair=None, brief_output=False):
    """Give the reviewer one item, no original paths, account dumps or prior recommendations."""
    if __package__:
        from . import knowledge
    else:
        import knowledge
    checked = knowledge.verify(report)
    d.require('leadership' in checked, '请指定 compare 报告目录')
    data = d.read(report/'report.json')
    row = next((r for r in data['matrix'] if r['id'] == feature), None)
    d.require(row is not None, '在该比较范围找不到业务 ID')
    keys = data['inputs'].keys() if not pair else set(pair)
    pairs = [p for p in row['pairs'] if {p['left'], p['right']} <= keys]
    d.require(pairs, '未登记这对 App 的可比条件')
    inputs = {k: v for k, v in data['inputs'].items() if k in keys}
    items = {k: v for k, v in row['items'].items() if k in keys}
    result = dict(question=data['question'], primary=data['primary'], synthetic=data['synthetic'],
                  inputs=inputs, feature=feature, name=row['name'], goal=row['goal'],
                  items=items, pairs=pairs, report_digest=checked['digest'])
    result['retest'] = [g for g in data['retest'] if g['feature'] == feature and set(g['apps']) <= keys]
    if brief_output:
        # Keep provenance once per app. The comparison engine alone may permit numeric comparisons.
        result['inputs'] = {k: {f: x for f, x in v.items() if f != 'app_key'} for k, v in inputs.items()}
        result['items'] = {k: {name: v[name] for name in ('status', 'refs', 'detail')}
                           for k, v in items.items()}
        result['pairs'] = []
        for p in pairs:
            facts = {k: p[k] for k in ('left', 'right', 'level', 'why')}
            if p['path']:
                facts['observed'] = {p[side]: {k: path[k] for k in ('steps', 'refs', 'start', 'end')}
                                     for side, path in p['path'].items()}
            else:
                facts['observed'] = None
            facts['missing'] = [k for k in (p['left'], p['right']) if not items[k]['refs']]
            facts['next'] = ('仅补证，不推断功能缺失' if facts['missing'] else
                             '可比较最短实走样本' if facts['observed'] else '仅核对可见事实，不比较步数')
            result['pairs'].append(facts)
    return result


def commands(sub):
    p = sub.add_parser('focus', help='只读一个业务及可选的两个 App，保留证据和限制')
    p.add_argument('report', type=Path)
    p.add_argument('feature')
    p.add_argument('--pair', nargs=2, metavar=('APP1', 'APP2'))
    p.add_argument('--brief', dest='brief_output', action='store_true',
                   help='只取本次能比较的实走步数、证据和缺口。详查时省略此开关')
    p.set_defaults(fn=focus, compact=True)
