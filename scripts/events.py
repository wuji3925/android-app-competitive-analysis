"""Single-writer input receipts. Journal facts supplied by the driver, never operate a device."""
from datetime import datetime, timezone
from pathlib import Path
import re
import unicodedata

if __package__:
    from . import discovery as d, preflight, screens
else:
    import discovery as d
    import preflight
    import screens

TARGETS = {'open': {'L0'}, 'tab': {'L0', 'L1'}, 'local': {'L1'}}
DIRECTIONS = {'up': '上', 'down': '下', 'left': '左', 'right': '右'}
OTHER = {'wait': '等待', 'back': '返回', 'redirect': '自动跳转', 'inspect': '核对当前画面'}
KINDS = {*TARGETS, *OTHER, 'scroll', 'swipe'}
PASSIVE = {'wait', 'redirect', 'inspect'}
PENDING = {'intent', 'sent'}
GENERIC = {'点击'+word for word in ('更多', '详情', '查看', '查看详情', '全部', '查看全部', '展开',
                                  '说明', '服务', '目录', '菜单', '图标', '切换', '按钮', '列表')}
RESULTS = ('observed', 'unchanged', 'uncertain')
BASES = ('navigation', 'document', 'preview', 'dismiss')
# Intentionally conservative. A tile that looks like an FAQ or an article can
# trigger a live chat or write a search term before the first screen change.
CONTEXT = re.compile(
    r'答疑|问答|疑问|提问|问一问|问问|咨询|咨詢|顾问|客服|咨询师|对话|会话|'
    r'猜你想问|大家都在问|常见问题|智能助手|小助手|智能问|ai助手|ai小|在线解答|'
    r'热搜|热门搜索|热门词|热词|大家都在搜|猜你想搜|搜索推荐|搜索建议|历史搜索|'
    r'搜索历史|快捷回复|快捷问题|服务了解更多|猜你还想问|大家还在问|热门问题|猜你想了解|'
    r'咨询入口|服务助手|在线销售|联系门店|推荐搜索|为你解答|智能问车|车主问答|'
    r'chatbot|livechat|askai|suggestedquestions|popularsearch|trendingsearch|quickreply')
TRIGGER = re.compile(
    r'[?？]|如何|怎样|怎么|能否|是否|好吗|吗$|怎么办|租用和买断|一键|联系|呼叫|拨打|拨号|'
    r'发消息|发送|提交|私信|聊天|留言|回复|立即预约|预约登记|报名|立即购买|下单|下订|支付|'
    r'转发|分享|授权|绑定|签到|领取|加入行程|确认使用|确认取消|删除|清空|开始充电|'
    r'解锁|锁车|鸣笛|寻车|开锁|启动车辆|导航到|去这里|去这儿|打电话|呼叫|立即试驾|'
    r'立即定购|立即订购|马上预约|加入购物车|转账|退出登录|开通|去支付|^问$|^ask|^send|'
    r'contactus|^chat|^call|^booknow|^applynow|^buynow|^contactdealer|^startchat|'
    r'发送至|去咨询|立即沟通|找销售|接通|开启对话|让他联系我|获取报价|询底价|'
    r'同意并|投票|发布内容|立即发布|回复评论|转给|复制口令|立即使用|确认兑换|去兑换|'
    r'解除绑定|上锁|远程启动|开启空调|停止充电|一键加电|激活钥匙|'
    r'加入群聊|加入车友群|添加好友|加企微|拨通|发给|发起求助|呼叫救援|'
    r'确认授权|申请试驾|预订试驾|确认预约|保存配置|同步至车|发送到车|'
    r'开启车窗|关闭车窗|开启后备箱|鸣笛闪灯|开始升级|立即安装|预约升级|'
    r'^(?:同意|允许|订阅|确认提交|去下单|购买|定购|订购|抢购|立即申请|'
    r'始终允许|仅本次允许|在使用该应用时允许|立即启用|启用|关注|点赞|收藏|'
    r'allow|agree|subscribe|checkout|purchase|paynow|confirmorder|share)$')
PARTIAL = re.compile(r'局部|半露|显示不全|部分露出|末字截断|被遮挡|灰显|置灰|不可操作|不可用按钮|'
                     r'clipped|disabled|obscured')
# Only action labels and their region. Do not treat an informational article about
# a feature as evidence that a live action occurred elsewhere on the same screen.
WRITE = re.compile(
    r'获取验证码|获取短信码|获取校验码|重发验证码|重新发送|验证码登录|短信登录|'
    r'申请退款|退款申请|签署协议|签订协议|同意协议|同意条款|上传日志|上传照片|上传凭证|'
    r'询问销售|找顾问|立即询价|我要询价|帮我问|问一下|扫码登录|确认登录|'
    r'加入心愿单|添加至心愿单|添加到心愿单|添加至购物车|添加到购物车|加入购物袋|'
    r'允许访问|允许使用|允许一次|仅允许一次|授权登录|允许定位|推送至车|推送到车|'
    r'远程开门|开车门|开车窗|关车窗|打开后备箱|解闭锁|紧急救援|呼叫服务|'
    r'确认购车|立即购车|确认用车|立即预订|立即预定|申请加电|'
    r'bookatestdrive|booktestdrive|requestaquote|requestquote|sendcode|'
    r'getverificationcode|addtocart|addtowishlist|startcharging|stopcharging|'
    r'allowonce|allowwhileusing|allowaccess|reserve(now|atestdrive)|uploadlogs|'
    r'^(?:点击|点按|立即|现在|确认|我要|申请|去|马上|同意并|继续)?'
    r'(?:发布(?:活动|动态|图文|帖子|视频)?|预约试驾|预约到店|预约体验|到店试驾|'
    r'参加活动|参与话题|加入车圈|兑换|领券|领积分|签到|询价|购车登记|'
    r'预订|预定|加购|登录|注册|打卡|保存|同意|允许|同意并继续|'
    r'开启定位|取消预约|取消订单|修改订单|清除记录|清除缓存|退出账号|加入收藏|'
    r'解锁车门|启动充电|解锁充电枪|加好友)(?:按钮|入口|图标)?$|'
    r'^(?:signin|login|register|accept|acceptall|iagree|post|publish|'
    r'confirm|send|subscribe|redeem|allow|alwaysallow|buy|order|'
    r'enablelocation|cancelorder|continuewithgoogle|requestrefund|unlock|lock)$')


def folded(value):
    norm = unicodedata.normalize('NFKC', value).casefold()
    return re.sub(r'[\s·•_:/—\-\ufe0e\ufe0f]+', '',
                  ''.join(c for c in norm if unicodedata.category(c) != 'Cf'))


def risk_notice(shot, name, region='', visible=''):
    """Screen prior labels as well as the latest transcription. Never decide safety from absence."""
    for part in (name, visible, region):
        value = folded(part)
        label = ''.join(c for c in value if c.isalnum())
        if TRIGGER.search(value) or TRIGGER.search(label) or WRITE.search(label):
            return '问句、联系、写入或敏感动作'
        if PARTIAL.search(value) or PARTIAL.search(label):
            return '局部、灰显或受遮挡，未见可操作的完整目标'
    for part in (name, visible, region, shot.get('state') or '', shot.get('facts') or ''):
        value = folded(part)
        if CONTEXT.search(value) or CONTEXT.search(''.join(c for c in value if c.isalnum())):
            return '可能对接会话、提交预设内容或写入搜索记录的区域'
    return ''


def transitional(shot):
    """A passive re-check is required on explicit loading screens before choosing targets."""
    text = folded(shot.get('state') or '')
    facts = folded(shot.get('facts') or '')
    if re.search(r'正在加载|仍在加载|尚未加载完|只见骨架|仅有骨架|仍为骨架|仍是骨架|'
                 r'仍在重算|价格重算中|等待内容加载|只见加载|'
                 r'(?<!从)(?<!未见)(?<!已无)(?:加载中|更新中|重算中)'
                 r'(?!提示已消失|字样消失|已消失|提示消失)', facts):
        return True
    return bool(re.search(r'加载中|加载骨架|正在加载|待加载|仅占位|首帧空白|等待加载|'
                          r'内容待载|切换中|过渡帧|loading|skeleton|更新中|重算中|'
                          r'(?<!已)加载$|占位$|过渡$', text))


def review_target(shot, name, region, visible, basis, synthetic=False):
    if any(x is not None for x in (region, visible, basis)) or not synthetic:
        d.require(basis in BASES and isinstance(region, str) and isinstance(visible, str)
                  and folded(region) and folded(visible), '点按前需登记区域、原文与只读依据')
        region, visible = short(region), short(visible)
    reason = risk_notice(shot, name, region or '', visible or '')
    d.require(not reason, reason+'，停止点按。只记录入口，禁止重放')
    d.require(not transitional(shot), '页面有明显加载标记，先等待并重采稳定后态，再重新定位目标')
    if basis:
        return dict(region=region, visible=visible, basis=basis)


def now():
    return datetime.now(timezone.utc).isoformat(timespec='microseconds')


def short(text):
    d.require(isinstance(text, str) and 0 < len(text.strip()) <= 100 and '\n' not in text
              and '\r' not in text, '需填写无隐私的简短目标、反馈或中断原因')
    return text.strip()


def pending(data):
    rows = data.get('events', [])
    return rows[-1] if rows and rows[-1]['phase'] in PENDING else None


def need_break(data):
    events = data.get('events', [])
    return bool(events and events[-1]['phase'] == 'interrupted' and
                data['evidence'][-1]['id'] == events[-1]['before'])


def timeline(data):
    """Independent from review/coverage updates. Detect accidental edits between commands."""
    return preflight.signature([data[k] for k in ('evidence', 'events', 'transitions')])


def targets(items):
    """Only a fresh, unique observation can supply an input target on this visit."""
    names, ids = {}, set()
    for item in items:
        d.require(item['id'] not in ids, '同一帧控件编号重复，请核对指向')
        ids.add(item['id'])
        name = folded(item['name'])
        names[name] = names.get(name, 0)+1
    return {item['id']: [item['name'], item['risk']] for item in items
            if item.get('risk') in ('L0', 'L1') and folded(item['name'])
            and names[folded(item['name'])] == 1
            and (item.get('hint') or {}).get('enabled', True) is True}


def describe(controls, before, kind, entry, direction):
    d.require(kind in KINDS, '只记录单次只读动作或本地可逆预览')
    d.require((direction in DIRECTIONS if kind in ('scroll', 'swipe') else direction is None),
              '滑动须记录手指方向，其他动作不填方向')
    if kind in TARGETS:
        target = controls.get(entry)
        d.require(target and target['state'] == before['state'] and before['id'] in target['evidence']
                  and target.get('risk') in TARGETS[kind] and target.get('kind') in ('candidate', kind)
                  and before['targets'].get(entry) == [target['name'], target['risk']],
                  '未找到前帧可用的同态低风险控件，请先核实名称、唯一性和风险')
        return '点击'+short(target['name']), target['risk']
    d.require(not entry, '该动作不绑定点击控件')
    return (DIRECTIONS[direction]+'滑' if direction else OTHER[kind]), 'L0'


def receipt(data, digest):
    """Call after capturing a fresh, unobstructed frame. A receipt only binds pixels and order."""
    e = pending(data)
    d.require(e and e['phase'] == 'sent', '没有待核实后态的已发动作')
    return dict(event=e['id'], scope=data['contract']['scope_hash'], sent=e['sent'],
                sha256=digest, captured=now())


def check_capture(data, capture, digest):
    e = pending(data)
    expected = receipt(data, digest)
    expected['captured'] = capture['captured']
    try:
        captured = datetime.fromisoformat(capture['captured'])
        canonical = captured.astimezone(timezone.utc).isoformat(timespec='microseconds')
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError('采集回执时间无效') from exc
    d.require(capture == expected and canonical == capture['captured'] and
              e['sent'] <= capture['captured'] <= now(),
              '采集回执不属于本次动作、时间异常或图片已变，请核实实际后态')


def touch_check(event):
    """Check driver-sent coordinates, never infer an application's response from a hit."""
    if 'duration_ms' in event:
        d.require(event['kind'] in ('scroll', 'swipe') and 'touch' in event
                  and type(event['duration_ms']) is int and event['duration_ms'] > 0,
                  '滑动时长需配套同一手势的实际起止坐标和正整数毫秒值')
    if 'bounds' not in event and 'touch' not in event:
        return
    width, height = event['screen']
    d.require(all(type(v) is int and v > 0 for v in (width, height)), '缺少原图分辨率')
    if 'bounds' in event:
        box = event['bounds']
        d.require(event['kind'] in (*TARGETS, 'back') and len(box) == 4 and
                  all(type(v) is int for v in box) and 0 <= box[0] < box[2] <= width and
                  0 <= box[1] < box[3] <= height, '目标区域须为当前原图内的点按控件')
        if 'sent' not in event:
            return
    values = event.get('touch', [])
    gesture = event['kind'] in ('scroll', 'swipe')
    d.require('sent' in event and event['via'] == 'driver' and
              event['kind'] not in PASSIVE and len(values) == (4 if gesture else 2) and
              all(type(v) is int and 0 <= v < (height if i % 2 else width)
                  for i, v in enumerate(values)), '实际输入类型或坐标与原屏不符')
    x, y = values[:2]
    if gesture:
        dx, dy = values[2]-x, values[3]-y
        direction = (('right' if dx > 0 else 'left') if abs(dx) > abs(dy) else
                     ('down' if dy > 0 else 'up'))
        d.require(abs(dx) != abs(dy) and direction == event['direction'], '手指方向不符或无法判明')
    elif 'bounds' in event:
        a, b, c, h = event['bounds']
        d.require(a <= x < c and b <= y < h, '实际点位在登记控件外')


def resolution(root, shot, session):
    path = session.private_path(root, shot['file'])
    d.require(session.file_sha(path) == shot['sha256'], '输入原图已变')
    return list(screens.dimensions(path.read_bytes()))


def attach_touch(root, data, event, touch, session, duration_ms=None):
    # The input has already happened. A bad report must never put it back in "intent".
    try:
        if duration_ms is not None:
            if isinstance(duration_ms, str) and duration_ms.isascii() and duration_ms.isdigit():
                duration_ms = int(duration_ms)
            event['duration_ms'] = duration_ms
        if touch is not None:
            event['screen'] = resolution(root, data['evidence'][-1], session)
            d.require(isinstance(touch, (list, tuple)) and all(
                type(v) is int or isinstance(v, str) and v.isascii() and v.isdigit()
                and len(v) <= 7 for v in touch), '触点格式无效')
            event['touch'] = [int(v) for v in touch]
        touch_check(event)
    except (TypeError, ValueError, OSError, KeyError):
        # Preserve intent and the fact of dispatch. Never retain arbitrary input strings.
        event.pop('touch', None)
        event.pop('duration_ms', None)
        event.update(phase='interrupted', closed=now(), reason='触点回执不匹配，保留断点。禁止重放',
                     touch_rejected=True)
        return '已发出但点位或方向未通过核验。先核实当前画面，下帧用 break，禁止重放'
    return '只读取实际后态，snap 后用 frame 关联该事件。禁止重放'


def validate(data, closed=False):
    """Check receipts against immutable image identities, actual order, controls and transitions."""
    if data.get('event_policy') != 'required':
        d.require(not data.get('events'), '旧材料不能补造实时操作回执')
        if data.get('event_policy') == 'declared':
            source = {item['id']: item for item in data['evidence'] if item['previous'] != '-'}
            used = set()
            for edge in data['transitions']:
                before, after = edge['evidence']
                row = source.pop(after, None)
                ref = edge.get('log_ref')
                d.require(row and ref and row['previous'] == before and ref == row.get('log_ref')
                          and row['action'] == edge['action'] and ref not in used,
                          '历史采集动作缺独立原始记录或与前后帧不符')
                used.add(ref)
            d.require(not source, '有历史操作未对应采集日志行')
        return
    rows = data['events']
    timeline = data['evidence']
    shots = {x['id']: x for x in timeline}
    positions = {x['id']: i for i, x in enumerate(timeline)}
    controls = {x['id']: x for x in data['entries']}
    seen, after, edges = set(), set(), {}
    last_pos, last_time = -1, ''
    for index, e in enumerate(rows):
        uid, phase = e['id'], e['phase']
        a = shots[e['before']]
        pos = positions[a['id']]
        d.require(uid not in seen and pos >= last_pos and a['sha256'] == e['before_sha']
                  and a['state'] == e['state'] and e['plan'] >= last_time, '事件序列或前帧不符 ' + uid)
        d.require((e['action'], e['risk']) == describe(controls, a, e['kind'], e.get('entry'),
                                                      e.get('direction')), '控件与事件不符 ' + uid)
        if 'review' in e:
            review = e['review']
            d.require(e['kind'] in TARGETS and isinstance(review, dict) and
                      set(review) == {'region', 'visible', 'basis'} and review['basis'] in BASES and
                      all(short(review[k]) == review[k] for k in ('region', 'visible')),
                      '点按核对记录格式无效 ' + uid)
        seen.add(uid)
        last_pos, last_time = pos, e['plan']
        if 'sent' in e:
            d.require(e['sent'] >= last_time and e['via'] in ('driver', 'human', 'system') and
                      (e['via'] == 'system') == (e['kind'] in PASSIVE), '发出时序或来源错误')
            last_time = e['sent']
        if e.get('touch_rejected'):
            d.require(e['touch_rejected'] is True and 'sent' in e and phase == 'interrupted' and
                      'touch' not in e, '有异常触点的记录只能中断')
        else:
            touch_check(e)
        if phase in PENDING:
            d.require(not closed and index == len(rows)-1 and pos == len(timeline)-1
                      and (phase == 'sent') == ('sent' in e) and
                      data['checkpoint'].get('event') == uid and data['checkpoint']['phase'] == phase,
                      '存在未结事件，请先确认实际后态或标记中断')
            continue
        d.require(e['closed'] >= last_time, '事件关闭时间异常')
        last_time = e['closed']
        if phase == 'interrupted':
            short(e['reason'])
            d.require('after' not in e and (pos+1 == len(timeline) or timeline[pos+1]['previous'] == '-'),
                      '中断后必须重建锚点')
            continue
        d.require(phase in RESULTS and 'sent' in e and e['sent'] <= e['captured'] <= e['closed'],
                  '缺少实际动作、采集时间或反馈')
        b = shots[e['after']]
        d.require(b['id'] not in after and positions[b['id']] == pos+1 and b['previous'] == a['id']
                  and b['sha256'] == e['after_sha'] and b['action'] == e['action']
                  and b['event'] == uid, '事件与前后画面不符 ' + uid)
        same = a['sha256'] == b['sha256'] or (a.get('surface') and a['surface'] == b.get('surface'))
        d.require(phase != 'observed' or not same, '同一画面不能声称状态改变')
        d.require(phase != 'unchanged' or a['state'] == b['state'], '画面未变时不得跳至新状态')
        last_pos = pos+1
        after.add(b['id'])
        if connects(e):
            edges[uid] = (e, b)
    d.require(after == {s['id'] for s in timeline if s['previous'] != '-'}, '连续采集缺操作回执')
    for edge in data['transitions']:
        pair = edges.pop(edge.get('event'), None)
        d.require(pair, '出现无回执或重复的导航边')
        e, b = pair
        d.require(edge['evidence'] == [e['before'], b['id']] and edge['to'] == b['state'] and
                  edge['entry'] == (e.get('entry') or 'A-'+b['id']) and edge['result'] == e['result']
                  and edge['action'] == e['action'] and edge['kind'] == e['kind'], '回执与步骤不符')
    d.require(not edges, '观察与路径记录缺少对应步骤')


def connects(e):
    # A recorded wait can join two visits of the same state without a user operation.
    return e['phase'] == 'observed' or (e['phase'] == 'unchanged' and e['kind'] in ('wait', 'inspect'))


def safety_stops(data):
    """An observed side effect is evidence, never a repeatable navigation instruction."""
    stopped = {c['id']: c for c in data['entries'] if 'safety_stop' in c}
    if not stopped:
        return set()
    journal = {r['id']: r for r in data.get('events', [])}
    frames = {s['id']: i for i, s in enumerate(data['evidence'])}
    for uid, c in stopped.items():
        note = c['safety_stop']
        d.require(isinstance(note, dict) and set(note) == {'event', 'seen'} and
                  all(isinstance(v, str) and v for v in note.values()), '风险记录需回执和后态 ' + uid)
        row = journal.get(note['event'], {})
        d.require(row.get('entry') == uid and row.get('sent') and
                  row.get('before') in c['evidence'] and note['seen'] in frames and
                  frames[note['seen']] > frames.get(row['before'], len(frames)) and
                  c.get('status') == d.HUMAN and c.get('reason', '').strip() and c.get('next', '').strip(),
                  '风险入口需对应实际输入、之后的观察与人工停止说明 ' + uid)
    return set(stopped)


def operate(root, command, uid, before=None, kind=None, entry=None, direction=None,
            expected=None, via=None, reason=None, bounds=None, touch=None, duration_ms=None,
            region=None, visible=None, basis=None):
    if __package__:
        from . import session as s
    else:
        import session as s
    d.require((bounds is None or command == 'begin') and
              ((touch is None and duration_ms is None) or command == 'sent'),
              '仅计划时登记目标区域，仅实际发出后记录触点')
    with s.writer(root):
        data = s.current(root)
        d.require(data.get('event_policy') == 'required', '使用新建的现场批次，历史资料不得倒填事件')
        s.label(uid)
        e = pending(data)
        if command == 'begin':
            d.require(not e and not need_break(data) and data['evidence'] and
                      uid not in s.index(data['events']), '有未结动作、编号重复或尚缺前帧锚点')
            shot = data['evidence'][-1]
            d.require(shot['id'] == before and s.file_sha(s.private_path(root, shot['file'])) == shot['sha256'],
                      '前帧已过期或原图已变')
            d.require(entry not in safety_stops(data), '该控件实际产生过非预期影响，禁止重放')
            controls = s.index(data['entries'])
            d.require(not entry or controls.get(entry, {}).get('status') not in (d.HUMAN, d.BLOCK, d.NA),
                      '受阻、排除或需人工操作的入口不能自动点按')
            action, risk = describe(controls, shot, kind, entry, direction)
            e = dict(id=uid, phase='intent', before=before, before_sha=shot['sha256'],
                     state=shot['state'], entry=entry, kind=kind, action=action, direction=direction,
                     risk=risk, expected=short(expected), plan=now())
            if kind in TARGETS:
                review = review_target(shot, shot['targets'][entry][0], region, visible, basis,
                                       data['preflight'].get('synthetic') is True)
                if review:
                    e['review'] = review
            if bounds is not None:
                e.update(bounds=list(bounds), screen=resolution(root, shot, s))
                touch_check(e)
            data['events'].append(e)
            follow = '仅登记意图。由唯一执行者核实前台和安全边界，实际发生后登记 sent'
        else:
            d.require(e and uid == e['id'], '没有该未结事件，禁止重复提交或重放设备动作')
            if command == 'sent':
                d.require(e['phase'] == 'intent', '动作已经发出，不能重放')
                e.update(phase='sent', sent=now(), via=via)
                follow = attach_touch(root, data, e, touch, s, duration_ms)
            else:
                d.require(command == 'interrupt', '不支持的事件操作')
                e.update(phase='interrupted', closed=now(), reason=short(reason))
                follow = '先核对实际画面，后续新帧用 break 重建位置，不重放'
        data['checkpoint'].update(event=uid, phase=e['phase'] if e['phase'] in PENDING else 'idle',
                                  last=e['before'], anchor=e['state'], next=follow)
        validate(data)
        data['timeline_hash'] = timeline(data)
        s.put(root/'run.json', data)
        result = dict(event=uid, phase=e['phase'], before=e['before'], action=e['action'], next=follow)
        if e.get('touch_rejected'):
            result['touch_rejected'] = True
        if e.get('action') in GENERIC:
            result['check_label'] = '核对区域和同名入口。下次采集按区域加控件原文命名，保留本次实际记录'
        return result


def bind(data, info, digest, event, outcome, capture):
    """Bind and close within the existing atomic frame commit, never as a separate side effect."""
    active = pending(data)
    if not active:
        d.require(not event and not outcome and not capture, '缺少匹配的待结事件')
        if data.get('event_policy') == 'required':
            d.require(info['previous'] == '-' and
                      info['kind'] == ('break' if data['evidence'] else 'start'),
                      '现场连续动作须先登记事件，首帧用 start，中断后用 break')
        return None
    d.require(active['id'] == event and active['phase'] == 'sent' and outcome in RESULTS,
              '需先登记 sent 并提供匹配的 --event 和 --outcome')
    d.require(capture, '缺少本次采集回执，请使用 snap 或由采集端提供 --receipt')
    proof = d.read(capture)
    check_capture(data, proof, digest)
    expected = dict(previous=active['before'], kind=active['kind'], action=active['action'],
                    entry_id=active.get('entry'))
    for key, value in expected.items():
        d.require(info.setdefault(key, value) == value, '动作与前帧记录冲突 ' + key)
    active.update(after=info['id'], after_sha=digest, phase=outcome,
                  result=short(info['result']), captured=proof['captured'], closed=now())
    info['result'] = active['result']
    return active


def commands(sub):
    p = sub.add_parser('event', help='只记录现场单次操作与回执，不操作设备')
    p.add_argument('root', type=Path)
    p.set_defaults(fn=operate, compact=True)
    modes = p.add_subparsers(dest='command', required=True)
    for name in ('begin', 'sent', 'interrupt'):
        step = modes.add_parser(name)
        step.add_argument('uid')
        if name == 'begin':
            step.add_argument('--before', required=True)
            step.add_argument('--kind', choices=sorted(KINDS), required=True)
            step.add_argument('--entry')
            step.add_argument('--region', help='点按目标所在区域的实际标题，不含隐私')
            step.add_argument('--visible', help='当前控件完整原文，图标注明含义，不含隐私')
            step.add_argument('--basis', choices=BASES, help='已核实的只读或可逆行为类型')
            step.add_argument('--direction', choices=sorted(DIRECTIONS))
            step.add_argument('--expected', required=True)
            step.add_argument('--bounds', type=int, nargs=4, metavar=('X1', 'Y1', 'X2', 'Y2'),
                              help='可选。当前原屏的点击区域，右下边界不含。登记后 sent 必须核对 --touch')
        elif name == 'sent':
            step.add_argument('--via', choices=('driver', 'human', 'system'), required=True)
            step.add_argument('--touch', nargs='*', metavar='PX',
                              help='驱动实际发出的原屏坐标。点按给 x y，滑动给 x1 y1 x2 y2')
            step.add_argument('--duration-ms', help='可选。驱动发出该次滑动使用的时长，毫秒')
        else:
            step.add_argument('--reason', required=True)
