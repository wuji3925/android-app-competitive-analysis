"""Portable, script-free brief and evidence appendix. No source images or absolute paths."""
import html
import re
from pathlib import Path

if __package__:
    from . import discovery as d, knowledge, session as s
else:
    import discovery as d
    import knowledge
    import session as s


def h(v):
    return html.escape(str(v), quote=True)


def plain(v):
    return ' '.join(str(v).split())


def md(value):
    return re.sub(r'([\\\[\]()*_!#|`])', r'\\\1', html.escape(plain(value)))


def anchor(feature):
    return 'item-' + feature.encode('utf-8').hex()


def header(result, detail=False):
    css = Path(__file__).with_suffix('.css').read_text(encoding='utf-8')
    label = '证据明细' if detail else '决策简报'
    link, title = ('management.html', '返回简报') if detail else ('details.html', '查看证据明细')
    apps = '　/　'.join(h(app['app']) for app in result['inputs'].values())
    marker = '<strong>演示数据 · 非实测</strong>' if result['synthetic'] else '固定样本 · 离线分析'
    if result.get('images'):
        marker += '　·　含原图，仅供授权范围'
    return f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none';style-src 'unsafe-inline';img-src data:;base-uri 'none';form-action 'none'">
<link rel="icon" href="data:,"><title>{h(result['question'])} · {label}</title><style>{css}</style></head>
<body class="{'detail' if detail else 'brief'}"><main>
<header><b>产品研究　/　{label}</b><span>{marker}</span><a href="{link}">{title} ↗</a></header>
<div class="apps">{apps}</div><h1>{h(result['question'])}</h1>"""


def context(result):
    primary = result['primary']
    title = '主 App 为' + result['inputs'][primary]['app'] if primary else '平行比较，未指定主 App'
    scope = result.get('scope_counts')
    if scope is not None:
        base = f"共同任务 {scope['shared']} 项，按任务与品牌配对计数。"
        if scope['specific']:
            base += f"另有 {scope['specific']} 项品牌补充记录，未计入下列配对。"
    else:
        base = f"共 {len(result['matrix'])} 项业务，按业务与品牌配对计数。"
    return title+'。'+base+'只在同条件、同起终点时列实走步数。耗时、成功率与满意度须另测。'


def stats(result):
    counts = result.get('scope_counts', {}).get('pairs', result['counts'])
    return [(name, counts.get(name, 0)) for name in ('可直接比较', '仅限已见维度', '证据不足')]


def evidence(item, result, full=False):
    def fmt(key, refs):
        b = result['inputs'][key]
        seen = ' '.join(refs if full or len(refs) <= 4 else [refs[0], '…', refs[-1]])
        return f"{key} / {b['run_id']} · {seen}"
    main = '　|　'.join(fmt(k, v) for k, v in item['evidence'].items())
    support = item.get('support') or {}
    if full and support:
        main += '　' + '　'.join('旁证 '+uid+' · '+' / '.join(fmt(k,v) for k,v in rows.items())
                                  for uid,rows in support.items())
    elif support:
        main += f'　另有 {len(support)} 项旁证见明细'
    return main


def note_html(item, index, result, detail):
    prefix = '' if detail else 'details.html'
    href = prefix+'#'+anchor(item['feature'])
    label = f"优先级 {item['priority']} · " if 'reviewer' in item else '待评审 · '
    extra = (f"<p><b>取舍</b>{h(item['tradeoff'])}</p>" if detail else '')
    lines = []
    for key, path in item.get('routes', {}).items():
        names = [path['start']] + path['actions']
        chain = ' → '.join(h(n) for n in names[:5])
        if len(names) > 5:
            chain += ' → … → ' + h(path['end'])
        lines.append(f'<div class="route"><b>{h(result["inputs"][key]["app"])}</b>'
                     f'<span>{chain}</span><strong>{path["steps"]} 步</strong></div>')
    if item.get('limitation'):
        extra += f'<p class="limited">{h(item["limitation"])}</p>'
    if detail:
        extra += '<p><b>来源</b>' + h(item.get('reviewer', '按同条件记录自动提炼，待产品评议')) + '</p>'
    return f"""<article>
<div class="num">{index:02}</div><div>
<div class="kicker">{label}{h(item['dimension'])}　/　{h(item['title'])}</div>
<h2>{h(item['observation'])}</h2>
{''.join(lines)}
<p><b>解读</b>{h(item['impact'])}</p>
<p><b>建议</b>{h(item['proposal'])}</p><p><b>验证</b>{h(item['validation'])}</p>
{extra}<a class="ref" href="{href}">{h(evidence(item, result, detail))} ↗</a></div></article>"""


def next_step(result):
    plan = next((r['retest'] for r in result.get('leadership',[]) if r.get('retest')), None)
    if plan:
        return plan
    if not result['retest']:
        return '扩充同条件任务样本，验证首次完成、回访与操作失误。'
    specific = {r['id'] for r in result['matrix'] if r.get('app_specific')}
    joint = [g for g in result['retest'] if g['feature'] not in specific]
    if not joint:
        return '复核品牌补充项的业务含义，确认存在共同目标后再配对。'
    item = next((g for g in joint if '缺少本批' in g['reason']), joint[0])
    row = next(r for r in result['matrix'] if r['id'] == item['feature'])
    actions = list(dict.fromkeys(r for r in item['next'] if r))
    return f"先复核{row['name']}。{item['reason']}。" + '。'.join(actions[:2])


def brief(result):
    out = [header(result)]
    if result['leadership']:
        out.append(f'<p class="decision">{h(result["leadership"][0]["proposal"])}</p>')
    out.extend([f"<p>{h(context(result))}</p>", '<div class="stats">'])
    for name, value in stats(result):
        out.append(f'<span><b>{value}</b>{name}</span>')
    out.append('</div>')
    if not result['leadership']:
        out.append('<h2>暂缓判断产品优劣，优先补齐可比证据。</h2>')
    out.extend(note_html(n, i, result, False) for i, n in enumerate(result['leadership'], 1))
    out.append(f'<aside><b>下一步</b>{h(next_step(result))}</aside>')
    out.append('<footer>样本范围　'+'　·　'.join(h(b['app']+' '+b['version']+' / '+b['role']+
               ' / '+b['condition']) for b in result['inputs'].values())+'</footer>')
    return ''.join(out) + '</main></body></html>'


def markdown(result):
    lines = ['# ' + md(result['question']), '']
    if result['synthetic']:
        lines.extend(['**演示数据，非实测。**', ''])
    if result['leadership']:
        lines.extend(['**' + md(result['leadership'][0]['proposal']) + '**', ''])
    for item in result['inputs'].values():
        lines.append('- ' + ' · '.join(md(item[k]) for k in
                                    ('app', 'version', 'role', 'condition', 'run_id')))
    lines.extend(['', md(context(result)), '', '，'.join(f"{n} {v} 对" for n, v in stats(result)), ''])
    if not result['leadership']:
        lines.append('暂缓判断产品优劣，优先补齐可比证据。\n')
    for i, note in enumerate(result['leadership'], 1):
        lines.extend([f"## {i}. {md(note['title'])} · {md(note['dimension'])}", '',
                      md(note['observation']), '', md(note['impact']), '',
                      '- 建议　' + md(note['proposal']), '- 验证　' + md(note['validation']),
                      '- 取舍　' + md(note['tradeoff'])])
        if note.get('limitation'):
            lines.append('- 限制　' + md(note['limitation']))
        lines.extend(['', f"[{md(evidence(note, result))}](details.html#{anchor(note['feature'])})", ''])
    return '\n'.join(lines + ['## 下一步', '', md(next_step(result)), '',
                             '[证据明细](details.html) · [补测清单](gaps.csv)', ''])


def observations(item, images):
    if not item['cases']:
        return h(('另查 ' + item['prior']) if item.get('prior') else item['detail'])
    parts = []
    for case in item['cases']:
        route = case['path']
        path = ''
        if route:
            for sample in route['samples']:
                chain = ' → '.join([sample['start'], *sample['actions'], sample['end']])
                path += f"<div>{sample['steps']} 步 · {h(chain)}　{h(' '.join(sample['refs']))}</div>"
        references = ' '.join(f'<a href="{h(images[eid])}" target="_blank" rel="noopener">{h(eid)}</a>'
                              if eid in images else h(eid) for eid in case['refs'])
        status = ' · '.join([case['id'], case['name'], case['status']])
        follow = '' if case['verified'] or case['status'] == d.NA else (
            f"<div>待补　{h(case.get('next', '核对条件'))}</div>")
        parts.append(f"<p><b>{h(status)}</b>{h(case['observation'])}</p>{path}{follow}"
                     f"<small>{h(' / '.join(case['pages']))}　·　{references}"
                     f"　·　{h('、'.join(case['dates']))}　·　{h(case['proof'])}</small>")
    return ''.join(parts)


def details(result):
    parts = [header(result, True), f'<p>{h(context(result))}</p>', '<h2>固定输入</h2>']
    for key, row in result['inputs'].items():
        scope = ' / '.join(h(row[k]) for k in ('app', 'platform', 'version', 'role', 'condition', 'run_id'))
        parts.append(f'<p><b>{h(key)}</b>{scope}<br><code>{h(row["digest"])}</code></p>')
    tip = '点击画面编号查看完整原图。' if result.get('images') else '在对应版本的 evidence.csv 按编号查图。'
    parts.append('<p>' + tip + '候选、受限和上版材料不证明产品缺失。'
                 '只有同条件、同起终点和连续前后帧才比较操作数。等待与自动跳转计零。</p>')
    parts.append('<nav><a href="matrix.csv">下载矩阵</a><a href="gaps.csv">补测清单</a>'
                 '<a href="report.json">完整数据</a></nav><h2>观察与建议</h2>')
    parts.extend(note_html(n, i, result, True) for i, n in enumerate(result['recommendations'], 1))
    if not result['recommendations']:
        parts.append('<p>暂缓判断产品优劣，补证后重新评议。</p>')
    parts.append('<h2>逐项比较</h2><nav>')
    for row in result['matrix']:
        parts.append(f'<a href="#{anchor(row["id"])}">{h(row["name"])}</a>')
    parts.append('</nav>')
    for row in result['matrix']:
        parts.append(f'<section id="{anchor(row["id"])}"><small>{h(row["domain"])}　/　{h(row["id"])}</small>'
                     f'<h2>{h(row["name"])}</h2><p>{h(row["goal"])}</p>')
        for key, item in row['items'].items():
            if row.get('app_specific') and item['status'] == '未在该包登记':
                continue
            parts.append(f'<div class="sample"><b>{h(key)}　·　{h(item["status"])}</b>'
                         f'<div>{observations(item, result.get("images", {}).get(key, {}))}</div></div>')
        if row.get('app_specific'):
            parts.append('<p>品牌补充记录，未纳入共同任务的配对。其他应用需另行确认。</p>')
        for record in ([] if row.get('app_specific') else row['pairs']):
            parts.append('<p><b>' + h(' / '.join([record['left'], record['right'], record['level']]))
                         + '</b>' + h(record['why']) + '</p>')
        parts.append('<a href="#">回到开头 ↑</a></section>')
    return ''.join(parts) + '</main></body></html>'


def export(folder, result):
    d.save(folder/'report.json', result)
    for name, method in [('management.html', brief), ('management.md', markdown), ('details.html', details)]:
        (folder/name).write_text(method(result), encoding='utf-8')
    keys = result['inputs'].keys()
    kind = {r['id']: '品牌补充' if r.get('app_specific') else '共同任务' for r in result['matrix']}
    knowledge.csv_file(folder/'matrix.csv', ('业务 ID', '领域', '项目', '目标',
                       *[label for k in keys for label in (k+' 结论', k+' 本批证据')], '比较依据', '口径'),
                       ((r['id'], r['domain'], r['name'], r['goal'],
                         *[v for k in keys for v in (r['items'][k]['status'], r['items'][k]['refs'])],
                         ' / '.join(f"{p['left']}–{p['right']} {p['level']} {p['why']}" for p in r['pairs']),
                         kind[r['id']])
                        for r in result['matrix']))
    knowledge.csv_file(folder/'gaps.csv', ('业务 ID', '双方', '原因', '左侧补证', '右侧补证', '口径'),
                       ((g['feature'], g['apps'], g['reason'], *g['next'], kind[g['feature']])
                        for g in result['retest']))
    files = {pick.name: s.file_sha(pick) for pick in sorted(folder.iterdir())}
    d.save(folder/'manifest.json', dict(schema=result['schema'], inputs=result['inputs'], files=files))
    (folder/'SHA256SUMS').write_text(''.join(f'{s.file_sha(p)}  {p.name}\n'
                                           for p in sorted(folder.iterdir())), encoding='utf-8')
