"""Integration on isolated synthetic PNGs. No driver commands or network."""
from pathlib import Path
from unittest.mock import patch

from scripts import brief, demo, discovery as d, events, fieldwork, knowledge, session as s

if __package__:
    from .test_fieldwork import Staging
else:
    from test_fieldwork import Staging


class Receipts(Staging):
    def setUp(self):
        super().setUp()
        self.settings(mode='live', device=dict(png=True, package='demo.app', version='1'))
        self.start(synthetic=True)
        self.add(controls=[
            dict(id='go', name='详情', risk='L0'),
            dict(id='pay', name='提交', risk='L3'),
            dict(id='unknown', name='未核实'),
            dict(id='off', name='停用', risk='L0', hint=dict(enabled=False)),
            dict(id='tab', name='分类', risk='L1')])

    def begin(self, oid='O1', before='E1', kind='open', entry='go', direction=None):
        return events.operate(self.run, 'begin', oid, before, kind, entry, direction, '核对显示')

    def sent(self, oid='O1', via='driver'):
        return events.operate(self.run, 'sent', oid, via=via)

    def proof(self, page='hub'):
        self.source.write_bytes(demo.image('DEMO_A', page))
        receipt = events.receipt(s.current(self.run), s.file_sha(self.source))
        s.put(self.base/'receipt.json', receipt)
        return receipt

    def finish(self, **args):
        return self.add(2, **dict(dict(event='O1', outcome='observed', action='点击详情'), **args))

    def test_side_effect_is_historical_evidence_but_not_a_route(self):
        self.begin()
        self.sent()
        self.proof()
        self.finish()
        before = s.current(self.run)
        halt = dict(id='go', safety_stop=dict(event='O1', seen='E2'), status=d.HUMAN,
                    reason='观察到非预期影响', next='不得重放')
        for wrong in [dict(event='O2', seen='E2'), dict(event='O1', seen='E1')]:
            with self.assertRaises(ValueError):
                self.apply(entries=[dict(halt, safety_stop=wrong)])
        self.apply(entries=[halt])
        saved = s.current(self.run)
        self.assertEqual(events.timeline(before), events.timeline(saved))
        self.assertEqual(events.safety_stops(saved), {'go'})
        out = knowledge.catalogue.build(saved, self.run)
        edge = next(iter(out['edges'].values()))
        self.assertTrue(edge['cut'] and edge['safety_stop'])
        self.assertTrue(any(r['axis']=='风险停止' for r in out['audit']['blocked']))
        knowledge.tables(self.base, out)
        self.assertIn('O1', (self.base/'safety-stops.csv').read_text(encoding='utf-8-sig'))
        with self.assertRaisesRegex(ValueError,'禁止重放'):
            self.begin('O2','E2')
        with self.assertRaisesRegex(ValueError,'禁止改写'):
            self.apply(entries=[dict(id='go', status=d.FULL)])
        with self.assertRaisesRegex(ValueError,'不能作为完成旅程'):
            self.apply(flows=[dict(id='walk',name='查详情',status=d.FULL,start='S1',end='S2',
                                   path=[edge['id']],evidence=['E1','E2'])])

    def test_excluded_control_cannot_be_activated_from_an_earlier_frame(self):
        self.apply(entries=[dict(id='go',status=d.NA,reason='已证实为同一位置的副本')])
        with self.assertRaisesRegex(ValueError,'排除'):
            self.begin()
        self.assertIsNone(events.pending(s.current(self.run)))

    def test_state_label_correction_keeps_the_id_and_original_text(self):
        with self.assertRaisesRegex(ValueError,'显示名称'):
            self.apply(states=[dict(id='S1', display_name='更新后')])
        self.apply(states=[dict(id='S1', display_name='跨时段', label_reason='首帧与末帧时间不同')])
        out=knowledge.catalogue.build(s.current(self.run), self.run)
        self.assertEqual(out['states']['S1']['name'], '跨时段')
        self.assertEqual(out['states']['S1']['original_name'], '默认')
        knowledge.tables(self.base, out)
        self.assertIn('首帧与末帧', (self.base/'state-labels.csv').read_text(encoding='utf-8-sig'))

    def test_reject_preset_prompts_and_history_before_intent(self):
        original = (self.run/'run.json').read_bytes()
        for kind, entry in (('open','go'), ('tab','tab'), ('local','tab')):
            for region, visible in [('加电答疑','租用和买断'), ('服务·了解更多','G9L正式上市'),
                                    ('大家都在搜','商品'), ('猜你想问','配置'),
                                    ('活动','该选哪款？'), ('在线 客服','关闭'),
                                    ('搜索推荐','车载冰箱'), ('设置','一键登录'),
                                    ('服务助手','近期资讯'), ('门店','获取报价'),
                                    ('Quick Reply','Review'), ('选项','同意并继续'),
                                    ('车辆','激活钥匙'), ('试驾','Contact Dealer'),
                                    ('文档','联\u200b系门店'), ('服务','立即预约')]:
                with self.subTest(kind=kind, visible=visible), self.assertRaisesRegex(ValueError,'停止点按'):
                    events.operate(self.run, 'begin', 'O1', 'E1', kind, entry, expected='阅读',
                                   region=region, visible=visible, basis='document')
        self.assertEqual(original, (self.run/'run.json').read_bytes())
        self.assertIsNone(events.pending(s.current(self.run)))

    def test_do_not_trust_short_names_and_record_review(self):
        for state, facts, name in [('S-发现-加电布局与答疑','','旧电池'), ('S-服务-了解更多','','配置'),
                                   ('S-搜索商品-热搜','','脚垫'), ('S-发现','下方有换电疑问','附近无站'),
                                   ('S-服务','','发送给好友')]:
            with self.assertRaisesRegex(ValueError,'停止点按'):
                events.review_target(dict(state=state,facts=facts), name, '卡片', '详情', 'navigation')
        for params in [(None,None,None), ('导航','返 回',None), ('  ','详情','navigation')]:
            with self.assertRaisesRegex(ValueError,'登记区域'):
                events.review_target({}, '详情', *params)
        events.operate(self.run, 'begin', 'O1', 'E1', 'open', 'go', expected='阅读',
                       region='问界车型', visible='详情', basis='document')
        review = events.pending(s.current(self.run))['review']
        self.assertEqual(review, dict(region='问界车型',visible='详情',basis='document'))
        self.sent()
        self.proof()
        self.finish()
        events.validate(s.current(self.run), closed=True)

    def test_loading_screen_is_not_a_target_even_if_button_is_visible(self):
        for label in ('列表-首帧空白','表单-加载中','卡片-切换中','listing-skeleton',
                      '试算-加载','预估总价-价格占位','轮毂-更新中'):
            with self.subTest(label=label), self.assertRaisesRegex(ValueError,'重采稳定后态'):
                events.review_target(dict(state=label),'详情','工具','详情','document')
        self.assertEqual(events.review_target(dict(state='稳定列表'),'详情','工具','详情',
                         'document')['visible'],'详情')

    def test_write_labels_on_a_misclassified_low_risk_target_leave_no_intent(self):
        original = (self.run/'run.json').read_bytes()
        for text in ('发布', '发布活动', '获取验证码', '申请退款', '立即预订', '我要询价',
                     '确认购车', '加入心愿单', '询问销售', '签署协议', '上传日志',
                     '推送至车机', '预约试驾', '申请加电', '启动充电', '参与话题',
                     '添 加 到 购 物 车', '发\u2060送', '【领券】', '【同意】',
                     '允许访问位置', '允许一次', '同意协议', '确认登录', 'Allow once',
                     'Sign in', 'Add to cart', 'Request a Quote', 'Book a test drive',
                     'Start charging'):
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, '停止点按'):
                events.operate(self.run, 'begin', 'O1', 'E1', 'open', 'go',
                               expected='查看', region='顶部', visible=text, basis='document')
        self.assertEqual(original, (self.run/'run.json').read_bytes())
        self.assertIsNone(events.pending(s.current(self.run)))

    def test_public_reading_labels_are_not_mistaken_for_actions(self):
        for text in ('加电', '发布会亮点', '我的发布', '试驾记录', '预约试驾说明', '车型参数表',
                     '收藏列表', '可用门店', '价格说明', '新一代 SU7', '已完成试驾', '付款记录',
                     '使用手册', 'Sign in history', 'Vehicle details'):
            with self.subTest(text=text):
                review = events.review_target({}, text, '栏目', text, 'navigation')
                self.assertEqual(review['visible'], text)

    def test_display_equivalent_labels_are_ambiguous_even_when_one_is_disabled(self):
        for alt in ('车系Ａ', '车系a', '车 系\u200bA', '车系\u2060A'):
            with self.subTest(alt=alt):
                targets = events.targets([dict(id='a', name='车系 A', risk='L0'),
                                          dict(id='b', name=alt, risk='L0', hint=dict(enabled=False)),
                                          dict(id='c', name='车系 B', risk='L0')])
                self.assertEqual(targets, {'c': ['车系 B', 'L0']})

    def test_loading_evidence_can_be_explicit_in_facts_only(self):
        for text in ('只见骨架屏，内容正在加载', '当前价格仍在重算中', '加载中', '正在加载新方案',
                     '附近门店仍在加载', '图片尚未加载完成'):
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, '重采稳定后态'):
                events.review_target({'state':'S1', 'facts':text}, '详情','工具','详情','document')
        for text in ('加载中提示已消失，内容稳定', '页面已加载完毕', '价格更新完成',
                     '从加载中的页面切至城市列表', '已无加载中提示'):
            self.assertFalse(events.transitional({'state':'S1', 'facts':text}))

    def test_incomplete_targets_and_hidden_side_effects_override_risk_tags(self):
        for text in ('车系栏最右（半露）', '第四格（右端局部）', '灰显选项', '遮住末字截断',
                     '仅本次允许','订阅','申请试驾','开始升级','立即安装','加入群聊','保存配置',
                     '收藏', '发起求助', 'Pay Now', '同 意', '启用'):
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, '停止点按'):
                events.review_target(dict(state='已加载'),'详情','右上角',text,'navigation')
        self.assertIsNotNone(events.review_target(dict(state='已加载'),'已收藏列表','上栏','我的收藏',
                                                  'navigation'))

    def test_similar_thumbnail_has_no_authority_to_reuse_details(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest('可选 Pillow')
        # Simulate a single tiny badge outside the status bar, at the same location.
        self.source.write_bytes(demo.image('DEMO_A','home'))
        with Image.open(self.source) as image:
            held = image.convert('RGB')
        x,y = held.width-3,held.height-3
        old = held.getpixel((x,y))
        held.putpixel((x,y),((old[0]+1)%256,old[1],old[2]))
        held.save(self.source)
        self.assertEqual(s.seen(self.run,self.source)['status'],'new')

    def test_control_box_recorded_with_actual_driver_coordinates(self):
        events.operate(self.run, 'begin', 'O1', 'E1', 'open', 'go', expected='核实',
                       bounds=[0, 0, 6, 6])
        result = events.operate(self.run, 'sent', 'O1', via='driver', touch=['0', '5'])
        self.assertEqual(result['phase'], 'sent')
        self.proof()
        self.finish()
        row = s.current(self.run)['events'][0]
        self.assertEqual((row['bounds'], row['touch']), ([0, 0, 6, 6], [0, 5]))
        self.assertEqual(row['phase'], 'observed')

    def test_box_rejects_impossible_intent_and_missed_tap_cannot_be_replayed(self):
        for bad in ([3, 3, 1, 1], [0, 0, 10**6, 10], [-1, 0, 1, 1], [1, 2, 3], [True, 0, 3, 4]):
            with self.assertRaises(ValueError):
                events.operate(self.run, 'begin', 'O1', 'E1', 'open', 'go', expected='查看', bounds=bad)
        events.operate(self.run, 'begin', 'O1', 'E1', 'open', 'go', expected='查看', bounds=[0, 0, 3, 3])
        rejected = events.operate(self.run, 'sent', 'O1', via='driver', touch=[3, 1])
        self.assertEqual(rejected['phase'], 'interrupted')
        data = s.current(self.run)
        self.assertTrue(events.need_break(data))
        self.assertIn('sent', data['events'][0])
        self.assertTrue(data['events'][0]['touch_rejected'])
        with self.assertRaises(ValueError):
            self.sent()
        with self.assertRaises(ValueError):
            self.begin('O2')

    def test_missing_required_coordinates_close_the_sent_intent(self):
        events.operate(self.run, 'begin', 'O1', 'E1', 'open', 'go', expected='查看', bounds=[0, 0, 3, 3])
        self.assertEqual(self.sent()['phase'], 'interrupted')
        self.assertTrue(events.need_break(s.current(self.run)))

    def test_direction_and_invalid_driver_data(self):
        for (a, b, c, y), direction in [((2, 4, 2, 1), 'up'), ((2, 1, 2, 4), 'down'),
                                        ((4, 1, 2, 1), 'left'), ((1, 1, 4, 1), 'right')]:
            e = dict(via='driver', kind='scroll', direction=direction, sent='t',
                     screen=[10, 10], touch=[a, b, c, y])
            events.touch_check(e)
            for bad in ([a, b], [c, y, a, b], [1, 1, 1, 1], [1, 1, 2, 2], [1, 1, 10, 9]):
                with self.assertRaises(ValueError):
                    events.touch_check(dict(e, touch=bad))
        self.begin()
        self.assertEqual(events.operate(self.run, 'sent', 'O1', via='driver',
                                        touch=['not-a-coordinate'])['phase'], 'interrupted')
        self.assertNotIn('not-a-coordinate', (self.run/'run.json').read_text())

    def test_open_return_duplicate_visits_and_route_uses_receipts(self):
        self.begin()
        self.sent()
        self.proof()
        self.finish()
        self.begin('O2', 'E2', 'back', None)
        self.sent('O2', 'human')
        self.proof('home')
        self.add(3, action='返回', kind='back', event='O2', outcome='observed',
                 state_id='S1', page='服务', page_id='P1', parent='-', result='显示首页')
        book = Path(knowledge.freeze(self.run, self.base/'lib')['entry']).parent
        result = knowledge.route(book, 'S:S1', 'S:S2', 100, recorded_only=True)
        self.assertEqual(brief.observed(result)['shortest_observed']['events'], ['O1'])
        self.assertEqual(knowledge.verify(book)['verified_images'], 3)
        self.assertEqual(knowledge.load_book(book)['edges']['T-E3']['event'], 'O2')
        self.assertIn('O2,observed,back', (book/'events.csv').read_text())
        self.assertEqual(len(s.current(self.run)['events']), 2)

    def test_click_did_not_change_the_screen(self):
        self.begin()
        self.sent()
        self.proof('home')
        with self.assertRaisesRegex(ValueError, '同一画面'):
            self.finish()
        with self.assertRaisesRegex(ValueError, '不得跳至新状态'):
            self.finish(outcome='unchanged')
        self.finish(outcome='unchanged', state_id='S1', page='服务', page_id='P1',
                    parent='-', result='无变化')
        data = s.current(self.run)
        self.assertFalse(data['transitions'])
        self.assertEqual(data['events'][0]['phase'], 'unchanged')
        self.assertEqual(s.index(data['entries'])['go']['status'], d.TODO)
        self.assertIn('操作', {x['axis'] for x in fieldwork.frontier(self.run)['blocked']})

    def test_unresolved_cannot_prove_navigation_even_with_new_pixels(self):
        self.begin()
        self.sent()
        self.proof()
        self.finish(outcome='uncertain', result='未知反馈')
        data = s.current(self.run)
        self.assertFalse(data['transitions'])
        self.assertEqual(data['evidence'][-1]['previous'], 'E1')
        with self.assertRaises(ValueError):
            self.begin('O2', 'E2')

    def test_wait_keeps_zero_step_and_two_equal_images(self):
        self.begin(kind='wait', entry=None)
        with self.assertRaises(ValueError):
            self.sent()
        self.sent(via='system')
        self.proof('home')
        self.finish(kind='wait', action='等待', outcome='unchanged', page='服务', page_id='P1',
                    parent='-', state_id='S1', result='仍在同一页面')
        self.begin('O2', 'E2', 'scroll', None, 'up')
        self.sent('O2')
        self.proof()
        self.add(3, kind='scroll', action='上滑', event='O2', outcome='observed')
        path = Path(knowledge.freeze(self.run, self.base/'lib')['entry']).parent
        b = knowledge.load_book(path)
        self.assertEqual([e['cost'] for e in b['edges'].values()], [0, 1])
        self.assertEqual(b['events'][1]['direction'], 'up')
        self.assertEqual(b['media']['E1']['sha256'], b['media']['E2']['sha256'])

    def test_stale_target_unknown_risk_disabled_and_duplicates_rejected(self):
        for entry in ['unknown', 'pay', 'off', 'none', 'tab']:
            with self.assertRaises(ValueError):
                self.begin(entry=entry)
        for kwargs in (dict(before='E9'), dict(kind='external'), dict(kind='scroll', entry=None),
                       dict(direction='down'), dict(kind='back', entry='go')):
            with self.assertRaises(ValueError):
                self.begin(**kwargs)
        self.begin()
        with self.assertRaises(ValueError):
            self.begin('O2')
        with self.assertRaises(ValueError):
            self.sent('O2')
        self.sent()
        with self.assertRaises(ValueError):
            self.sent()
        self.proof()
        for kwargs in [dict(kind='back'), dict(event='O2'), dict(entry_id='wrong'),
                       dict(previous='-'), dict(action='点其他按钮')]:
            with self.assertRaises(ValueError):
                self.finish(**kwargs)
        self.finish()
        with self.assertRaises(ValueError):
            self.begin(before='E2', kind='back', entry=None)

    def test_interruption_and_resume(self):
        self.begin()
        with self.assertRaises(ValueError):
            self.finish()
        with self.assertRaises(ValueError):
            self.apply(checkpoint=dict(phase='committed'))
        self.sent()
        with self.assertRaises(ValueError):
            knowledge.freeze(self.run, self.base/'lib')
        self.assertEqual(s.recover(self.run)['checkpoint']['event'], 'O1')
        events.operate(self.run, 'interrupt', 'O1', reason='连接中断')
        with self.assertRaises(ValueError):
            self.begin('O2')
        self.add(2, kind='break', previous='-', action='重新定位')
        self.assertFalse(s.current(self.run)['transitions'])
        self.begin('O2', 'E2', 'back', None)
        events.operate(self.run, 'interrupt', 'O2', reason='未执行')
        self.assertFalse(s.current(self.run)['transitions'])

    def test_mismatched_capture_and_recovery_do_not_reissue(self):
        self.begin()
        self.sent()
        receipt = self.proof()
        for key, val in [('event', 'OLD'), ('sha256', '0'*64), ('scope', 'stale'),
                         ('sent', 'yesterday'), ('captured', '0001')]:
            s.put(self.base/'receipt.json', dict(receipt, **{key: val}))
            with self.assertRaisesRegex(ValueError, '回执'):
                self.finish()
        s.put(self.base/'receipt.json', receipt)
        with patch.object(s, 'commit_frame', side_effect=OSError('simulated')):
            with self.assertRaises(OSError):
                self.finish()
        self.assertEqual(s.recover(self.run)['id'], 'E2')
        self.assertEqual(len(s.current(self.run)['events']), 1)
        self.assertFalse(s.recover(self.run)['pending_image'])

    def test_snapshot_issues_bound_receipt_without_input(self):
        import hashlib
        from scripts import preflight
        device = dict(version='1', package='demo.app', png=True,
                      device_key=hashlib.sha256(b'fixture').hexdigest()[:12])
        self.run = self.base/'run2'
        self.settings(mode='live', device=device)
        self.start(synthetic=True)
        self.add(controls=[dict(id='go', name='详情', risk='L0')])
        self.begin()
        self.sent()
        folder = self.base/'shot'
        with patch.object(preflight, 'adb_path', return_value='adb'), patch.object(
                preflight, 'device_command', return_value=['adb', '-s', 'fixture']), patch.object(
                preflight, 'capture', return_value=(demo.image('DEMO_A', 'hub'), None)):
            s.snapshot(self.run, folder, safe=True)
        self.source = folder/'screen.png'
        self.assertEqual(d.read(folder/'receipt.json')['event'], 'O1')
        self.finish()

    def test_manipulated_outcome_and_edge_cannot_freeze(self):
        self.begin()
        self.sent()
        self.proof()
        self.finish()
        before = s.current(self.run)
        from copy import deepcopy
        for table, key, value in [('transitions', 'kind', 'back'), ('events', 'after_sha', 'a'),
                                  ('events', 'via', 'system'), ('events', 'before', 'E2'),
                                  ('events', 'result', '假反馈'), ('entries', 'name', '假入口')]:
            altered = deepcopy(before)
            altered[table][0][key] = value
            s.put(self.run/'run.json', altered)
            with self.assertRaises(ValueError):
                knowledge.freeze(self.run, self.base/'lib')
        s.put(self.run/'run.json', before)
        with self.assertRaises(ValueError):
            self.apply(entries=[dict(id='go', name='另一个')])
        self.assertEqual(before, s.current(self.run))

    def test_historical_material_cannot_be_backfilled_or_promoted(self):
        self.run = self.base/'offline'
        self.settings()
        self.start()
        self.add()
        with self.assertRaises(ValueError):
            self.begin()
        with self.assertRaisesRegex(ValueError, '推测动作'):
            self.add(2, inferred=True)
        with self.assertRaisesRegex(ValueError, 'log_ref'):
            self.add(2, log_ref=None)
        self.add(2, previous='-', kind='break', action='无动作记录')
        path = Path(knowledge.freeze(self.run, self.base/'lib')['entry']).parent
        with self.assertRaisesRegex(ValueError, '没有现场'):
            knowledge.route(path, 'S:S1', 'S:S2', 100, recorded_only=True)

    def test_card_reuse_keeps_context_and_fresh_evidence(self):
        self.run = self.base/'cards'
        self.settings()
        self.start()
        self.add(facts='服务中心显示记录')
        seen = s.seen(self.run, self.source)
        self.assertEqual(seen['card']['facts'], '服务中心显示记录')
        with self.assertRaisesRegex(ValueError, '页与状态'):
            self.add(2, reuse='E1')
        same = dict(page='服务', page_id='P1', state_id='S1', parent='-', kind='wait',
                    action='等待', result='页面未变')
        with self.assertRaisesRegex(ValueError, '核图方式'):
            self.add(2, reuse='E1', human_reviewed=True, **same)
        self.add(2, reuse='E1', **same)
        self.add(3, reuse='E2', **same)
        self.source.write_bytes(demo.image('DEMO_A', 'hub'))
        with self.assertRaisesRegex(ValueError, '业务像素不同'):
            self.add(4, reuse='E1', **same)
        book = Path(knowledge.freeze(self.run, self.base/'library')['entry']).parent
        media = knowledge.load_book(book)['media']
        self.assertEqual([media[uid].get('reuse') for uid in ('E1', 'E2', 'E3')], [None, 'E1', 'E1'])
        self.assertEqual(media['E3']['previous'], 'E2')
        self.assertNotIn('facts', media['E2'])

    def test_realistic_demo_separates_equal_images_from_successful_actions(self):
        page = Path(demo.receipts(self.base/'proof'))
        plan = d.read(self.base/'proof/plan.json')
        self.assertEqual([plan[k] for k in ('frames', 'images', 'reuse')], [7, 3, 4])
        book = knowledge.load_book(page.parent)
        self.assertEqual((len(book['events']), len(book['edges']), len(book['media'])), (6, 5, 7))
        self.assertNotIn('T-E7', book['edges'])
        route = knowledge.route(page.parent, 'S:S-home', 'S:S-drives', 300, recorded_only=True)
        self.assertEqual(route['shortest_observed']['count'], 2)
        self.assertEqual(len(route['shortest_observed']['sequence']), 3)
        self.assertTrue(brief.observed(route)['synthetic'])
        self.assertIsNone(route['shortest'])
        self.assertIsNone(route['longest_simple'])
        self.assertIn('events', brief.observed(route)['shortest_observed'])
        from scripts import routes
        # The graph still connects the states. The original visits no longer form a real chain.
        book['edges']['T-E4']['before'] = 'E5'
        with patch.object(routes, 'longest', side_effect=AssertionError):
            checked = routes.calculate(book, 'S:S-home', 'S:S-drives', recorded_only=True)
        self.assertIsNone(checked['shortest_observed'])
        self.assertIsNone(checked['longest_observed'])
        self.assertIsNone(checked['shortest'])
        self.assertEqual(knowledge.verify(page.parent)['verified_images'], 7)
        self.assertTrue(book['synthetic'])
        self.assertIn('receiptInfo', page.read_text(encoding='utf-8'))

    def test_status_only_change_cannot_confirm_click(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest('可选 Pillow')
        self.run = self.base/'bar'
        band = self.base/'range.json'
        s.put(band, dict(top=5, bottom=12, checked=True, width=240, height=500))
        self.start(status_band=band, synthetic=True)
        image = Image.new('RGB', (240, 500), 'white')
        image.save(self.source)
        self.add(controls=[dict(id='go', name='详情', risk='L0')], bar_checked=True, facts='服务按钮')
        self.begin()
        self.sent()
        image.putpixel((22, 6), (0, 0, 0))
        image.save(self.source)
        self.assertEqual(s.seen(self.run, self.source)['status'], 'new')
        self.assertEqual(s.seen(self.run, self.source, bar_checked=True)['status'], 'same_status')
        s.put(self.base/'receipt.json', events.receipt(s.current(self.run), s.file_sha(self.source)))
        with self.assertRaisesRegex(ValueError, '同一画面'):
            self.finish(bar_checked=True)
        self.finish(outcome='unchanged', page='服务', state_id='S1', page_id='P1', parent='-',
                    result='系统时间变化', bar_checked=True, reuse='E1')
        self.assertFalse(s.current(self.run)['transitions'])

    def test_revisit_cannot_recycle_a_previous_enabled_target(self):
        self.begin(kind='wait', entry=None)
        self.sent(via='system')
        self.proof('home')
        common = dict(kind='wait', action='等待', outcome='unchanged', page='服务', page_id='P1',
                      parent='-', state_id='S1', result='入口仍可见')
        self.finish(controls=[dict(id='go', name='详情', risk='L0', hint=dict(enabled=False))], **common)
        with self.assertRaisesRegex(ValueError, '可用'):
            self.begin('O2', 'E2')
        self.begin('O2', 'E2', kind='wait', entry=None)
        self.sent('O2', via='system')
        self.proof('home')
        self.add(3, event='O2', controls=[dict(id='go', name='详情')], **common)
        with self.assertRaisesRegex(ValueError, '可用'):
            self.begin('O3', 'E3')
        self.begin('O3', 'E3', kind='wait', entry=None)
        self.sent('O3', via='system')
        self.proof('home')
        self.add(4, event='O3', controls=[dict(id='go', name='详情', risk='L0')], **common)
        self.assertEqual(self.begin('O4', 'E4')['phase'], 'intent')

    def test_fresh_tree_disabled_and_ambiguous_controls(self):
        self.run = self.base/'fresh'
        self.start(synthetic=True)
        tree = self.base/'tree.xml'
        tree.write_text('<hierarchy><node enabled="false" clickable="true"/></hierarchy>')
        control = dict(id='cta', name='详情', risk='L0')
        with self.assertRaisesRegex(ValueError, '重复'):
            self.add(controls=[control, control])
        self.add(tree=tree, bindings={'0':'cta'}, controls=[control, dict(id='a', name='明细', risk='L0'),
                 dict(id='b', name='明细', risk='L0')])
        for target in ('cta', 'a', 'b'):
            with self.assertRaisesRegex(ValueError, '可用'):
                self.begin(entry=target)

    def test_editing_event_details_between_calls_is_detected(self):
        self.begin()
        before = s.current(self.run)
        before['events'][0]['expected'] = '篡改过的预期'
        s.put(self.run/'run.json', before)
        with self.assertRaisesRegex(ValueError, '采集时间线'):
            self.sent()

    def test_only_the_original_fact_image_is_accepted(self):
        self.run = self.base/'fresh'
        self.start(synthetic=True)
        self.add(facts='服务入口')
        self.begin(kind='wait', entry=None)
        self.sent(via='system')
        self.proof('home')
        self.finish(kind='wait', action='等待', outcome='unchanged', page='服务', page_id='P1',
                    parent='-', state_id='S1', result='入口仍可见', reuse='E1')
        record = s.current(self.run)
        (self.run/record['evidence'][0]['file']).write_bytes(demo.image('DEMO_A', 'hub'))
        with self.assertRaisesRegex(ValueError, '原件'):
            s.seen(self.run, self.source)

    def test_return_guidance_for_generic_targets_and_bad_pointer(self):
        self.assertIn('check_label', self.begin())
        report = events.operate(self.run, 'sent', 'O1', via='driver', touch=['oops', '9'])
        self.assertTrue(report['touch_rejected'])
        self.assertEqual(report['phase'], 'interrupted')
        self.assertTrue(events.need_break(s.current(self.run)))
