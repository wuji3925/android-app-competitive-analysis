"""Offline review queues. Never transfer evidence between controls or infer clicks."""
from collections import Counter, defaultdict
from pathlib import Path
import tempfile

if __package__:
    from . import discovery as d, knowledge, scope_audit as audit, session
else:
    import discovery as d
    import knowledge
    import scope_audit as audit
    import session


def commands(sub):
    p = sub.add_parser('revisit', help='按页面、标签和风险整理复读队列，保留每个状态和原编号')
    p.add_argument('book', type=Path)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--media-root', type=Path)
    p.set_defaults(fn=export)


def group_controls(book):
    """Match exact labels only inside one book+page and one risk class. Never collapse IDs."""
    buckets = defaultdict(list)
    for row in audit.control_audit(book):
        uid, state, name, status, risk, refs, reason, _, guard, why, prior = row
        item = book['controls'][uid]
        if status == d.NA:
            continue
        found = status == d.FULL and not item.get('unmapped', False) and not item.get('safety_stop')
        page = book['states'][state]['page']
        if found:
            level = '已有本状态实证'
        elif guard == '禁止自动点按' or status in (*d.UNAVAILABLE, d.FAILED):
            level = '停在入口'
        else:
            level = '先核原件'
        # Keep high-risk records separate even when another state shares the same text.
        buckets[(page, name, risk, guard)].append(dict(id=uid, state=state, refs=refs, result=level,
            original=status, reason=why or reason or '', receipts=prior))
    groups = []
    for (page,name,risk,guard), entries in buckets.items():
        need = [x for x in entries if x['result'] != '已有本状态实证']
        observed = [x for x in entries if x['result'] == '已有本状态实证']
        if not need:
            phase = '仅有已核项'
        elif guard == '禁止自动点按' or any(x['result']=='停在入口' for x in need):
            phase = '停在入口'
        elif observed:
            phase = '同名异态待核'
        else:
            phase = '先核原件'
        groups.append(dict(page=page, name=name, risk=risk, restriction=guard, phase=phase,
                           entries=entries, pending=len(need), observed=len(observed)))
    order = ['同名异态待核','先核原件','停在入口','仅有已核项']
    return sorted(groups, key=lambda x:(order.index(x['phase']),-x['pending'],x['page'],x['name']))


def anchors(book):
    """Use structural parent, actual recorded predecessor and successor separately."""
    after = defaultdict(list)
    edges = defaultdict(list)
    task = defaultdict(list)
    for key,row in book['media'].items():
        prev = row.get('previous')
        if prev in book['media']:
            after[prev].append(key)
    for edge in book['edges'].values():
        if not edge.get('cut') and not edge.get('safety_stop'):
            edges[(edge['before'],edge['after'])].append(edge['id'])
    for item in book['features'].values():
        for c in item['cases']:
            for ref in dict.fromkeys(c['evidence']+c.get('route_evidence',[])):
                task[ref].append(c['id'])
    for key,row in book['media'].items():
        prev = row.get('previous')
        yield (key,book['states'][row['state']]['page'],row['state'],row.get('parent'),prev,
               after[key],edges[prev,key],row.get('event'),task[key],row.get('time'),row.get('sha256'))


def page_checks(book, groups):
    cells = defaultdict(list)
    for uid, _, key, status, *_ in audit.page_rows(book):
        cells[uid].append((key,status))
    pending = Counter()
    for row in groups:
        pending[row['page']] += row['pending']
    for uid,page in book['pages'].items():
        done = [k for k,v in cells[uid] if v == 'verified']
        other = [k+'·'+v for k,v in cells[uid] if v != 'verified']
        yield (uid,page['name'],page.get('parents', []),len(page['states']),len(page['evidence']),
               pending[uid],done,other,page['evidence'])


def export(book, out, media_root=None):
    d.require(not out.exists() and book.resolve() not in out.resolve().parents,
              '请在冻结包外使用新目录')
    verified = knowledge.verify(book,media_root)
    d.require('verified_images' in verified and not verified['index_only'], '需要有原图的单品资料包')
    b = knowledge.load_book(book)
    d.require(b['digest']==verified['digest'] and not b['legacy'] and b.get('controls'),
              '缺可核原件或本批独立控件记录，无法汇总')
    groups = group_controls(b)
    ids = [e['id'] for g in groups for e in g['entries']]
    eligible = {uid for uid,x in b['controls'].items() if x['status'] != d.NA}
    d.require(set(ids)==eligible and len(ids)==len(eligible), '适用控件不能重复或消失')
    pages = list(page_checks(b,groups))
    visits = list(anchors(b))
    summary = dict(app=b['app'], version=b['version'], run_id=b['run_id'], digest=b['digest'],
                   synthetic=b['synthetic'], controls=len(ids), excluded=len(b['controls'])-len(ids),
                   labels=len(groups), controls_by_stage=dict(Counter(
                        e['result'] for g in groups for e in g['entries'])),
                   groups_by_stage=dict(Counter(g['phase'] for g in groups)),
                   pending=sum(g['pending'] for g in groups), pages=len(pages), frames=len(visits),
                   note='同名仅方便回查，不共享实证。先核原件不表示可自动操作。跳转边与前后画面单列。')
    out.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        root=Path(tmp)/'out'
        root.mkdir(mode=0o700)
        knowledge.csv_file(root/'labels.csv',
            '页面 同名原文 风险 当前限制 复核顺序 适用 已核 待核 全部原编号 本组已核编号 待核编号'.split(),
            ((g['page'],g['name'],g['risk'],g['restriction'],g['phase'],len(g['entries']),
              g['observed'],g['pending'],[x['id'] for x in g['entries']],
              [x['id'] for x in g['entries'] if x['result']=='已有本状态实证'],
              [x['id'] for x in g['entries'] if x['result']!='已有本状态实证']) for g in groups))
        knowledge.csv_file(root/'controls.csv',
            '页面 标签 状态编号 入口编号 原进度 处置 复核限制 依据 原始画面 已有事件'.split(),
            ((g['page'],g['name'],e['state'],e['id'],e['original'],e['result'],g['restriction'],
              e['reason'],e['refs'],e['receipts']) for g in groups for e in g['entries']))
        knowledge.csv_file(root/'page-review.csv',
            '页面 标题 结构上级 状态数 画面数 未核入口 本页有据项 未实测或待核 画面'.split(),pages)
        knowledge.csv_file(root/'frame-map.csv',
            '编号 页面 状态 结构上级画面 实际前帧 后继画面 有效步骤编号 事件编号 关联案例 采集时刻 SHA256'.split(),visits)
        files = {p.name:session.file_sha(p) for p in sorted(root.iterdir())}
        d.save(root/'revisit.json',dict(summary,files=files,groups=groups))
        root.rename(out)
    return summary
