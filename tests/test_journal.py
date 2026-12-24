"""No phone or provider. Exercise the real prepare, claim, submit and inspect boundaries."""
import json
import tempfile
import unittest
from pathlib import Path

from scripts import demo, discovery as d, events, journal, offline, session as s


class Journal(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        demo.receipts(self.home/'demo')
        self.source = self.home/'demo/run'
        self.deck = self.home/'neutral'
        self.manifest = self.deck/'frames.json'
        self.trial = self.home/'trial'
        self.catalog = self.home/'catalog.json'
        s.put(self.catalog, [dict(id='X', name='样例', goal='展示样例')])

    def prepare(self, approved=True):
        return journal.prepare(self.source, self.deck, 'fixture', 'test', 'one', 'local', approved)

    def start(self, **more):
        return offline.start(self.trial, self.manifest, self.catalog, groups=self.deck/'groups.json',
                             journal=self.source, **more)

    def submit(self, step, **answer):
        path = self.home/'response.json'
        s.put(path, dict(id=step['id'], answer=answer,
                         usage=dict(input=15, output=7, model='fixture', tier='standard')))
        return offline.advance(self.trial, path)

    def test_projection_never_supplies_answers_or_log_ids(self):
        self.prepare()
        self.assertNotIn('演练页显示', self.manifest.read_text())
        self.assertNotIn('点击', self.manifest.read_text())
        self.assertEqual(self.start()['images'], 3)
        blind = self.home/'blind'
        offline.start(blind, self.manifest, self.catalog, blind=True)
        self.assertEqual(d.read(blind/'input.json')['plan'], d.read(self.trial/'input.json')['plan'])
        self.assertNotIn('journal', d.read(blind/'input.json'))
        step = offline.advance(self.trial)
        self.assertEqual(offline.advance(self.trial, claim=step['id'])['action'], 'claimed')
        self.assertEqual(offline.advance(self.trial)['action'], 'await_receipt')
        job = d.read(self.trial/'job.json')
        for term in ('演练页显示', '点击', 'O1', 'S-home', '查看试驾', '仍显示'):
            self.assertNotIn(term, job['prompt'])
        self.assertEqual(list(job['schema']['properties']), ['rows'])
        self.assertNotIn('kind', json.dumps(job['schema']))
        rows = [dict(n=x['n'], page='图页', facts='现场信息', d=[], e=[], r=[]) for x in job['images']]
        step = self.submit(step, rows=rows)
        self.assertEqual(step['kind'], 'reverse')
        end = self.submit(step, items=[])
        self.assertEqual((end['action'], end['usage']['total']), ('done', 44))
        self.assertEqual(offline.advance(self.trial), end)
        book = d.read(self.trial/'candidates.json')
        self.assertEqual([r['kind'] for r in book['final']],
                         ['cut', 'open', 'wait', 'open', 'back', 'back', 'open'])
        self.assertTrue(all(not e['verified'] for e in book['visits']))
        self.assertEqual([v['receipt']['event'] for v in book['visits'][1:]],
                         ['O1', 'O2', 'O3', 'O4', 'O5', 'O6'])
        self.assertTrue(offline.inspect(self.trial, visit='F0003')['rows'][0]['receipt']['connected'])
        issue = offline.inspect(self.trial, issues=True)['rows'][0]
        self.assertEqual((issue['id'], issue['basis'], issue['receipt']['phase']),
                         ('F0007', 'recorded', 'unchanged'))
        self.assertFalse(issue['receipt']['connected'])
        self.assertNotIn('打开服务', json.dumps(book, ensure_ascii=False))

    def test_no_silent_mixing_or_overwriting(self):
        with self.assertRaisesRegex(ValueError, '核准|确认'):
            self.prepare(False)
        self.assertFalse(self.deck.exists())
        self.prepare()
        with self.assertRaisesRegex(ValueError, '已存在'):
            self.prepare()
        for opts in (dict(blind=True), dict(static_guess=True), dict(cards=self.home)):
            with self.assertRaisesRegex(ValueError, '回执组'):
                self.start(**opts)

    def test_order_scope_and_cuts_must_match_even_for_equal_frames(self):
        self.prepare()
        for kind in ('role', 'synthetic', 'run_id', 'swap', 'cut', 'context', 'file', 'hold'):
            src = d.read(self.manifest)
            rows = src['frames']
            if kind == 'swap':
                rows[1], rows[2] = rows[2], rows[1]
            elif kind == 'file':
                rows[2]['file'] = rows[1]['file']
            elif kind == 'cut':
                rows[2]['break_before'] = True
            elif kind == 'context':
                rows[2]['context'] = 'other'
            elif kind == 'hold':
                rows[2]['overlay'] = 'system'
            else:
                src['scope'][kind] = False if kind == 'synthetic' else 'other'
            path = self.deck/(kind+'.json')
            s.put(path, src)
            with self.assertRaises(ValueError, msg=kind):
                offline.start(self.trial, path, journal=self.source)
            self.assertFalse(self.trial.exists())

    def test_interruption_is_not_a_new_edge_and_pending_blocks_export(self):
        events.operate(self.source, 'begin', 'O7', before='E7', kind='wait', expected='观察')
        with self.assertRaisesRegex(ValueError, '未结'):
            self.prepare()
        events.operate(self.source, 'sent', 'O7', via='system')
        with self.assertRaisesRegex(ValueError, '未结'):
            self.prepare()
        events.operate(self.source, 'interrupt', 'O7', reason='屏幕离开')
        self.prepare()
        self.start()
        paired = d.read(self.trial/'input.json')['journal']
        self.assertEqual(paired['interrupted'], [dict(event='O7', before='F0007', sent=True)])
        self.assertEqual(len(paired['receipts']), 6)

    def test_file_drift_is_checked_after_claim(self):
        self.prepare()
        self.start()
        first = offline.advance(self.trial)
        offline.advance(self.trial, claim=first['id'])
        original = self.source/s.current(self.source)['evidence'][0]['file']
        original.write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, '原图'):
            offline.advance(self.trial)

    def test_later_valid_change_is_not_part_of_the_original_trial(self):
        self.prepare()
        self.start()
        events.operate(self.source, 'begin', 'O7', before='E7', kind='wait', expected='观察')
        events.operate(self.source, 'interrupt', 'O7', reason='中断')
        with self.assertRaisesRegex(ValueError, '记录或断点'):
            offline.advance(self.trial)

    def test_generated_actions_cannot_replace_driver_receipts(self):
        self.prepare()
        self.start()
        step = offline.advance(self.trial)
        pictures = d.read(self.trial/'job.json')['images']
        rows = [dict(n=x['n'], page='图页', facts='现场信息', d=[], e=[], r=[],
                     action='再次执行', kind='back', unclear=False) for x in pictures]
        attempt = self.submit(step, rows=rows)
        self.assertEqual((attempt['retry'], attempt['usage']['failed']), (1, 1))
        end = self.submit(attempt, rows=rows)
        self.assertEqual((end['action'], end['usage']['total']), ('hold', 44))

    def test_all_reused_packet_does_not_request_a_model(self):
        self.prepare()
        self.start(limit=1, visits=1)
        step = offline.advance(self.trial)
        ids = []
        while step.get('kind') == 'scan':
            photos = d.read(self.trial/'job.json')['images']
            ids.extend(v['n'] for v in photos)
            step = self.submit(step, rows=[dict(n=x['n'], page='新', facts='内容', d=[], e=[], r=[])
                                           for x in photos])
        self.assertEqual(ids, [1, 2, 4])
        self.assertEqual(step['kind'], 'reverse')
        self.assertEqual(self.submit(step, items=[])['action'], 'done')


    def seal_fixture(self, *, clues=True, failed=False):
        s.put(self.catalog, [dict(id='X', name='样例', goal='识别样例入口')])
        self.prepare()
        self.start()
        step = offline.advance(self.trial)
        if failed:
            step = self.submit(step, rows=[])
            self.assertEqual(step['retry'], 1)
        job = d.read(self.trial/'job.json')
        step = self.submit(step, rows=[dict(n=x['n'], page='图页', facts='样例入口' if clues else '图页',
                                           d=[], e=[1] if clues else [], r=[]) for x in job['images']])
        self.assertEqual(step['kind'], 'reverse')
        step = self.submit(step, items=[])
        if clues:
            self.assertEqual(step['kind'], 'check')
            step = self.submit(step, items=[dict(n=1, id=1, verdict='e', cue='看到样例入口')])
        self.assertEqual(step['action'], 'done')
        return step['usage']

    def test_carried_journal_keeps_all_costs_and_recheck_findings(self):
        old = self.trial
        used = self.seal_fixture(failed=True)
        original = {p.name: p.read_bytes() for p in old.iterdir()}
        self.trial = self.home/'next'
        out = offline.extend(old, self.trial, goal_review=1)
        self.assertEqual((out['carried'], out['usage'], used['failed']), (4, used, 1))
        query = offline.advance(self.trial)
        self.assertEqual((query['kind'], query['images']), ('goal', 1))
        job = d.read(self.trial/'job.json')
        self.assertEqual(job['images'][0]['n'], 1)
        self.assertNotIn('O1', job['prompt'])
        answer = dict(n=1, id=1, verdict='d', cue='目标是识别入口')
        end = self.submit(query, items=[answer])
        self.assertEqual((end['action'], end['usage']['total']), ('done', used['total']+22))
        self.assertTrue((self.trial/'usage.jsonl').read_bytes().startswith(original['usage.jsonl']))
        book = d.read(self.trial/'candidates.json')
        self.assertEqual(book['goal_checks'], [answer])
        self.assertEqual(book['interrupted'], [])
        self.assertEqual(book['final'][0]['d'], [1])
        self.assertFalse(book['final'][1]['d'])
        self.assertEqual(offline.inspect(self.trial)['goal_checks'], 1)
        self.assertEqual(offline.advance(self.trial), end)
        self.assertEqual({p.name: p.read_bytes() for p in old.iterdir()}, original)
        with self.assertRaises(ValueError):
            offline.extend(self.trial, self.home/'another')

    def test_no_new_request_without_a_local_clue(self):
        self.seal_fixture(clues=False)
        new = self.home/'next'
        for cap in (0, -1, True, 25):
            with self.assertRaises(ValueError):
                offline.extend(self.trial, new, cap)
        offline.extend(self.trial, new)
        self.assertEqual(offline.advance(new)['action'], 'done')
        self.assertEqual(offline.inspect(new)['goal_checks'], 0)
        self.assertFalse((new/'job.json').exists())
        with self.assertRaises(ValueError):
            offline.extend(self.trial, new)

    def test_never_resend_missing_or_corrupt_prior_attempt(self):
        self.seal_fixture()
        new = self.home/'next'
        offline.extend(self.trial, new)
        for folder in [new, self.trial]:
            path = folder/'00001-0.json'
            raw = path.read_bytes()
            path.unlink()
            with self.assertRaises(ValueError):
                offline.advance(folder)
            path.write_bytes(raw)
            doc = d.read(path)
            doc['id'] = 'wrong'
            s.put(path, doc)
            with self.assertRaises(ValueError):
                offline.advance(folder)
            path.write_bytes(raw)
        usage = self.trial/'usage.jsonl'
        usage.write_text(usage.read_text().splitlines()[0]+'\n')
        with self.assertRaisesRegex(ValueError, '用量'):
            offline.extend(self.trial, self.home/'bad')
        self.assertFalse((self.home/'bad').exists())

    def test_neutral_duplicate_changed_after_scoring_cannot_be_used(self):
        self.seal_fixture()
        (self.deck/'F0007.png').write_bytes(b'different')
        with self.assertRaisesRegex(ValueError, '原图'):
            offline.inspect(self.trial)
        with self.assertRaises(ValueError):
            offline.extend(self.trial, self.home/'bad')

    def test_full_cost_film_audit_and_locked_video(self):
        from scripts import film_audit as fa, retention
        self.seal_fixture()
        videos = self.home/'clips'
        videos.mkdir()
        raw = videos/'T01.mp4'
        raw.write_bytes(b'synthetic placeholder only')
        key_path = self.home/'key.json'
        fa.video_key(videos, key_path, self.catalog)
        key = d.read(key_path)
        clip = key['clips'][0]
        self.assertEqual(clip['steps'], [])
        clip['frames'] = [dict(time=i, d=[1] if i == 0 else []) for i in range(7)]
        clip['steps'] = [dict(touch=i+.4, kind=k, partial=False, target='示例', aliases=[])
                         for i, k in enumerate(('open', 'wait', 'open', 'back', 'back', 'open'))]
        s.put(key_path, key)
        h = s.file_sha(key_path)
        overhead = self.home/'probe.jsonl'
        row = dict(id='probe', input=18, output=2, model='fixture', stage='probe', tier='light', seconds=.7)
        overhead.write_text(json.dumps(row))
        out = self.home/'audit'
        report = fa.score(self.trial, key_path, out, videos, overhead, 1, h)
        self.assertEqual(report['summary']['actions']['correct'], 6)
        self.assertTrue(report['videos_checked'])
        self.assertEqual(retention.measure(out/'paired.json')[1]['tokens'], 86)
        missing = self.home/'missing'
        fa.score(self.trial, key_path, missing, videos, overhead, 2)
        self.assertIsNone(retention.measure(missing/'paired.json')[1]['tokens'])
        replay = self.home/'replay'
        self.assertEqual(fa.score(self.trial, key_path, replay)['cost_scope'], 'replay')
        with self.assertRaises(ValueError):
            retention.paired(replay/'paired.json', out/'paired.json')
        with self.assertRaisesRegex(ValueError, '判据'):
            fa.score(self.trial, key_path, self.home/'altered', reference_sha='0'*64)
        with self.assertRaisesRegex(ValueError, '重复'):
            fa.score(self.trial, key_path, self.home/'duplicate', videos, self.trial/'usage.jsonl', 3)
        raw.write_bytes(b'drifted')
        with self.assertRaisesRegex(ValueError, '原录像'):
            fa.score(self.trial, key_path, self.home/'changed', videos)
        (videos/'T02.mp4').write_bytes(raw.read_bytes())
        with self.assertRaises(ValueError):
            fa.video_key(videos, self.home/'twice', self.catalog)

    def test_rank_entry_tasks_and_never_trust_a_verdict_without_proof(self):
        from scripts import recheck
        catalog = [dict(id='X', name='入口甲', goal='识别甲入口'), dict(id='Y', name='页乙', goal='找页乙'),
                   dict(id='Z', name='入口丙', goal='识别丙入口'), dict(id='G', name='结果', goal='看内容')]
        rows = [dict(n=1, page='入口甲', facts='入口丙', d=[], e=[1, 3], r=[]),
                dict(n=2, page='页乙', facts='说明', d=[4], e=[2], r=[])]
        tasks = recheck.goal_questions(catalog, rows, [1, 2], [], 1)
        self.assertEqual(sorted((t['n'], t['id']) for t in tasks), [(1, 1), (1, 3)])
        self.assertEqual(rows[0]['d'], [])
        with self.assertRaises(ValueError):
            recheck.checked_verdicts(dict(items=[dict(n=True, id=1, cue='有', verdict='d')]),
                                     [dict(n=1, id=1)])
