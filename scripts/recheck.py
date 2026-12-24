"""Build compact, independent checks and apply only frame-specific corrections."""
from collections import defaultdict
from copy import deepcopy
import re

if __package__:
    from . import replay as v
else:
    import replay as v


def focus(events, first, chosen):
    """Keep the fixed sample. Look again at weak guesses, shifted content and returns."""
    selected = {n for pair in chosen for n in pair.values() if n is not None}
    for e, r in zip(events, first):
        if not e['before'] or e.get('same'):
            continue
        delta = e.get('change', {})
        if (r['unclear'] or r['kind'] in ('cut', 'unknown') or
                ('content_dy' in delta and r['kind'] != 'scroll') or
                ('last_seen' in e and r['kind'] != 'back') or
                (delta.get('changed_per_mille', 1000) <= 18 and r['kind'] != 'wait')):
            selected.add(r['n'])
    return sorted(selected)


def steps_job(events, rows, targets, original=False):
    """Only the two endpoints have to be described. Never attach an inferred action to a fact."""
    def pair(n):
        before = events[n-1]['before']
        return ([n-1] if before else []) + [n]

    required = sorted({i for n in targets for i in pair(n)})
    context = '\n'.join(f"{i}|{v.fact(rows[i-1])}" for i in required) if not original else ''
    tests = '\n'.join('→'.join(map(str, pair(n)))+' '+v.movement(events[n-1]) for n in targets)
    return dict(prompt=v.SAFE + '\n' + v.MOTION +
                '\n按下列独立题号 n 即箭头尾端图号各给一条。只有一张图且标断的用 cut。'
                '两端业务画面相同应保留歧义。先看主体、选中状态和弹层，区分切换标签、'
                '滚动、返回和内容加载。动作名优先对应前图的具体入口。' +
                ('下列各图只按配对关系判断。' if original else '只有摘要，不得臆测图中其他文字。') +
                '\n' + context + '\n题目\n' + tests,
                images=required if original else [], schema=v.obj(rows=v.array(v.obj(n=v.INT, **v.EDGE))))


def checked_steps(result, ns):
    rows = v.validated(result['rows'], ns)
    return [dict(n=n, **v.action(rows[n])) for n in ns]


def unresolved(events, rows, checks, limit):
    def priority(step):
        n = step['n']
        first, e = rows[n-1], events[n-1]
        return (first['kind'] in ('cut', 'unknown'), 'last_seen' in e, first['unclear'],
                'wait' in (step['kind'], first['kind']), not step['unclear'], -n)
    conflicts = [r for r in checks if events[r['n']-1]['before'] and not events[r['n']-1].get('same')
                 and (rows[r['n']-1]['kind'] != r['kind'] or r['kind'] in ('cut', 'unknown'))]
    return sorted(r['n'] for r in sorted(conflicts, key=priority, reverse=True)[:limit])


def revise_steps(events, first, checks, reread):
    """A text summary cannot overrule a clear original. No gap ever becomes an edge."""
    updated = deepcopy(first)
    latest = {item['n']: item for item in reread}
    for row in checks:
        n = row['n']
        old, e = updated[n-1], events[n-1]
        if not e['before'] or e.get('same'):
            continue
        candidate = latest.get(n, row)
        if candidate['kind'] in ('cut', 'unknown'):
            continue
        if (old['kind'] in ('cut', 'unknown') or
                (not candidate['unclear'] and (n in latest or old['unclear']))):
            old.update(v.action(candidate))
    return updated


def checked_reverse(reply, targets, count):
    result = defaultdict(list)
    allowed = set(targets)
    for r in reply['items']:
        key = r['id']
        v.require(type(key) is int and 1 <= key <= count and r['frames']
                  and all(type(n) is int and n in allowed for n in r['frames']), '反查编号越界')
        result[key] = list(dict.fromkeys(result[key] + r['frames']))[:3]
    return {str(i): ns for i, ns in result.items()}


def disputes(catalog, rows, reverse, limit=2):
    """Prioritize distinct originals, not a majority of repeated occurrences."""
    direct = v.direct(rows)
    by_n = {r['n']: r for r in rows}
    work = []
    for i, entry in enumerate(catalog, 1):
        found, independent = direct[i], reverse.get(str(i), [])
        if set(found) & set(independent):
            continue
        terms = [t for t in re.split(r'[、，,/|；\s]+', entry['name']+' '+(entry.get('alias') or ''))
                 if len(t) >= 2]

        def score(n):
            r = by_n[n]
            return (any(t in r['page'] for t in terms), any(t in r['facts'] for t in terms),
                    i in r['r'], not r['unclear'], -len(r['d']), -n)
        if found or independent:
            # If both sides propose a different image, inspect one from each first.
            ranked = sorted(found, key=score, reverse=True)
            choices = ranked[:1] + independent + ranked[1:]
        else:
            # Look for overlooked panels and tasks where the requested outcome is information.
            clues = [n for n, r in by_n.items() if any(t in r['page'] for t in terms) or
                     i in r['r'] or (i in r['e'] and any(t in r['facts'] for t in terms))]
            choices = sorted(clues, key=score, reverse=True)[:1]
        work.extend(dict(n=n, id=i) for n in list(dict.fromkeys(choices))[:limit])
    return sorted(work, key=lambda r: (r['n'], r['id']))


def check_job(catalog, work):
    tests = '\n'.join(f"{q['n']} {q['id']} {catalog[q['id']-1]['name']}·{catalog[q['id']-1]['goal']}"
                      for q in work)
    return dict(prompt=v.SAFE + '\n' + v.LEVELS +
                '\n每个指定的图号 n 和目录 id 都要独立给一个 verdict。无关、对象不符或无依据用 x。'
                '同一图号或业务可以多次出现，不要串用。cue 写支持判断的具体可见事实，限16字。'
                '\n图号 目录号 业务和核查目标\n' + tests,
                images=sorted({q['n'] for q in work}),
                schema=v.obj(items=v.array(v.obj(n=v.INT, id=v.INT, cue=v.TXT,
                                                  verdict=dict(type='string', enum=list('derx'))))))


def checked_verdicts(reply, work):
    rows = reply['items']

    def keys(group):
        return sorted((r['n'], r['id']) for r in group)
    v.require(keys(rows) == keys(work) and
              all(type(r['n']) is int and type(r['id']) is int and r['verdict'] in list('derx') and
                  isinstance(r['cue'], str) and r['cue'].strip() for r in rows), '争议证据缺失或对象错位')
    return rows


def patch(rows, refs, decisions):
    """One verdict addresses one (image, goal). It cannot invalidate other evidence."""
    final = deepcopy(rows)
    affected = defaultdict(list)
    for r, ref in zip(final, refs):
        affected[ref].append(r)
    seen = set()
    for item in decisions:
        pair = item['n'], item['id']
        v.require(pair not in seen and pair[0] in affected and item['verdict'] in list('derx'),
                  '争议重复或缺少证据')
        seen.add(pair)
        for row in affected[pair[0]]:
            for k in 'der':
                row[k] = sorted((set(row[k])-{pair[1]}) | ({pair[1]} if k == item['verdict'] else set()))
    return final


def goal_questions(catalog, rows, refs, decisions, cap):
    """Prioritize missing goals only. No access to a reference, a journal or another trial."""
    direct = v.direct(rows)
    choices = defaultdict(set)
    cues = {}
    for r, visit in zip(rows, refs):
        if visit == r['n']:
            for k in r['e']+r['r']:
                choices[k].add(visit)
    for q in decisions:
        choices[q['id']].add(q['n'])
        cues[q['id'], q['n']] = q
    candidates = []
    for k, locations in choices.items():
        if k in direct:
            continue
        entry = catalog[k-1]
        goal = entry['goal']
        # An entry may itself be the research question. It never proves a later operation.
        entry_goal = (entry.get('criterion') == 'entry' or
                      bool(re.fullmatch(r'(识别|找到|查看|查找|定位|确认)[^和与及、，。]*入口', goal)))
        labels = [entry['name'], entry.get('alias', '')]
        pairs = {goal[i:i+2] for i in range(len(goal)-1)}

        def rank(n):
            verdict = cues.get((k, n), {})
            row = rows[n-1]
            text = v.fact(row) + ' ' + verdict.get('cue', '')
            hits = sum(pair in text for pair in pairs)
            named = any(a and a in text for a in labels)
            return (entry_goal and (k in row['e'] or named), verdict.get('verdict') == 'x',
                    hits, named, bool(verdict), -n)

        n = max(locations, key=rank)
        candidates.append((rank(n), n, k))
    selected, tasks = set(), []
    for _, n, k in sorted(candidates, reverse=True):
        if n in selected or len(selected) < cap:
            selected.add(n)
            tasks.append(dict(n=n, id=k))
    return tasks


def goal_job(catalog, tasks):
    job = check_job(catalog, tasks)
    job['prompt'] = (v.SAFE +
        '\n请依据原图逐条核对目标。判定标准是本项核查目标所需的可见证据。'
        'd 表示原图已经能回答具体问题。若任务仅要求识别某一入口，看到该入口本身就满足该目标，'
        '无需进入下一页，不能进一步声称业务办理成功。若问类型、条件、字段或状态，'
        '须有准确内容，不能仅凭入口、默认图标或宣传推断。'
        '仅见通往目标的入口为 e，仅有相关说明且不回答目标为 r，缺依据或对象不符为 x。'
        '列出图中确切证据或缺什么。每对 n 和 id 各一条，cue 不超过24字。\n图号 目录号 业务和核查目标\n'
        + '\n'.join(f"{q['n']} {q['id']} {catalog[q['id']-1]['name']}·{catalog[q['id']-1]['goal']}"
                    for q in tasks))
    return job
