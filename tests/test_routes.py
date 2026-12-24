"""Check path semantics against an independent enumeration of small directed graphs."""
import random
import unittest

from scripts import brief, routes


def graph(rows, size=5):
    book = dict(app='模拟', version='1', role='车主', condition='离线', run_id='R1', origins=['s0'],
                pages={}, states={}, edges={}, features={}, flows=[])
    for i in range(size):
        book['pages']['p'+str(i)] = dict(name='同名', states=['s'+str(i)])
        book['states']['s'+str(i)] = dict(name='默认', page='p'+str(i))
    for i, (a, z, cost) in enumerate(rows):
        uid = 't'+str(i)
        book['edges'][uid] = dict(id=uid, src='s'+str(a), dst='s'+str(z), cost=cost, cut=False,
                                  action='等待' if cost == 0 else '点击',
                                  before='e'+str(i), after='e'+str(i+1))
    return book


class Routes(unittest.TestCase):
    def test_paths_randomized(self):
        rng = random.Random(19)
        for _ in range(120):
            size = rng.randint(2, 8)
            rows = [(a, b, rng.randint(0, 1)) for a in range(size) for b in range(size)
                    if rng.random() < .26]
            def enumerate_all(v, seen):
                if v == size-1:
                    yield 0
                    return
                for a, b, n in rows:
                    if a == v and b not in seen:
                        yield from (n+other for other in enumerate_all(b, seen | {b}))
            expected = list(enumerate_all(0, {0}))
            result = routes.calculate(graph(rows, size), None, 's'+str(size-1))
            compact = brief.route(result)
            if 'reason' in result:
                self.assertEqual(compact, result)
            else:
                self.assertEqual(result['longest_exact'], compact['longest_exact'])
                for key in ('shortest', 'longest_simple', 'shortest_observed', 'longest_observed'):
                    self.assertEqual(compact['paths'].get(compact[key]), result[key])
            if not expected:
                self.assertIn('reason', result)
                continue
            self.assertEqual(result['shortest']['count'], min(expected))
            self.assertEqual(result['longest_simple']['count'], max(expected))
            self.assertTrue(result['longest_exact'])

    def test_longest_dag_can_be_exact_even_with_small_budget(self):
        book = graph([(0, 4, 1), (0, 1, 1), (1, 2, 1), (2, 4, 1)])
        out = routes.calculate(book, 'S:s0', 'P:p4', 1)
        self.assertTrue(out['longest_exact'])
        self.assertEqual(out['longest_simple']['count'], 3)
        self.assertFalse(out['cyclic'])

    def test_observed_steps_keep_wait_evidence_and_skip_inferences(self):
        book = graph([(0, 1, 1), (1, 2, 0), (2, 4, 1)])
        query = lambda: brief.observed(routes.calculate(book, 's0', 's4'))
        self.assertEqual(query()['shortest_observed'],
                         dict(count=2, actions=['点击', '点击'], evidence=['e0','e1','e2','e3']))
        self.assertNotIn('shortest', query())
        zero = brief.observed(routes.calculate(book, 's0', 's0'))['shortest_observed']
        self.assertEqual(zero, dict(count=0, evidence=[], actions=[]))
        book['edges']['t1']['before'] = 'e77'
        self.assertIsNone(query()['longest_observed'])
        book['edges']['t1']['cut'] = True
        self.assertIn('reason', query())

    def test_cycle_budget_and_observed_revisits(self):
        book = graph([(0, 1, 1), (1, 2, 1), (2, 1, 1), (1, 4, 1)])
        out = routes.calculate(book, None, 's4', 1)
        self.assertTrue(out['cyclic'])
        self.assertFalse(out['longest_exact'])
        out = routes.calculate(book, None, 's4')
        self.assertEqual(out['longest_observed']['count'], 4)
        self.assertEqual(out['longest_simple']['count'], 2)
        self.assertFalse(out['shortest']['measured'])

    def test_zero_wait_cuts_ambiguous_names_and_first_hit(self):
        book = graph([(0, 1, 1), (1, 2, 0), (2, 4, 1), (4, 3, 1), (3, 4, 1)])
        query = lambda: routes.calculate(book, 's0', 's4')
        self.assertEqual(query()['longest_observed']['count'], 2)
        self.assertEqual(query()['shortest']['count'], 2)
        self.assertEqual(routes.calculate(book, 's0', 's0')['shortest']['count'], 0)
        book['edges']['t1']['cut'] = True
        self.assertIn('reason', query())
        with self.assertRaisesRegex(ValueError, '歧义'):
            routes.calculate(book, None, 'P:同名')
        with self.assertRaisesRegex(ValueError, '预算'):
            routes.calculate(book, None, 's4', 0)

    def test_unseen_goal_and_recombined_only(self):
        book = graph([(0, 1, 1), (1, 4, 1)])
        book['features']['f'] = dict(name='报告', cases=[dict(verified=False, state='s4')])
        self.assertIn('reason', routes.calculate(book, None, 'F:报告'))
        book['edges']['t1']['before'] = 'e99'
        result = routes.calculate(book, None, 's4')
        self.assertFalse(result['shortest']['measured'])
        self.assertIsNone(result['shortest_observed'])
        self.assertIsNone(result['longest_observed'])
