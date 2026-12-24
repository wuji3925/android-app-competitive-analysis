"""Resumable host adapter for offline candidate generation. No provider SDK or API calls."""
import json
import math
import re
import unicodedata
from pathlib import Path

if __package__:
    from . import discovery as d, dispatch, evidence, preflight, recheck, replay, session
else:
    import discovery as d
    import dispatch
    import evidence
    import preflight
    import recheck
    import replay
    import session


def start(root, manifest, catalog=None, groups=None, seed=0, blind=False, cues=False, cards=None,
          limit=24, max_bytes=23500000, visits=48, static_guess=False, bind_ids=False):
    source = d.read(manifest)
    taxonomy = d.read(catalog) if catalog else list(d.catalog())
    d.require(taxonomy and all(r['name'] and r['goal'] and isinstance(r.get('alias', ''), str)
                              for r in taxonomy) and len({r['id'] for r in taxonomy}) == len(taxonomy),
              '目录必须逐项提供唯一 id、name、goal，alias 可为短文本')
    plan = evidence.packets(manifest, cards, limit, max_bytes, visits, blind, cues)
    d.require(source == d.read(manifest), '输入清单在分包期间改变')
    lookup = session.index(source['frames'])
    ids = replay.numbered(plan)
    sources = [lookup[uid] for uid in ids]
    if blind:
        d.require(all(re.fullmatch(r'F[0-9]+\.png', Path(s['file']).name) for s in sources),
                  '盲测只用中性文件名 F数字.png，不发送原文件名或路径')
    blocks = d.read(groups) if groups else [
        [ids[e['id']] for e in batch['events']] for batch in plan['packets']]
    d.require(all(isinstance(b, list) and b for b in blocks) and
              [n for b in blocks for n in b] == list(range(1, len(ids)+1)), '抽检分组须覆盖全部有效帧')
    data = dict(schema='replay/1', plan=plan, catalog=taxonomy, groups=blocks, seed=seed,
                blind=blind, static_guess=static_guess, max_bytes=max_bytes, limit=limit,
                manifest=str(manifest.resolve()), input_hash=preflight.signature(source),
                sources=sources)
    if bind_ids:
        data['bind_ids'] = True
    root.mkdir(mode=0o700, parents=True, exist_ok=False)
    session.put(root/'input.json', dict(data, digest=preflight.signature(data)))
    return dict(frames=plan['frames'], images=plan['images'], hold=plan['hold'], reuse=plan['reuse'],
                next='运行 replay next 获取单个任务。不把输入清单、日志或本地路径发给模型')


def partition(items, count, files, sizes, cap, byte_limit):
    group, pictures, size = [], set(), 0
    for item in items:
        extra = set(files(item))-pictures
        cost = sum(sizes[n] for n in extra)
        if group and (len(group) >= count or len(pictures)+len(extra) > cap or size+cost > byte_limit):
            yield group
            group, pictures, size = [], set(), 0
            extra = set(files(item))
            cost = sum(sizes[n] for n in extra)
        d.require(len(extra) <= cap and cost <= byte_limit, '单个复核任务超出上限，保留断点转人工')
        group.append(item)
        pictures.update(extra)
        size += cost
    if group:
        yield group


def checked_endpoints(reply, targets, events, retry, audit):
    """A second reply may include *only* extra rows for the provided left endpoints."""
    try:
        return recheck.checked_steps(reply, targets)
    except ValueError:
        if not retry:
            raise
    rows = reply['rows']
    keys = [row['n'] for row in rows]
    required = set(targets)
    extra = set(keys) - required
    left = {n-1 for n in targets if events[n-1].get('before')}
    d.require(all(type(k) is int for k in keys) and len(keys) == len(set(keys)) and
              required <= set(keys) and extra and extra <= left, '缺答、重复或出现题外编号')
    result = recheck.checked_steps(dict(rows=[r for r in rows if r['n'] in required]), targets)
    audit['excluded_context'] = sorted(extra)
    return result


def endpoint_job(data, events, first, ns, original=False):
    job = recheck.steps_job(events, first, ns, original)
    if data.get('bind_ids'):
        rows = job['schema']['properties']['rows']
        # Replace only this job's field. The schema primitives are shared across requests.
        rows['items']['properties']['n'] = dict(type='integer', enum=list(ns))
        rows.update(minItems=len(ns), maxItems=len(ns))
    return job


def jobs(data):
    """Reconstruct the next task from immutable replies, independent of conversational memory."""
    plan, catalog = data['plan'], data['catalog']
    numbers = replay.numbered(plan)
    events, prior, spans, refs, sizes = [], {}, [], [], {}
    context = None
    card_roots = {}
    for batch in plan['packets']:
        if batch['context'] != context:
            spans.append([])
            context = batch['context']
        for e in batch['events']:
            n = numbers[e['id']]
            events.append(e)
            # A card is only text. Give it an independent evidence check before inferring a grade.
            if e['route'] == 'card':
                refs.append(card_roots.setdefault((context, e['ref']), n))
            else:
                refs.append(numbers[e['ref']])
            spans[-1].append(n)
            sizes[n] = data['sources'][n-1]['bytes']
        job = replay.scan_job(plan, batch, catalog, prior)

        def scan(reply, retry=False, audit=None):
            return list(replay.unpack(plan, batch, job, reply, catalog, prior,
                                      'wait' if data['static_guess'] else 'unknown').values())

        if job['images'] or job['visits']:
            answer = yield 'scan', job, scan, len(job['images'])+len(job['visits'])
        else:
            answer = scan(dict(rows=[], visits=[]))
        prior.update({r['n']: r for r in answer})

    first = list(prior.values())
    stationary = {n for n, e in enumerate(events, 1) if e.get('same')}
    control = replay.sample(first, data['groups'], data['seed'], stationary)
    focus = set(recheck.focus(events, first, control))
    checks, rereads, decisions = [], [], []
    for span in spans:
        targets = [n for n in span if n in focus]
        for i in range(0, len(targets), 64):
            ns = targets[i:i+64]
            reply = yield ('branch', endpoint_job(data, events, first, ns),
                           lambda r, a, log: checked_endpoints(r, ns, events, a, log), len(ns))
            checks.extend(reply)
    disputed = set(recheck.unresolved(events, first, checks, math.ceil(len(first)/45)))
    for span in spans:
        items = [n for n in span if n in disputed]
        for ns in partition(items, 12, lambda n: [n-1, n], sizes, min(22, data['limit']), data['max_bytes']):
            reply = yield ('motion', endpoint_job(data, events, first, ns, True),
                           lambda r, a, log: checked_endpoints(r, ns, events, a, log), len(ns))
            rereads.extend(reply)
    revised = recheck.revise_steps(events, first, checks, rereads)
    tasks = []
    for span in spans:
        unique = [revised[n-1] for n in span if refs[n-1] == n]
        reverse = {}
        for i in range(0, len(unique), 512):
            part = unique[i:i+512]
            ns = [r['n'] for r in part]
            reply = yield ('reverse', replay.reverse_job(catalog, part),
                           lambda r, a, log: recheck.checked_reverse(r, ns, len(catalog)),
                           math.ceil(len(catalog)/8))
            for k, values in reply.items():
                reverse.setdefault(k, []).extend(values)
        tasks.append(recheck.disputes(catalog, unique, reverse))
    for work in tasks:
        for chunk in partition(work, 30, lambda r: [r['n']], sizes, min(18, data['limit']), data['max_bytes']):
            reply = yield ('check', recheck.check_job(catalog, chunk),
                           lambda r, a, log: recheck.checked_verdicts(r, chunk), len(chunk))
            decisions.extend(reply)
    final = recheck.patch(revised, refs, decisions)
    visits = [dict(e, n=i, verified=False, basis='break' if not e['before'] else
                   'stationary' if e.get('same') else 'inferred') for i, e in enumerate(events, 1)]
    return dict(schema='candidate-review/1', first=first, revised=revised, final=final, visits=visits,
                hold=plan['hold'], sample=control, disputes=tasks, verdicts=decisions,
                catalog=[x['id'] for x in catalog], scope=plan['scope'])


def ledger(root, history):
    rows = [r['usage'] for r in history if r.get('usage')]
    path = root/'usage.jsonl'
    session.atomic(path, ''.join(json.dumps(r, ensure_ascii=False)+'\n' for r in rows).encode())
    totals = dispatch.usage(path)['totals']
    return dict(calls=len(history), failed=sum(not r['ok'] for r in history), known=totals['tokens'],
                missing=len(history)-len(rows), total=totals['tokens'] if len(rows) == len(history) else None)


def metering(doc, uid, stage, retry):
    if doc is None:
        return None
    row = {k: doc[k] for k in ('input', 'output', 'cached', 'reasoning', 'image', 'tier', 'model') if k in doc}
    for k in ('input', 'output'):
        dispatch.number(row[k], k)
    for k, total in [('cached', 'input'), ('image', 'input'), ('reasoning', 'output')]:
        if k in row:
            d.require(dispatch.number(row[k], k) <= row[total], '用量子项越界')
    d.require(row['tier'] in dispatch.TIERS and evidence.nonempty(row['model']), '请填写实际模型和档位')
    if 'seconds' in doc:
        duration = doc['seconds']
        d.require(type(duration) in (int, float) and math.isfinite(duration) and duration >= 0,
                  '耗时请填非负秒数或省略')
        row['seconds'] = duration
    return dict(row, id=uid, stage=stage, retry=bool(retry))


def advance(root, reply=None, claim=None):
    d.require(claim is None or (evidence.nonempty(claim) and reply is None), '提交与领取需分开执行')
    with session.writer(root):
        data = d.read(root/'input.json')
        digest = data.pop('digest')
        manifest = Path(data['manifest'])
        d.require(preflight.signature(data) == digest and
                  preflight.signature(d.read(manifest)) == data['input_hash'], '输入变动，请新建修订')
        for row in data['sources']:
            path = session.private_path(manifest.parent, row['file'])
            row['bytes'] = path.stat().st_size
        program = jobs(data)
        history, result, step = [], None, 0
        while True:
            try:
                kind, job, validate, units = program.send(result)
            except StopIteration as end:
                d.require(not reply and not claim, '批次已完成，不重复领取或接收结果')
                for row in data['sources']:
                    path = session.private_path(manifest.parent, row['file'])
                    d.require(session.file_sha(path) == row['sha256'], '原图变化，禁止沿用旧结果')
                excluded = {r['id']: r['excluded_context'] for r in history if r.get('excluded_context')}
                book = dict(end.value, input_digest=digest, excluded_context=excluded)
                session.put(root/'candidates.json', dict(book, digest=preflight.signature(book)))
                (root/'job.json').unlink(missing_ok=True)
                return dict(action='done', usage=ledger(root, history), hold=end.value['hold'],
                            output=str(root/'candidates.json'), next='只生成待核候选，不能据此认定实走')
            step += 1
            stage = dict(scan='screen', branch='branch', motion='branch', reverse='review', check='review')[kind]
            for attempt in (0, 1):
                uid = preflight.signature([digest, step, kind, job, attempt])
                path = root/f'{step:05}-{attempt}.json'
                ticket = root/f'{step:05}-{attempt}.claim.json'
                if ticket.exists():
                    d.require(d.read(ticket) == dict(id=uid), '已领取的任务发生变动，请核对服务记录')
                if path.exists():
                    record = d.read(path)
                    signed = record.pop('digest')
                    d.require(record['id'] == uid and preflight.signature(record) == signed,
                              '任务或回执发生变动，请从原始记录核对')
                elif reply:
                    doc = d.read(reply)
                    d.require(doc['id'] == uid, '回执与当前任务不匹配，禁止重用旧回答')
                    record = dict(id=uid, kind=kind, usage=metering(doc.get('usage'), uid, stage, attempt))
                    try:
                        d.require('error' not in doc, '失败请求不能包含有效回答')
                        record.update(result=validate(doc['answer'], attempt, record), ok=True)
                    except (KeyError, ValueError, TypeError, AttributeError):
                        record.update(ok=False, reason='缺少有效回答、索引不符或格式不完整')
                    session.put(path, dict(record, digest=preflight.signature(record)))
                    reply = None
                else:
                    if claim is not None:
                        d.require(uid == claim, '领取编号与当前请求不同，不可重复调用')
                    if ticket.exists():
                        usage = dict(ledger(root, history), pending=1, total=None)
                        return dict(action='await_receipt', id=uid, usage=usage,
                                    next='已领取，核实服务回执并原号 submit，禁止自动重发')
                    images = []
                    for n in job.get('images', []):
                        row = data['sources'][n-1]
                        file = session.private_path(manifest.parent, row['file'])
                        d.require(session.file_sha(file) == row['sha256'], '原图变化，不可发送或复用')
                        images.append(dict(n=n, file=str(file), sha256=row['sha256']))
                    prompt = re.sub(r'\d{7,}', '数字已略', job['prompt'])
                    if attempt:
                        prompt += ' 请逐项检查编号、业务与实际可见信息，严格按指定结构，不漏不重。'
                    session.put(root/'job.json', dict(id=uid, prompt=prompt, schema=job['schema'],
                                                      images=images))
                    if claim is not None:
                        session.put(ticket, dict(id=uid))
                    return dict(action='claimed' if claim else 'request', id=uid, kind=kind,
                                stage=stage, retry=attempt,
                                routing_retry=attempt if kind == 'scan' else 0,
                                visual=bool(images), images=len(images), items=units, path=str(root/'job.json'),
                                usage=ledger(root, history), next='先 dispatch 并确认授权。仅发提示、格式、图号与对应原图')
                history.append(record)
                if record['ok']:
                    result = record['result']
                    break
            else:
                (root/'job.json').unlink(missing_ok=True)
                return dict(action='hold', step=step, usage=ledger(root, history),
                            reason='已尝试两次，保留全部分母，核实错误并转人工')


def inspect(root, visit=None, goal=None, issues=False, offset=0, limit=3, text=None):
    """Read a small projection of a finished run. Never turn an inference into an observed action."""
    d.require(0 < limit <= 20 and offset >= 0, '每次返回 1 至 20 条，偏移量从 0 开始')
    book = d.read(root/'candidates.json')
    expected = book.pop('digest')
    d.require(expected == preflight.signature(book), '待核结果有变动，核对回复后用 replay next 重建')
    data = d.read(root/'input.json')
    seal = data.pop('digest')
    d.require(preflight.signature(data) == seal and seal == book['input_digest'] and
              preflight.signature(d.read(Path(data['manifest']))) == data['input_hash'], '请先核实输入和授权')
    events, rows, first = book['visits'], book['final'], book['first']
    catalog = book['catalog']
    result = dict(verified=False, note='仅为回放候选。核对原图与真实操作日志后再入库')
    d.require(sum((visit is not None, goal is not None, bool(issues), text is not None)) <= 1,
              '每次只查一个编号、关键词或待核清单')
    if text is not None:
        # Search the observations, not their assigned labels. A possible match has no grade of its own.
        d.require(evidence.nonempty(text), '请填写页面或可见事实中的关键词')

        def norm(value):
            return unicodedata.normalize('NFKC', value).strip().casefold()

        needle = norm(text)
        found = {}
        for e, row in zip(events, rows):
            if e['ref'] in found:
                found[e['ref']]['visits'] += 1
            elif any(needle in norm(row[k]) for k in ('page', 'facts')):
                assigned = {k: [catalog[i-1] for i in row[k]] for k in 'der'}
                found[e['ref']] = dict(ref=e['ref'], first=e['id'], visits=1, page=row['page'],
                                       facts=row['facts'], **assigned)
        options = list(found.values())
    elif goal is not None:
        d.require(goal in catalog, '未收录此目标，请使用稳定业务编号')
        num = catalog.index(goal)+1
        found = {}
        for e, row in zip(events, rows):
            grade = next((key for key in 'der' if num in row[key]), None)
            if grade:
                item = found.setdefault(e['ref'], dict(ref=e['ref'], grade=grade, page=row['page'],
                                                        facts=row['facts'], visits=0, first=e['id']))
                item['visits'] += 1
        options = sorted(found.values(), key=lambda x: 'der'.index(x['grade']))
        result.update(goal=goal, by_level={k: sum(o['grade'] == k for o in options) for k in 'der'})
    elif visit is not None or issues:
        if visit in book['hold']:
            return dict(result, hold=visit)
        options = []
        for e, row, old in zip(events, rows, first):
            step = (row['kind'], row['action']) != (old['kind'], old['action'])
            fact = any(row[k] != old[k] for k in 'der')
            unclear = row['unclear'] or row['kind'] == 'unknown' or (e['before'] and row['kind'] == 'cut')
            if e['id'] != visit and not (issues and (unclear or step or fact)):
                continue
            options.append(dict(id=e['id'], before=e['before'], basis=e['basis'], ref=e['ref'],
                                page=row['page'], facts=row['facts'], kind=row['kind'], action=row['action'],
                                unclear=bool(unclear), action_changed=step, grade_changed=fact,
                                **{k: [catalog[i-1] for i in row[k]] for k in 'der'}))
        d.require(visit is None or options, '本次回放没有该访问编号')
    else:
        return dict(result, visits=len(events), held=len(book['hold']), unique=len({e['ref'] for e in events}),
                    direct_goals=len(replay.direct(rows)), catalog_size=len(catalog),
                    cuts=sum(not e['before'] for e in events), same=sum(bool(e.get('same')) for e in events))
    end = offset+limit
    return dict(result, total=len(options), rows=options[offset:end],
                next_offset=end if end < len(options) else None)



def commands(sub):
    p = sub.add_parser('replay', help='分包首读、局部独立复核和定点回图。仅生成候选，不调用模型')
    modes = p.add_subparsers(required=True)
    new = modes.add_parser('start')
    new.add_argument('root', type=Path)
    new.add_argument('manifest', type=Path)
    new.add_argument('--catalog', type=Path, help='稳定业务目录，缺省使用内置汽车候选')
    new.add_argument('--cards', type=Path, help='同范围已审短事实，盲测禁用')
    new.add_argument('--groups', type=Path, help='预先固定的抽检分组，按顺序覆盖所有可读帧')
    new.add_argument('--seed', type=int, default=0, help='抽检种子，默认 0')
    new.add_argument('--limit', type=int, default=24, help='单包原图数上限，默认 24')
    new.add_argument('--visits', type=int, default=48, help='每个首读包的访问数上限，默认 48')
    new.add_argument('--max-bytes', type=int, default=23500000, help='单包图片字节上限，另预留编码和协议开销')
    new.add_argument('--blind', action='store_true', help='要求中性文件名且不读历史证据卡')
    new.add_argument('--cues', action='store_true', help='用 Pillow 计算像素位移提示，原图不变')
    new.add_argument('--static-guess', action='store_true', help='仅预测实验，静止画面另猜等待，仍未核实')
    new.add_argument('--bind-ids', action='store_true', help='需支持整数枚举和固定数组长度，限制动作回答编号')
    new.set_defaults(fn=start, compact=True)
    q = modes.add_parser('inspect', help='本地查询候选摘要、单帧、业务或待核差异')
    q.add_argument('root', type=Path)
    select = q.add_mutually_exclusive_group()
    select.add_argument('--goal')
    select.add_argument('--text', help='检索页名、可见事实中的词，按原画面去重，涵盖尚未分级的内容')
    select.add_argument('--visit')
    select.add_argument('--issues', action='store_true')
    q.add_argument('--offset', type=int, default=0)
    q.add_argument('--limit', type=int, default=3)
    q.set_defaults(fn=inspect, compact=True)
    for name in ('next', 'submit', 'claim'):
        q = modes.add_parser(name)
        q.add_argument('root', type=Path)
        if name == 'submit':
            q.add_argument('reply', type=Path)
        elif name == 'claim':
            q.add_argument('claim', help='请求编号。领取后等待回执，禁止自动重发')
        q.set_defaults(fn=advance, compact=True)
