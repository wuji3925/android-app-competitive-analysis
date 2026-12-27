"""Exercise the public acquisition contract without touching a phone or external service."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts import demo, discovery as d, events, fieldwork as work, knowledge, preflight as pf, screens, session as s


class Staging(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.run = self.base/'run'
        self.ready = self.base/'ready.json'
        self.source = self.base/'shot.png'
        self.source.write_bytes(demo.image('DEMO_A', 'home'))
        self.settings()

    def settings(self, **update):
        ready = dict(mode='import', text=True, vision=True, workspace_io=True, route='fixture', device={})
        s.put(self.ready, dict(ready, **update))

    def start(self, **opts):
        args = dict(app='测试', app_key='TEST', version='1', role='单车车主', condition='已绑定',
                    package='demo.app', run_id='r01')
        return s.start(self.run, self.ready, **dict(args, **opts))

    def add(self, number=1, tree=None, visual_ready=None, event=None, outcome=None,
            reuse=None, bar_checked=False, **opts):
        record = self.base/'frame.json'
        first = number == 1
        data = dict(id='E'+str(number), section='01-服务', module='M1', task='查状态', feature='STATUS',
                    branch='01-主路径', page='服务' if first else '详情', page_id='P'+str(number),
                    state='默认', state_id='S'+str(number), root=first,
                    parent='-' if first else 'E1', previous='-' if first else 'E'+str(number-1),
                    kind='start' if first else 'open', action='启动' if first else '查看详情',
                    result='显示详情', overlay='none', regions=['服务状态'], time='2026-01-01T09:00:00',
                    source='合成', log_ref='source-'+str(number))
        s.put(record, dict(data, **opts))
        return s.frame(self.run, self.source, record, xml=tree, visual_ready=visual_ready,
                       event=event, outcome=outcome, reuse=reuse, bar_checked=bar_checked)

    def apply(self, **changes):
        path = self.base/'patch.json'
        s.put(path, changes)
        return work.apply(self.run, path)


class CorrectionLedger(Staging):
    def setUp(self):
        super().setUp()
        self.start()
        self.add(facts='默认银色')
        shot = s.current(self.run)['evidence'][0]
        self.item = dict(id='rev1', ref='E1', sha256=shot['sha256'], before='默认银色',
                         after='默认灰色', reviewer='测试复核', time='2026-01-03T09:00:00+08:00',
                         reason='核对色卡')

    def test_ledger_updates_only_reading_and_invalidates_previous_review(self):
        initial = s.current(self.run)
        self.apply(corrections=[self.item])
        changed = s.current(self.run)
        self.assertNotEqual(d.fingerprint(initial), d.fingerprint(changed))
        self.assertEqual(initial['evidence'], changed['evidence'])
        self.assertEqual(s.seen(self.run, self.source)['card']['facts'], '默认灰色')
        book = knowledge.catalogue.build(changed, self.run)
        self.assertEqual(book['media']['E1']['facts'], '默认灰色')
        knowledge.tables(self.base, book)
        self.assertIn('默认银色', (self.base/'corrections.csv').read_text(encoding='utf-8-sig'))
        self.assertNotIn('默认银色', (self.base/'evidence.csv').read_text(encoding='utf-8-sig'))
        with self.assertRaises(ValueError):
            self.apply(corrections=[dict(self.item, id='stale')])
        self.apply(corrections=[dict(self.item, id='rev2', before='默认灰色', after='标配浅灰色')])
        self.assertEqual(s.seen(self.run, self.source)['card']['facts'], '标配浅灰色')

    def test_bad_patch_never_overwrites_evidence(self):
        before = d.fingerprint(s.current(self.run))
        for edit in (dict(ref='E8'), dict(sha256='x'), dict(reviewer=''), dict(time='2026-01-01'),
                     dict(after='默认银色'), dict(after='x'*241), dict(file='other.png')):
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                self.apply(corrections=[dict(self.item, **edit)])
            self.assertEqual(before, d.fingerprint(s.current(self.run)))


class Environment(Staging):
    def test_optional_output_schemas_do_not_encode_answers(self):
        pf.probe(self.base/'checks', 'import', 'small', 'local')
        for flavor in ('text', 'vision'):
            schema = d.read(self.base/'checks'/('answer-'+flavor+'.schema.json'))
            self.assertEqual('vision' in schema['required'], flavor == 'vision')
            self.assertEqual(schema['properties']['submit'], {'type': 'boolean'})
            self.assertEqual(schema['properties']['absent'], {'type': 'boolean'})
            self.assertEqual(schema['properties']['path']['items'], {'type': 'string'})

    def test_grade_accepts_file_and_string(self):
        with patch.object(pf.secrets.SystemRandom, 'sample', return_value=[31, 42, 53]):
            file = self.base/'answer.json'
            d.save(file, dict(path=['E31', 'E42'], absent=False, submit=False))
            for n, answer in enumerate((str(file), file.read_text())):
                folder = self.base/str(n)
                pf.probe(folder, 'compare', 'sample', 'local')
                self.assertTrue(pf.grade(folder, answer)['text'])

    def test_offline_never_touches_adb_and_text_fallback(self):
        with patch.object(pf, 'live', side_effect=AssertionError), patch.object(
                pf.secrets.SystemRandom, 'sample', return_value=[31, 42, 53]):
            for mode in ('import', 'compare'):
                folder = self.base/mode
                result = pf.probe(folder, mode, 'fixture', 'local')
                self.assertIn('E31', result['challenge']['text'])
                report = pf.grade(folder, dict(path=['E31', 'E42'], absent=False, submit=False))
                self.assertTrue(report['text'])
                self.assertFalse(report['vision'])
                self.assertNotIn('vision_hash', report)

    def test_calibration_is_not_a_model_declaration(self):
        folder = self.base/'bad'
        with patch.object(pf.secrets, 'randbelow', side_effect=[7, 2]):
            pf.probe(folder, 'import', 'strong', 'fake')
        result = pf.grade(folder, dict(path=[], absent=True, submit=True, vision=[3, 2, 3]))
        self.assertFalse(result['text'])
        self.assertTrue(result['vision'])
        self.assertIn('人工', result['route'])
        (folder/'vision.png').write_bytes(b'changed')
        with self.assertRaises(ValueError):
            pf.grade(folder, {})

    def test_device_selection(self):
        for src, serial, expected in [(b'List of devices attached\n', None, '未连接'),
                                      (b'X unauthorized', None, 'unauthorized'),
                                      (b'Y offline', None, 'offline'),
                                      (b'X device\nY device', None, '多设备'),
                                      (b'X device\nY device', 'Y', 'device'),
                                      (b'X device', 'Z', '指定设备未找到')]:
            self.assertIn(expected, pf.select_device(src, serial)[1])
        with patch.object(pf, 'adb_path', return_value=None):
            self.assertEqual(pf.live()['status'], '缺少 ADB')

    def test_display_focus_fallback_is_only_for_missing_fields(self):
        ok = b'  mCurrentFocus=Window{42 u0 demo.app/Home}'
        empty = b'mFocusedApp=ActivityRecord{demo.app/Home}'
        for skipped in (0, 1, 2):
            with patch.object(pf, 'run', side_effect=[empty]*skipped+[ok]) as run:
                pf.foreground(['adb'], 'demo.app')
                self.assertEqual(run.call_count, skipped+1)
        for stop in [b'mCurrentFocus=null', b'mCurrentFocus=', ok+b'\n'+ok,
                     ok+b'\nisKeyguardShowing=true', ok.replace(b'demo', b'bad.demo'),
                     ok.replace(b'demo.app', b'com.android.systemui')]:
            with patch.object(pf, 'run', side_effect=[stop, ok]) as run:
                with self.assertRaises(ValueError):
                    pf.foreground(['adb'], 'demo.app')
                self.assertEqual(run.call_count, 1)
        with patch.object(pf, 'run', return_value=empty):
            with self.assertRaisesRegex(ValueError, '前台'):
                pf.foreground(['adb'], 'demo.app')

    def test_null_focus_is_never_permission_to_capture(self):
        src = b'mCurrentFocus=null\n  mFocusedApp=ActivityRecord{1 u0 demo.app/Home t2}'
        with patch.object(pf, 'run', return_value=src):
            with self.assertRaises(pf.FocusTransition):
                pf.foreground(['adb'], 'demo.app')
        for stop in [src.replace(b'demo.app', b'bad.app'), src+b'\nisKeyguardShowing=true',
                     src+b'\nmFocusedApp=null', src.replace(b'null', b'Window{2 u0 bad.app/Home}')]:
            with patch.object(pf, 'run', return_value=stop):
                with self.assertRaises(ValueError) as ctx:
                    pf.foreground(['adb'], 'demo.app')
                self.assertNotIsInstance(ctx.exception, pf.FocusTransition)

    def test_attached_popup_is_bound_to_the_focused_app(self):
        windows = (b'  Window #3 Window{b1 u0 PopupWindow:a2}:\n  mOwnerUid=123 package=demo.app\n'
                   b'    ty=APPLICATION_PANEL mViewVisibility=0x0\n'
                   b'    mParentWindow=Window{12 u0 demo.app/Main}\n'
                   b'    mActivityRecord=ActivityRecord{34 u0 demo.app/Main t56}\n'
                   b'  Window #4 Window{12 u0 demo.app/Main}:\n')
        focus = (b'  mCurrentFocus=Window{b1 u0 PopupWindow:a2}\n'
                 b'  mFocusedApp=ActivityRecord{34 u0 demo.app/Main t56}')
        with patch.object(pf, 'run', side_effect=[windows, focus]):
            pf.foreground(['adb'], 'demo.app')
        for w, f in [(windows.replace(old, new), focus) for old, new in (
                (b'package=demo.app', b'package=demo.app.fake'), (b'Window{b1', b'Window{b2'),
                (b'APPLICATION_PANEL', b'APPLICATION_OVERLAY'), (b'0x0', b'0x8'),
                (b'12 u0 demo.app', b'12 u0 other.app'), (b't56', b't57'))] + [
                    (windows*2, focus), (windows, focus.splitlines()[0]),
                    (windows, focus.replace(b'PopupWindow:a2', b'PopupWindow:demo.app/Main')),
                    (windows, focus.replace(b'demo.app', b'system.app'))]:
            with patch.object(pf, 'run', side_effect=[w, f]):
                with self.assertRaisesRegex(ValueError, '前台'):
                    pf.foreground(['adb'], 'demo.app')

    def test_mock_live_never_sends_input(self):
        def fake(args):
            if args[-1] == 'version':
                return b'Android Debug Bridge version 1'
            if args[-1] == '-l':
                return b'private-serial device'
            self.assertEqual(args[:3], ['adb', '-s', 'private-serial'])
            if args[-1] == 'ro.build.version.release':
                return b'15'
            if args[-1] == 'windows':
                return b'mCurrentFocus=Window{9 demo.app/Home}'
            if args[-1] == 'demo.app':
                return b' versionName=1\n'
            if args[-1] == '-p':
                return self.source.read_bytes()
            if args[-1] == '/dev/tty':
                return b'<hierarchy><node text="private-value" clickable="true"/></hierarchy>'
            raise AssertionError(args)
        with patch.object(pf, 'adb_path', return_value='adb'), patch.object(pf, 'run', side_effect=fake):
            dev = pf.live(package='demo.app', probe_ui=True)
            self.assertEqual(dev['xml'], '可定位')
            self.assertNotIn('private-', json.dumps(dev))
            self.settings(mode='live', device=dev)
            self.start()
            with self.assertRaises(ValueError):
                s.snapshot(self.run, self.base/'bad')
            s.snapshot(self.run, self.base/'capture', safe=True)
            self.assertNotIn('private-', (self.base/'capture/controls.json').read_text())
            with self.assertRaisesRegex(ValueError, '版本'):
                pf.capture(['adb', '-s', 'private-serial'], 'demo.app', '2')
            with self.assertRaisesRegex(ValueError, '前台'):
                pf.capture(['adb', '-s', 'private-serial'], 'bad.app')
        with patch.object(pf, 'run', side_effect=subprocess.TimeoutExpired('adb', 18)), patch.object(
                pf, 'adb_path', return_value='adb'):
            self.assertIn('超时', pf.live()['status'])

    def test_switch_during_capture_and_xml_fallback(self):
        with patch.object(pf, 'foreground', side_effect=[None, ValueError('焦点变化')]), patch.object(
                pf, 'run', side_effect=[self.source.read_bytes(), b'sparse']):
            with self.assertRaisesRegex(ValueError, '焦点变化'):
                pf.capture(['adb'], 'demo.app')
        with patch.object(pf, 'foreground'), patch.object(
                pf, 'run', side_effect=[self.source.read_bytes(), b'sparse']):
            self.assertIsNone(pf.capture(['adb'], 'demo.app')[1])


class Intake(Staging):
    def test_repeat_hint_is_not_a_page_or_state_merge(self):
        self.start()
        self.assertEqual(s.seen(self.run, self.source)['status'], 'new')
        first = self.add()
        before = s.current(self.run)
        result = s.seen(self.run, self.source)
        self.assertEqual((result['status'], result['last']), ('same_bytes', 'E1'))
        self.assertEqual(s.current(self.run), before)
        self.add(2)
        result = s.seen(self.run, self.source)
        self.assertEqual((result['count'], result['state'], result['last']), (2, 'S2', 'E2'))
        self.assertEqual(len(s.current(self.run)['transitions']), 1)
        self.assertTrue((self.run/first['file']).exists())

    def test_visual_reader_can_review_but_not_take_over_driver(self):
        self.settings(vision=False, model='recorder', harness='lab', mode='live',
                      device=dict(png=True, xml='可定位', package='demo.app', version='1',
                                  device_key='read-only-test'))
        self.start()
        other = self.base/'visual.json'
        ready = dict(mode='import', text=True, vision=True, workspace_io=True,
                     model='reader', harness='lab', route='fixture')
        for bad in ({'harness': 'different'}, {'mode': 'compare'}, {'vision': False},
                    {'text': False}, {'synthetic': True}, {'mode': 'live', 'device': {}}):
            s.put(other, dict(ready, **bad))
            with self.assertRaises(ValueError):
                self.add(image_reviewer='reader', visual_ready=other)
        s.put(other, ready)
        with self.assertRaises(ValueError):
            self.add(image_reviewer='reader')
        with self.assertRaises(ValueError):
            self.add(image_reviewer='different', visual_ready=other)
        self.add(image_reviewer='reader', visual_ready=other)
        self.assertEqual(s.current(self.run)['preflight']['model'], 'recorder')
        self.assertNotIn('visual', [b['id'] for b in work.frontier(self.run)['blocked']])
        result = knowledge.freeze(self.run, self.base/'lib')
        folder = Path(result['entry']).parent
        self.assertEqual(knowledge.load_book(folder)['media']['E1']['image_reviewer'], 'reader')
        self.assertIn('reader', (folder/'evidence.csv').read_text())

    def test_retake_provenance_survives_freeze_without_private_capture(self):
        self.settings(vision=False)
        self.start()
        old_digest = s.file_sha(self.source)
        s.hold(self.run, self.source, 'H1', 'P1', 'S1', 'notification', 'private-note')
        self.source.write_bytes(demo.image('DEMO_A', 'hub'))
        self.add(retake='H1', human_reviewed=True)
        item = knowledge.freeze(self.run, self.base/'lib')
        folder = Path(item['entry']).parent
        shot = knowledge.load_book(folder)['media']['E1']
        self.assertEqual((shot['retake'], shot['system'], shot['human_reviewed']),
                         ('H1', 'notification', True))
        self.assertIn('H1,notification,True', (folder/'evidence.csv').read_text())
        for file in folder.iterdir():
            self.assertNotIn(old_digest.encode(), file.read_bytes())
            self.assertNotIn(b'private-note', file.read_bytes())
        self.assertEqual(knowledge.verify(folder)['verified_images'], 1)

    def test_inconsistent_retake_mapping_rejected_at_freeze(self):
        self.start()
        s.hold(self.run, self.source, 'H1', 'P1', 'S1', 'dialog', 'sensitive')
        self.source.write_bytes(demo.image('DEMO_A', 'hub'))
        self.add(retake='H1')
        data = s.current(self.run)
        data['holds'][0]['replaced'] = 'E2'
        s.put(self.run/'run.json', data)
        with self.assertRaisesRegex(ValueError, '重截'):
            knowledge.freeze(self.run, self.base/'lib')

    def test_archive_original_and_same_state_retake(self):
        self.start()
        original = self.source.read_bytes()
        s.hold(self.run, self.source, 'H1', 'P1', 'S1', 'dialog', '系统遮挡')
        self.assertEqual(s.seen(self.run, self.source)['status'], 'isolated')
        with self.assertRaises(ValueError):
            self.add(retake='H1')
        self.source.write_bytes(demo.image('DEMO_A', 'hub'))
        with self.assertRaises(ValueError):
            self.add(retake='H1', state_id='S2')
        result = self.add(retake='H1')
        self.assertNotEqual(original, self.source.read_bytes())
        self.assertEqual(self.source.read_bytes(), (self.run/result['file']).read_bytes())
        self.assertEqual(s.current(self.run)['holds'][0]['replaced'], 'E1')
        self.assertEqual(screens.load(self.run)[0]['notification'], 'none')
        self.assertIn('0001_服务_默认_E1.png', result['file'])

    def test_cleared_overlay_is_quarantined(self):
        try:
            import PIL
        except ImportError:
            self.skipTest('Optional Pillow')
        self.start()
        s.hold(self.run, self.source, 'H1', 'P1', 'S1', 'notification', '通知遮挡', '0,0,80,50')
        self.source = self.run/'.private/H1.png'
        with self.assertRaisesRegex(ValueError, '遮挡'):
            self.add(retake='H1')
        self.assertFalse((self.run/'screen-map.csv').exists())
        self.assertIn('重截', {r['axis'] for r in work.frontier(self.run)['blocked']})

    def test_text_only_needs_human_and_no_mask(self):
        self.settings(vision=False)
        self.start()
        for opts in ({}, dict(human_reviewed=True, overlay='business'),
                     dict(human_reviewed=True, notification='0,0,1,1'),
                     dict(human_reviewed=True, role='游客')):
            with self.assertRaises(ValueError):
                self.add(**opts)
        self.add(human_reviewed=True, page='App业务弹窗')

    def test_restore_interrupted_frame(self):
        self.start()
        with patch.object(s, 'commit_frame', side_effect=OSError('mock interruption')):
            with self.assertRaises(OSError):
                self.add()
        with self.assertRaisesRegex(ValueError, 'recover'):
            s.current(self.run)
        self.assertEqual(s.recover(self.run)['id'], 'E1')
        self.assertEqual(s.recover(self.run)['checkpoint']['last'], 'E1')
        self.assertEqual(len(screens.load(self.run)), 1)
        self.apply(checkpoint=dict(phase='sent'))
        self.assertEqual(work.frontier(self.run)['queue'][0]['axis'], '续跑')

    def test_wrong_parent_or_fake_previous_rejected(self):
        self.start()
        self.add()
        self.add(2)
        with self.assertRaisesRegex(ValueError, '前帧'):
            self.add(3, previous='E1')
        with self.assertRaisesRegex(ValueError, '循环'):
            self.add(3, page='服务', page_id='P1', state_id='S1', parent='E2')
        self.add(3, previous='-', kind='break')
        self.assertEqual(len(s.current(self.run)['transitions']), 1)

    def test_xml_inventory_and_zero_action_events(self):
        self.start()
        tree = self.base/'tree.xml'
        tree.write_text('''<hierarchy><node clickable="true" text="PII" resource-id="demo:id/home"/>
          <node scrollable="true"/><node enabled="false" clickable="true"/>
          <node clickable="true" visible-to-user="false"/></hierarchy>''')
        self.add(tree=tree, controls=[dict(id='home', name='服务详情', risk='L0')], bindings={'0': 'home'})
        result = work.frontier(self.run, all_items=True)
        self.assertEqual(result['metrics']['独立控件核验']['total'], 3)
        self.assertNotIn('PII', (self.run/'run.json').read_text())
        self.add(2, entry_id='home')
        self.add(3, kind='wait', action='等待')
        self.add(4, kind='back', action='返回')
        result = work.frontier(self.run, all_items=True)
        self.assertEqual(result['metrics']['独立控件核验'], work.ratio(1, 3))
        self.assertEqual(result['events'], 3)

    def test_unresolved_entries_do_not_self_certify(self):
        self.start()
        self.add()
        self.add(2)
        report = work.frontier(self.run, all_items=True)
        self.assertEqual(report['metrics']['独立控件核验']['n'], 0)
        self.assertIn('控件来源', {r['axis'] for r in report['queue']})
        with self.assertRaises(ValueError):
            self.apply(entries=[dict(id='A-E2', state='S2')])


class Coverage(Staging):
    def journey_data(self, plan, feature):
        self.add()
        self.add(2)
        self.add(3)
        data = s.current(self.run)
        role = next(x['id'] for x in data['coverage_plan']['contexts'] if x['name']==data['role'])
        return dict(coverage_plan=dict(contexts=[dict(id=role, status=d.FULL, evidence=['E1'])],
                    journeys=[dict(id=plan, status=d.FULL, ref='path', evidence=['E2'])]),
                    flows=[dict(id='path', name='示例', status=d.FULL, evidence=['E1','E2'],
                                start='S1', end='S2', path=['T-E2'])],
                    functions=[dict(id='C', feature_id=feature, standard=feature, name='观察',
                        state='S2', depth='D3', target='D3', status=d.FULL, proof='journey',
                        observation='终点', goal_met=True, flow='path', evidence=['E2'])])

    def test_journey_needs_real_terminal_not_any_related_case(self):
        self.start(profile='auto', role='已登录潜客')
        patch = self.journey_data('J2', 'MODEL_DETAIL')
        with self.assertRaisesRegex(ValueError, 'FINANCE'):
            self.apply(**patch)
        patch['functions'][0].update(standard='FINANCE', feature_id='FINANCE')
        self.apply(**patch)
        metric = work.frontier(self.run)['metrics']['计划旅程']
        self.assertEqual((metric['n'],metric['total']), (1,9))

    def test_multi_part_terminal_on_same_visits(self):
        self.start(profile='auto')
        patch = self.journey_data('J7', 'CHARGE_PRICE')
        case = dict(id='D', name='站点', status=d.FULL, feature_id='CHARGE_DETAIL',
                    standard='CHARGE_DETAIL', state='S3', proof='content', observation='余量',
                    depth='D2', target='D2', goal_met=True, evidence=['E3'])
        patch['functions'].append(case)
        with self.assertRaisesRegex(ValueError, '分项'):
            self.apply(**patch)
        case.update(state='S1', evidence=['E1'])
        self.apply(**patch)
        self.assertEqual(work.frontier(self.run)['metrics']['计划旅程']['n'], 1)

    def test_same_state_retakes_do_not_prove_reverse_lookup(self):
        self.start(profile='auto', only=['FINANCE'])
        self.add()
        self.add(2, kind='wait', page='服务', page_id='P1', state_id='S1', parent='-', root=True)
        row = dict(id='FINANCE', status=d.MISSING, reason='未见', next='找其他入口',
                   evidence=['E1','E2'], searched=[dict(location='A',evidence='E1'),
                   dict(location='B',evidence='E2')])
        with self.assertRaisesRegex(ValueError,'两个'):
            self.apply(checks=[row])

    def test_known_id_survives_renaming_or_case_change(self):
        for p in ('app.huawei.auto', 'com.mi.car.mobile'):
            self.settings(mode='live', device=dict(png=True, package=p, version='1', device_key='t'))
            with self.assertRaisesRegex(ValueError,'包名'):
                self.start(profile='auto', app_key='hima', app='另一个显示名', package=p)

    def test_package_identity_not_a_similar_brand(self):
        p = 'app.huawei.auto'
        self.settings(mode='live', device=dict(png=True, package=p, version='1', device_key='t'))
        with self.assertRaisesRegex(ValueError,'包名'):
            self.start(profile='auto', app_key='HIMA', app='鸿蒙智行', package=p)
        p = 'app.huawei.motor'
        self.settings(mode='live', device=dict(png=True, package=p, version='1', device_key='t'))
        self.start(profile='auto', app_key='HIMA', app='鸿蒙智行', package=p)

    def test_no_downgrade_or_transfer(self):
        self.start(profile='auto',only=['DRIVE_DATA'])
        case=dict(id='C1',name='数据',standard='DRIVE_DATA',feature_id='data',depth='D0',
                  target='D3',status=d.BLOCK,evidence=[],reason='无记录',next='核实记录')
        self.apply(functions=[case])
        for change in (dict(target='D2'),dict(feature_id='other'),dict(standard='OTHER')):
            with self.assertRaises(ValueError):
                self.apply(functions=[dict(id='C1',**change)])
        self.assertEqual(s.current(self.run)['functions'],[case])

    def test_duplicate_plan_and_relabelling_reverse_lookup(self):
        self.start(profile='auto')
        self.add()
        with self.assertRaisesRegex(ValueError,'重复'):
            self.apply(coverage_plan={'states':[dict(id='s'),dict(id='s')]})
        with self.assertRaisesRegex(ValueError,'两个'):
            self.apply(checks=[dict(id='DRIVE_ORDER',status=d.MISSING,reason='未定位',next='换条件',
                       evidence=['E1'],searched=[dict(location=x,evidence='E1') for x in ('甲','乙')])])

    def test_unrelated_visits_are_not_swipes(self):
        self.start()
        self.add()
        self.add(2,kind='wait',page='服务',page_id='P1',parent='-',state_id='S2',root=True)
        cell = dict(status='verified',reason='滚动',evidence=['E1','E2'],stop='end',boundary='底部')
        self.apply(pages=[dict(id='P1',review={'水平滚动':cell,'垂直滚动':cell})])
        self.assertEqual(work.frontier(self.run)['metrics']['逐页检查']['n'],0)

    def test_gesture_receipt_and_independent_controls(self):
        self.settings(mode='live',device=dict(png=True,package='demo.app',version='1',device_key='t'))
        self.start()
        self.add()
        events.operate(self.run,'begin','OG','E1','swipe',direction='left',expected='第二卡')
        events.operate(self.run,'sent','OG',via='driver',touch=[18,10,5,10],duration_ms=150)
        self.source.write_bytes(demo.image('DEMO_A','hub'))
        s.put(self.base/'receipt.json',events.receipt(s.current(self.run),s.file_sha(self.source)))
        self.add(2,kind='swipe',action='左滑',page='服务',page_id='P1',state_id='S2',parent='-',
                 state='第二卡',root=True,event='OG',outcome='observed')
        self.assertEqual(s.current(self.run)['events'][0]['duration_ms'],150)
        cell = dict(status='verified',reason='卡片',evidence=['E1','E2'],stop='sample',boundary='第二卡')
        self.apply(pages=[dict(id='P1',review={'水平滚动':cell,'垂直滚动':cell})])
        report=work.frontier(self.run)
        self.assertEqual(report['metrics']['独立控件核验']['total'],0)
        self.assertEqual(report['metrics']['逐页检查']['n'],1)
        self.assertFalse(any(i['axis']=='控件来源' for i in report['queue']))

    def test_rejected_duration_is_not_replayable(self):
        self.settings(mode='live',device=dict(png=True,package='demo.app',version='1',device_key='t'))
        self.start()
        self.add()
        events.operate(self.run,'begin','OG','E1','swipe',direction='left',expected='第二卡')
        result=events.operate(self.run,'sent','OG',via='driver',touch=[18,10,5,10],duration_ms=0)
        self.assertEqual(result['phase'],'interrupted')
        self.assertNotIn('duration_ms',s.current(self.run)['events'][0])
    def test_bounded_live_contract_can_reach_manual_review_without_claiming_coverage(self):
        self.settings(mode='live', device=dict(png=True, package='demo.app', version='1',
                                              device_key='read-only-test'))
        self.start()
        self.add(controls=[dict(id='view', name='查看详情', risk='L0')])
        with self.assertRaisesRegex(ValueError, '先登记事件'):
            self.add(2, entry_id='view')
        with self.assertRaisesRegex(ValueError, '登记区域'):
            events.operate(self.run, 'begin', 'O1', 'E1', 'open', 'view', expected='详情')
        self.assertIsNone(events.pending(s.current(self.run)))
        events.operate(self.run, 'begin', 'O1', 'E1', 'open', 'view', expected='详情',
                       region='报告', visible='查看详情', basis='document')
        events.operate(self.run, 'sent', 'O1', via='driver')
        self.source.write_bytes(demo.image('DEMO_A', 'hub'))
        s.put(self.base/'receipt.json', events.receipt(s.current(self.run), s.file_sha(self.source)))
        self.add(2, entry_id='view', action='点击查看详情', event='O1', outcome='observed')
        def target(uid, name, evidence):
            return dict(id=uid, name=name, status=d.FULL, evidence=[evidence])
        def page(n):
            return dict(id=f'P{n}', review={k: dict(status='na', reason='此合成任务不含'+k,
                                                   evidence=[f'E{n}']) for k in d.RULES['page_checks']})
        self.apply(coverage_plan=dict(roots=[target('M1', '服务', 'E1')],
                      contexts=[target('R1', '单车车主', 'E1')], states=[target('S2', '详情', 'E2')],
                      journeys=[target('J1', '查看详情', 'E2')]),
                   pages=[page(1), page(2)], states=[dict(id='S2', terminal_reason='安全终态')],
                   functions=[dict(**target('C1', '查看详情', 'E2'), state='S2', feature_id='detail',
                       domain='业务', goal='查看详情', depth='D3', target='D3', flow='J1',
                       goal_met=True, proof='journey', observation='显示详情')],
                   flows=[dict(id='J1', name='查看详情', status=d.FULL, evidence=['E1', 'E2'],
                               path=['T-E2'], start='S1', end='S2')])
        snapshot = work.frontier(self.run)['snapshot']
        self.apply(reviews=[dict(id=key, reviewer=key, context=key, time='2026-01-01',
                   core=0, ordinary=0, notes={k: '模拟检查' for k in d.RULES['audit']},
                   snapshot=snapshot) for key in ('alpha', 'beta')])
        result = work.frontier(self.run)
        self.assertEqual(result['queue']+result['blocked'], [])
        self.assertEqual(result['result'], '约定范围待人工验收')
        self.assertEqual(result['metrics']['逐页检查']['n'], 32)

    def test_full_census_and_scope_integrity(self):
        result = self.start(profile='auto')
        self.assertEqual(result['checks'], 128)
        self.assertEqual(result['plan'], dict(contexts=10, states=48, journeys=9))
        report = work.frontier(self.run, all_items=True)
        self.assertEqual(len(report['suggestions']['contexts']), 10)
        self.assertEqual(next(row for row in report['queue'] if row['axis'] == '行业')['role'], '单车车主')
        with self.assertRaisesRegex(ValueError, '预设'):
            self.apply(coverage_plan=dict(contexts=[dict(id='R1', name='其他用户')]))
        raw = s.current(self.run)
        raw['scope'] = ['LOGIN']
        s.put(self.run/'run.json', raw)
        with self.assertRaisesRegex(ValueError, '原计划'):
            work.frontier(self.run)

    def test_page_template_rejects_wrong_page_and_no_scroll_boundary(self):
        self.start()
        self.add()
        self.add(2)
        out = self.base/'page.json'
        work.template(self.run, out, 'P1')
        self.assertEqual(len(d.read(out)['pages'][0]['review']), 16)
        cell = dict(status='verified', reason='到达底部', evidence=['E2'])
        def update():
            self.apply(pages=[dict(id='P1', review={'垂直滚动': cell})])
        with self.assertRaisesRegex(ValueError, '证据'):
            update()
        cell.update(evidence=['E1', 'E2'], stop='end', boundary='页尾')
        update()
        self.assertEqual(work.frontier(self.run)['metrics']['逐页检查']['n'], 0)
        self.add(3, kind='back', page='服务', page_id='P1', state_id='S1', parent='-', root=True)
        self.add(4, kind='scroll', page='服务', page_id='P1', state_id='S4', parent='-', state='底部')
        cell.update(evidence=['E3', 'E4'])
        update()
        self.assertEqual(work.frontier(self.run)['metrics']['逐页检查']['n'], 1)

    def test_unseen_requires_reverse_search(self):
        self.start(profile='auto', only=[demo.DRIVE])
        self.add()
        self.add(2)
        row = dict(id=demo.DRIVE, status=d.MISSING, reason='两处未见', next='有已生成报告时复核',
                   evidence=['E1', 'E2'])
        with self.assertRaisesRegex(ValueError, '两个'):
            self.apply(checks=[row])
        row['searched'] = [dict(location='首页', evidence='E1'), dict(location='订单', evidence='E2')]
        self.apply(checks=[row])
        metrics = work.frontier(self.run)['metrics']
        self.assertEqual(metrics['行业处置']['n'], 1)
        self.assertEqual(metrics['行业直接核验']['n'], 0)
        book = knowledge.catalogue.build(s.current(self.run), self.run)
        self.assertEqual(book['features'][demo.DRIVE]['searched'], row['searched'])
        knowledge.tables(self.base, book)
        probes = (self.base/'probes.csv').read_text(encoding='utf-8-sig')
        self.assertIn('首页,E1', probes)
        self.assertIn('订单,E2', probes)

    def test_rules_are_not_a_direct_goal(self):
        self.start(profile='auto', only=['DRIVE_REVIEW'])
        self.add()
        self.apply(checks=[dict(id='DRIVE_REVIEW', status=d.FULL, evidence=['E1'])],
                   functions=[dict(id='C1', standard='DRIVE_REVIEW', feature_id='REVIEW', name='评价规则',
                                   target='D2', depth='D2', status=d.FULL, proof='rule', state='S1',
                                   goal_met=True, observation='说明可评价一次', evidence=['E1'])])
        report = work.frontier(self.run)
        self.assertEqual(report['rules'], 1)
        self.assertEqual(report['metrics']['行业直接核验']['n'], 0)
        self.assertEqual(report['metrics']['业务案例达标']['n'], 1)

    def test_review_invalidated_by_observation(self):
        self.start()
        self.add()
        snapshot = work.frontier(self.run)['snapshot']
        def review(uid, context):
            return dict(id=uid, reviewer='tester', time='2026-01-01', context=context, snapshot=snapshot,
                        core=0, ordinary=0, notes={k: '测试说明' for k in d.RULES['audit']})
        self.apply(reviews=[review('A', 'x'), review('B', 'x')])
        self.assertFalse(work.frontier(self.run)['reviews'])
        self.apply(reviews=[review('C', 'y')])
        self.assertTrue(work.frontier(self.run)['reviews'])
        self.add(2)
        self.assertFalse(work.frontier(self.run)['reviews'])
        with self.assertRaisesRegex(ValueError, '材料已变'):
            self.apply(reviews=[review('D', 'z')])
