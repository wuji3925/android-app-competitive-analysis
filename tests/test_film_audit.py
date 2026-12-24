"""Video key examples contain no real screenshots or recordings."""
import copy
import unittest

from scripts import film_audit as fa


class FilmAudit(unittest.TestCase):
    def setUp(self):
        actions = [('cut', ''), ('open', '点击会员中心'), ('scroll', '下滑'), ('wait', '观察'),
                   ('cut', ''), ('back', '返回')]
        self.book = dict(catalog=['ONE', 'TWO', 'THREE'], hold=[],
                         final=[dict(n=n, kind=k, action=a, d=[1, 3] if n == 1 else [2] if n == 2 else [])
                                for n, (k, a) in enumerate(actions, 1)],
                         visits=[dict(n=n, id=str(n), before=None if k == 'cut' else str(n-1))
                                 for n, (k, _) in enumerate(actions, 1)])
        self.key = dict(schema='video-review/1', catalog=self.book['catalog'][:], clips=[
            dict(id='a', sha256='a'*64, frames=[dict(time=i, d=[1] if i == 0 else [2] if i == 3 else [])
                                              for i in range(4)], steps=[
                dict(kind='open', target='会员中心', aliases=['会员'], touch=.5, partial=False),
                dict(kind='scroll', direction='up', touch=1.5, partial=False),
                dict(kind='wait', touch=2.5, partial=False, weak=True)]),
            dict(id='b', sha256='b'*64, frames=[dict(time=i, d=[]) for i in range(2)], steps=[
                dict(kind='back', touch=.5, partial=False), dict(kind='back', touch=1.5, partial=True)])])

    def test_control_and_direction_are_stricter_than_type(self):
        out = fa.compare(self.book, self.key)
        scores = out['metrics']
        self.assertEqual(sum(scores['actions'].values()), 4)
        self.assertEqual(sum(scores['strict'].values()), 3)
        self.assertEqual(scores['flows'], {'a': True})
        self.assertEqual(scores['exact_flows'], {'a': False})
        self.assertEqual(scores['all_flows'], {'a': False, 'b': False})
        self.assertEqual(len(scores['all_actions']), 5)
        self.assertEqual(sum(scores['all_actions'].values()), 3)
        self.assertEqual(scores['features'], {'ONE': True, 'TWO': True})
        self.assertEqual(scores['aligned'], {'ONE': True, 'TWO': False})
        self.assertEqual(out['extra'], ['THREE'])
        self.book['final'][1]['action'] = '更多'
        self.assertFalse(fa.compare(self.book, self.key)['metrics']['strict']['a-1'])

    def test_unknown_truth_abstention_and_wrong_side_have_different_denominators(self):
        self.book['final'][1]['kind'] = 'unknown'
        self.key['clips'][0]['steps'][1]['kind'] = 'unknown'
        values = fa.compare(self.book, self.key)['metrics']
        self.assertFalse(values['actions']['a-1'])
        self.assertIsNone(values['actions']['a-2'])
        self.assertIsNone(values['flows']['a'])
        self.assertFalse(values['all_actions']['a-2'])

    def test_no_shift_or_duplicate_video_ids(self):
        for label in ['time', 'directions', 'partial', 'cut', 'catalog', 'hold', 'clip', 'digest', 'role']:
            b, k = copy.deepcopy(self.book), copy.deepcopy(self.key)
            a, z = k['clips']
            if label == 'time':
                a['steps'][0]['touch'] = 1.2
            elif label == 'directions':
                a['steps'][1]['direction'] = 'side'
            elif label == 'partial':
                z['steps'][0]['partial'] = True
            elif label == 'cut':
                b['visits'][4]['before'] = '4'
            elif label == 'catalog':
                k['catalog'].reverse()
            elif label == 'hold':
                b['hold'] = ['1']
            elif label == 'clip':
                a['id'] = z['id']
            elif label == 'digest':
                a['sha256'] = z['sha256']
            else:
                z['frames'][0]['d'] = [True]
            with self.assertRaises(ValueError, msg=label):
                fa.compare(b, k)

    def test_normalization_uses_only_explicit_equivalents(self):
        step = dict(kind='open', target='会员中心', aliases=['VIP'])
        for word in ['点按 会员中心', '打开会员中心入口', '点击 ＶＩＰ 按钮']:
            self.assertTrue(fa.strict(dict(kind='open', action=word), step))
        for word in ['会员', '积分会员中心', '打开', '点击更多']:
            self.assertFalse(fa.strict(dict(kind='open', action=word), step))
        for word in ['向上滑动', '手指上滑', 'up']:
            self.assertTrue(fa.strict(dict(kind='scroll', action=word), dict(kind='scroll', direction='up')))
        self.assertFalse(fa.strict(dict(kind='scroll', action='上滑或下滑'),
                                   dict(kind='scroll', direction='down')))


    def test_sent_without_after_must_match_the_last_video_window(self):
        self.book['interrupted'] = [dict(before='6', sent=True)]
        fa.compare(self.book, self.key)
        for bad in ([], [dict(before='5', sent=True)], [dict(before='6', sent=False)]):
            self.book['interrupted'] = bad
            with self.assertRaisesRegex(ValueError, '中断'):
                fa.compare(self.book, self.key)

    def test_contacts_independent_from_meaning_and_success(self):
        event = dict(kind='open', phase='unchanged', touch=[1, 2])
        tap = dict(kind='unknown', xy=[1, 2])
        size = [20, 30]
        self.assertTrue(fa.match_contact(tap, event, size))
        self.assertFalse(fa.match_contact(tap, dict(event, touch=[2, 1]), size))
        self.assertIsNone(fa.match_contact(tap, dict(kind='open'), size))
        self.assertIsNone(fa.match_contact(dict(tap, weak=True), event, size))
        self.assertFalse(fa.match_contact(tap, dict(kind='wait'), size))
        slide = dict(kind='scroll', xy=[1, 25, 1, 2], direction='up')
        self.assertTrue(fa.match_contact(slide, dict(kind='swipe', direction='up'), size))
        self.assertFalse(fa.match_contact(slide, dict(kind='scroll', direction='down'), size))
        self.assertTrue(fa.match_contact(dict(kind='wait', xy=[]), dict(kind='inspect'), size))
        for malformed in (dict(tap, xy=[True, 2]), dict(tap, xy=[1, 30]),
                          dict(tap, kind='wait'), dict(slide, direction='down')):
            with self.assertRaises(ValueError):
                fa.match_contact(malformed, event, size)
        with self.assertRaises(ValueError):
            fa.match_contact(tap, dict(event, screen=[10, 10]), size)
