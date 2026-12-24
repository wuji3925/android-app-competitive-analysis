"""Single-agent decisions, eligibility, privacy, fallback and actual-usage arithmetic."""
from pathlib import Path
import json
import tempfile
import unittest

from scripts import dispatch as router, session as session


class Routing(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.pool = self.root/'pool.json'
        self.ledger = self.root/'calls.jsonl'
        self.config = dict(mode='import', harness='lab', models=[])
        self.add('tiny', 'light', False)
        self.add('reader', 'light', True)
        self.add('middle', 'standard', True)
        self.add('senior', 'strong', True)
        self.calls = [dict(id='1', stage='screen', model='reader', tier='light', input=900,
                           output=100, cached=500, image=360, reasoning=20),
                      dict(id='2', stage='branch', model='senior', tier='strong', input=700,
                           output=300, retry=True)]
        self.save_calls()

    def add(self, model, tier, vision, **opts):
        row = dict(mode='import', workspace_io=True, model=model, harness='lab', device={},
                   route='unit test', text=True, vision=vision, synthetic=True)
        session.put(self.root/model, dict(row, **opts))
        self.config['models'].append(dict(ready=model, tier=tier, ui_checked=vision,
                                          images_allowed=vision))

    def save_calls(self):
        self.ledger.write_text(''.join(json.dumps(record)+'\n' for record in self.calls))

    def pick(self, stage, **kw):
        session.put(self.pool, self.config)
        return router.dispatch(stage, self.pool, synthetic=True, **kw)

    def test_script_and_advice_never_imply_a_call(self):
        self.assertEqual(router.dispatch('script', self.pool)['action'], 'local')
        for stage in router.TASKS:
            result = router.dispatch(stage)
            self.assertEqual(result['action'], 'advice')
            self.assertNotIn('model', result)

    def test_batched_output_controls_both_budget_and_context(self):
        self.config.update(usage='calls.jsonl', budget=dict(tokens=4040))
        result = self.pick('screen', items=2, input_tokens=1400)
        self.assertEqual((result['per_item'], result['output_cap'], result['action']), (320, 640, 'select'))
        self.assertEqual(self.pick('screen', items=2, input_tokens=1401)['action'], 'hold')
        self.assertEqual(self.pick('screen', items=2, retry=1, input_tokens=1400)['action'], 'hold')
        self.config['models'][1]['window'] = 2039
        self.assertEqual(self.pick('screen', items=2, input_tokens=1400)['model'], 'middle')
        for invalid in (True, 0, -2, 1.5):
            with self.assertRaises(ValueError):
                self.pick('screen', items=invalid)

    def test_stage_switch_and_reset(self):
        self.assertEqual(self.pick('structure')['model'], 'tiny')
        self.assertEqual(self.pick('screen')['model'], 'reader')
        self.assertEqual(self.pick('structure', visual=True)['model'], 'reader')
        self.assertEqual(self.pick('screen', signal='unclear')['model'], 'middle')
        self.assertEqual(self.pick('branch', signal='conflict')['model'], 'senior')
        self.assertEqual(self.pick('screen')['tier'], 'light')
        self.assertEqual(self.pick('branch', retry=1)['tier'], 'strong')
        self.assertEqual(self.pick('branch', retry=2)['action'], 'hold')

    def test_missing_context_and_risk_never_promote(self):
        for signal in ('overlay', 'missing', 'unreadable', 'unsafe', 'private'):
            result = router.dispatch('screen', self.pool, signal=signal)
            self.assertEqual(result['action'], 'hold')
            self.assertNotIn('model', result)

    def test_only_eligible_readers_and_authorized_mode(self):
        self.pick('screen')
        self.assertEqual(router.dispatch('screen', self.pool)['action'], 'hold')
        for key in ('ui_checked', 'images_allowed'):
            self.config['models'][1][key] = False
            self.assertEqual(self.pick('screen')['model'], 'middle')
            self.config['models'][1][key] = True
        self.config['mode'] = 'live'
        self.assertEqual(self.pick('screen')['model'], 'reader')
        self.config['mode'] = 'compare'
        self.assertEqual(self.pick('ui')['action'], 'hold')
        self.add('review', 'standard', True, mode='compare')
        self.assertEqual(self.pick('ui')['model'], 'review')
        with self.assertRaisesRegex(ValueError, '阶段'):
            self.pick('plan')

    def test_checked_tasks_and_context_are_separate_from_tier(self):
        self.config['models'][0].update(window=1024, stages=['structure'])
        self.assertEqual(self.pick('structure', input_tokens=804)['model'], 'tiny')
        self.assertEqual(self.pick('structure', input_tokens=805)['model'], 'reader')
        self.assertEqual(self.pick('structure')['model'], 'reader')
        self.assertEqual(self.pick('plan', input_tokens=10)['model'], 'reader')
        self.assertTrue(self.pick('structure')['synthetic'])

    def test_explicit_failover_and_draft_only(self):
        self.add('backup', 'light', True)
        self.assertEqual(self.pick('screen', exclude=['reader'])['model'], 'backup')
        self.config['models'][2]['enabled'] = False
        self.assertEqual(self.pick('review')['action'], 'draft')
        self.assertEqual(self.pick('screen', retry=1)['action'], 'hold')
        self.config['models'] = self.config['models'][3:4]
        self.assertEqual(self.pick('structure')['action'], 'hold')
        self.config['allow_strong_fallback'] = True
        one = self.pick('structure')
        self.assertEqual((one['tier'], one['effort']), ('strong', 'low'))

    def test_no_fallback_to_text_for_pixels(self):
        self.config['models'] = self.config['models'][:1]
        self.add('invalid', 'light', True, text=False)
        self.add('other', 'standard', True, harness='different')
        self.add('blind', 'strong', False)
        self.config['models'].append(dict(tier='light', ready='missing'))
        result = self.pick('screen')
        self.assertEqual(result['action'], 'hold')
        self.assertEqual(sum(result['excluded'].values()), 5)

    def test_all_registered_checks_must_pass_for_assigned_capability(self):
        self.config['models'] = self.config['models'][1:2]
        self.config['models'][0].update(checks=['repeat'])
        self.assertEqual(self.pick('screen')['action'], 'hold')
        ready = json.loads((self.root/'reader').read_text())
        session.put(self.root/'repeat', dict(ready, vision=False))
        self.assertEqual(self.pick('screen')['action'], 'hold')
        self.assertEqual(self.pick('structure')['action'], 'select')
        for change in [dict(text=False), dict(model='other'), dict(harness='other'),
                       dict(mode='compare'), dict(workspace_io=False)]:
            session.put(self.root/'repeat', dict(ready, **change))
            self.assertEqual(self.pick('structure')['action'], 'hold')
        session.put(self.root/'repeat', ready)
        self.assertEqual(self.pick('screen')['action'], 'select')

    def test_live_failure_and_conflicting_tiers(self):
        self.config.update(mode='live', models=[])
        self.add('unavailable', 'light', True, mode='live', device=dict(png=False))
        self.assertEqual(self.pick('screen')['action'], 'hold')
        self.add('local', 'standard', True)
        self.config['models'].append(dict(ready='local', tier='light'))
        with self.assertRaisesRegex(ValueError, '多个档位'):
            self.pick('plan')

    def test_ledger_counts_inclusive_totals_once(self):
        x = router.usage(self.ledger)
        t = x['totals']
        self.assertEqual([t[k] for k in ('calls', 'tokens', 'strong_calls', 'retries')], [2, 2000, 1, 1])
        self.assertEqual(t['image_reported'], 1)
        self.assertEqual(x['models']['reader']['tokens'], 1000)
        self.assertEqual(x['stages']['branch']['tokens'], 1000)

    def test_cost_per_accepted_counts_failures_and_unfinished_tasks(self):
        q = router.usage(self.ledger, tasks=4, accepted=3)['quality']
        self.assertEqual(q, dict(tasks=4, accepted=3, pending=1, tokens_per_accepted=666.67))
        self.assertIsNone(router.usage(self.ledger, tasks=2, accepted=0)['quality']['tokens_per_accepted'])
        for total, passed in [(3, None), (None, 1), (1, 2), (0, 0), (2, -1)]:
            with self.assertRaises(ValueError):
                router.usage(self.ledger, tasks=total, accepted=passed)

    def test_fail_closed_on_invalid_or_duplicate_usage(self):
        for values in [dict(id='1'), dict(cached=9000), dict(reasoning=301), dict(output=-1),
                       dict(input=True), dict(tier='ultra'), dict(retry='yes')]:
            self.calls[1] = dict(self.calls[1], **values)
            self.save_calls()
            with self.assertRaisesRegex(ValueError, '第 2 行'):
                router.usage(self.ledger)
            self.calls[1] = dict(id='2', stage='plan', tier='light', input=700, output=300, model='tiny')

    def test_budget_reserve_and_strong_limit(self):
        self.config.update(usage='calls.jsonl', budget=dict(tokens=3000, reserve=500, strong_calls=1))
        self.assertEqual(self.pick('structure', input_tokens=280)['action'], 'select')
        self.assertEqual(self.pick('structure', input_tokens=281)['action'], 'hold')
        self.assertEqual(self.pick('review', input_tokens=320)['action'], 'select')
        self.assertEqual(self.pick('review', input_tokens=100, signal='conflict')['action'], 'hold')
        with self.assertRaisesRegex(ValueError, 'input-tokens'):
            self.pick('screen')
        self.config.pop('usage')
        with self.assertRaisesRegex(ValueError, '台账'):
            self.pick('review', input_tokens=1)
