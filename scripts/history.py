"""Cross-version reader. Store pointers by stable ID, never merge graphs or evidence IDs."""
import html
from pathlib import Path
from urllib.parse import urlencode, quote

if __package__:
    from . import discovery as d, session as s
else:
    import discovery as d
    import session as s


def append(catalog, book, path):
    refs = catalog.setdefault('history', {'pages': {}, 'features': {}})
    idx = len(catalog['revisions'])-1
    delta = book.get('changes', {})
    for group in refs:
        indexed = refs[group]
        changes = {uid: status for status, ids in delta.get(group, {}).items() for uid in ids}
        for uid, row in book[group].items():
            status = row.get('status', '页面实见')
            if status in ('范围外', d.TODO) and not row.get('cases'):
                continue
            event = dict(name=row['name'], sample=idx, status=status, delta=changes.get(uid, 'baseline'))
            indexed.setdefault(uid, []).append(event)
    catalog['latest'] = path


def search(folder, query, limit=10):
    catalog = d.read(folder/'catalog.json')
    terms = query.casefold().split()
    d.require(terms and 0 < limit <= 100, '请输入页面或业务及有效返回数量')
    results = []
    for group, table in catalog['history'].items():
        for key, events in table.items():
            labels = ' '.join([key] + [e['name'] for e in events]).casefold()
            if not all(term in labels for term in terms):
                continue
            revisions = []
            for item in reversed(events):
                rev = catalog['revisions'][item['sample']]
                revisions.append(dict(**item, **{k: rev[k] for k in
                                       ('path', 'digest', 'version', 'role', 'condition', 'run_id')}))
            results.append(dict(kind=group, id=key, observations=revisions))
    return dict(app_key=catalog['app_key'], total=len(results), matches=results[:limit],
                note='这里只列历史实见或有明确处置的记录。未复核不能推断删除。查路径请指定单一版本与角色。')


def render(folder, catalog, app):
    esc = html.escape
    links, items = [], []
    revisions = catalog['revisions']
    for i, rev in reversed(list(enumerate(revisions))):
        name = ' · '.join(esc(rev[k]) for k in ('version', 'role', 'condition', 'run_id'))
        links.append(f'<p><a href="{quote(rev["path"])}/index.html">{name} ↗</a></p>')
    for group, table in catalog['history'].items():
        for uid, events in table.items():
            names = ' / '.join(dict.fromkeys(e['name'] for e in reversed(events)))
            category = '页面' if group == 'pages' else '业务'
            rows = []
            for event in reversed(events):
                rev = revisions[event['sample']]
                to = quote(rev['path'])+'/index.html#'+urlencode(dict(tab=group, id=uid))
                line = ' · '.join(esc(v) for v in (rev['version'], rev['role'], rev['condition'],
                                                   rev['run_id'], event['name'], event['status']))
                rows.append(f'<p><a href="{esc(to)}">{line} ↗</a></p>')
            items.append(f'<details><summary>{category}　<b>{esc(names)}</b>　{esc(uid)} · {len(rows)} 批</summary>'
                         + ''.join(rows) + '</details>')
    page = f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline';base-uri 'none'">
<title>{esc(app)} · 版本索引</title>
<style>body{{max-width:920px;margin:40px auto;padding:0 20px;color:#153441;font:16px/1.6 system-ui;overflow-wrap:anywhere}}
a{{color:#00665b;text-underline-offset:.25em}}details{{border-top:1px solid #cadae0;padding:13px 0}}
summary{{cursor:pointer}}input{{padding:12px;border:1px solid #617b88;border-radius:8px;font:inherit;margin:0 0 20px;
width:100%;box-sizing:border-box}}small{{color:#476168}}</style>
<h1>{esc(app)} · 版本索引</h1><p>按归档顺序列出独立批次。只在选定的版本和角色内查询路径。</p>
{''.join(links)}<h2>查页面和业务沿革</h2>
<p>同一稳定编号合并显示。没有本轮记录表示需要核实，不能据此推断功能已下线。</p>
<input type="search" aria-label="检索历史" placeholder="名称、稳定编号、版本或身份"><main>{''.join(items)}</main>
<script>document.querySelector('input').oninput=e=>{{const q=e.target.value.toLowerCase().trim();
for(const el of document.querySelectorAll('details'))el.hidden=!el.textContent.toLowerCase().includes(q);}}</script></html>"""
    s.atomic(folder/'index.html', page.encode())
    index = [f"- [{r['version']} · {r['role']} · {r['run_id']}]({r['path']}/index.html)"
             for r in reversed(revisions)]
    s.atomic(folder/'README.md', ('# '+app+' · 单品知识库\n\n[版本与页面沿革](index.html)\n\n'
                                  + '\n'.join(index)+'\n').encode())


def commands(sub):
    p = sub.add_parser('history', help='用稳定编号检索单 App 历次版本、身份及证据包')
    p.add_argument('folder', type=Path)
    p.add_argument('query')
    p.add_argument('--limit', type=int, default=10)
    p.set_defaults(fn=search)
