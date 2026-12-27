"""Single-writer observation log. Keep structural parentage separate from trace order."""
import hashlib
import json
import os
import re
import tempfile
from contextlib import contextmanager
from pathlib import Path

if __package__:
    from . import discovery as d, events, preflight, screens, visual
else:
    import discovery as d
    import events
    import preflight
    import screens
    import visual

KINDS = {'open', 'tab', 'local', 'swipe', 'scroll', 'back', 'wait', 'redirect',
         'retry', 'external', 'inspect'}
NO_STEP = {'wait', 'redirect', 'inspect'}
CONTROL = d.CONTROL


def label(text):
    d.require(isinstance(text, str) and re.fullmatch(r'[\w-]{1,80}', text)
              and not text.startswith('-'), f'编号需为字母、数字、汉字、下划线或连字符 {text!r}')
    return text


def file_sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024*512), b''):
            digest.update(block)
    return digest.hexdigest()


def atomic(path, raw):
    fd, temp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as file:
            file.write(raw)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temp, path)
    finally:
        Path(temp).unlink(missing_ok=True)


def put(path, data):
    atomic(path, (json.dumps(data, ensure_ascii=False, indent=2)+'\n').encode())


def private_path(root, rel):
    target = root / rel
    d.require(not Path(rel).is_absolute() and '..' not in Path(rel).parts
              and root.resolve() in target.resolve().parents, '写入路径越界')
    return target


def index(rows):
    return {r['id']: r for r in rows}


def validate_scope(data):
    contract = data['contract']
    fixed = ('app_key', 'version', 'platform', 'role', 'condition', 'profile', 'scope',
             'run_id', 'package', 'targets', 'preflight', 'history')
    if contract['version'] == 3:
        fixed += ('event_policy', 'status_band')
    else:
        d.require(contract['version'] == 2 and 'event_policy' not in data, '未知采集协议或试图降级')
    payload = {k: data[k] for k in fixed}
    d.require(preflight.signature(payload) == contract['scope_hash'], '原计划或条件已变，请创建关联修订')
    events.validate(data)
    visual.audit(data)
    if contract['version'] == 3:
        d.require(data.get('timeline_hash') == events.timeline(data),
                  '采集时间线有变动，请核实原始证据与操作记录')
    d.require(set(data['targets']) <= index(data['checks']).keys(), '计划核查项缺失')
    expected = initial_plan(data)
    for group, items in expected.items():
        actual = index(data['coverage_plan'].get(group, []))
        d.require(all(all(actual.get(i['id'], {}).get(k) == v for k, v in i.items()
                          if k not in ('status', 'evidence')) for i in items),
                  '预设核查维度被改动 ' + group)


def initial_plan(data):
    """Census for a complete EV inventory. A scope-limited run keeps only its own context."""
    def task(uid, name, **extra):
        return dict(id=uid, name=name, status=d.TODO, evidence=[], **extra)

    if data['profile'] != 'auto' or data['scope']:
        return {'contexts': [task('R1', data['role'])]}
    spec = d.read(d.REF/'automotive/scenarios.json')
    roles = [task('R'+str(n), r['name'], goal=r['focus']) for n, r in enumerate(spec['personas'], 1)]
    if data['role'] not in {r['name'] for r in roles}:
        roles.insert(0, task('R0', data['role']))
    states = [task('O%d-%d' % (i, j), obj+' · '+value)
              for i, (obj, rows) in enumerate(spec['states'].items(), 1)
              for j, value in enumerate(rows, 1)]
    journeys = [task('J'+str(i), j['goal'], goal=j['stop'], candidates=j['path'], role=j['role'])
                for i, j in enumerate(spec['journeys'], 1)]
    return dict(contexts=roles, states=states, journeys=journeys)


def current(root):
    d.require(not (root / '.commit.json').exists(), '待提交记录未恢复，先执行 recover')
    data = d.read(root/'run.json')
    validate_scope(data)
    return data


def check_identity(app, app_key, package):
    """A known app name or stable ID must agree with the observed Android package."""
    registry = d.read(d.REF/'automotive/packages.json')
    for key, known in registry.items():
        if (app.strip().casefold() in {n.casefold() for n in known['names']}
                or app_key.strip().casefold() == key.casefold()):
            d.require(package in known['packages'],
                      '应用与已核包名不符。核实客户端或渠道后更新本地对照表')


@contextmanager
def writer(root):
    lock = root / '.writer'
    try:
        lock.mkdir()
    except FileExistsError as exc:
        raise ValueError('检测到写入锁。核实写者已退出后再移除 .writer 空目录') from exc
    try:
        yield
    finally:
        lock.rmdir()


def start(root, ready, app, app_key, version, role, condition, run_id, profile='general',
          package='unknown', platform='Android', only=None, base=None, synthetic=False, status_band=None):
    profile_check = d.read(ready)
    if synthetic:
        profile_check['synthetic'] = True
    d.require(profile_check['mode'] in ('live', 'import') and profile_check['workspace_io']
              and 'route' in profile_check, '先完成现场或历史导入预检')
    device = profile_check['device']
    if profile_check['mode'] == 'live' and not profile_check.get('synthetic'):
        d.require(device.get('png') is True and device.get('version') and device.get('package')
                  and device.get('device_key'), '现场缺少实机版本、包名、设备或画面预检')
        d.require(platform.strip().casefold() == 'android', '现场 ADB 预检限 Android')
        if profile == 'auto':
            check_identity(app, app_key, package)
    if profile_check['mode'] == 'live' and device.get('version'):
        d.require(device['version'] == version and device.get('package') == package,
                  '预检的版本或包名与任务不一致')
    data = d.plan(app, version, role, profile, only or [])
    d.require(all(isinstance(v, str) and v.strip() for v in
                  (app, version, role, condition, platform, package)), '缺少应用、版本或采集条件')
    data.update(app_key=label(app_key), package=package, platform=platform,
                role=role, condition=condition, run_id=label(run_id), screen_map=True,
                preflight=profile_check, holds=[], coverage_plan={}, history={},
                targets=[item['id'] for item in data['checks']])
    if base:
        if __package__:
            from .knowledge import load_book, baseline
        else:
            from knowledge import load_book, baseline
        previous = load_book(base)
        d.require(previous['synthetic'] == bool(profile_check.get('synthetic')),
                  '合成演练与正式研究不能互为基线')
        d.require((previous['app_key'], previous['platform']) == (app_key, platform),
                  '上版应用或平台不符')
        if package != 'unknown' and previous['package'] != 'unknown':
            d.require(previous['package'] == package, '上版包名不符')
        data['history'] = baseline(previous)
    data['coverage_plan'] = initial_plan(data)
    fixed = ('app_key', 'version', 'platform', 'role', 'condition', 'profile', 'scope',
             'run_id', 'package', 'targets', 'preflight', 'history')
    data['event_policy'] = 'required' if profile_check['mode'] == 'live' else 'declared'
    data['events'] = []
    data['timeline_hash'] = events.timeline(data)
    data['status_band'] = visual.configure(status_band)
    fixed += ('event_policy', 'status_band')
    data['contract'] = dict(version=3, scope_hash=preflight.signature({k: data[k] for k in fixed}))
    root.mkdir(mode=0o700, parents=True, exist_ok=False)
    d.save(root / 'run.json', data)
    return dict(workspace=str(root), checks=len(data['checks']), conditions=[role, condition],
                plan={k: len(v) for k, v in data['coverage_plan'].items()},
                mode=profile_check['mode'], route=profile_check['route'],
                next='核对所有一级入口和角色条件，登记目标。再用 frame 保存首屏')


def prior_picture(root, data, raw, bar_checked=False):
    """Same bytes in this run can save a second transfer, not a transition or verification."""
    sha = hashlib.sha256(raw).hexdigest()
    if any(sha in (h['original'], h.get('masked')) for h in data['holds']):
        return dict(status='isolated', next='隔离图不可复用，同状态重截')
    surface = visual.surface(data, raw, bar_checked)
    matches = [e for e in data['evidence'] if e['kind'] == 'screen' and visual.match(e, sha, surface)]
    if not matches:
        return dict(status='new', next='核对原图、系统遮挡和页面分支')
    latest = matches[-1]
    candidate = private_path(root, latest['file'])
    d.require(file_sha(candidate) == latest['sha256'], '同图候选的原件发生变化')
    original = visual.fact_source(latest, index(data['evidence']))
    if original is not latest:
        d.require(file_sha(private_path(root, original['file'])) == original['sha256'],
                  '复用事实的原件已经变化')
    state = index(data['states'])[latest['state']]
    follow = ('复用已核文字。另核身份、遮挡、动作和后态，每次保留独立帧号' if original.get('facts')
              else '没有已核短事实，请独立核对业务画面、控件与后态')
    return dict(status=visual.match(latest, sha, surface), count=len(matches), last=latest['id'],
                page=state['page'], card=visual.card(data, latest),
                state=latest['state'], next=follow)


def seen(root, source, bar_checked=False):
    raw = source.read_bytes()
    screens.dimensions(raw)
    return prior_picture(root, current(root), raw, bar_checked)


def snapshot(root, output, adb=None, serial=None, safe=False):
    data = current(root)
    ready = data['preflight']
    device = ready['device']
    d.require(safe and ready['mode'] == 'live' and ready['text'] and device.get('png')
              and (ready['vision'] or device.get('xml') == '可定位'),
              '仅在已通过现场预检且确认画面无敏感输入时使用 --safe')
    exe = preflight.adb_path(adb)
    d.require(exe, '没有找到 ADB')
    cmd = preflight.device_command(exe, serial)
    d.require(hashlib.sha256(cmd[-1].encode()).hexdigest()[:12] == device['device_key'],
              '设备已改变，请重新预检')
    png, tree = preflight.capture(cmd, data['package'], data['version'])
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    with (output/'screen.png').open('xb') as f:
        f.write(png)
    hints = controls(tree) if tree is not None else []
    d.save(output/'controls.json', hints)
    if events.pending(data) and events.pending(data)['phase'] == 'sent':
        d.save(output/'receipt.json', events.receipt(data, hashlib.sha256(png).hexdigest()))
    return dict(screen=str(output/'screen.png'), controls=len(hints), picture=prior_picture(root, data, png),
                next='先复核系统遮挡和业务状态，再用 frame 登记。临时目录不要分享')


def controls(xml):
    """Preserve actionable positions, not device text or private field values."""
    result = []
    for slot, node in enumerate(xml.iter('node')):
        actions = [name for name in ('clickable', 'long-clickable', 'scrollable', 'checkable')
                   if node.get(name) == 'true']
        if not actions or node.get('visible-to-user') == 'false':
            continue
        item = dict(slot=slot, bounds=node.get('bounds', ''), actions=actions,
                    enabled=node.get('enabled') != 'false', widget=node.get('class', '').split('.')[-1])
        rid = node.get('resource-id', '').split('/')[-1]
        if re.fullmatch(r'[a-zA-Z_][a-zA-Z0-9_]{0,79}', rid):
            item['resource'] = rid
        result.append(item)
    return result


def hold(root, source, uid, page_id, state_id, system, reason, rect=None):
    """Quarantine an obstructed capture, optionally save just a cleared system region."""
    with writer(root):
        data = current(root)
        label(uid)
        d.require(uid not in index(data['holds']) and reason.strip()
                  and system in ('notification', 'dialog'), '须说明系统弹窗或通知与重截原因')
        raw = source.read_bytes()
        screens.dimensions(raw)
        entry = dict(id=uid, page=label(page_id), state=label(state_id), system=system,
                     reason=reason, rect=rect, original=hashlib.sha256(raw).hexdigest())
        d.require(all(e['sha256'] != entry['original'] for e in data['evidence']),
                  '该画面已登记，请先核对并隔离原批次')
        if rect is not None:
            d.require(rect != 'none', '可省略矩形，不存遮挡图')
            path = private_path(root, '.private/' + uid + '.png')
            path.parent.mkdir(exist_ok=True, mode=0o700)
            cleaned = screens.prepare(raw, rect)
            entry['masked'] = hashlib.sha256(cleaned).hexdigest()
            with path.open('xb') as file:
                file.write(cleaned)
        data['holds'].append(entry)
        put(root/'run.json', data)
        return dict(id=uid, next='保持同一业务状态，系统弹窗消失后重截。用 retake 关联，不能用遮挡图核验')


def upsert(rows, record, fixed=()):
    uid = label(record['id'])
    existing = index(rows).get(uid)
    if existing is None:
        rows.append(record)
        return record
    for key in fixed:
        d.require(existing.get(key) == record.get(key), f'编号冲突 {uid} / {key}')
    existing.update(record)
    return existing


def observed(rows, uid, name, ev, **fields):
    existing = index(rows).get(uid)
    if existing:
        d.require(existing['name'] == name and all(existing.get(k) == v for k, v in fields.items()),
                  '同一编号对应了不同状态或页面 ' + uid)
        if ev not in existing['evidence']:
            existing['evidence'].append(ev)
        existing['status'] = d.FULL
        return existing
    return upsert(rows, dict(id=uid, name=name, status=d.FULL, evidence=[ev], **fields))


def add_observation(data, row, info, logged=None):
    ev, page, state, module = row['id'], info['page_id'], info['state_id'], info['module']
    previous, parent = row['previous'], row['parent']
    evs, states = index(data['evidence']), index(data['states'])
    d.require(ev not in evs and info['time'].strip() and info['source'].strip(),
              '截图编号重复或缺少时间和来源')
    d.require(all(info.get(k, data[k]) == data[k] for k in
                  ('app_key', 'version', 'role', 'platform', 'condition', 'package')),
              '设备或样本条件发生变化，请分批采集')
    d.require(isinstance(info.get('regions', []), list), '页面区域使用数组')
    observed(data['modules'], module, row['section'], ev)
    old = index(data['pages']).get(page)
    if old:
        d.require(old['name'] == row['page'], '同一页面 ID 改变名称，请先核对')
    else:
        old = upsert(data['pages'], dict(id=page, name=row['page'], module=module,
                                        review={}, parents=[], roots=[], regions=[]))
    if parent != '-':
        parent_id = states[evs[parent]['state']]['page']
        d.require(parent_id != page, '结构父级不能是本页，滚动或返回时沿用原上级')
        page_map = index(data['pages'])
        seen, pending = set(), [parent_id]
        while pending:
            node = pending.pop()
            d.require(node != page, '页面层级出现循环。跨页互跳只记录 previous 和动作')
            if node not in seen:
                seen.add(node)
                pending.extend(page_map[node]['parents'])
        if parent_id not in old['parents']:
            old['parents'].append(parent_id)
    elif info.get('root') is True and module not in old['roots']:
        old['roots'].append(module)
    for region in info.get('regions', []):
        d.require(isinstance(region, str) and region.strip(), '区域名称无效')
        if region not in old['regions']:
            old['regions'].append(region)
    observed(data['states'], state, row['state'], ev, page=page)
    if info.get('retake'):
        hold = index(data['holds']).get(info['retake'])
        d.require(hold and not hold.get('replaced') and (hold['page'], hold['state']) ==
                  (page, state) and hold['original'] != row['sha256'], '重截图须在同一业务状态且画面已更新')
        hold['replaced'] = ev
    d.require(not any(row['sha256'] in (h['original'], h.get('masked')) for h in data['holds']),
              '已标记为遮挡的截图不能当作原始依据')
    data['evidence'].append(dict(id=ev, kind='screen', file=row['file'], state=state,
                                 sha256=row['sha256'], time=info['time'], source=info['source'],
                                 parent=parent, previous=previous, feature=row['feature'],
                                 branch=row['branch'], action=row['action'], step=row['step'],
                                 section=row['section'], task=row['task'], retake=info.get('retake'),
                                 human_reviewed=info.get('human_reviewed') is True))
    kind = info['kind']
    if logged:
        data['evidence'][-1]['event'] = logged['id']
    if previous != '-' and (not logged or events.connects(logged)):
        d.require(info.get('basis', 'recorded') == 'recorded' and not info.get('inferred'),
                  '推测动作只留在候选区，截图序列缺实录请用 break')
        if data.get('event_policy') == 'declared':
            d.require(info.get('log_ref'), '历史动作要引用采集日志行 log_ref，只有截图请用 break')
            data['evidence'][-1]['log_ref'] = label(info['log_ref'])
        d.require(kind in KINDS and info.get('result', '').strip(), '缺少动作类型或实际反馈')
        d.require(previous == data['evidence'][-2]['id'],
                  '前帧不是上次实际画面。回到旧页须重截，未记录的中间操作请用 break')
        source = evs[previous]['state']
        d.require(kind != 'inspect' or source == state, '只读观察不能替代跳转')
        control = info.get('entry_id') or ('A-' + ev)
        seen = index(data['entries']).get(control)
        if seen:
            d.require(seen['state'] == source and seen.get('kind') in ('candidate', kind),
                      '操作和前态入口不匹配')
            seen.update(status=d.FULL, kind=kind)
            if previous not in seen['evidence']:
                seen['evidence'].append(previous)
        else:
            entry = observed(data['entries'], control, row['action'], previous, state=source, kind=kind)
            if kind in CONTROL:
                entry['unmapped'] = True
        data['transitions'].append(dict(id='T-' + ev, entry=control, action=row['action'],
                                        to=state, result=info['result'], kind=kind,
                                        evidence=[previous, ev]))
        if logged:
            data['transitions'][-1]['event'] = logged['id']
        elif data.get('event_policy') == 'declared':
            data['transitions'][-1]['log_ref'] = info['log_ref']
    elif previous == '-':
        d.require(kind in ('start', 'break'), '断点或起点须标 start 或 break')
    if data.get('event_policy') == 'required':
        data['evidence'][-1]['targets'] = events.targets(info.get('controls', []))
    for item in info.get('controls', []):
        key = label(item['id'])
        entry = index(data['entries']).get(key)
        if entry:
            d.require((entry['state'], entry['name']) == (state, item['name']),
                      '同名控件必须指向同一状态和语义 ' + key)
            if ev not in entry['evidence']:
                entry['evidence'].append(ev)
            continue
        upsert(data['entries'], dict(id=key, name=item['name'], state=state, kind='candidate',
                                     status=d.TODO, evidence=[ev], hint=item.get('hint'),
                                     risk=item.get('risk', 'unknown')))
    data['checkpoint'] = dict(phase='committed', anchor=state, last=ev,
                              path=info.get('path', []), next=info.get('next', '执行 next'))


def commit_frame(root):
    path = root/'.commit.json'
    intent = d.read(path)
    data = intent['data']
    validate_scope(data)
    current_hash = file_sha(root/'run.json')
    d.require(current_hash == intent['before'] or d.read(root/'run.json') == data,
              '写入期间记录发生变化，需人工核对')
    rows = intent['rows']
    outputs = screens.outputs(rows)
    last = rows[-1]
    target = private_path(root, last['file'])
    target.parent.mkdir(exist_ok=True, parents=True, mode=0o700)
    if not target.exists():
        temp = root/'.frame.png'
        d.require(file_sha(temp) == last['sha256'], '待提交截图摘要不符')
        os.replace(temp, target)
    d.require(file_sha(target) == last['sha256'], '目标图片内容冲突')
    for name, raw in outputs.items():
        atomic(root/name, raw)
    put(root/'run.json', data)
    path.unlink()
    return dict(id=last['id'], file=last['file'], next=data['checkpoint']['next'])


def recover(root):
    with writer(root):
        if (root/'.commit.json').exists():
            return commit_frame(root)
        state = current(root)['checkpoint']
        return dict(checkpoint=state, pending_image=(root/'.frame.png').exists(),
                    next='核对设备、前台和后态。未决动作禁止盲目重放')


def frame(root, source, record, xml=None, hints=None, visual_ready=None,
          event=None, outcome=None, receipt=None, reuse=None, bar_checked=False):
    with writer(root):
        data, info = current(root), d.read(record)
        d.require(info['overlay'] == 'none' and info.get('notification', 'none') == 'none',
                  '系统遮挡请用 hold，App 本身的业务弹窗应原样采集')
        reviewer = preflight.visual_reviewer(data['preflight'], visual_ready) if visual_ready else None
        d.require(info.get('image_reviewer') == reviewer, '辅助核图须提供对应预检及实际 image_reviewer')
        d.require(reviewer or (data['preflight']['vision'] is True and data['preflight']['text'] is True)
                  or info.get('human_reviewed') is True,
                  '需通过预检的视觉模型或人工确认画面与遮挡')
        d.require(not (xml and hints), 'XML 和已提取控件二选一')
        if xml or hints:
            items = controls(preflight.tree(xml.read_bytes())) if xml else d.read(hints)
            info.setdefault('controls', [])
            bound = set()
            for item in items:
                slot = str(item['slot'])
                key = info.get('bindings', {}).get(slot)
                if key:
                    d.require(key not in bound, '多个控件绑定同一编号，请核实唯一性')
                    bound.add(key)
                    declared = next((c for c in info['controls'] if c['id'] == key), None)
                    if declared:
                        # A supplied name or risk cannot override a disabled current node.
                        enabled = (declared.get('hint') or {}).get('enabled', True) is True
                        declared['hint'] = dict(item, enabled=enabled and item.get('enabled', True) is True)
                        continue
                existing = index(data['entries']).get(key)
                name = existing['name'] if existing else item.get('resource') or '控件 ' + slot
                info['controls'].append(dict(id=key or ('X-' + info['id'] + '-' + slot),
                                             name=name, hint=item))
        rows = screens.load(root, full=False)
        raw = screens.prepare(source.read_bytes(), 'none')
        digest = hashlib.sha256(raw).hexdigest()
        def verify(shot):
            return file_sha(private_path(root, shot['file'])) == shot['sha256']
        card = visual.prepare(data, info, raw, digest, bar_checked, reuse, verify)
        if event and not receipt:
            receipt = source.with_name('receipt.json')
        logged = events.bind(data, info, digest, event, outcome, receipt)
        row = {key: info[key] for key in screens.FIELDS[:11] if key != 'step'}
        count = sum(all(old[k] == row[k] for k in ('section', 'feature', 'task', 'branch'))
                    for old in rows)
        row.update(step=f'{count+1:04d}', notification='none', sha256=digest)
        row['file'] = screens.relative(row)
        screens.validate(rows + [row])
        d.require(len(Path(row['file']).name.encode()) + 17 <= 255,
                  '页面和状态组成的文件名过长，请缩短显示名以保留摘要后缀')
        add_observation(data, row, info, logged)
        data['evidence'][-1].update(card)
        events.validate(data)
        if reviewer:
            data['evidence'][-1]['image_reviewer'] = reviewer
        if data['contract']['version'] == 3:
            data['timeline_hash'] = events.timeline(data)
        d.require(not private_path(root, row['file']).exists(), '目标文件已存在')
        d.require(not (root/'.frame.png').exists(), '有未登记临时帧，先核对来源并移出工作区')
        atomic(root/'.frame.png', raw)
        put(root/'.commit.json', dict(before=file_sha(root/'run.json'), data=data, rows=rows+[row]))
        return commit_frame(root)
