"""Offline contract example. Synthetic UI records only, never a model or device test."""
import io
import json
from pathlib import Path

if __package__:
    from . import comparison, discovery as d, fieldwork, knowledge, preflight, session as s
else:
    import comparison
    import discovery as d
    import fieldwork
    import knowledge
    import preflight
    import session as s

DRIVE = 'TEST_DRIVE_REPORT'
FOCUS = [DRIVE, 'DRIVE_DATA', 'DRIVE_REVIEW']
ROLE, CONDITION = '已完成试驾用户', '报告已生成'
PAGES = {
    'home': ('首页', 'Home'),
    'hub': ('服务中心', 'Services'),
    'drives': ('我的试驾', 'Test drives'),
    'mail': ('消息中心', 'Inbox'),
    'report': ('试驾报告', 'Drive report'),
}
PATHS = {'DEMO_A': [['home', 'hub', 'drives', 'report'], ['home', 'mail', 'report']],
         'DEMO_B': [['home', 'report']]}


def image(key, page):
    """Optional English mockups. Standard-library fallback uses a numbered position card."""
    try:
        from PIL import Image, ImageDraw, ImageFont
        title = ImageFont.load_default(size=42)
        body = ImageFont.load_default(size=26)
        small = ImageFont.load_default(size=18)
    except (ImportError, TypeError, OSError):
        return preflight.challenge_image(list(PAGES).index(page), 1 if key == 'DEMO_A' else 2)
    accent = '#006757' if key == 'DEMO_A' else '#3056A4'
    canvas = Image.new('RGB', (480, 800), '#EDF2F5')
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((0, 0, 479, 154), accent)
    draw.text((30, 26), key+'    /    SIMULATION', '#FFFFFF', small)
    draw.text((28, 72), PAGES[page][1], '#FFFFFF', title)
    draw.text((26, 186), 'TEST DRIVE    /    EV 01', accent, small)
    if page == 'report':
        rows = ['EV 01   -   Complete', 'Duration     25 min', 'Distance     12 km']
    else:
        rows = [PAGES[route[route.index(page)+1]][1] for route in PATHS[key] if page in route]
        rows = [text + '     >' for text in rows]
    for n, row in enumerate(rows):
        y = 224 + n*106
        draw.rounded_rectangle((24, y, 456, y+90), radius=18, fill='white')
        draw.text((48, y+28), row, '#102735', body)
    draw.text((26, 740), 'Synthetic sample    /    No user data', '#475967', small)
    output = io.BytesIO()
    canvas.save(output, 'PNG')
    return output.getvalue()


def make_app(out, key, ready):
    root = out/'runs'/key
    inputs = out/'examples'/key
    inputs.mkdir(parents=True)
    name = '模拟甲' if key == 'DEMO_A' else '模拟乙'
    start = dict(app=name, app_key=key, version='1.0', role=ROLE, condition=CONDITION,
                 run_id='demo01', profile='auto', only=FOCUS, package='demo.ev.'+key[-1].lower())
    d.save(inputs/'start.json', start)
    s.start(root, ready, **start)
    flows, end_ids = [], []
    idx = 0
    for n, route in enumerate(PATHS[key], 1):
        trace = []
        for j, page in enumerate(route):
            idx += 1
            ev = 'E'+str(idx)
            previous = trace[-1] if trace else '-'
            title = PAGES[page][0]
            origin = '' if not j else route[j-1]
            targets = [r[r.index(page)+1] for r in PATHS[key] if page in r and page != r[-1]]
            controls = [dict(id=page+'-'+p, name=PAGES[p][0], risk='L0') for p in targets]
            info = dict(id=ev, module='M1', section='01-首页', feature=DRIVE, task='查看报告',
                        branch=f'{n:02}-'+('常规入口' if n == 1 else '消息回访'),
                        page_id='P-'+page, page=title, state_id='S-'+page,
                        state='已生成' if page == 'report' else '默认',
                        parent=previous, previous=previous, root=not j,
                        action='点击'+title if j else '从首页开始', kind='open' if j else 'start',
                        result='显示'+title, overlay='none', controls=controls,
                        source='合成演示 · 示意图', time=f'2026-01-01T10:00:{idx:02}+08:00',
                        regions=[c['name'] for c in controls] or ['车型', '时长', '里程'])
            if origin:
                info['entry_id'] = origin+'-'+page
            raw = inputs/(ev+'.png')
            raw.write_bytes(image(key, page))
            spec = inputs/(ev+'.json')
            d.save(spec, info)
            s.frame(root, raw, spec)
            trace.append(ev)
        end_ids.append(trace[-1])
        flows.append(dict(id=f'J{n}', name='报告'+('常规入口' if n == 1 else '消息回访'), status=d.FULL,
                          start='S-home', end='S-report', path=['T-'+e for e in trace[1:]], evidence=trace))
    pending = dict(status=d.BLOCK, evidence=[], reason='样本未提供可评价订单', next='使用待评价记录核对页面，停在提交前')
    ready_case = dict(status=d.FULL, state='S-report', goal_met=True, evidence=end_ids[:1])
    record = dict(
        checks=[dict(id=i, status=d.FULL, evidence=end_ids[:1]) for i in FOCUS[:2]] +
               [dict(id=FOCUS[2], **pending)], flows=flows,
        states=[dict(id='S-report', terminal_reason='本次验证到正文为止，未进行分享或提交')],
        functions=[
            dict(id='C1', feature_id='report', standard=DRIVE, name='试驾报告正文', depth='D3',
                 target='D3', proof='journey', observation='已显示 EV 01 的本次报告',
                 flow='J1', alternatives=[f['id'] for f in flows[1:]],
                 start_key='首页', endpoint='报告正文', **ready_case),
            dict(id='C2', feature_id='metrics', standard=FOCUS[1], name='行程数据', depth='D2',
                 target='D2', proof='content', observation='行驶 12 公里，用时 25 分钟',
                 endpoint='时长及里程', **ready_case),
            dict(id='C3', feature_id='review', standard=FOCUS[2], name='试驾评价', depth='D0',
                 target='D2', goal_met=False, **pending)],
        coverage_plan={
            'roots': [dict(id='M1', name='首页', status=d.FULL, evidence=['E1'])],
            'contexts': [dict(id='R1', name=ROLE, status=d.FULL, evidence=end_ids)],
            'states': [dict(id='S-report', name='已生成', status=d.FULL, evidence=end_ids)],
            'journeys': [{k: flow[k] for k in ('id', 'name', 'status', 'evidence')} for flow in flows]})
    d.save(inputs/'observations.json', record)
    fieldwork.apply(root, inputs/'observations.json')
    return Path(knowledge.freeze(root, out/'library')['entry']).parent


def sample_pool(folder, mode, fixture):
    """A portable dry run. All entries are synthetic, never a source of real permissions."""
    folder.mkdir(parents=True)
    models = []
    for name, tier, visual in [('text', 'light', False), ('eye', 'light', True),
                               ('general', 'standard', True), ('expert', 'strong', False)]:
        d.save(folder/(name+'.json'), dict(fixture, model='demo-'+name, vision=visual))
        models.append(dict(ready=name+'.json', tier=tier, ui_checked=visual, images_allowed=visual))
    example = dict(id='sim-1', model='demo-eye', stage='probe', tier='light', input=600,
                   output=100, cached=150, image=250, retry=False)
    (folder/'usage.jsonl').write_text(json.dumps(example)+'\n', encoding='utf-8')
    d.save(folder/'pool.json', dict(mode=mode, harness='fixture', models=models, usage='usage.jsonl',
                                    budget=dict(tokens=5000, reserve=1200, strong_calls=1)))


def demo(out):
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    for mode in ('import', 'compare'):
        fixture = dict(mode=mode, synthetic=True, workspace_io=True, device={},
                       text=True, vision=True, model='fixture', harness='fixture', route='合成示例，未做能力检测')
        d.save(out/(mode+'.json'), fixture)
        sample_pool(out/'routing'/mode, mode, fixture)
    books = [make_app(out, key, out/'import.json') for key in PATHS]
    example = [dict(primary='DEMO_A', feature=DRIVE, priority=1, dimension='信息架构',
                    observation='模拟甲可从服务中心或消息找回报告，模拟乙的样本在首页提供入口。',
                    impact='消息被清理后，用户可能更依赖固定入口。',
                    proposal='在模拟甲试驾完成后的首页增加报告入口，保留服务中心的历史记录。',
                    tradeoff='首页空间有限，报告入口可能挤占其他常用服务。',
                    validation='分别测试有消息和无消息时的首次找到率及回访成功率。',
                    evidence={'DEMO_A': ['E1', 'E2', 'E4', 'E5', 'E6', 'E7'], 'DEMO_B': ['E1', 'E2']},
                    reviewer='示例评议，按合成记录编写')]
    # The second route is a separate verified journey within the same business.
    d.save(out/'findings.json', example)
    result = comparison.compare(books, out/'report', out/'compare.json',
                                '试驾后，如何让用户更快找回报告？', primary='DEMO_A',
                                only=FOCUS, findings=out/'findings.json', include_images=True)
    return dict(synthetic=True, books=[str(path) for path in books],
                inputs=str(out/'examples'), **result)


def commands(sub):
    p = sub.add_parser('demo', help='用合成数据演练双视图及离线比较，不连接手机')
    p.add_argument('out', type=Path)
    p.set_defaults(fn=demo)
