"""Freeze portable, queryable single-app books. Never mutate a source snapshot."""
import csv
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path

if __package__:
    from . import brief, catalogue, discovery as d, history, routes, session as s
else:
    import brief
    import catalogue
    import discovery as d
    import history
    import routes
    import session as s

baseline = catalogue.baseline


def digest(book):
    return catalogue.signature({k: v for k, v in book.items() if k != 'digest'})


def load_book(path):
    path = Path(path)
    file = path / 'kb.json' if path.is_dir() else path
    book = d.read(file)
    d.require(book.get('schema') == 'app-study/2' and book.get('digest') == digest(book),
              '资料包版本或摘要不符 ' + str(path))
    return book


def csv_file(file, columns, rows):
    with file.open('x', encoding='utf-8-sig', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(columns)
        for row in rows:
            cells = []
            for value in row:
                if isinstance(value, (list, tuple)):
                    value = ' '.join(str(item) for item in value)
                text = str(value) if value is not None else ''
                cells.append("'" + text if text.lstrip().startswith(('=', '+', '-', '@')) else text)
            writer.writerow(cells)


def case_steps(b):
    """Keep the order inside each declared itinerary, including zero-input waits."""
    flows = {v['id']:v for v in b['flows']}
    for feature in b['features'].values():
        for c in feature['cases']:
            for ident in [c['flow'], *c.get('alternatives', [])]:
                if ident not in flows:
                    continue
                flow = flows[ident]
                legs = [b['edges'][n] for n in flow['path']]
                continuous = bool(legs) and c['verified'] and flow['verified'] and (
                    flow['end'] == c['state'] == legs[-1]['dst'] and flow['start'] == legs[0]['src']
                    and all(not leg['cut'] and leg.get('before') and leg.get('after') for leg in legs)
                    and all(u['after']==v['before'] and u['dst']==v['src']
                            for u,v in zip(legs, legs[1:])))
                for n, leg in enumerate(legs, 1):
                    yield (c['id'], feature['id'], ident, n, leg['id'], leg['src'], leg['action'],
                           leg['dst'], leg.get('before'), leg.get('after'), leg['kind'],
                           leg['cost'] if continuous else '', leg.get('event'), leg.get('log_ref'),
                           '连续' if continuous else '待核', '停用' if leg.get('safety_stop') else '')


def tables(out, b):
    features = list(b['features'].values())
    context = (b['app_key'], b['version'], b['run_id'], b['role'], b['condition'])
    stops = {uid:c for uid,c in b.get('controls',{}).items() if c.get('safety_stop')}
    if stops:
        csv_file(out/'safety-stops.csv', ('入口', '原始名称', '现场等级', '输入回执', '影响观察', '说明', '限制'),
                 ((uid,c['name'],c['risk'],c['safety_stop']['event'],c['safety_stop']['seen'],
                   c['reason'],c['next']) for uid,c in stops.items()))
    aliases = [(k,v) for k,v in b.get('states',{}).items() if v.get('original_name')]
    if aliases:
        csv_file(out/'state-labels.csv', ('稳定编号', '原名', '检索名', '依据', '截图'),
                 ((k,v['original_name'],v['name'],v['label_reason'],v['evidence']) for k,v in aliases))
    if b.get('tasks'):
        csv_file(out/'follow-up.csv', ('任务', '名称', '状态', '依据', '原因', '待办'),
                 ((t['id'],t['name'],t['status'],t['evidence'],t.get('reason'),t.get('next'))
                  for t in b['tasks']))
    if any(f.get('searched') for f in features):
        csv_file(out/'probes.csv', ('业务', '检查状态', '已查位置', '证据', '限制', '待补'),
                 ((f['id'], f['status'], p['location'], p['evidence'], f.get('reason'), f.get('next'))
                  for f in features for p in f.get('searched', [])))
    csv_file(out/'features.csv', ('id', '业务域', '实际名称或候选', '目标', '结论', '案例', '上版来源',
                                  '补充分支', '分支证据', '历史记录', '历史编号'),
             ((f['id'], f['domain'], f['name'], f['goal'], f['status'],
               [c['id'] for c in f['cases']], f.get('prior', {}).get('origin'), f.get('note'),
               f.get('observed_refs'), f.get('prior', {}).get('note'), f.get('prior', {}).get('refs'))
              for f in features))
    csv_file(out/'cases.csv', ('案例', '功能', '名称', '状态', '目标深度', '实际深度', '依据', '实见',
                              '关联状态', '旅程', '证据', '旅程沿线', '排查记录', '待补',
                              '关联状态证据', '直接核验', '旅程终点', '起点口径', '目标口径',
                              '应用', '版本', '批次', '角色', '条件'),
             ((c['id'], f['id'], c['name'], c['status'], c['target'], c['depth'], c['proof'],
               c['observation'], c['state'], c['flow'], c['evidence'], c['route_evidence'],
               c['search_evidence'], c['next'],
               [e for e in c['evidence'] if b['media'].get(e,{}).get('state') == c['state']],
               '是' if c['verified'] else '否',
               c['state'] if c['verified'] and c['proof']=='journey' and c['route_evidence'] else '',
               c['start_key'], c['endpoint'], *context)
              for f in features for c in f['cases']))
    csv_file(out/'case-steps.csv', ('案例', '功能', '旅程', '序号', '步骤', '来源状态', '动作', '后态',
                                   '前图', '后图', '类型', '操作数', '现场回执', '原日志行', '衔接', '限制'),
             case_steps(b))
    csv_file(out/'pages.csv', ('页面', '栏目', '页面名', '直接上级', '根栏目', '页面区域', '状态', '业务', '截图'),
             ((p['id'], b['modules'][p['module']], p['name'], p['parents'], p['roots'], p['regions'],
               p['states'], p['features'], p['evidence']) for p in b['pages'].values()))
    csv_file(out/'routes.csv', ('步骤', '来源状态', '动作', '后态', '类型', '操作数', '前图', '后图', '反馈', '现场回执', '原日志行'),
             ((e['id'], e['src'], e['action'], e['dst'], e['kind'], '' if e['cut'] else e['cost'],
               e['before'], e['after'], e['result'], e.get('event'), e.get('log_ref'))
              for e in b['edges'].values()))
    if b.get('event_policy') == 'required':
        fields = ('id', 'phase', 'kind', 'action', 'entry', 'direction', 'risk', 'expected',
                  'before', 'before_sha', 'plan', 'sent', 'via', 'captured', 'after', 'after_sha',
                  'closed', 'result', 'reason', 'screen', 'bounds', 'touch', 'touch_rejected', 'duration_ms')
        review = ('region', 'visible', 'basis')
        csv_file(out/'events.csv', (*fields, *review),
                 ((*[e.get(k, '') for k in fields], *[e.get('review',{}).get(k,'') for k in review])
                  for e in b['events']))
    if b.get('corrections'):
        fields = ('id', 'ref', 'sha256', 'before', 'after', 'reviewer', 'time', 'reason')
        csv_file(out/'corrections.csv', fields, ([r[k] for k in fields] for r in b['corrections']))
    frame_fields = ('state', 'section', 'task', 'branch', 'step', 'parent', 'previous',
                    'action', 'source', 'time', 'file', 'sha256', 'retake', 'system', 'human_reviewed',
                    'image_reviewer', 'facts', 'reuse', 'event', 'log_ref')
    csv_file(out/'evidence.csv', ('id', *frame_fields, 'app_key', 'version', 'run_id', 'role', 'condition'),
             ((uid, *[e.get(key) for key in frame_fields], *context)
              for uid, e in b['media'].items()))
    csv_file(out/'gaps.csv', ('队列', '来源', '目标', '原因', '下一步', '角色', '条件', '线索', '入口', '风险'),
             ((kind, r['axis'], r['id'], r['reason'], r['next'], r.get('role'), r.get('condition'),
               r.get('evidence'), r.get('entries'), r.get('risk')) for kind in ('queue', 'blocked')
              for r in b['audit'][kind]))
    for name in ('pages', 'features', 'edges'):
        with (out/(name+'.jsonl')).open('x', encoding='utf-8') as file:
            for row in b[name].values():
                file.write(json.dumps(row, ensure_ascii=False, separators=(',', ':'))+'\n')


def page_index(book):
    index = {}
    for pid, page in book['pages'].items():
        index[pid] = dict(parent=page['parents'], children=[], incoming=[], outgoing=[])
    for pid, page in book['pages'].items():
        for parent in page['parents']:
            index[parent]['children'].append(pid)
    for uid, edge in book['edges'].items():
        origin = book['states'][edge['src']]['page']
        dest = book['states'][edge['dst']]['page']
        index[origin]['outgoing'].append(uid)
        index[dest]['incoming'].append(uid)
    return index


def reader(b):
    summary = [f"# {b['app']} · {b['version']} · {b['run_id']}", '',
               f"{b['platform']} · {b['role']} · {b['condition']} · {b['audit']['result']}", '',
               f"{len(b['pages'])} 个页面，{len(b['edges'])} 条操作记录，{len(b['media'])} 帧。",
               '从 [双视图](index.html) 查上下级、页面位置和业务。原始截图仅供授权范围。',
               '', '## 模型读取顺序', '',
               '1. 先读 manifest.json 和 pages.csv。页面树按实际界面组织，父级不代表用户一定点过。',
               '2. 业务查 features.csv、cases.csv，按编号定位 kb.json。关联状态只供检索。'
               '连续旅程按 case-steps.csv 的案例、旅程和序号核对。候选缺证不代表产品缺失。',
               '3. 在 skill 根目录运行下列命令。BOOK 为本目录，目标支持 P:页面、S:状态、F:业务。',
               '', '```sh',
               'python3 -B scripts/study.py find "$BOOK" "关键词" --limit 4',
               'python3 -B scripts/study.py route "$BOOK" --from S:起点 --to F:目标',
               '```', '',
               '4. 路线只用同条件下的有向操作。跨帧拼接仅为推导，实走路径必须连续。'
               '等待和自动跳转计零。未知步数不参与极值。核对原图用 evidence.csv，补测看 gaps.csv。',
               '5. 引用带上 App、版本、批次、证据 ID 和 kb.json 的 digest。沿用材料引用原批次。',
               '', '## 本轮范围', '']
    for key, value in b['metrics'].items():
        if value:
            summary.append(f"- {key} " + (f"{value['n']}/{value['total']}" if value['total'] else '未建分母'))
    if b.get('event_policy') == 'required':
        summary.insert(2, '现场操作见 [逐次回执](events.csv)。页面无变化或反馈未确认时，'
                       '保留事件并单列补测。只查有回执的批次可用 route --recorded-only。\n')
    if b['storage'] == 'index':
        summary.insert(2, '**无图索引**　按编号回查授权原件。\n')
    if b.get('corrections'):
        summary.insert(2, '事实卡及路径使用[复读后的文字](corrections.csv)，原始操作回执保留采集时的记录。\n')
    if b.get('synthetic'):
        summary.insert(2, '**合成演示，不能用作真实产品证据。**\n')
    return '\n'.join(summary)+'\n'


def manifest(out, b):
    fixed = ('schema', 'app_key', 'app', 'package', 'version', 'platform', 'role', 'condition', 'run_id',
             'source_hash', 'digest', 'metrics', 'legacy', 'storage', 'synthetic', 'scope', 'acquisition')
    meta = {key: b[key] for key in fixed}
    visits = [v.get('time') for v in b['media'].values()]
    meta['observations'] = dict(count=len(visits), first=visits[0] if visits else None,
                                last=visits[-1] if visits else None)
    meta.update(event_policy=b.get('event_policy', 'legacy'), result=b['audit']['result'], files={
        path.name: s.file_sha(path) for path in sorted(out.iterdir()) if path.is_file()})
    d.save(out/'manifest.json', meta)
    (out/'SHA256SUMS').write_text(''.join(
        f'{s.file_sha(path)}  {path.name}\n' for path in sorted(out.iterdir())
        if path.is_file() and path.name != 'SHA256SUMS'), encoding='utf-8')


def write_book(out, book):
    if __package__:
        from .viewer import render
    else:
        from viewer import render
    book['digest'] = digest(book)
    d.save(out/'kb.json', book)
    d.save(out/'changes.json', book.get('changes', {}))
    d.save(out/'coverage.json', book['audit'])
    tables(out, book)
    if book['storage'] != 'index':
        if __package__:
            from .query_index import build
        else:
            from query_index import build
        build(out, book)
    (out/'README.md').write_text(reader(book), encoding='utf-8')
    (out/'index.html').write_text(render(book), encoding='utf-8')
    manifest(out, book)


def verify_files(root):
    lines = (root/'SHA256SUMS').read_text(encoding='utf-8').splitlines()
    listed = {}
    for line in lines:
        sha, name = line.split('  ', 1)
        d.require(name not in listed and Path(name).name == name, '目录清单无效')
        listed[name] = sha
    d.require(set(listed) == {p.name for p in root.iterdir() if p.name not in ('SHA256SUMS', '.DS_Store')},
              '资料包文件集合已变')
    for name, sha in listed.items():
        item = s.private_path(root, name)
        d.require(item.is_file() and s.file_sha(item) == sha, '资料文件已改变 ' + name)
    meta = d.read(root/'manifest.json')
    d.require(meta['files'] == {k: v for k, v in listed.items() if k != 'manifest.json'},
              '摘要清单不匹配')
    return meta, listed


def verify(book, media_root=None):
    root = Path(book)
    meta, listed = verify_files(root)
    if meta['schema'] == 'comparison/2':
        result = d.read(root/'report.json')
        d.require(meta['inputs'] == result['inputs'] and result['schema'] == meta['schema'] and
                  {'management.md', 'management.html', 'details.html', 'matrix.csv', 'gaps.csv',
                   'report.json'} <= listed.keys(), '比较包缺少交付物或固定输入不一致')
        assets = {p for refs in result.get('images', {}).values() for p in refs.values()}
        d.require(assets == {p for p in listed if p.endswith('.png')} and
                  all(name == 'image-'+listed[name]+'.png' for name in assets), '带图报告引用不一致')
        return dict(files=len(listed), verified_images=len(assets), inputs=len(meta['inputs']),
                    leadership=len(result['leadership']), digest=listed['report.json'])
    b = load_book(root)
    d.require(meta['digest'] == b['digest'], '资料包摘要不匹配')
    count = 0
    if b['storage'] != 'index':
        if b['storage'] == 'library':
            allowed = (root.resolve().parents[2] / 'media').resolve()
        else:
            d.require(media_root, '复验外部引用时需指定原始批次 --media-root')
            allowed = media_root.resolve()
        checked = {}
        for uid, shot in b['media'].items():
            path = (root/shot['file']).resolve()
            d.require(allowed in path.parents and path.is_file(), '图像丢失或超出资料范围 ' + uid)
            if path not in checked:
                checked[path] = s.file_sha(path)
            d.require(checked[path] == shot['sha256'], '截图摘要不符 ' + uid)
            count += 1
    return dict(digest=b['digest'], files=len(listed), verified_images=count,
                index_only=b['storage'] == 'index')


def preview(snapshot, media_root, out, app_key, condition, coverage=None, branches=None,
            historical=None, prior_label=None):
    data = d.read(snapshot)
    d.require('contract' not in data, '旧快照回放使用 schema 1，当前工作区请使用 freeze')
    book = catalogue.build(data, media_root, s.label(app_key), condition, coverage,
                           branches, historical, prior_label)
    book.update(storage='references', changes={})
    d.require(not out.exists(), '旧回放保留，请用新目录')
    for item in book['media'].values():
        item['file'] = Path(os.path.relpath((media_root/item['file']).resolve(), out.resolve())).as_posix()
    out.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        temp = Path(tmp)/'result'
        temp.mkdir(mode=0o700)
        write_book(temp, book)
        temp.rename(out)
    return dict(entry=str(out/'index.html'), pages=len(book['pages']), metrics=book['metrics'],
                **verify(out, media_root))


def component(value):
    d.require(isinstance(value, str) and re.fullmatch(r'[\w-][\w.-]{0,79}', value)
              and not value.endswith('.'), '版本路径需为文字、数字、点和连字符')
    return value


def copy_assets(source, library, dest, b, assets):
    for uid, shot in b['media'].items():
        sha = shot['sha256']
        path = s.private_path(source, shot['file'])
        if sha not in assets:
            # The first readable path becomes canonical. Later revisions reuse it by SHA-256.
            rel = Path(shot['file'])
            d.require(rel.parts[0] == 'screenshots', '新批次须从 frame 采集')
            rel = Path('media', *rel.parts[1:-1], rel.stem+'_'+sha[:16]+rel.suffix)
            target = s.private_path(library, rel)
            target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            if not target.exists():
                raw = path.read_bytes()
                d.require(hashlib.sha256(raw).hexdigest() == sha, '原图已变 ' + uid)
                s.atomic(target, raw)
            assets[sha] = rel.as_posix()
        target = s.private_path(library, assets[sha])
        d.require(s.file_sha(target) == sha, '库内图片内容冲突 ' + uid)
        shot['original_path'] = shot['file']
        shot['file'] = Path(os.path.relpath(target, dest)).as_posix()


def freeze(root, library):
    data = s.current(root)
    b = catalogue.build(data, root)
    b.update(changes=catalogue.difference(data.get('history'), b), storage='library')
    key = s.label(data['app_key'])
    library = library / key
    d.require(root.resolve() != library.resolve() and root.resolve() not in library.resolve().parents,
              '资料库须独立于采集工作区')
    library.mkdir(parents=True, exist_ok=True, mode=0o700)
    with s.writer(library):
        path = library/'catalog.json'
        catalog = d.read(path) if path.exists() else dict(app_key=key, platform=b['platform'],
                                                         package=b['package'], assets={}, revisions=[])
        d.require(catalog['app_key'] == key and catalog['platform'] == b['platform']
                  and catalog['package'] == b['package'], 'App 代码已被其他平台或包名使用')
        if catalog['revisions'] and 'synthetic' not in catalog:
            first = s.private_path(library, catalog['revisions'][0]['path'])
            catalog['synthetic'] = load_book(first)['synthetic']
        d.require(catalog.setdefault('synthetic', b['synthetic']) == b['synthetic'],
                  '合成演练与正式研究请分库保存')
        relative = Path('versions', component(b['version']), s.label(b['run_id']))
        dest = s.private_path(library, relative)
        fingerprint = catalogue.signature(data)
        previous = next((r for r in catalog['revisions'] if r['path'] == relative.as_posix()), None)
        if previous:
            d.require(previous['input'] == fingerprint, '该修订已冻结，请换新 run_id 并关联上一版')
            checked = verify(dest)
            d.require(checked['digest'] == previous['digest'], '目录和冻结版本摘要不一致')
            history.render(library, catalog, b['app'])
            return dict(entry=str(dest/'index.html'), reused=True, **checked)
        if b['changes'] and not data['history'].get('legacy'):
            d.require(any(r['digest'] == b['changes']['previous_digest'] for r in catalog['revisions']),
                      '当前资料库不含指定的上一版')
        dest.parent.mkdir(mode=0o700, exist_ok=True, parents=True)
        before = len(catalog['assets'])
        copy_assets(root, library, dest, b, catalog['assets'])
        with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
            temp = Path(tmp)/'result'
            temp.mkdir(mode=0o700)
            write_book(temp, b)
            if dest.exists():
                d.require(load_book(dest)['digest'] == b['digest'], '发现未登记的其他修订，拒绝覆盖')
            else:
                temp.rename(dest)
        verification = verify(dest)
        catalog['revisions'].append(dict(path=relative.as_posix(), input=fingerprint,
                                         digest=b['digest'], version=b['version'], role=b['role'],
                                         condition=b['condition'], run_id=b['run_id']))
        history.append(catalog, b, relative.as_posix())
        s.put(path, catalog)
        history.render(library, catalog, b['app'])
        return dict(entry=str(dest/'index.html'), result=b['audit']['result'], reused=False,
                    new_images=len(catalog['assets'])-before, **verification)


def portable_index(book, out, reviewed_digest):
    """Index-only export, no upload. Human review of text is still required."""
    b = load_book(book)
    d.require(b['digest'] == reviewed_digest, '请核对本版文字与公开范围后给出匹配的完整 digest')
    d.require(not out.exists(), '目标目录已存在')
    b['original_digest'] = b['digest']
    b['storage'] = 'index'
    for item in b['media'].values():
        item['file'] = ''
        item.pop('original_path', None)
    out.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        folder = Path(tmp)/'result'
        folder.mkdir()
        write_book(folder, b)
        # JSON Lines are local convenience files. The portable JSON and CSV contain the same rows.
        for path in folder.glob('*.jsonl'):
            path.unlink()
        for name in ('manifest.json', 'SHA256SUMS'):
            (folder/name).unlink()
        manifest(folder, b)
        folder.rename(out)
    return dict(out=str(out), published=False, warning='此包仍含文字，核对后按目标仓库规则另行同步',
                **verify(out))


def find(book, query, limit=5):
    b = load_book(book)
    terms = query.casefold().strip().split()
    d.require(terms and 0 < limit <= 100, '输入查询关键词和 1–100 的条数')
    links = page_index(b)
    matches = []
    for kind in ('features', 'pages'):
        for uid, item in b[kind].items():
            labels = [uid, item['name'], *item.get('aliases', []), *item.get('regions', []),
                      item.get('domain', ''), item.get('goal', '')]
            key = ' '.join(labels).casefold()
            if not all(t in key for t in terms):
                continue
            rank = 0 if query.casefold() in (uid.casefold(), item['name'].casefold()) else 1
            if kind == 'pages':
                ref = links[uid]
                def names(ids):
                    return {p: b['pages'][p]['name'] for p in ids}
                record = dict(type='page', id=uid, name=item['name'], module=b['modules'][item['module']],
                              parents=names(item['parents']), children=names(ref['children'][:24]),
                              regions=item['regions'], states=item['states'][:8],
                              evidence=item['evidence'][:5], features=item['features'][:10],
                              totals=dict(children=len(ref['children']), states=len(item['states']),
                                          evidence=len(item['evidence']), features=len(item['features']),
                                          incoming=len(ref['incoming'])),
                              incoming=[b['edges'][e] for e in ref['incoming'][:3]])
            else:
                record = dict(type='business', id=uid, name=item['name'], status=item['status'],
                              goal=item['goal'], next=item['next'], prior=item.get('prior'),
                              branch=item.get('note'), observed_refs=item.get('observed_refs', []),
                              cases_total=len(item['cases']),
                              cases=[dict(id=c['id'], actual=c['name'], state=c['state'],
                                          proof=c['proof'], evidence=c['evidence'][:5],
                                          evidence_total=len(c['evidence']),
                                          search_evidence=c.get('search_evidence', [])[:5],
                                          route_evidence=c.get('route_evidence', [])[:8],
                                          route_total=len(c.get('route_evidence', [])),
                                          flow=c['flow'], alternatives=c.get('alternatives', []),
                                          observation=c['observation'][:240]) for c in item['cases'][:6]])
            matches.append((rank, uid, record))
    return dict(app=b['app'], revision=b['run_id'], version=b['version'], role=b['role'],
                condition=b['condition'], total=len(matches), matches_truncated=len(matches)>limit,
                note='摘要限制展示数量。核对 totals 与返回条数，全部记录见 kb.json、cases.csv 和 evidence.csv。',
                results=[r for _, _, r in sorted(matches, key=lambda m: m[:2])[:limit]])


def route(book, source, target, budget, recorded_only=False):
    data = load_book(book)
    if recorded_only:
        d.require(data.get('event_policy') == 'required', '此批没有现场事件回执')
        d.require(all(edge.get('event') for edge in data['edges'].values()), '存在无事件回执的边')
    return routes.calculate(data, source, target, budget, recorded_only=recorded_only)


def commands(sub):
    p = sub.add_parser('preview', help='只读转换历史 snapshot.json，图像保留在原位')
    p.add_argument('snapshot', type=Path)
    for name in ('media-root', 'out', 'coverage'):
        p.add_argument('--'+name, type=Path, required=name != 'coverage')
    p.add_argument('--branches', type=Path, help='同批补充分支表，按 ID、名称、结果、证据读取')
    p.add_argument('--historical', type=Path, help='历史特色入口表，仅展示旧批次编号')
    p.add_argument('--prior-label', help='历史特色记录的原批次和修订号')
    p.add_argument('--app-key', required=True)
    p.add_argument('--condition', required=True)
    p.set_defaults(fn=preview)
    p = sub.add_parser('freeze', help='固化知识库、双视图与覆盖报告')
    p.add_argument('root', type=Path)
    p.add_argument('library', type=Path)
    p.set_defaults(fn=freeze)
    for name, method, description in (
            ('find', find, '按编号或名称查页面或业务'),
            ('route', route, '查询最短路线、最长简单路线和实走极值'),
            ('verify', verify, '验收知识库或竞品报告及所含原图'),
            ('pack-index', portable_index, '输出已审文字的无图归档，不上传')):
        p = sub.add_parser(name, help=description)
        p.add_argument('book', type=Path)
        p.set_defaults(fn=method)
        if name == 'find':
            p.add_argument('--brief', dest='project', action='store_const', const=brief.find,
                           help='省略空的可选字段，保留数量与截断标记')
            p.add_argument('query')
            p.add_argument('--limit', type=int, default=5)
        elif name == 'route':
            view = p.add_mutually_exclusive_group()
            view.add_argument('--brief', dest='project', action='store_const', const=brief.route,
                              help='相同路线共用 paths 记录，保留实走和推导的区别')
            view.add_argument('--observed', dest='project', action='store_const', const=brief.observed,
                              help='仅取最短和最长实走样本、按顺序排列的截图编号与操作')
            p.add_argument('--recorded-only', action='store_true', help='仅返回有连续事件回执的路径，禁止拼接')
            p.add_argument('--from', dest='source')
            p.add_argument('--to', dest='target', required=True)
            p.add_argument('--budget', type=int, default=50000)
        elif name == 'verify':
            p.add_argument('--media-root', type=Path)
        else:
            p.add_argument('out', type=Path)
            p.add_argument('--reviewed-digest', required=True)
