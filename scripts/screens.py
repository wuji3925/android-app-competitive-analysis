"""Private screenshot archive. No device actions, publishing or automatic masking."""
import argparse
import csv
import hashlib
import html
import io
import os
import re
import struct
import tempfile
import zlib
from pathlib import Path

FIELDS = 'id section task feature branch step page state parent previous action notification file sha256 next'.split()
LABEL = r'[\w\u4e00-\u9fff-]{1,42}'
ID = r'E[1-9][0-9]*'


def check(ok, message):
    if not ok:
        raise ValueError(message)


def dimensions(raw):
    check(raw.startswith(b'\x89PNG\r\n\x1a\n') and raw[12:16] == b'IHDR', '需要真机 PNG')
    i, pixels = 8, False
    while i + 12 <= len(raw):
        length = int.from_bytes(raw[i:i+4], 'big')
        end = i + 8 + length
        check(end+4 <= len(raw) and zlib.crc32(raw[i+4:end]) == int.from_bytes(raw[end:end+4], 'big'),
              'PNG 损坏')
        tag = raw[i+4:i+8]
        pixels |= tag == b'IDAT'
        i = end + 4
        if tag == b'IEND':
            check(i == len(raw) and pixels, 'PNG 内容异常')
            return struct.unpack('>II', raw[16:24])
    raise ValueError('截图不完整')


def prepare(raw, notice):
    w, h = dimensions(raw)
    if notice == 'none':
        return raw
    check(re.fullmatch(r'\d+,\d+,\d+,\d+', notice), '仅接受 none 或确认的通知矩形')
    box = tuple(map(int, notice.split(',')))
    x, y, right, bottom = box
    check(0 <= x < right <= w and 0 <= y < bottom <= h and bottom-y < h/2, '通知范围异常，请复核或重截')
    from PIL import Image
    im = Image.open(io.BytesIO(raw))
    check(im.mode in ('RGB', 'RGBA'), '请重截 RGB/RGBA PNG')
    im.paste((48, 52, 56, 255)[:len(im.mode)], box)
    out = io.BytesIO()
    im.save(out, format='PNG')
    return out.getvalue()


def relative(row):
    stem = '{step}_{page}_{state}_{id}.png'.format(**row)
    return 'screenshots/{section}/{feature}_{task}/{branch}/'.format(**row) + stem


def validate(rows):
    seen, counters, children = {}, {}, {}
    for r in rows:
        uid = r['id']
        check(re.fullmatch(ID, uid) and uid not in seen, '编号重复或无效 '+uid)
        for key in ('section','task','feature','branch','page','state'):
            check(re.fullmatch(LABEL, r[key]) and not r[key].startswith('-'), '不安全的命名 '+key)
        check(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', r['feature']), '功能编号无效')
        check(r['action'].strip() and not re.search(r'[\r\n]|^\s*[=+@-]',r['action']), '缺少有效动作')
        group = tuple(r[k] for k in ('section','feature','task','branch'))
        counters[group] = counters.get(group, 0)+1
        check(r['step'] == f'{counters[group]:04d}' and r['file'] == relative(r), '路径或步骤不符 '+uid)
        check(r['notification']=='none' or re.fullmatch(r'\d+,\d+,\d+,\d+',r['notification']), '缺少通知复核')
        for k in ('parent','previous'):
            check(r[k] in seen or r[k] == '-', '引用缺失或倒置 '+uid+' '+k)
        if r['previous'] != '-':
            children.setdefault(r['previous'], []).append(uid)
        seen[uid] = r
    for uid, r in seen.items():
        r['next'] = ' '.join(children.get(uid, []))


def outputs(rows):
    validate(rows)
    buf = io.StringIO()
    writer = csv.DictWriter(buf, FIELDS, lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    cards = []
    def links(value):
        return ' '.join(f'<a href="#{v}">{v}</a>' if v != '-' else '—' for v in value.split()) or '—'
    for r in rows:
        a = {k:html.escape(v) for k,v in r.items()}
        cards.append(('<article id="{id}"><h3>{section} › {task} · {feature}</h3>'
                      '<p>{branch} / {step} · {id}</p><a href="{file}"><img loading="lazy" src="{file}" alt="{page}"></a>'
                      '<h3>{page} · {state}</h3><p>{action}</p>').format(**a)
                     + '上级 '+links(r['parent'])+'　前图 '+links(r['previous'])+'　后图 '+links(r['next'])+'</article>')
    page = ('<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">'
            '<title>截图路径</title><style>body{font:15px system-ui;background:#f0f4fa;color:#183451}'
            'main{display:grid;grid-template-columns:repeat(auto-fill,minmax(285px,1fr));gap:14px}'
            'article{padding:16px;background:white;border-radius:16px;overflow-wrap:anywhere}'
            'article:target{outline:3px solid #008779}img{width:100%;height:340px;object-fit:contain}'
            'a{color:#006859}</style><h2>截图路径 · 点击编号跳转</h2><main>'+''.join(cards)+'</main>')
    return {'screen-map.csv':buf.getvalue().encode('utf-8-sig'), 'screen-map.html':page.encode()}


def load(root, full=True):
    index = root/'screen-map.csv'
    if not index.exists():
        check(not (root/'screen-map.html').exists() and not any((root/'screenshots').rglob('*.png')),
              '已有截图缺少路径表，请单独建批次或先核对索引')
        return []
    with index.open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    for name, raw in outputs(rows).items():
        # A whole-file LF -> CRLF Git checkout is reversible. No mixed endings,
        # other rewrites, manifest changes, or differences in PNG bytes allowed.
        actual = (root/name).read_bytes()
        check(actual == raw or (b'\r' not in raw and actual == raw.replace(b'\n', b'\r\n')),
              '索引不一致 '+name)
    check({p.relative_to(root).as_posix() for p in (root/'screenshots').rglob('*.png')} ==
          {r['file'] for r in rows}, '有漏图或未登记图片')
    for r in rows:
        path = root/r['file']
        check(root.resolve() in path.resolve().parents, '文件越界')
        if full:
            check(hashlib.sha256(path.read_bytes()).hexdigest()==r['sha256'], '摘要不符 '+r['id'])
    return rows


def add(root, source, **info):
    root.mkdir(exist_ok=True, parents=True, mode=0o700)
    with (root/'.screen-lock').open('x') as lock:
        try:
            rows = load(root, False)
            raw = prepare(source.read_bytes(), info['notification'])
            n = sum(all(r[k]==info[k] for k in ('section','feature','task','branch')) for r in rows)+1
            row = dict(info, step=f'{n:04d}', sha256=hashlib.sha256(raw).hexdigest())
            row['file'] = relative(row)
            files = outputs(rows+[row])
            dest = root/row['file']
            check(root.resolve() in dest.resolve().parents, '路径越界')
            dest.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            with dest.open('xb') as f:
                f.write(raw)
            for name, content in files.items():
                with tempfile.NamedTemporaryFile(dir=root, delete=False) as f:
                    f.write(content)
                os.replace(f.name, root/name)
            return row
        finally:
            # Windows disallows removing a lock while our file handle is still open.
            lock.close()
            Path(lock.name).unlink()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('verify')
    capture = sub.add_parser('add')
    capture.add_argument('source', type=Path)
    for key in FIELDS[:12]:
        if key != 'step':
            capture.add_argument('--'+key, required=True)
    args = vars(parser.parse_args())
    root = args.pop('folder')
    if args.pop('command') == 'verify':
        check((root/'screen-map.csv').is_file(), '无截图索引')
        print(len(load(root)), 'screens OK')
    else:
        print(add(root, **args)['file'])
