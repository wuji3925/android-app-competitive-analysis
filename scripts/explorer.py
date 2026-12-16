"""Read-only local views generated from one audited snapshot."""
import html
import json
import sqlite3
from pathlib import Path
from urllib.parse import quote

STYLE = """
*{box-sizing:border-box}body{margin:auto;max-width:1180px;padding:32px 5%;background:#f4f6fa;
color:#152838;font:16px/1.6 system-ui}a{color:#075a72;text-underline-offset:4px}
header,section,details{background:white;padding:1rem 1.4rem;border-radius:14px;margin-bottom:14px}
header{background:#103547;color:#fff}nav{display:flex;gap:1rem;flex-wrap:wrap;margin:20px 0}
h1,h2{margin:0 0 .6rem}small,summary{font-weight:600}summary{cursor:pointer}
section{overflow:auto}table{width:100%;border-collapse:collapse}td,th{padding:9px;text-align:left;
border-bottom:1px solid #ddd}th{white-space:nowrap}tr:target,details:target{background:#fff3c4}
img{max-height:380px;max-width:100%;display:block}article{display:flex;flex-wrap:wrap;gap:16px}
figure{margin:0}p,td,summary{overflow-wrap:anywhere}input{padding:.8rem;width:100%;font-size:inherit}
"""


def esc(s):
    return html.escape(str(s))


def table(head, rows):
    return ('<table><tr>' + ''.join(f'<th>{h}</th>' for h in head.split()) +
            '</tr>' + ''.join('<tr>' + ''.join(f'<td>{esc(v)}</td>' for v in row)
                              + '</tr>' for row in rows) + '</table>')


def viewer(data, report):
    ev = {e['id']: e for e in data['evidence']}
    states = {s['id']: s for s in data['states']}
    pages = {p['id']: p for p in data['pages']}
    entries = {e['id']: e for e in data['entries']}

    def state(uid):
        if not uid:
            return '尚无实证页面'
        s = states[uid]
        return f"{pages[s['page']]['name']} / {s['name']} ({uid})"

    def images(refs):
        return '<article>' + ''.join(
            f'<figure><a href="../{quote(ev[e]["file"])}"><img loading="lazy" '
            f'alt="{esc(e)}" src="../{quote(ev[e]["file"])}"></a>'
            f'<figcaption>{esc(e)} · {esc(ev[e]["source"])}</figcaption></figure>'
            for e in refs if ev[e]['kind'] == 'screen') + '</article>'

    verified = report['verification']
    checks = report['metrics']['行业核查']
    parts = ['<!doctype html><html lang="zh"><meta charset="utf-8"><link rel="icon" href="data:,">'
             '<meta name="viewport" content="width=device-width,initial-scale=1">'
             f'<title>{esc(data["app"])} · App Explorer</title><style>{STYLE}</style>'
             '<header><small>APP EXPLORER　/　本地研究档案</small>'
             f'<h1>{esc(data["app"])} · {esc(report["result"])}</h1>'
             f'{esc(data["version"])}　{esc(data["role"])}　'
             f'{len(pages)} 个页面　{len(data["functions"])} 个功能案例　'
             f'{len(report["gaps"])} 项待复核</header>',
             '<nav><a href="#audit">覆盖</a><a href="#features">功能案例</a>'
             '<a href="#ia">导航与截图</a><a href="#graph">状态跳转</a>'
             '<a href="#flows">核心流程</a><a href="#gaps">补测</a></nav>',
             '<section id="audit"><h2>已知范围</h2>',
             f'<p><b>行业项已处置 {checks["n"]}/{checks["total"]}　'
             f'功能案例已核验 {verified["n"]}/{verified["total"]}</b><br>'
             '缺少条件可以登记处置，仍须补证才能核验功能。分母为零时暂无可计算结果。</p>',
             table('指标 达标数 分母 实际 参考目标', [
                 (k, m['n'], m['total'], '—' if not m['total'] else str(m['percent'])+'%',
                  str(m['target'])+'%') for k, m in report['metrics'].items()]),
             '</section><section id="features"><h2>功能案例</h2>'
             '<input type="search" placeholder="筛选功能、编号、状态或页面" aria-label="筛选功能"></section>']
    for f in data['functions']:
        parts.append(f'<details class="feature"><summary>{esc(f.get("standard") or f["id"])}'
                     f' · {esc(f["name"])}　{esc(f["status"])}</summary>'
                     f'<p>{esc(state(f.get("state")))} · {esc(f["depth"])} / {esc(f["target"])}</p>'
                     f'<p>{esc(f.get("route",""))} {esc(f.get("reason",""))}</p>'
                     f'{images(f.get("evidence", []))}</details>')
    parts.append('<section id="ia"><h2>导航与截图</h2>')
    for module in data['modules']:
        parts.append(f'<h3>{esc(module["name"])}</h3>')
        for uid, page in pages.items():
            if page['module'] != module['id']:
                continue
            parts.append(f'<details><summary>{esc(uid)} · {esc(page["name"])}</summary>')
            for sid, s in states.items():
                if s['page'] == uid:
                    parts.append(f'<p>{esc(s["name"])} · {esc(s["status"])}</p>')
                    parts.append(images([e for e, r in ev.items() if r.get('state') == sid]))
            parts.append('</details>')
    parts += ['</section><section id="graph"><h2>实际跳转</h2>',
              table('步骤 来源 入口 动作 →目标 反馈', [
                  (t['id'], state(entries[t['entry']]['state']), entries[t['entry']]['name'],
                   t['action'], state(t['to']), t['result']) for t in data['transitions']]),
              '</section><section id="flows"><h2>核心流程</h2>',
              table('任务 实测步骤 状态', [(f['name'], ' → '.join(f.get('path', [])), f['status'])
                                          for f in data['flows']]),
              '</section><section id="gaps"><h2>复查与补测</h2>',
              table('类别 编号 原因 下一步', [(g['group'], g['id'], g['reason'], g['next'])
                                           for g in report['gaps']]),
              '</section><script>document.querySelector("input").oninput=function(){'
              'for(const d of document.querySelectorAll(".feature"))'
              'd.hidden=!d.textContent.toLowerCase().includes(this.value.toLowerCase())'
              '}</script></html>']
    return '\n'.join(parts)


def workbook(tables, path):
    from openpyxl import Workbook
    book = Workbook()
    book.remove(book.active)
    for label, rows in tables.items():
        sheet = book.create_sheet(label)
        keys = list(dict.fromkeys(k for row in rows for k in row))
        sheet.append(keys or ['无记录'])
        for number, row in enumerate(rows, 2):
            for i, key in enumerate(keys, 1):
                value = row.get(key)
                if isinstance(value, (list, dict)):
                    value = json.dumps(value, ensure_ascii=False)
                cell = sheet.cell(number, i, value)
                if isinstance(value, str):
                    cell.data_type = 's'
        sheet.freeze_panes = 'B2'
        sheet.auto_filter.ref = sheet.dimensions
        for column in sheet.columns:
            sheet.column_dimensions[column[0].column_letter].width = 25
    book.save(path)


def export(data, report, root, folder, xlsx=False):
    if Path(folder).name != folder or folder in ('', '.', '..'):
        raise ValueError('导出目录需为新的单层名称')
    dest = root / folder
    dest.mkdir(mode=0o700)
    for name, obj in [('snapshot', data), ('coverage', report)]:
        (dest / (name+'.json')).write_text(json.dumps(obj, ensure_ascii=False, indent=2),
                                          encoding='utf-8')
    page = viewer(data, report)
    if (root / 'screen-map.html').is_file():
        page = page.replace('<nav>', '<nav><a href="../screen-map.html">逐图路径与分支</a>', 1)
    (dest / 'index.html').write_text(page, encoding='utf-8')
    tables = {k: v for k, v in data.items() if isinstance(v, list) and k != 'scope'}
    tables['metrics'] = [dict(name=k, **v) for k, v in report['metrics'].items()]
    tables['verification'] = [report['verification']]
    tables['gaps'] = report['gaps']
    con = sqlite3.connect(dest / 'snapshot.sqlite')
    try:
        with con:
            con.execute('CREATE TABLE records(kind TEXT, seq INTEGER, body TEXT, PRIMARY KEY(kind, seq))')
            for kind, rows in tables.items():
                con.executemany('INSERT INTO records VALUES(?,?,?)', [
                    (kind, i, json.dumps(row, ensure_ascii=False)) for i, row in enumerate(rows)])
            con.execute('CREATE TABLE metadata(body TEXT)')
            con.execute('INSERT INTO metadata VALUES(?)', (json.dumps({
                k: v for k, v in data.items() if k not in tables}, ensure_ascii=False),))
    finally:
        con.close()
    if xlsx:
        workbook(tables, dest / 'inventory.xlsx')
