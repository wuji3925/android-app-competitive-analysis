"""Single-version inventory across explicitly selected contexts, without graph joins."""
from collections import defaultdict
from pathlib import Path

if __package__:
    from . import discovery as d, fieldwork, knowledge
else:
    import discovery as d
    import fieldwork
    import knowledge


def collect(paths, only=None, out=None):
    books = [knowledge.load_book(p) for p in paths]
    fields = ('app_key', 'platform', 'package', 'version', 'profile', 'synthetic')
    identities = {tuple(b[k] for k in fields) for b in books}
    d.require(len(identities) == 1, '只汇总同一应用、平台、包名、版本及样本类型')
    first = books[0]
    d.require(len({b['digest'] for b in books}) == len(books), '重复输入同一批次')
    if len(books) > 1:
        d.require(first['version'] not in ('unknown', 'unknown-version', '未知', '待核') and
                  first['package'] not in ('unknown', '未知', '待核'), '版本和包名明确后才能跨批次汇总')
    auto = first['profile'] == 'auto'
    specs = {r['id']: r for r in d.catalog()} if auto else {}
    ids = set()
    for b in books:
        ids.update(uid for uid, item in b['features'].items() if item['status'] != '历史记录')
    d.require(ids and (not only or set(only) <= ids), '无对应业务编号')
    keys = set(only) if only else (set(specs) if auto else ids)
    headers, seen, samples = [], defaultdict(list), []
    for number, b in enumerate(books, 1):
        name = f"{number}. {b['role']} / {b['condition']} / {b['run_id']}"
        headers.append(name)
        samples.append(dict(context=name, digest=b['digest'], result=b['audit']['result']))
        for kind, items in b.get('coverage_plan', {}).items():
            for item in items:
                if item.get('status') == d.FULL and item.get('evidence'):
                    seen[kind].append(item.get('name'))
    rows = []
    direct, closed, pending = [], [], []
    for uid in sorted(keys):
        cells = [b['features'].get(uid) or {} for b in books]
        statuses = [r.get('status', '未登记') for r in cells]
        active = [r for r in statuses if r not in ('未登记', '范围外', '沿用上版', '历史记录')]
        if '直接核验' in active:
            direct.append(uid)
        if active and all(s in ('直接核验', d.NA) for s in active) and '直接核验' in active:
            closed.append(uid)
        else:
            pending.append(uid)
        spec = specs.get(uid, {})
        label = spec.get('name') or next(r['name'] for r in cells if r)
        rows.append([uid, label, spec.get('role'), spec.get('condition'), *statuses])
    result = dict(app=first['app'], version=first['version'], synthetic=first['synthetic'],
                  contexts=samples, anywhere=fieldwork.ratio(len(direct), len(keys)),
                  all_declared=fieldwork.ratio(len(closed), len(keys)), needs_review=pending,
                  additional=sorted(ids-set(specs)) if auto and not only else [],
                  note='每项业务只计一次。分别计算至少一组条件直接核验与全部已登记适用条件均直接核验。'
                       '未登记、沿用和仅说明不证明实测，缺失身份须另查。禁止拼接不同条件的路径。')
    if auto and not only:
        scenarios = d.read(d.REF/'automotive/scenarios.json')
        expected = {'contexts': [x['name'] for x in scenarios['personas']],
                    'journeys': [x['goal'] for x in scenarios['journeys']],
                    'states': [k+' · '+v for k, values in scenarios['states'].items() for v in values]}
        result['plan'] = {k: dict(checked=len(set(names) & set(seen[k])), total=len(names),
                                 unverified=[n for n in names if n not in seen[k]])
                          for k, names in expected.items()}
    if out:
        for path in paths:
            d.require(path.resolve() not in out.resolve().parents, '汇总表须置于输入包之外')
        knowledge.csv_file(out, ['业务 ID', '目标', '参考身份', '参考条件', *headers], rows)
        result['matrix'] = str(out)
    return result


def commands(sub):
    p = sub.add_parser('inventory', help='同一 App 同版本按多身份汇总，不拼接页面和证据')
    p.add_argument('paths', nargs='+', type=Path)
    p.add_argument('--only', nargs='+')
    p.add_argument('--out', type=Path, help='可选，另存按条件展开的 CSV 矩阵')
    p.set_defaults(fn=collect)
