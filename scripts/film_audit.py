"""Score two sealed workflows against independently labelled video, without reading live actions as truth."""
import hashlib
import json
import math
import re
import unicodedata
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

if __package__:
    from . import discovery as d, dispatch, events, journal, offline, preflight, session
else:
    import discovery as d
    import dispatch
    import events
    import journal
    import offline
    import preflight
    import session


def name(text):
    value = unicodedata.normalize('NFKC', text).casefold()
    value = re.sub(r'[\W_]+', '', value)
    value = re.sub(r'^(?:点击|点按|点选|轻触|轻点|选择|切换至|切换到|切到|展开|打开|进入|点|按|'
                   r'顶部|底部|右上角|左上角|右下角|左下角|导航栏|导航|页签|标签栏|标签|tab)+', '', value)
    return re.sub(r'(?:按钮|图标|标签页|页签|标签|入口|选项|tab|卡片)+$', '', value)


def strict(row, step):
    """Type and exact control/alias, or finger direction. No fuzzy post-hoc matching."""
    if step['kind'] != row['kind']:
        return False
    if step['kind'] == 'open':
        target = name(row['action'])
        return bool(target and target in {name(x) for x in [step['target'], *step['aliases']]})
    if step['kind'] == 'scroll':
        words = {'up': '上', 'down': '下', 'left': '左', 'right': '右'}
        direction = words[step['direction']]
        text = name(row['action'])
        return (text == step['direction'] or
                re.fullmatch(r'(?:手指)?(?:向|往)?' + direction + r'(?:滑动?|滚动?)', text) is not None)
    return step['kind'] in ('wait', 'back')


def timepoint(x):
    return type(x) in (float, int) and math.isfinite(x) and x >= 0


def validate(key):
    seen, films = set(), set()
    catalog = key['catalog']
    d.require(key['schema'] == 'video-review/1' and key['clips'] and
              isinstance(catalog, list) and catalog and len(set(catalog)) == len(catalog) and
              all(isinstance(x, str) and x.strip() for x in catalog), '视频判据或业务编号无效')
    for clip in key['clips']:
        tag, sha = session.label(clip['id']), clip['sha256']
        d.require(tag not in seen and sha not in films and re.fullmatch('[a-f0-9]{64}', sha),
                  '每段原始视频需有独立编号和内容摘要')
        seen.add(tag)
        films.add(sha)
        frames, steps = clip['frames'], clip['steps']
        d.require(frames and steps and all(type(s['partial']) is bool for s in steps) and
                  len(steps) == len(frames)-1+int(steps[-1]['partial']) and
                  not any(s['partial'] for s in steps[:-1]), '仅允许段末缺后态')
        for i, frame in enumerate(frames):
            goals = frame['d']
            d.require(timepoint(frame['time']) and isinstance(goals, list) and
                      len(set(goals)) == len(goals) and
                      all(type(v) is int and 1 <= v <= len(catalog) for v in goals),
                      '视频位置或可见功能编号无效')
            if i < len(steps):
                s = steps[i]
                kind = s['kind']
                d.require(timepoint(s['touch']) and frame['time'] < s['touch'] and
                          (s['partial'] or s['touch'] < frames[i+1]['time']) and
                          kind in ('open', 'back', 'scroll', 'wait', 'unknown') and
                          type(s.get('weak', False)) is bool, '视频操作不在对应前后画面之间')
                if kind == 'open':
                    d.require(isinstance(s['target'], str) and name(s['target']) and
                              isinstance(s['aliases'], list) and
                              all(isinstance(v, str) and name(v) for v in s['aliases']),
                              '点击判据必须提供具体控件和核准别名')
                if kind == 'scroll':
                    d.require(s['direction'] in ('up', 'down', 'left', 'right'), '缺少手指方向')


def compare(book, key):
    validate(key)
    visits = book['visits']
    rows = book['final']
    catalog = key['catalog']
    d.require(book['catalog'] == catalog and not book['hold'] and
              len(rows) == len(visits) == sum(len(c['frames']) for c in key['clips']),
              '两侧目录、留置帧或访问数量不符，先人工核对，不自动对齐')
    results, detail, paths = defaultdict(dict), [], []
    truth, prediction = defaultdict(set), defaultdict(set)
    n = 0
    partial_visits = []
    for clip in key['clips']:
        tag = clip['id']
        correct, exact, moves = [], [], []
        for i, f in enumerate(clip['frames']):
            e, row = visits[n], rows[n]
            prev = visits[n-1]['id'] if i else None
            n += 1
            d.require(row['n'] == e['n'] == n and e['before'] == prev, '录像与回放断点或图号不符')
            for k in f['d']:
                truth[catalog[k-1]].add(n)
            d.require(all(type(k) is int and 1 <= k <= len(catalog) for k in row['d']),
                      '候选的业务目录号越界')
            for k in row['d']:
                prediction[catalog[k-1]].add(n)
            if not i:
                d.require(row['kind'] == 'cut', '段首不可恢复前一段的动作')
                continue
            s = clip['steps'][i-1]
            k = f'{tag}-{i}'
            ok = None if s['kind'] == 'unknown' else row['kind'] == s['kind']
            right = None if ok is None else strict(row, s)
            correct.append(ok)
            exact.append(right)
            results['actions'][k] = ok
            results['strict'][k] = right
            if s['kind'] != 'wait':
                results['nonwait'][k] = ok
                moves.append(ok)
            results['all_actions'][k] = ok is True and not s.get('weak')
            detail.append(dict(id=k, visit=e['id'], time=s['touch'], n=n, kind=s['kind'],
                               predicted=row['kind'], action=row['action'], correct=ok, strict=right))
        partial = clip['steps'][-1]['partial']
        if partial:
            partial_visits.append(visits[n-1]['id'])
            results['all_actions'][f"{tag}-{len(clip['steps'])}"] = False
        else:
            results['flows'][tag] = None if None in correct else all(correct)
            results['exact_flows'][tag] = None if None in exact else all(exact)
            if moves:
                results['nonwait_flows'][tag] = None if None in moves else all(moves)
        results['all_flows'][tag] = (not partial and all(correct) and
                                      not any(s.get('weak') for s in clip['steps']))
        paths.append(dict(id=tag, partial=partial, pairs=len(correct),
                          right=correct.count(True), strict=exact.count(True)))
    if 'interrupted' in book:
        d.require(partial_visits == [x['before'] for x in book['interrupted'] if x['sent']],
                  '已发出但中断的窗口与录像不符，先核对源记录')
    for k, frames in truth.items():
        results['features'][k] = k in prediction
        results['aligned'][k] = bool(prediction.get(k, set()) & frames)
    for label in ('features', 'aligned', 'actions', 'flows', 'strict', 'exact_flows'):
        results.setdefault(label, {})
    return dict(metrics=dict(results), extra=sorted(prediction.keys()-truth.keys()),
                support={k: sorted(v) for k, v in prediction.items()},
                reference={k: sorted(v) for k, v in truth.items()}, steps=detail, paths=paths)


def video_key(videos, output, catalog=None):
    """No trial or capture log allowed here. Clip stems encode only the fixed order."""
    d.require(not output.exists(), '判据文件已存在，请另建修订')
    items = d.read(catalog) if catalog else list(d.catalog())
    ids = [x['id'] for x in items]
    d.require(ids and len(ids) == len(set(ids)) and
              all(isinstance(i, str) and i.strip() for i in ids), '需要唯一业务目录')
    clips = []
    for file in sorted(videos.glob('*.mp4')):
        tag = session.label(file.stem)
        raw = session.private_path(videos, file.name)
        d.require(raw.is_file() and raw.stat().st_size, '录像文件为空')
        clips.append(dict(id=tag, sha256=session.file_sha(raw), frames=[], steps=[]))
    d.require(clips and len({c['sha256'] for c in clips}) == len(clips), '录像为空或重复')
    output.parent.mkdir(parents=True, exist_ok=True)
    session.put(output, dict(schema='video-review/1', catalog=ids, clips=clips))
    return dict(clips=len(clips), goals=len(ids), next='核对编号顺序。仅看原始录像独立填写并封存，不读取预测和回执')


def check_videos(key, videos):
    validate(key)
    d.require({f.stem for f in videos.glob('*.mp4')} == {c['id'] for c in key['clips']},
              '录像清单不一致，核对缺失或多余片段')
    for c in key['clips']:
        file = session.private_path(videos, c['id']+'.mp4')
        d.require(session.file_sha(file) == c['sha256'], '原录像摘要不符 ' + c['id'])


def match_contact(step, event, screen):
    """The video's coordinate origin must coincide with the full-size frame. No rescaling."""
    xy = step['xy']
    d.require(isinstance(screen, list) and len(screen) == 2 and
              all(type(v) is int and v > 0 for v in screen) and
              isinstance(xy, list) and all(type(v) is int and 0 <= v < screen[i % 2]
                                           for i, v in enumerate(xy)), '原屏尺寸或录像触点无效')
    if event.get('screen'):
        d.require(event['screen'] == screen, '录像与前图分辨率不符，禁止换算点位')
    kind = step['kind']
    result = None
    if kind == 'wait':
        d.require(not xy, '等待窗口不能有触点')
        result = event['kind'] in events.PASSIVE
    elif kind == 'scroll':
        d.require(len(xy) == 4, '录像滑动须有起止坐标')
        dx, dy = xy[2]-xy[0], xy[3]-xy[1]
        direction = ('right' if dx > 0 else 'left') if abs(dx) > abs(dy) else ('down' if dy > 0 else 'up')
        d.require(abs(dx) != abs(dy) and direction == step['direction'], '录像方向与触点不符')
        result = event['kind'] in ('scroll', 'swipe') and event['direction'] == direction
    elif xy:
        d.require(len(xy) == 2, '录像点按须有两个坐标')
        if event['kind'] in events.PASSIVE or event['kind'] in ('scroll', 'swipe'):
            result = False
        elif event.get('touch') is not None:
            result = event['touch'] == xy
    if step.get('weak') or event.get('touch_rejected'):
        return None
    return result


def contacts(root, reference, videos):
    """Check physical input separately from screen labels and outcomes. Never read model answers."""
    key = d.read(reference)
    check_videos(key, videos)
    run = journal.source(root)
    shots = run['evidence']
    sent = [e for e in run['events'] if 'sent' in e]
    d.require(len(shots) == sum(len(c['frames']) for c in key['clips']) and
              len(sent) == sum(len(c['steps']) for c in key['clips']), '录像与现场的前后帧或操作数不符')
    n = 0
    results = {}
    for clip in key['clips']:
        for i, _ in enumerate(clip['frames']):
            shot = shots[n]
            d.require(shot['previous'] == (shots[n-1]['id'] if i else '-') and
                      events.resolution(root, shot, session) == clip['screen'], '断点、尺寸或原图不匹配')
            n += 1
            if i < len(clip['steps']):
                event = sent[len(results)]
                step = clip['steps'][i]
                d.require(shot['id'] == event['before'] and
                          step['partial'] == (event['phase'] == 'interrupted'), '输入窗口与记录顺序不符')
                results[event['id']] = match_contact(step, event, clip['screen'])
    return dict(total=len(results), matched=list(results.values()).count(True),
                mismatches=[i for i, ok in results.items() if ok is False],
                unresolved=[i for i, ok in results.items() if ok is None],
                note='点按比坐标，滑动比手指方向，等待核空窗。与控件名、反馈和业务完成分开判断')


def audit_usage(root, book, overhead, expected_overhead):
    """Keep probe and repair costs separate from replay without silently dropping them."""
    counts = offline.sealed_usage(root, book)
    usage = (root/'usage.jsonl').read_bytes()
    if expected_overhead is None:
        d.require(overhead is None, '请明确预检和额外请求的总次数')
        return usage, counts, 'replay'
    d.require(type(expected_overhead) is int and expected_overhead >= 0, '额外请求次数须为非负整数')
    known = 0
    if overhead is not None:
        known = dispatch.usage(overhead)['totals']['calls']
        lines = overhead.read_text(encoding='utf-8-sig').splitlines()
        usage = ''.join(line+'\n' for line in lines if line.strip()).encode()+usage
    d.require(known <= expected_overhead, '额外请求数小于实际台账行数')
    counts['attempts'] += expected_overhead
    counts['counted'] += known
    counts['complete'] = counts['complete'] and known == expected_overhead
    return usage, counts, 'total'


def score(root, reference, output, videos=None, overhead=None, expected_overhead=None, reference_sha=None):
    # Read the reference only after a completed, independently sealed prediction is available.
    offline.inspect(root)
    book = d.read(root/'candidates.json')
    lock = book.pop('digest')
    d.require(lock == preflight.signature(book), '预测文件变化')
    raw = reference.read_bytes()
    if reference_sha is not None:
        d.require(hashlib.sha256(raw).hexdigest() == reference_sha, '判据文件已改变')
    key = json.loads(raw)
    if videos is not None:
        check_videos(key, videos)
    out = compare(book, key)
    summary = {k: dict(total=len(values), correct=list(values.values()).count(True),
                       known=len(values)-list(values.values()).count(None),
                       unknown=list(values.values()).count(None)) for k, values in out['metrics'].items()}
    data = d.read(root/'input.json')
    sample = preflight.signature([data[x] for x in ('input_hash', 'catalog', 'plan', 'groups', 'seed')])
    d.require(not output.exists(), '结果目录已存在，请另建修订')
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)/'score'
        stage.mkdir(mode=0o700)
        usage, counts, scope = audit_usage(root, book, overhead, expected_overhead)
        session.atomic(stage/'usage.jsonl', usage)
        dispatch.usage(stage/'usage.jsonl')  # Also rejects duplicates across the two ledgers.
        spec = dict(schema='paired-study/1', sample=sample, rubric=preflight.signature(key),
                    metrics=out['metrics'], prediction=lock, **counts, cost_scope=scope,
                    videos_checked=videos is not None, usage='usage.jsonl')
        session.put(stage/'detail.json', out)
        session.put(stage/'paired.json', spec)
        stage.rename(output)
    return dict(summary=summary, extra=len(out['extra']), output=str(output), cost_scope=scope,
                videos_checked=videos is not None, usage=counts,
                note='衡量输入还原和可见功能。中断仅评连续前缀，保守项计错。不能据此证明业务完成')


def commands(sub):
    p = sub.add_parser('video-key', help='仅从原录像和目录建空白判据。片名用零填充的顺序编号')
    p.add_argument('videos', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--catalog', type=Path)
    p.set_defaults(fn=video_key, compact=True)
    p = sub.add_parser('audit-contacts', help='按独立录像校验现场点位、滑动方向和等待。缺证单列')
    for name in ('root', 'reference', 'videos'):
        p.add_argument(name, type=Path)
    p.set_defaults(fn=contacts, compact=True)
    p = sub.add_parser('audit-video', help='用独立录像判据给已完成回放评分，保留中断和逐项证据')
    for name in ('root', 'reference', 'output'):
        p.add_argument(name, type=Path)
    p.add_argument('--videos', type=Path, help='按编号核对全部 .mp4 文件摘要')
    p.add_argument('--reference-sha', help='开盲前锁定的判据文件 SHA-256')
    p.add_argument('--overhead', type=Path, help='本组回放外的预检、返工等 usage 格式台账')
    p.add_argument('--expected-overhead', type=int, help='本组额外请求数，含缺量次数。省略则仅比较回放')
    p.set_defaults(fn=score, compact=True)
