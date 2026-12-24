"""Evidence reuse and candidate generation must remain independent of real input events."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

from scripts import demo, discovery as d, evidence, offline, preflight, recheck, replay, session as s


class Packets(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.source = self.base/'input.json'
        self.facts = self.base/'facts.json'
        self.cache = self.base/'cards.json'
        self.trial = self.base/'trial'
        self.response = self.base/'response.json'
        self.scope = {k: k+'-1' for k in evidence.SCOPE}
        self.scope['synthetic'] = True
        self.rows = []
        self.doc = dict(schema='evidence-input/1', scope=self.scope, frames=self.rows)
        for n, page in enumerate(('home', 'home', 'hub', 'home'), 1):
            self.add(n, demo.image('DEMO_A', page))
        self.save()
        self.catalog = self.base/'goals.json'
        s.put(self.catalog, [dict(id='A', name='查看服务', goal='阅读服务列表')])

    def save(self):
        s.put(self.source, self.doc)

    def add(self, n, raw):
        name = f'F{n:04}'
        file = self.base/(name+'.png')
        file.write_bytes(raw)
        self.rows.append(dict(id=name, context='one', file=file.name, sha256=s.file_sha(file),
                              allowed=True, overlay='none', break_before=n == 1))

    def packet(self, **opts):
        return evidence.packets(self.source, **opts)

    def cache_input(self, **extra):
        first = self.rows[0]
        data = dict(id=first['id'], sha256=first['sha256'], page='服务', facts='查看服务',
                    reviewed=True)
        s.put(self.facts, dict(scope=self.packet()['scope'], rows=[dict(data, **extra)]))
        return evidence.remember(self.source, self.facts, self.cache)

    def test_visits_not_collapsed_or_copied_from_previous_action(self):
        plan = self.packet(limit=1)
        self.assertEqual((plan['frames'], plan['images'], plan['reuse']), (4, 2, 2))
        a, b = plan['packets']
        self.assertEqual(a['events'][1]['same'], 'bytes')
        self.assertEqual(b['events'][1]['ref'], 'F0001')
        self.assertEqual(b['events'][1]['before'], 'F0003')
        self.assertIn('F0003', b['images'])
        prior = {1: dict(page='服务', facts='控件', d=[1], action='不应外发', kind='open'),
                 2: dict(page='服务', facts='控件', action='不应外发')}
        job = replay.scan_job(plan, b, d.read(self.catalog), prior)
        self.assertNotIn('不应外发', job['prompt'])
        self.assertEqual(job['visits'], [4])

    def test_hold_is_a_barrier_and_context_is_a_cache_boundary(self):
        self.rows[1].update(overlay='notification', file='missing.png')
        self.rows[3]['context'] = 'other'
        self.save()
        plan = self.packet()
        self.assertEqual((plan['hold'], plan['images']), (['F0002'], 3))
        self.assertTrue(all(e['before'] is None for batch in plan['packets'] for e in batch['events']))
        self.rows[0]['allowed'] = False
        self.save()
        self.assertEqual(self.packet()['hold'], ['F0001', 'F0002'])

    def test_every_scope_change_invalidates_and_blind_refuses_cards(self):
        self.assertEqual(self.cache_input()['saved'], 1)
        warm = self.packet(cards=self.cache)
        self.assertEqual((warm['reuse'], warm['images']), (3, 1))
        self.assertEqual(warm['cards']['F0001'], dict(page='服务', facts='查看服务'))
        with self.assertRaisesRegex(ValueError, '盲测'):
            self.packet(cards=self.cache, blind=True)
        for k in self.scope:
            old = self.scope[k]
            self.scope[k] = 'changed' if k != 'synthetic' else False
            self.save()
            self.assertFalse(self.packet(cards=self.cache)['cards'], k)
            self.scope[k] = old
        self.rows[0]['allowed'] = False
        self.save()
        self.assertFalse(self.packet(cards=self.cache)['cards'])

    def test_changed_files_unsupported_actions_and_unapproved_not_cached(self):
        for extras in [dict(action='成功'), dict(kind='wait'), dict(reviewed=False), dict(sha256='stale')]:
            with self.assertRaises(ValueError):
                self.cache_input(**extras)
        self.cache_input()
        card = d.read(self.cache)
        next(iter(card['cards'].values()))['facts'] = '误改'
        s.put(self.cache, card)
        with self.assertRaisesRegex(ValueError, '卡损坏'):
            self.packet(cards=self.cache)
        (self.base/'F0001.png').write_bytes((self.base/'F0003.png').read_bytes())
        with self.assertRaisesRegex(ValueError, '摘要'):
            self.packet()

    def test_path_traversal_duplicates_and_oversize_block(self):
        with self.assertRaises(ValueError):
            self.packet(max_bytes=1)
        self.rows[1]['id'] = self.rows[0]['id']
        self.save()
        with self.assertRaises(ValueError):
            self.packet()
        self.rows[0]['file'] = '../outside.png'
        self.save()
        with self.assertRaisesRegex(ValueError, '越界'):
            self.packet()

    @unittest.skipUnless(importlib.util.find_spec('PIL'), '可选 Pillow')
    def test_explicit_status_band_only_no_pixel_tolerance_for_app(self):
        from PIL import Image
        from io import BytesIO
        self.rows.clear()
        for n, y in enumerate([10, 11, 12, 24, 25], 1):
            image = Image.new('RGB', (160, 480), 'white')
            image.putpixel((23, y), (1, 2, 3))
            buf = BytesIO()
            image.save(buf, 'PNG')
            self.add(n, buf.getvalue())
        self.doc['band'] = dict(top=10, bottom=24, checked=True, width=160, height=480)
        self.save()
        self.assertEqual(self.packet()['images'], 5)
        for row in self.rows:
            row['bar_checked'] = True
        self.save()
        before = [s.file_sha(self.base/r['file']) for r in self.rows]
        plan = self.packet(cues=True)
        self.assertEqual(plan['images'], 3)
        self.assertEqual(plan['packets'][0]['events'][1]['route'], 'status')
        self.assertEqual(before, [s.file_sha(self.base/r['file']) for r in self.rows])
        for bad in [dict(top=-1), dict(bottom=27), dict(width=1), dict(checked=False)]:
            original = self.doc['band']
            self.doc['band'] = dict(original, **bad)
            self.save()
            with self.assertRaises(ValueError):
                self.packet()
            self.doc['band'] = original

    def test_stationary_reporting_does_not_switch_review_targets(self):
        rows = [dict(n=n, kind='open', unclear=True, d=[1], e=[], r=[]) for n in range(1, 5)]
        rows[2].update(kind='wait', d=[])
        groups = [[1, 2, 3, 4]]
        observed = replay.sample(rows, groups, 1, {3})
        rows[2]['kind'] = 'unknown'
        self.assertNotEqual(observed, replay.sample(rows, groups, 1))
        self.assertEqual(observed, replay.sample(rows, groups, 1, {3}))
        rows[3]['kind'] = 'unknown'
        self.assertEqual(replay.sample(rows, groups, 1, {3})[0]['branch'], 4)

    def test_replay_round_trip_with_one_paid_retry(self):
        offline.start(self.trial, self.source, self.catalog, blind=True)
        step = offline.advance(self.trial)
        self.assertEqual(step, offline.advance(self.trial))
        self.assertEqual((step['images'], step['items']), (2, 3))
        price = dict(input=10, output=2, cached=1, tier='light', model='demo')
        s.put(self.response, dict(id=step['id'], answer={'rows': []}, usage=price))
        step = offline.advance(self.trial, self.response)
        self.assertEqual((step['retry'], step['usage']['failed']), (1, 1))
        with self.assertRaisesRegex(ValueError, '回执'):
            offline.advance(self.trial, self.response)
        a = dict(kind='open', action='打开', unclear=False)
        answer = dict(rows=[dict(n=n, page='页面', facts='查看服务', d=[], e=[1], r=[], **a)
                            for n in (1, 3)], visits=[dict(n=4, kind='back', action='返回', unclear=False)])
        s.put(self.response, dict(id=step['id'], answer=answer, usage=price))
        step = offline.advance(self.trial, self.response)
        self.assertEqual((step['kind'], step['visual']), ('branch', False))
        job = d.read(self.trial/'job.json')
        import re
        ns = [int(x) for x in re.findall(r'^(?:\d+→)?(\d+) ', job['prompt'].split('\n题目\n')[-1], re.M)]
        answer = dict(rows=[dict(n=n, **(a if n != 4 else dict(a, kind='back'))) for n in ns])
        s.put(self.response, dict(id=step['id'], answer=answer, usage=price))
        step = offline.advance(self.trial, self.response)
        self.assertEqual(step['kind'], 'reverse')
        self.assertFalse(step['visual'])
        s.put(self.response, dict(id=step['id'], answer=dict(items=[dict(id=1, frames=[3])]), usage=price))
        step = offline.advance(self.trial, self.response)
        self.assertEqual((step['kind'], step['images']), ('check', 1))
        s.put(self.response, dict(id=step['id'],
                                  answer=dict(items=[dict(id=1, n=3, verdict='d', cue='服务列表')]), usage=price))
        end = offline.advance(self.trial, self.response)
        self.assertEqual(end['action'], 'done')
        self.assertEqual(end['usage'], dict(calls=5, failed=1, known=60, missing=0, total=60))
        self.assertEqual(offline.advance(self.trial), end)
        result = d.read(self.trial/'candidates.json')
        self.assertFalse(any(e['verified'] for e in result['visits']))
        self.assertEqual(result['final'][1]['kind'], 'unknown')
        self.assertEqual(result['final'][2]['d'], [1])
        self.assertEqual(result['final'][3]['kind'], 'back')
        self.assertFalse((self.trial/'job.json').exists())
        summary = offline.inspect(self.trial)
        self.assertEqual((summary['visits'], summary['unique'], summary['direct_goals']), (4, 2, 1))
        hit = offline.inspect(self.trial, goal='A', limit=1)
        self.assertEqual((hit['total'], hit['next_offset'], hit['rows'][0]['first']), (2, 1, 'F0003'))
        self.assertFalse(hit['verified'])
        lookup = offline.inspect(self.trial, text=' 服务 ', limit=1)
        self.assertEqual((lookup['total'], lookup['rows'][0]['visits'], lookup['next_offset']), (2, 3, 1))
        self.assertEqual(lookup['rows'][0]['e'], ['A'])
        self.assertEqual(offline.inspect(self.trial, text='页面', offset=1)['rows'][0]['d'], ['A'])
        self.assertFalse(lookup['verified'])
        self.assertEqual(offline.inspect(self.trial, text='打开')['total'], 0)
        self.assertEqual(offline.inspect(self.trial, text='.*')['total'], 0)
        with self.assertRaises(ValueError):
            offline.inspect(self.trial, text=' ')
        with self.assertRaises(ValueError):
            offline.inspect(self.trial, text='查看', goal='A')
        self.assertEqual(offline.inspect(self.trial, goal='A', offset=1)['rows'][0]['visits'], 3)
        one = offline.inspect(self.trial, visit='F0002')['rows'][0]
        self.assertEqual((one['kind'], one['ref'], one['before']), ('unknown', 'F0001', 'F0001'))
        self.assertIn('F0002', {r['id'] for r in offline.inspect(self.trial, issues=True)['rows']})
        with self.assertRaises(ValueError):
            offline.inspect(self.trial, goal='unknown')
        result['final'][0]['facts'] = 'edited'
        s.put(self.trial/'candidates.json', result)
        with self.assertRaisesRegex(ValueError, '变动'):
            offline.inspect(self.trial)
        offline.advance(self.trial)
        self.assertEqual(offline.inspect(self.trial), summary)

    def test_cards_deduplicate_grades_but_maintain_each_visit(self):
        self.cache_input(facts='服务列表 123456789')
        offline.start(self.trial, self.source, self.catalog, cards=self.cache)
        step = offline.advance(self.trial)
        job = d.read(self.trial/'job.json')
        self.assertNotIn('123456789', job['prompt'])
        self.assertEqual((step['kind'], step['images'], step['items']), ('scan', 1, 2))
        a = dict(kind='open', action='查看', unclear=False)
        answer = dict(rows=[dict(n=3, page='列表', facts='内容', d=[], e=[], r=[], **a)],
                      visits=[dict(n=4, **a)])
        price = dict(tier='light', model='test', input=12, output=1, seconds=1.75)
        s.put(self.response, dict(id=step['id'], answer=answer, usage=price))
        step = offline.advance(self.trial, self.response)
        self.assertEqual(json.loads((self.trial/'usage.jsonl').read_text())['seconds'], 1.75)
        import re
        job = d.read(self.trial/'job.json')
        ns = [int(x) for x in re.findall(r'^(?:\d+→)?(\d+) ', job['prompt'].split('\n题目\n')[-1], re.M)]
        self.assertEqual(step['items'], len(ns))
        s.put(self.response, dict(id=step['id'], answer=dict(rows=[dict(n=n, **a) for n in ns])))
        step = offline.advance(self.trial, self.response)
        job = d.read(self.trial/'job.json')
        self.assertEqual(job['prompt'].count('|服务|服务列表'), 1)
        s.put(self.response, dict(id=step['id'], answer=dict(items=[dict(id=1, frames=[1])])))
        step = offline.advance(self.trial, self.response)
        self.assertEqual((step['kind'], step['images']), ('check', 1))
        s.put(self.response, dict(id=step['id'], answer=dict(items=[dict(id=1, n=1, verdict='d',
                                                                        cue='直接显示列表')])))
        self.assertEqual(offline.advance(self.trial, self.response)['action'], 'done')
        rows = d.read(self.trial/'candidates.json')['final']
        self.assertEqual([x['d'] for x in rows], [[1], [1], [], [1]])
        self.assertEqual(rows[1]['kind'], 'unknown')

    def test_optional_bounded_schema_uses_endpoint_ids_only(self):
        events = [dict(before=None), dict(before='F1'), dict(before='F2'), dict(before='F3')]
        rows = [dict(page='页', facts='可见') for _ in events]
        for original in (True, False):
            job = offline.endpoint_job(dict(bind_ids=True), events, rows, [2, 4], original)
            requested = job['schema']['properties']['rows']
            self.assertEqual(requested['items']['properties']['n']['enum'], [2, 4])
            self.assertEqual((requested['minItems'], requested['maxItems']), (2, 2))
            other = offline.endpoint_job({}, events, rows, [3], original)
            self.assertNotIn('enum', other['schema']['properties']['rows']['items']['properties']['n'])
        self.assertEqual(replay.INT, dict(type='integer'))

    def test_context_only_surplus_is_bounded_after_one_paid_retry(self):
        def reply(*ns):
            return dict(rows=[dict(n=n, kind='open', action='打开', unclear=False) for n in ns])
        events = [{}, dict(before='F1'), dict(before='F2'), dict(before='F3'), {}]
        log = {}
        with self.assertRaises(ValueError):
            offline.checked_endpoints(reply(1, 2, 4), [2, 4], events, 0, log)
        valid = offline.checked_endpoints(reply(1, 2, 4), [2, 4], events, 1, log)
        self.assertEqual((valid, log['excluded_context']), (reply(2, 4)['rows'], [1]))
        for bad in (reply(2, 4, 5), reply(1, 2), reply(1, 2, 2, 4), reply(1, 2, 4, True)):
            with self.assertRaises(ValueError):
                offline.checked_endpoints(bad, [2, 4], events, 1, {})
        with self.assertRaises(ValueError):
            offline.checked_endpoints(reply(4, 5), [5], events, 1, {})

    def test_optional_claim_never_reissues_an_inflight_request(self):
        offline.start(self.trial, self.source, self.catalog)
        suggested = offline.advance(self.trial)
        uid = suggested['id']
        with self.assertRaises(ValueError):
            offline.advance(self.trial, claim='wrong')
        claimed = offline.advance(self.trial, claim=uid)
        self.assertEqual(claimed['action'], 'claimed')
        resumed = offline.advance(self.trial)
        self.assertEqual(resumed['action'], 'await_receipt')
        self.assertEqual(offline.advance(self.trial, claim=uid), resumed)
        self.assertIsNone(resumed['usage']['total'])
        self.assertEqual(resumed['usage']['pending'], 1)
        s.put(self.response, dict(id=uid, error='failed',
                                  usage=dict(tier='light', model='demo', input=15, output=0)))
        retry = offline.advance(self.trial, self.response)
        self.assertEqual((retry['action'], retry['retry'], retry['usage']['known']), ('request', 1, 15))
        with self.assertRaises(ValueError):
            offline.advance(self.trial, claim=uid)
        self.assertEqual(offline.advance(self.trial, claim=retry['id'])['action'], 'claimed')

    def test_unknown_usage_is_not_zero_and_retries_stop(self):
        offline.start(self.trial, self.source, self.catalog)
        step = offline.advance(self.trial)
        for attempt in range(2):
            s.put(self.response, dict(id=step['id'], error='no answer'))
            step = offline.advance(self.trial, self.response)
        self.assertEqual((step['action'], step['usage']['missing']), ('hold', 2))
        self.assertIsNone(step['usage']['total'])
        self.assertEqual(step, offline.advance(self.trial))

    def test_replay_cannot_resume_if_scope_changed(self):
        offline.start(self.trial, self.source)
        self.scope['role'] = 'new'
        self.save()
        with self.assertRaisesRegex(ValueError, '输入变动'):
            offline.advance(self.trial)

    def test_reread_patch_only_touches_conflicting_view_and_goal(self):
        rows = [dict(n=n, d=[1, 2], e=[], r=[]) for n in [1, 2, 3]]
        final = recheck.patch(rows, [1, 1, 3], [dict(n=1, id=1, verdict='e')])
        self.assertEqual([r['d'] for r in final], [[2], [2], [1, 2]])
        self.assertEqual(rows[0]['d'], [1, 2])
        with self.assertRaisesRegex(ValueError, '重复'):
            recheck.patch(rows, [1, 1, 3], [dict(n=2, id=1, verdict='x')])
