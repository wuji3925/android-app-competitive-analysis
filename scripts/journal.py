"""Pair each visit with its own closed driver receipt. The model never receives this ledger."""
from pathlib import Path
from tempfile import TemporaryDirectory

if __package__:
    from . import discovery as d, events, evidence, session, visual
else:
    import discovery as d
    import events
    import evidence
    import session
    import visual

KEYS = ('app_key', 'platform', 'package', 'version', 'role', 'condition', 'run_id')


def generic(action):
    return action in events.GENERIC


def source(root):
    data = session.current(root)
    d.require(data['contract']['version'] == 3 and data.get('event_policy') == 'required' and
              data['preflight']['mode'] == 'live' and data['evidence'],
              '仅接收有锚点的实时采集批次，不用导入记录补造回执')
    events.validate(data, closed=True)
    d.require(len(session.index(data['evidence'])) == len(data['evidence']), '原始访问编号重复')
    return data


def scope(data):
    return dict({k: data[k] for k in KEYS}, synthetic=bool(data['preflight'].get('synthetic')))


def prepare(root, output, model, recipe, catalog, policy, approved=False, status_band=None):
    """Produce one local, neutral input for both arms. Export no UI labels, outcomes or event IDs."""
    d.require(approved, '请先审过每张原图的遮挡与使用范围，确认可用于本次回放才加 --approved')
    d.require(not output.exists(), '准备目录已存在，禁止覆写原始材料')
    run = source(root)
    src = dict(schema='evidence-input/1', scope=dict(scope(run), model=model, recipe=recipe,
               catalog=catalog, policy=policy), frames=[])
    # Only an explicit, reviewed band for this whole export can opt into status-only reuse.
    if status_band:
        src['band'] = visual.configure(status_band)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        folder = Path(tmp)/'input'
        folder.mkdir(mode=0o700)
        blocks = []
        for i, s in enumerate(run['evidence'], 1):
            uid = f'F{i:04d}'
            path = session.private_path(root, s['file'])
            dest = folder/(uid+'.png')
            session.atomic(dest, path.read_bytes())
            d.require(session.file_sha(dest) == s['sha256'], '原图发生变化，停止准备')
            cut = s['previous'] == '-'
            if cut:
                blocks.append([])
            blocks[-1].append(i)
            src['frames'].append(dict(id=uid, file=dest.name, sha256=s['sha256'], context='single',
                                      break_before=cut, allowed=True, overlay='none',
                                      bar_checked=bool(status_band)))
        evidence.scope_key(src)
        session.put(folder/'frames.json', src)
        session.put(folder/'groups.json', blocks)
        d.require(source(root)['timeline_hash'] == run['timeline_hash'] and not output.exists(),
                  '导出过程中记录改变，另建目录重试')
        folder.rename(output)
    return dict(frames=len(src['frames']), groups=len(blocks), output=str(output),
                note='仅向已核准的模型发送任务规定的原图和提示，不发送清单、路径或日志')


def pair(root, spec, plan, verify_files=True):
    run = source(root)
    d.require(all(spec['scope'][k] == v for k, v in scope(run).items()),
              '应用、批次、版本、角色、条件或样例标记不匹配')
    shots = run['evidence']
    visits = [v for p in plan['packets'] for v in p['events']]
    d.require(len(shots) == len(visits) == len(spec['frames']) and not plan['hold'] and
              not plan['cards'], '记录回放必须有全序列可用原图，不得补齐、漏图或混用事实卡')
    by_id = {}
    for i, (s, f, event) in enumerate(zip(shots, spec['frames'], visits), 1):
        uid = f'F{i:04d}'
        cut = s['previous'] == '-'
        d.require(f['id'] == event['id'] == uid and Path(f['file']).name == uid+'.png' and
                  f['sha256'] == s['sha256'] and f['break_before'] is cut and
                  event['before'] == (None if cut else by_id.get(s['previous'])),
                  '回执图号、顺序、断点或原图摘要不匹配 ' + uid)
        if verify_files:
            d.require(session.file_sha(session.private_path(root, s['file'])) == s['sha256'],
                      '采集原图已变 ' + uid)
        by_id[s['id']] = uid
    receipts, interrupted = {}, []
    for e in run['events']:
        before = by_id[e['before']]
        if e['phase'] == 'interrupted':
            interrupted.append(dict(event=e['id'], before=before, sent='sent' in e))
            continue
        kind = e['kind']
        category = ('open' if kind in events.TARGETS else 'scroll' if kind in ('scroll', 'swipe')
                    else 'wait' if kind in events.PASSIVE else 'back')
        receipts[by_id[e['after']]] = dict(event=e['id'], before=before, phase=e['phase'],
                                             kind=category, action=e['action'], input_kind=kind,
                                             connected=events.connects(e), via=e['via'])
    d.require(set(receipts) == {v['id'] for v in visits if v['before']}, '缺少有效动作绑定')
    return dict(path=str(root.resolve()), scope=run['contract']['scope_hash'],
                timeline=run['timeline_hash'], receipts=receipts, interrupted=interrupted)


def check(data, spec, verify_files=False):
    if 'journal' in data:
        old = data['journal']
        d.require(old == pair(Path(old['path']), spec, data['plan'], verify_files),
                  '采集记录或断点已变，请保留当前回放并新建修订')
