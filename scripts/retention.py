"""Compare paired, already scored trials on the same reference and full usage ledger."""
import json
import math
from pathlib import Path

if __package__:
    from . import discovery as d, dispatch, session
else:
    import discovery as d
    import dispatch
    import session


def measure(path):
    spec = d.read(path)
    d.require(spec.get('schema') == 'paired-study/1' and
              all(isinstance(spec.get(k), str) and spec[k].strip() for k in ('sample', 'rubric')),
              '需要相同数据集与评分规则的固定标识')
    metrics = spec['metrics']
    d.require({'features', 'actions', 'flows'} <= metrics.keys(), '至少列功能、相邻动作和全链流程')
    for name, items in metrics.items():
        d.require(isinstance(items, dict) and all(isinstance(k, str) and k.strip()
                  and v in (True, False, None) and type(v) in (bool, type(None))
                  for k, v in items.items()), '分项请用 true、false 或 null 标注 ' + name)
    ledger = session.private_path(path.parent, spec['usage'])
    tally = dispatch.usage(ledger)['totals']
    d.require(dispatch.number(spec['attempts'], 'attempts') >= tally['calls'], '台账行数超过全部调用数')
    complete = 0 < tally['calls'] == spec['attempts'] and spec.get('complete') is True
    with ledger.open(encoding='utf-8-sig') as stream:
        rows = [json.loads(line) for line in stream if line.strip()]
    complete = complete and all(r.get('usage', True) is not False and r.get('included', True) is True
                                and r.get('tokens', r['input']+r['output']) == r['input']+r['output']
                                for r in rows)
    measured = all(type(r.get('seconds')) in (int, float) and math.isfinite(r['seconds'])
                   and r['seconds'] >= 0 for r in rows)
    return spec, dict(attempts=spec['attempts'], counted=tally['calls'], retries=tally['retries'],
                      known=tally['tokens'], tokens=tally['tokens'] if complete else None,
                      seconds=round(sum(r['seconds'] for r in rows), 3) if measured and complete else None)


def paired(baseline, candidate):
    a, left = measure(baseline)
    b, right = measure(candidate)
    d.require(all(a[k] == b[k] for k in ('sample', 'rubric')), '样本或评分口径不一致')
    scope = a.get('cost_scope', 'total')
    d.require(scope in ('total', 'replay') and scope == b.get('cost_scope', 'total'),
              '两组用量范围不一致，区分纯回放与全部用量')
    d.require(a['metrics'].keys() == b['metrics'].keys(), '缺少配对指标')
    critical = a.get('critical', {})
    d.require(critical == b.get('critical', {}) and critical.keys() <= a['metrics'].keys(),
              '高优先级清单不匹配')
    stats, lower, unresolved, critical_losses = {}, [], [], {}
    for metric, old in a['metrics'].items():
        new = b['metrics'][metric]
        d.require(old.keys() == new.keys(), '配对项目不同 ' + metric)
        lost = sorted(k for k in old if old[k] is True and new[k] is False)
        gained = sorted(k for k in old if old[k] is False and new[k] is True)
        missing = sum(old[k] is None or new[k] is None for k in old)
        important = critical.get(metric, [])
        d.require(isinstance(important, list) and set(important) <= old.keys(), '未知关键项目')
        high = sorted(set(important) & set(lost))
        if high:
            critical_losses[metric] = high
        if not old or missing:
            unresolved.append(metric)
        if len(lost) > len(gained):
            lower.append(metric)
        stats[metric] = dict(total=len(old), baseline=sum(v is True for v in old.values()),
                             candidate=sum(v is True for v in new.values()), missed=missing,
                             lost=lost, gained=gained)
    diff = None if None in (left['tokens'], right['tokens']) else right['tokens']-left['tokens']
    seconds = None if None in (left['seconds'], right['seconds']) else round(right['seconds']-left['seconds'], 3)
    saved = None if diff is None or not left['tokens'] else round(-100*diff/left['tokens'], 3)
    quality = not (lower or critical_losses or unresolved)
    verified = all(t.get('videos_checked', True) is True for t in (a, b))
    return dict(quality_retained=quality, cost_scope=scope, references_checked=verified, lower=lower, unresolved=unresolved, critical_losses=critical_losses,
                review_losses=[k for k, v in stats.items() if v['lost']], metrics=stats,
                baseline=left, candidate=right, delta_tokens=diff, saved_percent=saved, delta_seconds=seconds,
                passed=quality and verified and scope == 'total' and diff is not None and diff < 0,
                note='只对当前配对样本有效。逐项复查丢失项与库外声称，缺总量、未核原片或有未判题不能通过')


def commands(sub):
    p = sub.add_parser('paired', help='对比同样本已评分结果，检查覆盖、动作、全链与含返工总用量')
    p.add_argument('baseline', type=Path)
    p.add_argument('candidate', type=Path)
    p.set_defaults(fn=paired, compact=True)
