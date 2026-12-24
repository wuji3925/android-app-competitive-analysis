import json
import tempfile
import unittest
from pathlib import Path

from scripts import retention, session


class Retention(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name)
        self.metrics = dict(features={'A': True, 'B': False}, actions={'C': True}, flows={'D': True})

    def report(self, name, amount, **extra):
        row = dict(id='once', model='model', stage='screen', tier='light', input=amount,
                   cached=2, output=5, reasoning=1, seconds=1.5)
        ledger = self.base/(name+'.jsonl')
        ledger.write_text(json.dumps(row)+'\n'+json.dumps(dict(row, id='twice', retry=True))+'\n')
        spec = dict(schema='paired-study/1', sample='one', rubric='fixed', metrics=self.metrics,
                    attempts=2, usage=ledger.name, complete=True)
        path = self.base/(name+'.json')
        session.put(path, dict(spec, **extra))
        return path

    def test_cost_includes_retries_excludes_duplicate_cached_and_reasoning(self):
        result = retention.paired(self.report('before', 15), self.report('after', 5))
        self.assertTrue(result['passed'])
        self.assertEqual(result['saved_percent'], 50)
        self.assertEqual(result['candidate']['tokens'], 20)
        self.assertEqual(result['candidate']['retries'], 1)

    def test_refuse_shortcuts_or_missing_denominator(self):
        a = self.report('a', 30)
        for change in [dict(sample='two'), dict(rubric='new'),
                       dict(metrics=dict(self.metrics, features={'A': True}))]:
            with self.assertRaises(ValueError):
                retention.paired(a, self.report('b', 5, **change))
        for change in [dict(metrics=dict(self.metrics, flows={'D': False})),
                       dict(metrics=dict(self.metrics, flows={'D': None})),
                       dict(attempts=3), dict(complete=False)]:
            self.assertFalse(retention.paired(a, self.report('b', 5, **change))['passed'])
        self.assertIsNone(retention.paired(a, self.report('b', 5, attempts=3))['delta_tokens'])

    def test_critical_miss_cannot_be_offset_by_different_hit(self):
        high = dict(features=['A'])
        a = self.report('a', 30, critical=high)
        b = self.report('b', 5, critical=high, metrics=dict(self.metrics, features={'A': False, 'B': True}))
        result = retention.paired(a, b)
        self.assertFalse(result['passed'])
        self.assertEqual(result['critical_losses'], high)
        self.assertEqual(result['metrics']['features']['gained'], ['B'])

    def test_incomplete_meter_or_unjudged_question_cannot_count_as_savings(self):
        old = self.report('a', 20)
        ledger = self.base/'b.jsonl'
        for flag in (dict(included=False), dict(usage=False), dict(tokens=2)):
            new = self.report('b', 5)
            rows = [json.loads(x) for x in ledger.read_text().splitlines()]
            rows[0].update(flag)
            ledger.write_text(''.join(json.dumps(x)+'\n' for x in rows))
            self.assertIsNone(retention.paired(old, new)['delta_tokens'])
        new = self.report('b', 5, attempts=0)
        ledger.write_text('')
        self.assertFalse(retention.paired(old, new)['passed'])
        new = self.report('b', 5, metrics=dict(self.metrics, actions={'C': None}))
        result = retention.paired(old, new)
        self.assertEqual(result['metrics']['actions']['lost'], [])
        self.assertEqual(result['unresolved'], ['actions'])

    def test_no_full_savings_verdict_for_partial_cost_scope_or_unverified_film(self):
        for kwargs in (dict(cost_scope='replay'), dict(videos_checked=False)):
            x = retention.paired(self.report('a', 30, **kwargs), self.report('b', 5, **kwargs))
            self.assertEqual(x['delta_tokens'], -50)
            self.assertFalse(x['passed'])
