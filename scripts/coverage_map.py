"""Read-only crosswalk from page checks and individual controls to their original frames."""
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import quote
import json
import os
import tempfile

if __package__:
    from . import discovery as d, knowledge, revisit, scope_audit, session
else:
    import discovery as d
    import knowledge
    import revisit
    import scope_audit
    import session


def commands(sub):
    parser = sub.add_parser('coverage-map', help='按页查看交互证据与缺口，双向核对控件、原件和操作回执')
    parser.add_argument('books', nargs='+', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--media-root', type=Path)
    parser.set_defaults(fn=export)


def grade(topic, status, boundary):
    if status != 'verified':
        return {'blocked': '受阻', 'na': '不适用'}.get(status, '待核')
    if topic in ('垂直滚动', '水平滚动'):
        return {'sample': '局部抽样', 'repeat': '连续重复', 'end': '已见末端'}.get(boundary, '待核')
    return '有实证'


def proof_index(book):
    """Keep successful edges, failed receipts and later discovery of side effects distinct."""
    by_id = defaultdict(list)
    media = book['media']
    events = {e['id']: e for e in book.get('events', [])}
    for edge in book['edges'].values():
        uid = edge['entry']
        control = book['controls'].get(uid)
        if not control or control.get('safety_stop') or edge.get('cut') or edge.get('safety_stop'):
            continue
        a, z = edge['before'], edge['after']
        if (a == z or a not in control['evidence'] or a not in media or z not in media
                or media[a]['state'] != control['state'] or edge['src'] != control['state']
                or media[z]['state'] != edge['dst'] or media[z].get('previous') != a):
            continue
        if book.get('event_policy') == 'required':
            e = events.get(edge.get('event'))
            if (not e or e['phase'] != 'observed' or e.get('entry') != uid
                    or e.get('before') != a or e.get('after') != z
                    or e.get('before_sha') != media[a]['sha256']
                    or e.get('after_sha') != media[z]['sha256']
                    or media[z].get('event') != e['id'] or e.get('kind') != edge['kind']):
                continue
            kind = '现场回执'
        else:
            if not edge.get('log_ref'):
                continue
            kind = '历史日志'
        by_id[uid].append(dict(id=edge['id'], before=a, after=z, via=kind,
                               event=edge.get('event') or edge.get('log_ref'),
                               within=edge['src'] == edge['dst']))
    return by_id


def controls(book):
    groups = revisit.group_controls(book)
    proof = proof_index(book)
    all_ids = set()
    events = {e['id']: e for e in book.get('events', [])}
    for group in groups:
        for x in group['entries']:
            uid = x['id']
            d.require(uid not in all_ids, '复查队列原编号重复 ' + uid)
            all_ids.add(uid)
            record = book['controls'][uid]
            stop = record.get('safety_stop')
            checked = x['result'] == '已有本状态实证'
            stage = '缺对应步骤' if checked and not proof[uid] else x['result']
            attempts = []
            for eid in x['receipts']:
                event = events[eid]
                attempts.append([eid, event['phase'], event['before'], event.get('after')])
            yield dict(id=uid, page=group['page'], name=group['name'], risk=group['risk'],
                       state=x['state'], refs=x['refs'], guard=group['restriction'],
                       phase=group['phase'], stage=stage, source=x['original'], attempts=attempts,
                       reason=x['reason'], stop=stop, steps=proof[uid] if checked else [])
    for uid, entry in book['controls'].items():
        if entry['status'] != d.NA:
            continue
        d.require(uid not in all_ids, '不适用项不能进入适用分母 ' + uid)
        all_ids.add(uid)
        pid = book['states'][entry['state']]['page']
        yield dict(id=uid, page=pid, name=entry['name'], risk=entry.get('risk'),
                   state=entry['state'], refs=entry['evidence'], guard='禁止自动点按',
                   phase='排除', stage='排除', source=d.NA, attempts=[], stop=None,
                   reason=entry.get('reason'), steps=[])
    d.require(all_ids == set(book['controls']), '复查清单与原始控件不一致')


def collect(book, link):
    pages = {pid: dict(id=pid, title=p['name'], frames=p['evidence'], cells=[], controls=[])
             for pid, p in book['pages'].items()}
    loc = {k: book['states'][r['state']]['page'] for k, r in book['media'].items()}
    cells = Counter()
    stages = Counter()
    counts = Counter()
    for pid, _, topic, status, refs, why, how, bound, todo in scope_audit.page_rows(book):
        kind = grade(topic, status, how)
        d.require(all(e in loc for e in refs) and (not refs or any(loc[e] == pid for e in refs)),
                  '检查证据不能脱离原页面 ' + pid)
        cells[kind] += 1
        pages[pid]['cells'].append(dict(topic=topic, grade=kind, refs=refs, status=status,
                                        reason=why, boundary=bound, next=todo))
    for item in controls(book):
        pid = item['page']
        d.require(all(loc.get(e) == pid and book['media'][e]['state'] == item['state']
                      for e in item['refs']), '控件引用与页面状态不符 ' + item['id'])
        stages[item['stage']] += 1
        if item['stage'] != '排除':
            counts['restricted'] += int(item['guard'] == '禁止自动点按')
            counts['stopped'] += int(bool(item['stop']))
            counts['same_state'] += int(any(e['within'] for e in item['steps']))
            counts['supported'] += int(bool(item['steps']))
        pages[pid]['controls'].append(item)
    for page in pages.values():
        d.require([c['topic'] for c in page['cells']] == d.RULES['page_checks']
                  and all(loc[e] == page['id'] for e in page['frames']), '缺检查项或页面引用不全')
    stats = dict(pages=len(pages), frames=len(loc), cells=dict(cells), stages=dict(stages),
                 eligible=len(book['controls'])-stages['排除'], **counts)
    return dict(key=book['app_key'], name=book['app'], version=book['version'],
                run=book['run_id'], digest=book['digest'], synthetic=book['synthetic'],
                href=link, frames=loc, pages=list(pages.values()), stats=stats)


def html(data):
    base = Path(__file__).parent
    css = (base/'coverage_map.css').read_text(encoding='utf-8')
    js = (base/'coverage_map.js').read_text(encoding='utf-8')
    # Never render labels as markup, or link to URLs from a research note.
    body = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
    return f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>逐页核验 · 交互与控件</title>
<style>{css}</style></head><body><main>
<header><a href="#all">逐页核验</a><span>本地只读 · 仅供获准人员</span></header>
<div id="notice"></div><div id="view"></div>
<noscript>需要启用本地脚本。也可直接查阅同目录中的 CSV 文件。</noscript></main>
<script type="application/json" id="source">{body}</script><script>{js}</script></body></html>"""


def export(books, out, media_root=None):
    out = out.resolve()
    d.require(books and not out.exists(), '请指定资料包和全新的独立目录')
    seen = set()
    result = []
    for source in books:
        path = source.resolve()
        d.require(path not in out.parents, '输出目录不能位于冻结包内')
        proof = knowledge.verify(path, media_root)
        d.require('index_only' in proof and not proof['index_only'], '需含可核原件的单品资料包')
        b = knowledge.load_book(path)
        d.require(b['digest'] == proof['digest'] and not b['legacy'] and b['pages']
                  and (path/'index.html').is_file(), '需要当前版的结构化知识库')
        key = (b['app_key'], b['version'], b['run_id'])
        d.require(key not in seen, '输入批次重复，请逐一核对应用、版本和批次')
        seen.add(key)
        d.require(not result or result[0]['synthetic'] == b['synthetic'], '实测与合成演练必须分开')
        link = quote(Path(os.path.relpath(path/'index.html', out)).as_posix(), safe='/')
        result.append(collect(b, link))
    payload = dict(schema='coverage-map/1', topics=d.RULES['page_checks'], books=result)
    info = [{k: item[k] for k in ('key','version','run','digest','synthetic','stats')} for item in result]
    out.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        folder = Path(tmp)/'out'
        folder.mkdir(mode=0o700)
        (folder/'index.html').write_bytes(html(payload).encode('utf-8'))
        knowledge.csv_file(folder/'pages.csv',
            ['应用','版本','批次','页面','标题',*payload['topics'],'控件实证','适用控件','受限控件','排除项'],
            ([b['key'],b['version'],b['run'],p['id'],p['title'],*[c['grade'] for c in p['cells']],
              sum(bool(x['steps']) for x in p['controls']),
              sum(x['stage']!='排除' for x in p['controls']),
              sum(x['stage']!='排除' and x['guard']=='禁止自动点按' for x in p['controls']),
              sum(x['stage']=='排除' for x in p['controls'])]
             for b in result for p in b['pages']))
        knowledge.csv_file(folder/'controls.csv',
            '应用 版本 批次 页面 状态 控件 标签 原始进度 处置 限制 同名组 前帧候选 已核步骤 已核前后帧 同状态编号步骤 记录类型 停用关联'.split(),
            ([b['key'], b['version'], b['run'], p['id'], x['state'], x['id'], x['name'],
              x['source'], x['stage'], x['guard'], x['phase'], x['refs'],
              [e['id'] for e in x['steps']], [e['before']+'→'+e['after'] for e in x['steps']],
              [e['id'] for e in x['steps'] if e['within']], [e['via'] for e in x['steps']],
              (x['stop'] or {}).get('event','')]
             for b in result for p in b['pages'] for x in p['controls']))
        files = {p.name: session.file_sha(p) for p in sorted(folder.iterdir())}
        d.save(folder/'manifest.json', dict(schema=payload['schema'], sources=info, files=files))
        folder.rename(out)
    return dict(entry=str(out/'index.html'), sources=info)
