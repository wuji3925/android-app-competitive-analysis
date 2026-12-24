"""Synthetic records only. No network, handset or customer data."""
import base64
import hashlib
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from scripts import discovery as d, knowledge as kb
from scripts.explorer import export

PNG = base64.b64decode(
    'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk'
    '+A8AAQUBAScY42YAAAAASUVORK5CYII=')


def sample(root):
    data = d.plan('模拟 <script>bad()</script>', '1', '已完成试驾用户', 'auto',
                  ['TEST_DRIVE_REPORT'])
    data['checks'][0].update(status=d.FULL, evidence=['E2'])
    for i in (1, 2):
        screen = root / f'画面 {i}.png'
        screen.write_bytes(PNG)
        data['evidence'].append(dict(id=f'E{i}', file=screen.name, kind='screen',
                                     sha256=hashlib.sha256(PNG).hexdigest(), state=f'S{i}',
                                     source='模拟', time='2026-12-14'))
        data['pages'].append(dict(id=f'P{i}', name=['记录', '报告'][i-1], module='M',
                                  review=dict.fromkeys(d.RULES['page_checks'], '模拟测试')))
        data['states'].append(dict(id=f'S{i}', name='默认', page=f'P{i}', status=d.FULL,
                                   evidence=[f'E{i}']))
    data['states'][1]['terminal_reason'] = '终点只读'
    data['modules'] = [dict(id='M', name='试驾', status=d.FULL, evidence=['E1'])]
    data['entries'] = [dict(id='A', name='查看报告', state='S1', status=d.FULL, evidence=['E1'])]
    data['transitions'] = [dict(id='T', entry='A', action='点击', to='S2', result='查看正文',
                                evidence=['E1', 'E2'])]
    data['functions'] = [dict(id='C', feature_id='F', name='=1+1', state='S2', status=d.FULL,
                              standard='TEST_DRIVE_REPORT', target='D3', depth='D3', flow='J',
                              route='我的试驾 → 报告', goal_met=True, evidence=['E2'])]
    data['flows'] = [dict(id='J', name='回访', start='S1', end='S2', path=['T'], status=d.FULL,
                          evidence=['E1', 'E2'])]
    return data


def review(data, number):
    data['reviews'].append(dict(id=number, snapshot=d.fingerprint(data), core=0, ordinary=0,
                                notes=dict.fromkeys(d.RULES['audit'], '模拟记录')))


class Discovery(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.data = sample(self.root)

    def audit(self):
        return d.audit(self.data, self.root)

    def test_legacy_preview_keeps_evidence_namespaces_separate(self):
        snap = self.root/'snapshot.json'
        d.save(snap, self.data)
        branches = self.root/'branches.csv'
        branches.write_text('ID,名称,结果,证据\nSEARCH,跨域搜索,已见入口,E1\n', encoding='utf-8')
        old = self.root/'old.csv'
        old.write_text('模块,功能,证据,观察及边界\n旧版,旧入口,E2,旧记录\n', encoding='utf-8')
        out = self.root/'preview'
        result = kb.preview(snap, self.root, out, 'DEMO', '旧样本', branches=branches,
                            historical=old, prior_label='old/r02')
        self.assertEqual(result['verified_images'], 2)
        book = kb.load_book(out)
        self.assertIsNone(book['metrics']['页面复查'])
        self.assertEqual(book['features']['EXTRA-SEARCH']['observed_refs'], ['E1'])
        item = next(f for f in book['features'].values() if f['name'] == '旧入口')
        self.assertEqual(item['prior']['origin'], 'old/r02')
        self.assertFalse(item['cases'])
        self.assertNotIn(item['id'], book['pages']['P2']['features'])
        self.assertNotIn('<script>bad()', (out/'index.html').read_text())
        self.assertEqual(d.read(snap), self.data)

    def test_legacy_extra_rows_require_matching_ids(self):
        snap = self.root/'snapshot.json'
        d.save(snap, self.data)
        source = self.root/'branches.csv'
        source.write_text('ID,名称,结果,证据\nSEARCH,跨域搜索,已见入口,E999\n', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, '当前批次'):
            kb.preview(snap, self.root, self.root/'new', 'MOCK', '旧批次', branches=source)
        self.assertFalse((self.root/'new').exists())

    def test_catalog(self):
        candidates = list(d.catalog())
        ids = {c['id'] for c in candidates}
        self.assertEqual(len(ids), 128)
        self.assertEqual(len(candidates), len(ids))
        self.assertEqual(len({c['domain'] for c in candidates}), 12)
        scenarios = d.read(d.REF / 'automotive/scenarios.json')
        roles = {r['name'] for r in scenarios['personas']}
        self.assertEqual(len(roles), 10)
        self.assertEqual(len(scenarios['states']), 11)
        for c in candidates:
            self.assertIn(c['role'], roles)
            self.assertIn(c['object'], scenarios['states'])
            self.assertTrue(c['entries'] and c['goal'] and c['condition'])
            self.assertIn(c['risk'], {'L0', 'L1', 'L2', 'L3', 'L4'})
        for journey in scenarios['journeys']:
            self.assertLessEqual(set(journey['path']), ids)
        self.assertFalse(d.plan('其他', '1', '游客', 'general')['checks'])

    def test_risk(self):
        self.assertTrue(d.gate('local_preview', 'L1'))
        for action, risk in [('unlock', 'L0'), ('view', 'L2'), ('pay', 'L3'),
                             ('view', 'L4'), ('unknown', 'L0'), ('view', '?')]:
            self.assertFalse(d.gate(action, risk))

    def test_no_record(self):
        self.data = d.plan('模拟', '1', '潜客', 'auto', ['TEST_DRIVE_REPORT'])
        self.data['checks'][0].update(status=d.BLOCK, reason='无记录', next='使用已有记录')
        report = self.audit()
        self.assertEqual(report['metrics']['行业核查']['n'], 1)
        self.assertIsNone(report['metrics']['确认功能截图']['percent'])
        self.assertFalse(report['converged'])
        self.assertFalse(report['gaps'][0]['executable'])

    def test_unobserved_case(self):
        self.data = d.plan('模拟', '1', '潜客', 'auto', ['TEST_DRIVE_REPORT'])
        item = self.data['checks'][0]
        item.update(status=d.BLOCK, reason='无记录', next='使用已有记录')
        self.data['functions'].append(dict(item, id='C1', standard=item['id'],
                                           depth='D0', target='D3', goal_met=False))
        report = self.audit()
        self.assertEqual(report['verification'], {'n': 0, 'total': 1})
        export(self.data, report, self.root, 'pending')
        self.assertFalse(self.data['pages'])
        self.data['functions'][0]['depth'] = 'D2'
        with self.assertRaises(ValueError):
            self.audit()

    def test_graph_dead_end(self):
        self.data['states'][1].pop('terminal_reason')
        self.assertIn('S2', [g['id'] for g in self.audit()['gaps']])

    def test_cannot_remove_plan(self):
        self.data['checks'].clear()
        with self.assertRaises(ValueError):
            self.audit()

    def test_all_metrics_and_two_rounds(self):
        self.assertTrue(all(m['percent'] == 100 for m in self.audit()['metrics'].values()))
        review(self.data, 1)
        self.assertFalse(self.audit()['converged'])
        review(self.data, 2)
        self.assertEqual(self.audit()['result'], '待人工复核')
        self.data['checkpoint']['phase'] = 'sent'
        self.assertEqual(self.audit()['result'], '部分核验')
        del self.data['pages'][0]['review']['水平滚动']
        self.assertFalse(self.audit()['converged'])
        self.assertIn('水平滚动', [g['reason'] for g in self.audit()['gaps']])

    def test_changed_evidence(self):
        (self.root / '画面 1.png').write_bytes(b'changed')
        with self.assertRaises(ValueError):
            self.audit()

    def test_escape(self):
        self.data['evidence'][0]['file'] = '../escape'
        with self.assertRaises(ValueError):
            self.audit()

    def test_wrong_state(self):
        self.data['functions'][0]['evidence'] = ['E1']
        with self.assertRaises(ValueError):
            self.audit()

    def test_wrong_depth(self):
        f = self.data['functions'][0]
        f.update(depth='D1', target='D2')
        with self.assertRaises(ValueError):
            self.audit()
        f.update(target='D1')
        with self.assertRaises(ValueError):
            self.audit()
        self.data['checks'][0].update(status=d.PART, reason='仅入口', next='核实正文')
        self.audit()
        f.update(goal_met=False)
        with self.assertRaises(ValueError):
            self.audit()

    def test_result_without_journey(self):
        self.data['functions'][0].pop('flow')
        with self.assertRaises(ValueError):
            self.audit()

    def test_incomplete_route(self):
        for path in ([], ['T', 'T'], ['unknown']):
            self.data['flows'][0]['path'] = path
            with self.assertRaises(ValueError):
                self.audit()

    def test_no_edge(self):
        self.data['transitions'].clear()
        with self.assertRaises(ValueError):
            self.audit()

    def test_read_only_export(self):
        export(self.data, self.audit(), self.root, 'out')
        out = self.root / 'out'
        self.assertEqual(d.read(out / 'snapshot.json'), self.data)
        html = (out / 'index.html').read_text(encoding='utf-8')
        self.assertNotIn('<script>bad()', html)
        con = sqlite3.connect(out / 'snapshot.sqlite')
        try:
            row = con.execute("SELECT body FROM records WHERE kind='transitions'").fetchone()
            self.assertEqual(json.loads(row[0])['to'], 'S2')
        finally:
            con.close()
        with self.assertRaises(FileExistsError):
            export(self.data, self.audit(), self.root, 'out')
        with self.assertRaises(ValueError):
            export(self.data, self.audit(), self.root, '../out')
