"""Pairing tests use invented metadata, never production records."""
import unittest
from scripts import comparison as c


class PairConditions(unittest.TestCase):
    def result(self, meta=None, attributes=None, right=None):
        book = dict(app='A', platform='Android', role='已登录潜客', condition='无订单', version='1.0')
        book.update(meta or {})
        case = dict(verified=True, proof='journey', endpoint='车型明细',
                    dates=['2026-12-27'], path=dict(start='购车页', steps=2))
        case.update(attributes or {})
        data = dict(refs=['E1'], cases=[case])
        return c.pair(book, dict(dict(book, app='B'), **(right or {})), data, data)

    def test_identical_placeholder_is_not_verified(self):
        for dim in ('role', 'platform', 'condition', 'version'):
            for value in ('  当前账号　', '未知版本', '   ', '-', 'UNKNOWN-ROLE', 'ＵＮＫＮＯＷＮ',
                          'N/A', '待 核', 'un\u2060known', None, '？', '未知', 'TBD'):
                with self.subTest(field=dim, value=value):
                    level, _, steps = self.result({dim: value})
                    self.assertEqual(level, c.LIMITED)
                    self.assertIsNone(steps)

    def test_only_placeholders_are_normalized(self):
        self.assertEqual(self.result()[0], c.DIRECT)
        self.assertEqual(self.result()[2]['left']['steps'], 2)
        self.assertEqual(self.result(right=dict(condition='无 订单'))[0], c.LIMITED)
        self.assertEqual(self.result(right=dict(version='Ｎ／Ａ'))[0], c.LIMITED)
        self.assertEqual(self.result(right=dict(version='2.0'))[0], c.DIRECT)

    def test_placeholder_endpoint_prevents_result_comparison(self):
        self.assertEqual(self.result(attributes=dict(endpoint='？'))[0], c.LIMITED)
        self.assertIsNone(c.measured({}, dict(flow='F', start_key='公开页', endpoint='待核实')))

    def test_unresolved_origin_is_not_a_step_baseline(self):
        self.assertIsNone(self.result(attributes=dict(path=dict(start='未核实', steps=2)))[2])
        self.assertIsNone(c.measured({}, dict(flow='F', start_key='Unknown', endpoint='报告')))
