"""End-to-end fixture, version reuse, private export, and decision guardrails."""
import csv
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts import comparison as comp, demo, discovery as d, fieldwork, history, inventory, knowledge as kb
from scripts import brief, dispatch, session as s, scope_audit, report


class Books(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.temp.name)/'双品牌 演练'
        output = demo.demo(cls.root)
        cls.books = [Path(p) for p in output['books']]
        cls.a, cls.b = cls.books

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name)

    def compare(self, **opts):
        settings = dict(ready=self.root/'compare.json', question='报告？', only=demo.FOCUS,
                        primary='DEMO_A', out=self.out/'report')
        return comp.compare(self.books, **dict(settings, **opts))

    def replay(self, end=7, custom=None, **opts):
        inputs = self.root/'examples/DEMO_A'
        lib = self.out/'library'
        if not lib.exists():
            shutil.copytree(self.root/'library/DEMO_A', lib/'DEMO_A')
        run = self.out/'run'
        arguments = dict(d.read(inputs/'start.json'), version='1.1', run_id='r02', base=self.a)
        s.start(run, self.root/'import.json', **dict(arguments, **opts))
        for i in range(1, end+1):
            frame = inputs/f'E{i}.json'
            if custom is not None:
                frame = self.out/'frame.json'
                s.put(frame, custom(d.read(inputs/f'E{i}.json')))
            s.frame(run, inputs/f'E{i}.png', frame)
        if end == 7:
            fieldwork.apply(run, inputs/'observations.json')
        result = kb.freeze(run, lib)
        return result, Path(result['entry']).parent

    def test_independent_cli(self):
        exe = Path(__file__).resolve().parents[1]/'scripts/study.py'
        completed = subprocess.run([sys.executable, '-B', str(exe), 'find', str(self.a), '报告'],
                                   cwd=self.out, capture_output=True, text=True, check=True)
        self.assertGreaterEqual(json.loads(completed.stdout)['total'], 2)

    def test_case_exports_distinguish_related_states_and_actual_routes(self):
        b = kb.load_book(self.a)
        meta = d.read(self.a/'manifest.json')
        self.assertEqual(meta['package'], b['package'])
        self.assertEqual(meta['observations']['count'], len(b['media']))
        with (self.a/'cases.csv').open(encoding='utf-8-sig') as f:
            rows = {c['案例']: c for c in csv.DictReader(f)}
        self.assertEqual(rows['C1']['旅程终点'], 'S-report')
        self.assertTrue(rows['C2']['关联状态证据'])
        self.assertEqual(rows['C2']['旅程终点'], '')
        self.assertTrue(all(c['版本']==b['version'] and c['角色']==b['role'] for c in rows.values()))
        with (self.a/'case-steps.csv').open(encoding='utf-8-sig') as f:
            steps = list(csv.DictReader(f))
        self.assertTrue(steps)
        for flow in b['flows']:
            part = [e for e in steps if e['旅程']==flow['id']]
            self.assertEqual([e['步骤'] for e in part], flow['path'])
            self.assertTrue(all(e['衔接']=='连续' and e['案例']=='C1' and int(e['序号'])==i
                                for i,e in enumerate(part,1)))
        b['edges'][steps[0]['步骤']]['cut'] = True
        row = next(iter(kb.case_steps(b)))
        self.assertEqual((row[11],row[-2]), ('','待核'))

    def test_complete_audit_sidecar_and_honest_denominators(self):
        b = kb.load_book(self.a)
        dest = self.out/'sidecar'
        result = scope_audit.export(self.a, dest)
        self.assertEqual(result['direct'],dict(n=2,total=3,percent=66.67))
        self.assertEqual(result['cells'],16*len(b['pages']))
        with (dest/'business.csv').open(encoding='utf-8-sig') as src:
            rows=list(csv.reader(src))
        self.assertEqual(len(rows),129)
        self.assertTrue(all(len(r)==len(rows[0]) for r in rows))
        self.assertEqual(kb.verify(self.a)['digest'],result['digest'])
        with self.assertRaises(ValueError):
            scope_audit.export(self.a,self.a/'extra')

    def test_state_audit_rejects_substitution_and_unrelated_shots(self):
        b = kb.load_book(self.a)
        source = self.out/'review.json'
        note = dict(id='S',feature=demo.DRIVE,object='演示车',field='示意值',context='演练',
                    limit='演练',next='复查',kind='回切',points=[['E1','甲'],['E2','乙'],['E3','甲']])
        def check(**override):
            s.put(source,dict(digest=b['digest'],items=[dict(note,**override)]))
            return scope_audit.anchors(b,source)
        self.assertEqual(check()[0]['trace'],['T-E2','T-E3'])
        for v in (dict(points=[['E1','甲'],['E2','乙'],['E1','甲']]),
                  dict(points=[['E1','甲'],['E2','乙'],['E7','甲']]),
                  dict(points=[['E1','甲'],['E2','乙'],['E3','丙']]),
                  dict(kind='冲突'),dict(kind='异步'),dict(kind='保留')):
            with self.assertRaises(ValueError):
                check(**v)
        s.put(source,dict(digest='not-the-book',items=[note]))
        with self.assertRaisesRegex(ValueError,'固定版本'):
            scope_audit.anchors(b,source)

    def test_loading_not_empty_and_terms_are_anchored(self):
        check = scope_audit.detail_fields
        refs = ['E2', 'E3']
        note = dict(id='S01', phases={'E2':'待载', 'E3':'过渡'})
        with self.assertRaisesRegex(ValueError, '末帧'):
            check(note, refs, '异步')
        note['phases']['E3'] = '明确空态'
        with self.assertRaisesRegex(ValueError, '空态文案'):
            check(note, refs, '异步')
        note['empty_marker'] = '暂无历史记录'
        self.assertEqual(check(note, refs, '异步'), ['E2 待载', 'E3 明确空态'])
        note['terms'] = {'宣传值':'E2'}
        with self.assertRaisesRegex(ValueError, '逐项'):
            check(note, refs, '权益')
        note['terms'].update(适用对象='E2', 单次额度='E3', 周期次数='E3', 限制例外='E5')
        with self.assertRaisesRegex(ValueError, '逐项'):
            check(note, refs, '权益')
        note['terms']['限制例外'] = 'E3'
        self.assertEqual(len(check(note, refs, '权益')), 5)

    def test_unverified_sibling_retained_without_fake_sightings(self):
        b=kb.load_book(self.a)
        feat=b['features'][demo.DRIVE]
        first=feat['cases'][0]
        feat['cases'].append(dict(first,id='C4',name='上次报告',status=d.BLOCK,verified=False,
                                  depth='D0',proof='pending',next='补第二张报告',evidence=['E1']))
        item=comp.fact(b,feat)
        self.assertEqual(item['cases'][1]['refs'],[])
        gaps=list(comp.case_gaps(demo.DRIVE,'A','B',item,dict(cases=[])))
        self.assertEqual((len(gaps),gaps[0]['case'],gaps[0]['next'][0]),(1,'C4','补第二张报告'))

    def test_demo_routing_for_both_phases_reserves_and_isolation(self):
        a = self.root/'routing/import/pool.json'
        b = self.root/'routing/compare/pool.json'
        self.assertEqual(dispatch.dispatch('structure', a, input_tokens=500)['action'], 'hold')
        for pool, stage, model in [(a,'structure','demo-text'), (a,'screen','demo-eye'),
                                    (b,'decision','demo-general'), (b,'ui','demo-general')]:
            result = dispatch.dispatch(stage, pool, input_tokens=800, synthetic=True)
            self.assertEqual(result['model'], model)
            self.assertTrue(result['synthetic'])
        self.assertEqual(dispatch.dispatch('screen', a, input_tokens=2800, synthetic=True)['action'], 'hold')
        self.assertEqual(dispatch.dispatch('review', a, input_tokens=2800, synthetic=True)['action'], 'select')

    def test_offline_routing_guide_agrees_with_selector(self):
        page = (self.root/'routing/index.html').read_text(encoding='utf-8')
        table = json.loads(page.split('id="demo-data" type="application/json">')[1].split('</script>')[0])
        self.assertEqual(set(table['stages']), set(dispatch.TASKS) | {'script'})
        self.assertEqual(len(table['rows']), len(table['stages'])*len(table['signals'])*len(table['bounds']))
        self.assertNotIn(str(self.root), page)
        for key, entry in table['rows'].items():
            stage, signal, size = key.split('.')
            pool = self.root/'routing'/entry['mode']/'pool.json'
            flags = entry['addon'].split()
            opts = {}
            if flags:
                name, value = flags
                if name == '--exclude':
                    opts['exclude'] = [value]
                elif name == '--retry':
                    opts['retry'] = int(value)
                else:
                    self.assertEqual(name, '--signal')
                    opts['signal'] = value
            output = dispatch.dispatch(stage, pool, synthetic=True, input_tokens=int(size), **opts)
            for field in ('action', 'model', 'effort', 'reason', 'send'):
                self.assertEqual(entry.get(field), output.get(field), key)
            self.assertEqual(entry.get('usable'), output.get('budget', {}).get('usable'), key)
            self.assertEqual(entry.get('cap'), output.get('output_cap'), key)
        self.assertEqual(table['rows']['review.limit.1600']['action'], 'draft')
        self.assertEqual(table['rows']['screen.overlay.800']['action'], 'hold')

    def test_brief_commands_preserve_meaning_and_are_smaller(self):
        exe = Path(__file__).resolve().parents[1]/'scripts/study.py'
        def compare_output(*args):
            cli = [sys.executable, '-B', str(exe), *args]
            full = subprocess.check_output(cli, cwd=self.out)
            compact = subprocess.check_output([*cli, '--brief'], cwd=self.out)
            self.assertLess(len(compact), len(full))
            return json.loads(full), json.loads(compact)
        full, small = compare_output('route', self.a, '--from', 'P:首页', '--to', 'F:体验报告')
        for label in ('shortest', 'longest_simple', 'shortest_observed', 'longest_observed'):
            self.assertEqual(full[label], small['paths'][small[label]])
        full, small = compare_output('next', self.root/'runs/DEMO_A', '--limit', '3')
        for label in ('snapshot', 'result', 'pending_count', 'blocked_count', 'checkpoint'):
            self.assertEqual(full[label], small[label])
        for label in ('queue', 'blocked'):
            self.assertEqual(len(full[label]), len(small[label]))
            for item, row in zip(full[label], small[label]):
                self.assertEqual((item['id'], item['axis']), (row['id'], row['axis']))
                if item.get('topics'):
                    self.assertEqual(small['checklists'][row['checklist']], item['topics'])
        for name, ratio in full['metrics'].items():
            self.assertEqual(small['metrics'][name], [ratio['n'], ratio['total']] if ratio else None)
        full, small = compare_output('find', self.a, '报告', '--limit', '1')
        self.assertTrue(small['matches_truncated'])
        self.assertEqual(small['total'], full['total'])
        self.assertEqual(small['results'][0]['id'], full['results'][0]['id'])
        self.assertEqual(brief.find(kb.find(self.a, 'no-such-result'))['results'], [])
        with self.assertRaisesRegex(ValueError, '完整审计'):
            fieldwork.frontier(self.root/'runs/DEMO_A', all_items=True, brief_output=True)

    def test_focus_limits_data_without_erasing_gaps(self):
        report = self.root/'report'
        item = brief.focus(report, demo.DRIVE, ['DEMO_A', 'DEMO_B'])
        self.assertEqual(item['pairs'][0]['level'], comp.DIRECT)
        self.assertNotIn('recommendations', item)
        self.assertNotIn('images', item)
        self.assertNotIn('leadership', item)
        self.assertTrue(item['synthetic'])
        self.assertEqual(brief.focus(report, 'DRIVE_REVIEW')['pairs'][0]['level'], comp.GAP)
        with self.assertRaisesRegex(ValueError, '业务 ID'):
            brief.focus(report, 'NO_SUCH_ITEM')
        with self.assertRaisesRegex(ValueError, '未登记'):
            brief.focus(report, demo.DRIVE, ['DEMO_B', 'DEMO_C'])

    def test_focus_brief_uses_only_script_approved_step_pairs(self):
        get = lambda feature: brief.focus(self.root/'report', feature, brief_output=True)['pairs'][0]
        item = get(demo.DRIVE)
        self.assertEqual(item['observed']['DEMO_A']['refs'], ['E5', 'E6', 'E7'])
        self.assertEqual(item['observed']['DEMO_B']['steps'], 1)
        self.assertFalse(item['missing'])
        no_route = get('DRIVE_DATA')
        self.assertFalse(no_route['missing'])
        self.assertIsNone(no_route['observed'])
        gap = get('DRIVE_REVIEW')
        self.assertEqual(set(gap['missing']), {'DEMO_A', 'DEMO_B'})
        self.assertIsNone(gap['observed'])
        self.assertIn('补证', gap['next'])

    def test_brand_only_observations_do_not_inflate_shared_gaps(self):
        books = {key: {'profile':'auto', 'features':{}} for key in ('A','B')}
        for k,b in books.items():
            b['features']['U'] = dict(name='查看明细', domain='选配', goal='查看', cases=[],
                                      status=d.TODO, standard='U')
            b['features']['V'] = dict(b['features']['U'], standard=None)
        rows = list(comp.aligned(books, None).values())
        self.assertEqual([r['app_specific'] for r in rows], [False, True, True])
        for row in rows:
            row['pairs'] = [dict(level=comp.GAP)]
        data = dict(matrix=rows, counts={comp.GAP:3}, scope_counts=comp.scope_counts(rows), primary=None)
        self.assertEqual(data['scope_counts'], {'shared':1, 'specific':2, 'pairs':{comp.GAP:1}})
        self.assertEqual(dict(report.stats(data))[comp.GAP], 1)
        self.assertIn('另有 2 项',report.context(data))
        self.assertEqual(comp.scope_counts(rows[1:])['pairs'], {})
        # Preserve old comparison input, including the legacy denominator.
        del data['scope_counts']
        self.assertEqual(dict(report.stats(data))[comp.GAP], 3)

    def test_alignment_cannot_shadow_an_app_only_id(self):
        feature=dict(name='规格', domain='选配', goal='查看', cases=[],status=d.TODO,standard=None)
        with self.assertRaisesRegex(Exception, '编号冲突'):
            comp.aligned({'A':dict(profile='auto',features={'U':feature}),
                          'B':dict(profile='auto',features={'U':dict(feature,alignment='A/U')})}, None)
    def test_secondary_refs_cannot_supply_missing_core_images_or_invent_paths(self):
        notes = d.read(self.root/'findings.json')
        note = notes[0]
        b = kb.load_book(self.a)
        ids = b['features']['DRIVE_DATA']['cases'][0]['evidence'][:1]
        note.update(support={'DRIVE_DATA':{'DEMO_A':ids}}, limitation='旁证限于数据区',
                    retest='用同一入口补测等待生成的状态。')
        findings = self.out/'findings.json'
        for bad in [
            dict(support={'DRIVE_DATA':{'DEMO_A':['E999']}}),
            dict(support={'DRIVE_REVIEW':{'DEMO_A':ids}}),
            dict(support={'DRIVE_DATA':{'DEMO_X':ids}}),
            dict(support={'other':{'DEMO_A':ids}}),
            dict(evidence={'DEMO_A':ids}), dict(limitation='  '), dict(priority=True),
            dict(routes={'DEMO_A':{'steps':0}})]:
            s.put(findings,[dict(note, **bad)])
            with self.assertRaises(ValueError):
                self.compare(findings=findings)
        s.put(findings,notes)
        self.compare(findings=findings)
        dest = self.out/'report'
        self.assertIn('旁证 DRIVE_DATA', (dest/'details.html').read_text(encoding='utf-8'))
        self.assertIn(note['retest'], (dest/'management.md').read_text(encoding='utf-8'))
        self.assertEqual(d.read(dest/'report.json')['counts'],d.read(self.root/'report/report.json')['counts'])

    def test_visual_findings_by_supporting_model(self):
        notes = d.read(self.root/'findings.json')
        notes[0].update(dimension='UI', images_checked=True, image_reviewer='reader')
        findings = self.out/'notes.json'
        ready, other = self.out/'writer.json', self.out/'image.json'
        previous = d.read(self.root/'compare.json')
        s.put(ready, dict(previous, vision=False))
        s.put(other, dict(previous, model='reader'))
        s.put(findings, notes)
        with self.assertRaisesRegex(ValueError, '辅助核图'):
            self.compare(ready=ready, findings=findings)
        with self.assertRaisesRegex(ValueError, '执行环境'):
            self.compare(ready=ready, findings=findings, visual_ready=self.root/'import.json')
        self.compare(ready=ready, findings=findings, visual_ready=other)
        result = d.read(self.out/'report/report.json')
        self.assertFalse(result['preflight']['vision'])
        self.assertEqual(result['leadership'][0]['image_reviewer'], 'reader')

    def test_book_query(self):
        self.assertEqual(kb.verify(self.a)['verified_images'], 7)
        result = kb.find(self.a, '试驾报告')
        page = next(r for r in result['results'] if r['type'] == 'page')
        self.assertEqual(set(page['parents']), {'P-drives', 'P-mail'})
        self.assertEqual(len(page['incoming']), 2)
        result = kb.route(self.a, 'P:首页', 'F:体验报告', 100)
        self.assertEqual((result['shortest_observed']['count'], result['longest_observed']['count']), (2, 3))
        self.assertIn('reason', kb.route(self.a, None, 'F:试驾评价', 100))
        self.assertNotIn(str(self.root), (self.a/'index.html').read_text())
        for page in kb.load_book(self.a)['pages'].values():
            self.assertIn(demo.DRIVE, page['features'])
        item = kb.find(self.a, demo.DRIVE)['results'][0]['cases'][0]
        self.assertEqual(item['route_total'], 7)

    def test_sqlite_projection(self):
        db = sqlite3.connect((self.a/'index.sqlite').as_uri()+'?mode=ro', uri=True)
        self.addCleanup(db.close)
        self.assertEqual(db.execute('PRAGMA foreign_key_check').fetchall(), [])
        self.assertEqual(db.execute('SELECT COUNT(*) FROM page_features WHERE feature=?',
                                    (demo.DRIVE,)).fetchone()[0], 5)
        self.assertEqual(db.execute('SELECT COUNT(*) FROM evidence').fetchone()[0], 7)
        self.assertEqual(db.execute('SELECT digest FROM metadata').fetchone()[0], kb.load_book(self.a)['digest'])

    def test_unseen_search_evidence_is_not_a_positive_page_association(self):
        src = self.root/'runs/DEMO_A'
        data = s.current(src)
        data['functions'][-1]['evidence'] = ['E1', 'E2']
        data['checks'][-1]['evidence'] = ['E1', 'E2']
        b = kb.catalogue.build(data, src)
        case = b['features']['DRIVE_REVIEW']['cases'][0]
        self.assertEqual(case['search_evidence'], ['E1', 'E2'])
        self.assertNotIn('DRIVE_REVIEW', b['pages']['P-home']['features'])
        self.assertFalse(comp.fact(b, b['features']['DRIVE_REVIEW'])['refs'])

    def test_revision_is_idempotent_and_immutable(self):
        result, book = self.replay()
        self.assertEqual(result['new_images'], 0)
        lib = self.out/'library'
        idx = d.read(lib/'DEMO_A/catalog.json')
        self.assertEqual(len(idx['assets']), 5)
        self.assertEqual(len(idx['revisions']), 2)
        delta = d.read(book/'changes.json')
        self.assertEqual(len(delta['pages']['unchanged']), 5)
        self.assertEqual(len(delta['features']['unchanged']), 3)
        self.assertTrue(kb.freeze(self.out/'run', lib)['reused'])
        self.assertEqual(d.read(lib/'DEMO_A/catalog.json'), idx)
        self.assertEqual(len(history.search(lib/'DEMO_A', 'P-report')['matches'][0]['observations']), 2)
        local = s.current(self.out/'run')
        local['checkpoint']['next'] = '未保存修订'
        s.put(self.out/'run/run.json', local)
        with self.assertRaisesRegex(ValueError, '已冻结'):
            kb.freeze(self.out/'run', lib)

    def test_partial_revisit_never_inherits_current_success(self):
        result, book = self.replay(end=1, only=[demo.DRIVE])
        info = kb.load_book(book)
        self.assertEqual(info['features'][demo.DRIVE]['status'], d.TODO)
        self.assertIn('未复核', info['features'][demo.DRIVE]['prior']['note'])
        self.assertIn('P-report', info['changes']['pages']['unverified'])
        self.assertIn(demo.DRIVE, info['changes']['recheck'])
        self.assertIn('reason', kb.route(book, None, 'F:试驾报告', 100))

    def test_non_comparable_and_changed_page(self):
        _, book = self.replay(end=2, role='游客')
        delta = d.read(book/'changes.json')
        self.assertFalse(delta['comparable'])
        self.assertEqual(len(delta['pages']['different_context']), 2)

    def test_context_inventory_without_double_counting(self):
        _, other = self.replay(end=1, version='1.0', role='游客')
        coverage = inventory.collect([self.a, other], out=self.out/'by-role.csv')
        self.assertEqual(coverage['anywhere']['n'], 2)
        self.assertEqual(coverage['anywhere']['total'], 128)
        self.assertEqual(coverage['all_declared']['n'], 0)
        self.assertEqual(coverage['plan']['contexts']['checked'], 1)
        self.assertEqual(inventory.collect([self.a], demo.FOCUS)['anywhere']['total'], 3)
        with self.assertRaises(ValueError):
            inventory.collect([self.a, self.a])
        with self.assertRaises(ValueError):
            inventory.collect([self.a, self.b])

    def test_structural_delta(self):
        def new(frame):
            if frame['page_id'] == 'P-report':
                frame['page'] = '试驾结果'
            return frame
        _, book = self.replay(custom=new)
        delta = d.read(book/'changes.json')
        self.assertIn('P-report', delta['pages']['changed'])
        self.assertIn(demo.DRIVE, delta['recheck'])

    def test_index_only_and_tamper_detection(self):
        with self.assertRaisesRegex(ValueError, 'digest'):
            kb.portable_index(self.a, self.out/'bad', 'wrong')
        out = self.out/'index'
        r = kb.portable_index(self.a, out, kb.load_book(self.a)['digest'])
        self.assertEqual(r['verified_images'], 0)
        self.assertTrue(r['index_only'])
        self.assertFalse(list(out.rglob('*.png')))
        self.assertFalse(any(v['file'] for v in kb.load_book(out)['media'].values()))
        self.assertFalse(list(out.glob('*.jsonl')))
        self.assertFalse(list(out.glob('*.sqlite')))
        (out/'features.csv').write_text('修改过')
        with self.assertRaisesRegex(ValueError, '改变'):
            kb.verify(out)

    def test_hash_mismatch_in_raw_image(self):
        _, book = self.replay()
        shot = kb.load_book(book)['media']['E1']
        (book/shot['file']).write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, '截图摘要'):
            kb.verify(book)
        with self.assertRaises(ValueError):
            comp.compare([book, self.b], self.out/'bad', self.root/'compare.json', '对照')

    def test_multi_path_report_and_non_evidence(self):
        result = d.read(self.root/'report/report.json')
        self.assertEqual(result['counts'], {comp.DIRECT: 2, comp.GAP: 1})
        row = next(r for r in result['matrix'] if r['id'] == demo.DRIVE)
        a = row['pairs'][0]['path']['left']
        self.assertEqual(a['steps'], 2)
        self.assertEqual([p['steps'] for p in a['samples']], [3, 2])
        self.assertIsNone(next(r for r in result['matrix'] if r['id'] == 'DRIVE_DATA')['pairs'][0]['path'])
        self.assertEqual(result['leadership'][0]['dimension'], '信息架构')
        self.assertIn('演示数据', (self.root/'report/management.md').read_text())
        self.assertNotIn('产品缺失', (self.root/'report/management.md').read_text())
        self.assertEqual(len(result['leadership']), 2)
        self.assertEqual(len(result['recommendations']), 3)
        self.assertEqual({n['feature'] for n in result['leadership']}, {demo.DRIVE})

    def test_rebind_primary_and_no_device(self):
        before = {b: kb.verify(b) for b in self.books}
        with patch('scripts.preflight.live', side_effect=AssertionError):
            self.compare(primary='DEMO_B')
        result = d.read(self.out/'report/report.json')
        self.assertIn('模拟乙', result['leadership'][0]['proposal'])
        self.assertEqual(before, {b: kb.verify(b) for b in self.books})
        with self.assertRaisesRegex(ValueError, '主 App 已改变'):
            self.compare(primary='DEMO_B', out=self.out/'x', findings=self.root/'findings.json')
        with self.assertRaisesRegex(ValueError, '旧报告'):
            self.compare()

    def test_synthetic_isolation(self):
        inputs = self.root/'examples/DEMO_A'
        plain = d.read(self.root/'import.json')
        plain.pop('synthetic')
        s.put(self.out/'manual.json', plain)
        args = dict(d.read(inputs/'start.json'), run_id='r02')
        with self.assertRaisesRegex(ValueError, '互为基线'):
            s.start(self.out/'sample', self.out/'manual.json', base=self.a, **args)
        lib = self.out/'lib'
        shutil.copytree(self.root/'library/DEMO_A', lib/'DEMO_A')
        s.start(self.out/'sample', self.out/'manual.json', **args)
        s.frame(self.out/'sample', inputs/'E1.png', inputs/'E1.json')
        with self.assertRaisesRegex(ValueError, '分库'):
            kb.freeze(self.out/'sample', lib)

    def test_comparison_rejects_cross_use_of_examples(self):
        # Vary marks only inside temporary, image-free fixtures.
        other = []
        for source in self.books:
            data = kb.load_book(source)
            folder = self.out/data['app_key']
            folder.mkdir()
            data.update(synthetic=False, storage='index')
            for frame in data['media'].values():
                frame['file'] = ''
                frame.pop('original_path', None)
            kb.write_book(folder, data)
            other.append(folder)
        for inputs, error in (([other[0], self.b], '不可混用'), (other, '演练预检')):
            with self.assertRaisesRegex(ValueError, error):
                comp.compare(inputs, out=self.out/'blocked', ready=self.root/'compare.json',
                             question='比较报告')
            self.assertFalse((self.out/'blocked').exists())

    def test_missing_evidence_still_delivers_brief(self):
        self.compare(only=['DRIVE_REVIEW'], primary=None)
        self.assertIn('暂缓判断', (self.out/'report/management.html').read_text())
        self.assertEqual(d.read(self.out/'report/report.json')['recommendations'], [])

    def test_include_images_is_explicit_scoped_and_deduplicated(self):
        result = self.compare()
        self.assertEqual(result['images'], 0)
        sub = self.out/'with_images'
        result = self.compare(only=['DRIVE_DATA'], include_images=True, out=sub)
        expected = {kb.load_book(path)['media'][eid]['sha256'] for path, eid in
                    [(self.a, 'E4'), (self.b, 'E2')]}
        self.assertEqual(result['images'], len(expected))
        self.assertEqual({s.file_sha(p) for p in sub.glob('*.png')}, expected)
        self.assertIn('href="image-', (sub/'details.html').read_text())
        for app, refs in d.read(sub/'report.json')['images'].items():
            self.assertEqual(len(refs), 1)
            self.assertEqual(set(refs), {'E4'} if app == 'DEMO_A' else {'E2'})
        self.assertEqual(kb.verify(sub)['verified_images'], len(expected))
        (sub/'management.md').write_text('意外修改')
        with self.assertRaisesRegex(ValueError, '资料文件已改变'):
            kb.verify(sub)

    def test_wrong_endpoint_or_role(self):
        a, b = map(kb.load_book, self.books)
        left, right = [comp.fact(book, book['features'][demo.DRIVE]) for book in (a, b)]
        self.assertEqual(comp.pair(a, dict(b, role='游客'), left, right)[0], comp.LIMITED)
        right['cases'][0]['endpoint'] = '分享'
        self.assertEqual(comp.pair(a, b, left, right)[0], comp.LIMITED)
        self.assertEqual(comp.pair(a, b, left, dict(refs=[]))[0], comp.GAP)

    def test_review_needs_valid_evidence_and_actual_visual_check(self):
        notes = d.read(self.root/'findings.json')
        note = notes[0]
        note['dimension'] = 'UI设计'
        findings = self.out/'review.json'
        s.put(findings, notes)
        with self.assertRaisesRegex(ValueError, '实际看图'):
            self.compare(findings=findings)
        note['images_checked'] = True
        note['evidence']['DEMO_A'] = ['E999']
        s.put(findings, notes)
        with self.assertRaisesRegex(ValueError, '引用'):
            self.compare(findings=findings)

    def test_html_and_csv_escaping(self):
        payload = '</title><script>alert(1)</script>'
        self.compare(question=payload)
        for name in ('management.html', 'details.html', 'management.md'):
            self.assertNotIn(payload, (self.out/'report'/name).read_text())
        kb.csv_file(self.out/'test.csv', ['x'], [[' =1+1']])
        with (self.out/'test.csv').open(encoding='utf-8-sig') as f:
            self.assertEqual(list(csv.reader(f))[-1][0], "' =1+1")
