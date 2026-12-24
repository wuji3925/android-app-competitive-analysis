"""Plan private evidence packets. Deduplicate observations, never visits, reviews or events."""
import hashlib
from pathlib import Path

if __package__:
    from . import discovery as d, motion, preflight, screens, session
else:
    import discovery as d
    import motion
    import preflight
    import screens
    import session

SCOPE = 'app_key platform package version role condition run_id catalog model recipe policy'.split()


def nonempty(text):
    return isinstance(text, str) and bool(text.strip())


def scope_key(spec):
    scope = spec['scope']
    d.require(spec['schema'] == 'evidence-input/1' and type(scope.get('synthetic')) is bool
              and all(nonempty(scope[k]) for k in SCOPE), '缺少固定采集条件、模型、目录或审核策略')
    d.require(isinstance(spec['frames'], list) and spec['frames'], '需要完整的逐帧输入清单')
    return preflight.signature(dict(schema=spec['schema'], scope=scope, band=spec.get('band')))


def frames(manifest, cues=False):
    """Only read names from the local manifest. Neither file names nor text go into packets."""
    spec = d.read(manifest)
    scope = scope_key(spec)
    previous, prev_pixels, ids = None, None, set()
    for item in spec['frames']:
        uid = session.label(item['id'])
        d.require(uid not in ids and nonempty(item['context']) and type(item['break_before']) is bool,
                  '重复编号、缺少子批次或断点标记 ' + uid)
        ids.add(uid)
        if item['break_before'] or previous and previous['context'] != item['context']:
            previous = prev_pixels = None
        out = dict(id=uid, context=item['context'], before=previous['id'] if previous else None)
        if item.get('allowed') is not True or item.get('overlay') != 'none':
            previous = prev_pixels = None
            yield dict(out, before=None, status='hold')
            continue
        file = session.private_path(manifest.parent, item['file'])
        raw = file.read_bytes()
        screens.dimensions(raw)
        sha = hashlib.sha256(raw).hexdigest()
        d.require(sha == item['sha256'], '原图摘要不一致 ' + uid)
        band = spec.get('band') if item.get('bar_checked') is True else None
        pixels = motion.describe(raw, band, cues) if band or cues else {}
        match = ['status', pixels['surface']] if band else ['bytes', sha]
        key = preflight.signature([scope, item['context'], match])
        out.update(sha256=sha, key=key, size=len(raw), status='eligible')
        if previous:
            if previous['sha256'] == sha:
                out['same'] = 'bytes'
            elif previous['key'] == key:
                out['same'] = 'status'
            elif cues:
                out['change'] = motion.difference(prev_pixels, pixels)
        previous, prev_pixels = out, pixels
        yield out


def remember(manifest, observations, out):
    """Normalize visual facts from a completed job. Do not cache classifications or actions."""
    lookup = {r['id']: r for r in frames(manifest)}
    cards = {}
    scope = scope_key(d.read(manifest))
    doc = d.read(observations)
    d.require(doc['scope'] == scope and isinstance(doc['rows'], list), '观察与采集条件不匹配')
    for row in doc['rows']:
        d.require(set(row) == {'id', 'sha256', 'page', 'facts', 'reviewed'} and
                  row['reviewed'] is True and all(nonempty(row[k]) and len(row[k]) <= 240
                                                  for k in ('page', 'facts')),
                  '仅保存已核准的短页名与可见事实，动作与结论另记')
        image = lookup[row['id']]
        key = image.get('key')
        d.require(key and row['sha256'] == image['sha256'] and key not in cards,
                  '未获准、重复或错图，请核对原始观察')
        cards[key] = row
    result = dict(schema='visual-cards/1', scope=scope, cards=cards)
    d.save(out, dict(**result, digest=preflight.signature(result)))
    return dict(saved=len(cards), scope=scope)


def load_cards(path, scope, lookup):
    if path is None:
        return {}
    data = d.read(path)
    digest = data.pop('digest')
    d.require(data['schema'] == 'visual-cards/1' and preflight.signature(data) == digest,
              '证据卡损坏，请从原始观察重建')
    if data['scope'] != scope:
        return {}
    result = {}
    for key, row in data['cards'].items():
        source = lookup.get(row['id'], {})
        if source.get('key') == key and source.get('sha256') == row['sha256'] and row['reviewed'] is True:
            result[key] = row
    return result


def packets(manifest, cards=None, limit=24, max_bytes=23500000, visits=48, blind=False, cues=False):
    """Keep every occurrence in temporal order. A packet may need short prior facts as context."""
    d.require(not (blind and cards), '盲测不读取历史证据卡')
    d.require(min(limit, visits, max_bytes) > 0, '请设置正数批次上限')
    scope = scope_key(d.read(manifest))
    rows = list(frames(manifest, cues))
    lookup = session.index(rows)
    saved = load_cards(cards, scope, lookup)
    groups, seen, latest, refs, blocked = [], {}, {}, {}, []
    batch = None
    for row in rows:
        uid = row['id']
        if row['status'] == 'hold':
            blocked.append(uid)
            batch = None
            continue
        key = row['key']
        if key in saved:
            card = saved[key]
            ref = card['id']
            refs[ref] = {k: card[k] for k in ('page', 'facts')}
            route = 'card'
        elif key in seen:
            ref = seen[key]
            route = 'bytes' if row['sha256'] == lookup[ref]['sha256'] else 'status'
        else:
            ref, route = uid, 'image'
            seen[key] = uid
        size = row['size'] if route == 'image' else 0
        d.require(size <= max_bytes, '单张原图超过发送上限，请改用本地核对 ' + uid)
        if (not batch or batch['context'] != row['context'] or len(batch['events']) >= visits or
                batch['bytes'] + size > max_bytes or (size and len(batch['images']) >= limit)):
            batch = dict(context=row['context'], images=[], events=[], bytes=0)
            groups.append(batch)
        if size:
            batch['images'].append(uid)
            batch['bytes'] += size
        event = {k: row[k] for k in ('id', 'before', 'same', 'change') if k in row}
        event.update(ref=ref, route=route)
        if key in latest:
            event['last_seen'] = latest[key]
        latest[key] = uid
        batch['events'].append(event)
    return dict(schema='evidence-plan/1', scope=scope, frames=len(rows), images=len(seen),
                reuse=len(rows)-len(seen)-len(blocked), hold=blocked, cards=refs, packets=groups)


def commands(sub):
    p = sub.add_parser('packets', help='逐帧列出原图与可复用的事实，保留独立访问和断点')
    p.add_argument('manifest', type=Path)
    p.add_argument('--cards', type=Path)
    p.add_argument('--limit', type=int, default=24)
    p.add_argument('--visits', type=int, default=48)
    p.add_argument('--max-bytes', type=int, default=23500000)
    p.add_argument('--blind', action='store_true')
    p.add_argument('--cues', action='store_true', help='用 Pillow 在本机统计位移提示，不判断动作')
    p.set_defaults(fn=packets, compact=True)
    p = sub.add_parser('remember', help='仅保存经核准的观察文字供同条件复用')
    for key in ('manifest', 'observations', 'out'):
        p.add_argument(key, type=Path)
    p.set_defaults(fn=remember, compact=True)
