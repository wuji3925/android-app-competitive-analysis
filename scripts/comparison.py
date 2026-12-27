"""Step two: compare only pinned observations, never operate a device or rewrite inputs."""
from collections import Counter
from datetime import date
import hashlib
from pathlib import Path
import tempfile
import unicodedata

if __package__:
    from . import discovery as d, knowledge, preflight
else:
    import discovery as d
    import knowledge
    import preflight

DIRECT, LIMITED, GAP = '可直接比较', '仅限已见维度', '证据不足'
UNKNOWN = frozenset((
    '', 'unknown', 'unknownversion', 'unknownrole', 'unknowncondition', 'unknownuser',
    'unspecified', 'notknown', 'notprovided', 'notverified', 'unverified', 'na', 'none',
    'null', 'tbd', 'tbc', 'todo', '未知', '不明', '不详', '未明确', '未确认', '未提供',
    '未指定', '待核', '当前账号', '当前帐号', '当前用户', '默认账号', '未核实', '未核',
    '未验证', '待确认', '待验证', '待核实', '待补', '待定', '身份未知', '角色未知',
    '版本未知', '未知版本', '条件未知', '未知身份', '未知角色', '未记录', '不适用',
))


def is_placeholder(value):
    """Normalize placeholders only. Never turn different real conditions into an equal pair."""
    if not isinstance(value, str):
        return True
    text = unicodedata.normalize('NFKC', value).casefold()
    return ''.join(c for c in text if c.isalnum()) in UNKNOWN


def citation(book, refs):
    return ' / '.join([book['app_key'], book['version'], book['run_id'], ' '.join(refs)])


def measured(book, case):
    """Use a verified, contiguous recorded journey only. Do not price inferred shortcuts."""
    if (not case.get('flow') or is_placeholder(case.get('start_key'))
            or is_placeholder(case.get('endpoint'))):
        return None
    flow = next((f for f in book['flows'] if f['id'] == case['flow'] and f['verified']), None)
    if not flow or flow['end'] != case['state']:
        return None
    edges = [book['edges'][step] for step in flow['path']]
    if not edges or any(e['cut'] for e in edges) or any(
            a['after'] != z['before'] for a, z in zip(edges, edges[1:])):
        return None
    if any(e['dst'] == case['state'] for e in edges[:-1]):
        return None
    return dict(steps=sum(e['cost'] for e in edges), flow=flow['id'],
                refs=[edges[0]['before']] + [e['after'] for e in edges],
                actions=[e['action'] for e in edges if e['cost']],
                start=case['start_key'], end=case['endpoint'])


def valid_date(raw):
    try:
        date.fromisoformat(raw[:10])
        return True
    except (ValueError, TypeError):
        return False


def fact(book, feature):
    if feature is None:
        return dict(status='未在该包登记', refs=[], detail='需核对范围和实际入口', cases=[])
    outcome = []
    for c in feature['cases']:
        # A failed search belongs in the denominator, never among product sightings.
        refs = ([] if c.get('depth') == 'D0' or c['status'] in (d.NA, d.MISSING)
                else [e for e in c['evidence'] if e in book['media']])
        verified = bool(refs and c['verified'] and c['status'] == d.FULL and
                        feature['status'] not in (d.NA, d.MISSING, '范围外', '沿用上版'))
        route = measured(book, c) if verified else None
        if c.get('depth') == 'D3' and not route:
            verified = False
        if route:
            paths = [route]
            for alt in c.get('alternatives', []):
                other = measured(book, dict(c, flow=alt))
                d.require(other and book['media'][other['refs'][0]]['state'] ==
                          book['media'][route['refs'][0]]['state'], '备选旅程起终点或证据不一致')
                paths.append(other)
            refs = list(dict.fromkeys(refs+[e for sample in paths for e in sample['refs']]))
            route = dict(min(paths, key=lambda p: p['steps']), samples=paths)
        pages = list(dict.fromkeys(book['states'][book['media'][e]['state']]['page'] for e in refs))
        outcome.append(dict(id=c['id'], name=c['name'], status=c['status'], proof=c['proof'],
                            observation=c['observation'], verified=verified, refs=refs, path=route,
                            next=c.get('next') or feature.get('next') or '核实该案例的目标及终态',
                            depth=c.get('depth'), target=c.get('target'),
                            endpoint=c['endpoint'], pages=[book['pages'][p]['name'] for p in pages],
                            dates=sorted({book['media'][e]['time'][:10] for e in refs})))
    refs = list(dict.fromkeys(e for c in outcome for e in c['refs']))
    return dict(status=feature['status'], refs=refs, cases=outcome,
                detail=feature.get('next') or feature.get('reason') or '需要同条件的入口与结果',
                prior=feature.get('prior', {}).get('origin'))


def pair(left, right, a, z):
    if not a['refs'] or not z['refs']:
        missing = [b['app'] for b, item in ((left, a), (right, z)) if not item['refs']]
        return GAP, '、'.join(missing)+'缺少本批可核实的画面', None
    differences = [label for field, label in [('platform', '平台'), ('role', '角色'), ('condition', '业务条件')]
                   if is_placeholder(left[field]) or is_placeholder(right[field]) or left[field] != right[field]]
    if is_placeholder(left['version']) or is_placeholder(right['version']):
        differences.append('版本未知')
    if differences:
        return LIMITED, '、'.join(differences)+'不同或未核，只对照画面', None
    matches = [(x, y) for x in a['cases'] for y in z['cases']
               if x['verified'] and y['verified'] and not is_placeholder(x['endpoint']) and
               x['endpoint'] == y['endpoint'] and x['proof'] == y['proof']]
    if len(matches) != 1:
        return LIMITED, '相同目标与证明层级的配对不唯一或缺失，不比较步数', None
    x, y = matches[0]
    if (not x['dates'] or not y['dates'] or not all(valid_date(t) for t in x['dates'] + y['dates'])
            or x['dates'] != y['dates']):
        return LIMITED, '记录日期未核或不同，只对照所见样本', None
    if (x['path'] and y['path'] and not is_placeholder(x['path'].get('start'))
            and x['path']['start'] == y['path'].get('start')):
        return DIRECT, '同条件、同起终点，各取已登记旅程中最短的实走样本', dict(left=x['path'], right=y['path'])
    return DIRECT, '同条件终点可比，缺同起点的连续路径，不比较步数', None


def case_gaps(feature, left, right, a, z):
    """Keep missing sibling cases separate even if one path is directly comparable."""
    for i, (key, item) in enumerate(((left, a), (right, z))):
        for case in item['cases']:
            if case['verified'] or case['status'] == d.NA:
                continue
            next_steps = ['', '']
            next_steps[i] = case['next']
            reason = ' · '.join([key, case['id'], case['name'], case['status'], case['proof']])
            if item['status'] == d.NA:
                reason += ' · 排除项与实际案例冲突，需复核'
            yield dict(feature=feature, apps=[left, right], reason=reason,
                       case=case['id'], app=key, next=next_steps)


def aligned(books, only):
    union = {}
    for key, book in books.items():
        for uid, feature in book['features'].items():
            if feature['status'] == '范围外' and not feature['cases'] and not only:
                continue
            # App-specific capabilities never match by translated display name.
            common = (feature['standard'] if book['profile'] == 'auto' and feature['standard']
                      else feature.get('alignment'))
            feature_key = common or key + '/' + uid
            if only and feature_key not in only:
                continue
            row = union.setdefault(feature_key, dict(id=feature_key, name=feature['name'],
                                                      domain=feature['domain'], goal=feature['goal'],
                                                      app_specific=not bool(common), items={}))
            d.require(row['app_specific'] == (not bool(common)), '共同编号与品牌补充编号冲突 ' + feature_key)
            d.require(key not in row['items'], '同一 App 有重复业务映射 ' + feature_key)
            row['items'][key] = feature
    if only:
        d.require(set(only) <= union.keys(), '范围中含未知业务编号')
    d.require(union, '资料包没有可比较的业务')
    for row in union.values():
        row['items'] = {k: fact(b, row['items'].get(k)) for k, b in books.items()}
    return union


def scope_counts(matrix):
    """Keep the legacy cartesian matrix for focus, out of cross-app denominators."""
    shared = [row for row in matrix if not row['app_specific']]
    return dict(shared=len(shared), specific=len(matrix)-len(shared),
                pairs=dict(Counter(p['level'] for r in shared for p in r['pairs'])))


def reference(book, item):
    if item['refs']:
        return citation(book, item['refs'][:3]) + (' 等' if len(item['refs']) > 3 else '')
    if item.get('prior'):
        return '另查 ' + item['prior']
    return book['app_key'] + ' / ' + book['run_id'] + ' · 无本批证据'


def automatic(record, row, left, right, primary):
    a, z = row['items'][left['app_key']], row['items'][right['app_key']]
    if record['path']:
        x, y = record['path']['left'], record['path']['right']
        diff = x['steps'] - y['steps']
        observed = f"最短实走样本为{left['app']} {x['steps']} 步，{right['app']} {y['steps']} 步"
        implication = '操作数量不同，任务耗时与成功率仍需用户验证。' if diff else '操作数量一致，不能据此推断易用性相同。'
        action = '补测同一起点下的失败恢复与找回路径'
        if primary and diff > 0:
            action = f"在{left['app']}验证能否合并中间步骤，保留必要确认"
        elif primary and diff < 0:
            action = f"保留{left['app']}当前入口，验证结果反馈是否清楚"
        return dict(priority=1 if diff else 3, dimension='任务路径', feature=row['id'],
                    routes={left['app_key']: x, right['app_key']: y},
                    title=row['name'], observation=observed, impact=implication,
                    proposal=action, validation='同任务完成率、操作数和误触次数',
                    tradeoff='缩短路径可能降低确认信息的可见性',
                    evidence={left['app_key']: x['refs'], right['app_key']: y['refs']})
    if record['level'] == DIRECT:
        x, y = next((x, y) for x in a['cases'] for y in z['cases']
                    if x['verified'] and y['verified'] and not is_placeholder(x['endpoint'])
                    and x['endpoint'] == y['endpoint'] and x['proof'] == y['proof'])
        return dict(priority=2, dimension='业务结果', feature=row['id'], title=row['name'],
                    observation=f"{left['app']} · {x['observation'][:80]}。{right['app']} · {y['observation'][:80]}。",
                    impact='已看到相同目标下的内容，暂不判断完成效率。',
                    proposal='补齐同一起点与找回路径，核对是否支持下一步操作',
                    validation='同条件结果可见性与任务完成率', tradeoff='需控制样本与账号差异',
                    evidence={left['app_key']: x['refs'], right['app_key']: y['refs']})
    return None


def reviewed(findings, matrix, books, primary, ready, visual_model=None):
    d.require(isinstance(findings, list), '评议须为逐项记录的数组')
    for note in findings:
        d.require(isinstance(note, dict), '每项评议须为对象')
        d.require((note.get('primary') or None) == primary, '主 App 已改变，请重做评议')
        d.require(not {'routes', 'level', 'path', 'steps', 'verified'} & note.keys(),
                  '评议不能写入可比等级、实走路径或步数。由固定包和连续回执计算')
        needed = ('dimension', 'observation', 'impact', 'proposal', 'validation', 'tradeoff', 'reviewer')
        d.require(all(isinstance(note.get(k), str) and note[k].strip() for k in needed),
                  '评议需观察、影响假设、建议、代价、验证和复核人')
        d.require(type(note.get('priority')) is int and note['priority'] in (1, 2, 3),
                  '建议优先级需为 1、2 或 3')
        d.require(isinstance(note.get('feature'), str) and note['feature'] in matrix,
                  '主评议业务须在本次矩阵中')
        item = matrix[note['feature']]
        refs = note.get('evidence')
        d.require(isinstance(refs,dict) and len(refs) >= 2 and refs.keys() <= books.keys() and
                  (not primary or primary in refs), '评议需双方证据，且包含主 App')
        def check_refs(row, cited):
            for app, ids in cited.items():
                d.require(isinstance(ids, list) and ids and all(isinstance(n,str) for n in ids)
                          and len(set(ids))==len(ids) and set(ids) <= set(row['items'][app]['refs']),
                          '评议引用不属于本次业务、重复或缺图 ' + app)
        check_refs(item, refs)
        # Adjacent evidence does not substitute for the primary pairing, add steps or
        # affect coverage. Preserve every secondary task ID in the brief and the appendix.
        support = note.get('support', {})
        d.require(isinstance(support,dict), '旁证须按业务编号组织')
        for uid, cited in support.items():
            d.require(uid in matrix and uid != note['feature'] and isinstance(cited,dict)
                      and cited and cited.keys() <= refs.keys(), '旁证只能来自同次矩阵内的另一项和已评应用')
            check_refs(matrix[uid], cited)
        if 'retest' in note:
            d.require(isinstance(note['retest'],str) and note['retest'].strip(),
                      '优先补证须写明可验证的起点与目标')
        if 'image_reviewer' in note:
            d.require(visual_model and note['image_reviewer'] == visual_model, '辅助核图模型与预检不符')
        if ('image_reviewer' in note or note.get('images_checked') or
                any(term in note['dimension'].upper() for term in ('界面', 'UI', '视觉', '布局', '色彩'))):
            d.require(note.get('images_checked') is True and
                      (ready.get('vision') is True or note.get('image_reviewer') or note.get('human_visual') is True)
                      and all(books[k]['storage'] != 'index' for k in refs),
                      '界面结论须由可读图的模型或人员实际看图')
        pairings = [r for r in item['pairs'] if r['left'] in refs and r['right'] in refs]
        d.require(pairings and all(r['level'] != GAP for r in pairings), '无对应可核对的双方材料')
        if support or any(r['level'] != DIRECT for r in pairings):
            d.require(isinstance(note.get('limitation'),str) and note['limitation'].strip(),
                      '有限可比或跨业务旁证须说明可比维度和限制')
        yield dict(note, title=item['name'])


def compare(books, out, ready, question, primary=None, only=None, findings=None,
            include_images=False, visual_ready=None):
    check = d.read(ready)
    d.require(check['mode'] == 'compare' and 'route' in check, '先完成 compare 离线预检')
    d.require(check['text'] is True, '文字证据与安全题需先通过，或由人工按离线模板复核')
    d.require(question.strip(), '请填写本轮决策问题')
    sources, locations = {}, {}
    for path in books:
        b = knowledge.load_book(path)
        d.require(path.is_dir(), '比较时指定已冻结的资料包目录')
        if b['storage'] != 'references':
            knowledge.verify(path)
        else:
            meta, _ = knowledge.verify_files(path)
            d.require(meta['digest'] == b['digest'], '历史包目录摘要不匹配')
        if include_images:
            d.require(b['storage'] == 'library', '带图输出只接受可校验原图的本地冻结库')
        key = b['app_key']
        d.require(key not in sources, '同批比较应为不同 App，版本复核使用 changes.json')
        sources[key] = b
        locations[key] = path
    d.require(len(sources) >= 2 and (not primary or primary in sources), '至少两个不同 App，主 App 必须属于输入')
    d.require(len({b['synthetic'] for b in sources.values()}) == 1, '演练包与正式资料包不可混用')
    d.require(not check.get('synthetic') or all(b['synthetic'] for b in sources.values()),
              '演练预检不能用于正式比较，请重新运行 probe 和 grade')
    d.require(not out.exists(), '旧报告保留，请另给新修订目录')
    for path in books:
        d.require(path.resolve() not in out.resolve().parents, '报告不得写入输入资料包')
    if primary:
        sources = {primary: sources[primary], **sources}
    matrix = aligned(sources, only)
    counts = Counter()
    notes, gaps = [], []
    keys = list(sources)
    for row in matrix.values():
        row['pairs'] = []
        for i, k in enumerate(keys):
            if primary and i:
                break
            for other in keys[i+1:]:
                left, right = sources[k], sources[other]
                a, z = row['items'][k], row['items'][other]
                level, why, path = pair(left, right, a, z)
                record = dict(left=k, right=other, level=level, why=why, path=path)
                pending = list(case_gaps(row['id'], k, other, a, z))
                if pending:
                    gaps.extend(pending)
                    if level == DIRECT:
                        record['why'] += '。仅限已核案例，其他情形见补测清单'
                counts[level] += 1
                row['pairs'].append(record)
                if level != DIRECT or not path:
                    gaps.append(dict(feature=row['id'], apps=[k, other], reason=why,
                                     next=[a['detail'], z['detail']]))
                note = automatic(record, row, left, right, primary)
                if note:
                    if pending:
                        note['limitation'] = '仅限已核案例。另需补测' + '、'.join(
                            g['app'] + '/' + g['case'] for g in pending)
                    notes.append(note)
    visual_model = preflight.visual_reviewer(check, visual_ready) if visual_ready else None
    human = list(reviewed(d.read(findings), matrix, sources, primary, check, visual_model)) if findings else []
    chosen = sorted(human, key=lambda x: x['priority']) + sorted(notes, key=lambda x: x['priority'])
    # Explicit editorial selections define the brief. Keep background facts in the appendix.
    candidates = [n for n in chosen if n.get('reviewer') or (
        n['feature'] in {f['feature'] for f in human} and n.get('routes') and n['priority'] == 1
    )] if human else [n for n in chosen if n.get('routes')] or chosen
    lead = []
    for note in candidates:
        if len(lead) < 3 and not any(n['feature'] == note['feature'] and
                                    n['dimension'] == note['dimension'] for n in lead):
            lead.append(note)
    result = dict(schema='comparison/2', question=question, primary=primary,
                  synthetic=any(v.get('synthetic') for v in sources.values()),
                  preflight={k: check.get(k) for k in ('mode', 'model', 'harness', 'text', 'vision', 'route')},
                  inputs={k: {field: v[field] for field in (
                    'app', 'app_key', 'version', 'role', 'condition', 'platform', 'run_id', 'digest')}
                          for k, v in sources.items()}, counts=dict(counts), matrix=list(matrix.values()),
                  scope_counts=scope_counts(list(matrix.values())),
                  recommendations=chosen, leadership=lead, retest=gaps)
    if __package__:
        from .report import export
    else:
        from report import export
    out.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        folder = Path(tmp)/'result'
        folder.mkdir(mode=0o700)
        if include_images:
            images = {}
            for row in result['matrix']:
                for app, item in row['items'].items():
                    for eid in item['refs']:
                        shot = sources[app]['media'][eid]
                        target = folder/('image-'+shot['sha256']+'.png')
                        if not target.exists():
                            data = (locations[app]/shot['file']).read_bytes()
                            d.require(hashlib.sha256(data).hexdigest() == shot['sha256'],
                                      '读取过程中截图发生变化')
                            target.write_bytes(data)
                        images.setdefault(app, {})[eid] = target.name
            result['images'] = images
        export(folder, result)
        knowledge.verify(folder)
        folder.rename(out)
    return dict(leadership=str(out/'management.html'), detailed=str(out/'details.html'),
                images=len(list(out.glob('image-*.png'))),
                counts=dict(counts), scope_counts=result['scope_counts'], findings=len(lead), retest=len(gaps))


def commands(sub):
    p = sub.add_parser('compare', help='第二步，固定包离线比较，必出领导版与证据明细')
    p.add_argument('books', nargs='+', type=Path)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--ready', type=Path, required=True)
    p.add_argument('--question', required=True)
    p.add_argument('--primary')
    p.add_argument('--only', nargs='+')
    p.add_argument('--findings', type=Path)
    p.add_argument('--visual-ready', type=Path, help='实际核图的辅助视觉模型 compare 预检')
    p.add_argument('--include-images', action='store_true', help='仅限获准范围，将涉及的完整原图复制进离线报告')
    p.set_defaults(fn=compare)
