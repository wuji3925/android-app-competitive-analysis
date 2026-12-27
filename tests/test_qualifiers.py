"""Observed values must remain anchored to the right branch, clock and field."""
from pathlib import Path
import tempfile
import unittest

from scripts import scope_audit as a, session as s


class Qualifiers(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.p = Path(tmp.name)/'samples.json'
        rows = ['A', 'B', 'C']
        self.note = dict(id='a', feature='PRICE', object='站点样本', field='展示单价',
                         context='同站驻留', limit='显示口径', next='重新打开',
                         kind='跨时段', boundary_time='2026-05-01T18:00:00+08:00',
                         points=[['B','1.20'],['C','1.20']], policy_ref='A', policy='18 时切换')
        self.b = dict(digest='sample', features={'PRICE':dict(cases=[
                          dict(evidence=rows,route_evidence=[])])},
                      media={k: {'time':v} for k,v in zip(rows+['D'], [
                          '2026-05-01T17:50:00+08:00', '2026-05-01T17:59:35+08:00',
                          '2026-05-01T10:00:00+00:00', '2026-05-01T19:00:00+08:00'])},
                      edges={'E':dict(id='E',before='B',after='C',cost=0,kind='wait',cut=False)})
    def review(self, **kwargs):
        s.put(self.p,dict(digest='sample',items=[dict(self.note,**kwargs)]))
        return a.anchors(self.b,self.p)[0]

    def test_unchanged_still_counts_as_timed_observation(self):
        self.assertEqual(self.review()['trace'],['E'])
        self.assertEqual(len(self.review(points=[['B','1.20'],['C','1.38']])['qualifiers']),4)

    def test_wrong_boundary_or_rule(self):
        for args in (dict(boundary_time='2026-05-01T18:00:00'),
                     dict(boundary_time='2026-05-01T18:01:00+08:00'),
                     dict(boundary_time='2026-05-01T17:59:35+08:00'),
                     dict(policy_ref='B'),dict(policy_ref='D'),dict(policy='')):
            with self.assertRaises(ValueError):
                self.review(**args)

    def test_times_cannot_hide_a_return_or_a_reload(self):
        for change in (dict(kind='back',cost=1),dict(kind='redirect'),dict(cut=True)):
            self.b['edges']['E'].update(dict(kind='wait',cost=0,cut=False))
            self.b['edges']['E'].update(change)
            with self.assertRaises(ValueError):
                self.review()

    def test_required_qualifiers(self):
        for mode, terms in a.TERM_SETS.items():
            values=dict.fromkeys(terms,'B')
            self.assertEqual(len(self.review(kind=mode,terms=values)['qualifiers']),len(terms))
            for term in terms:
                with self.assertRaisesRegex(ValueError,'逐项'):
                    self.review(kind=mode,terms={k:v for k,v in values.items() if k!=term})
                with self.assertRaisesRegex(ValueError,'逐项'):
                    self.review(kind=mode,terms={**values,term:'D'})


    def test_regions_are_not_a_sequence(self):
        ok = dict(kind='同屏',regions=['地图标注','站卡汇总'],points=[['B','1/5'],['B','2/5']],
                  resolution='口径待核')
        item = self.review(**ok)
        self.assertEqual(item['trace'],[])
        self.assertEqual(item['qualifiers'],['B 地图标注 1/5','B 站卡汇总 2/5'])
        for bad in (dict(regions=['地图标注']),dict(regions=['站卡','站 卡']),dict(resolution=''),
                    dict(points=[['A','1/5'],['B','2/5']]),dict(kind='改变')):
            with self.assertRaises(ValueError):
                self.review(**{**ok,**bad})

    def test_disjoint_exit_paths(self):
        points = [['A','详情'],['B','首页'],['C','详情'],['D','列表']]
        args = dict(kind='退出对照', points=points)
        self.b['features']['PRICE']['cases'][0]['evidence'].append('D')
        self.b['states']=dict(first=dict(page='detail'),again=dict(page='detail'))
        self.b['edges'] = dict(x=dict(id='x',before='A',after='B',cost=1,kind='back',cut=False,
                                      src='first',action='返回'),
                               y=dict(id='y',before='C',after='D',cost=1,kind='open',cut=False,
                                      src='again',action='点击关闭'))
        self.assertEqual(self.review(**args)['trace'],['x','y'])
        for bad in (dict(action='点击更多'),dict(cut=True),dict(before='A'),dict(cost=0)):
            original = self.b['edges']['y'].copy()
            self.b['edges']['y'].update(bad)
            with self.assertRaises(ValueError):
                self.review(**args)
            self.b['edges']['y']=original
        self.b['states']['again']['page']='other'
        with self.assertRaises(ValueError):
            self.review(**args)

    def test_controls_preserve_prior_risk_and_block_suggestions(self):
        self.b.update(controls=dict(go=dict(name='普通标题',risk='L0',state='s',status='已观察',
                                            evidence=['B'])), events=[dict(id='O',entry='go',before='B')])
        self.b['media']['B']['facts']='大家都在搜'
        row = next(a.control_audit(self.b))
        self.assertEqual((row[4],row[8],row[-1]),('L0','禁止自动点按',['O']))
        self.assertEqual(self.b['controls']['go']['risk'],'L0')


    def test_charge_or_assistance_chart_does_not_prove_driving_weekly_report(self):
        from scripts import fieldwork as f, discovery as d
        case=dict(id='x',standard='STATS',state='s2',status=d.FULL,proof='content',evidence=['A','B'])
        src={'A':dict(state='s1',feature='STATS'),'B':dict(state='s2',feature='STATS')}
        fields=dict(scope='驾驶',period='本周',measure='行驶总里程',period_ref='A',measure_ref='B')
        f.validate_statistic(dict(case,statistic=fields),src)
        for variant in ({},dict(fields,period_ref='C'),dict(fields,measure_ref='A'),
                        dict(fields,scope='充电'),dict(fields,measure='辅助驾驶里程')):
            with self.assertRaises(ValueError):
                f.validate_statistic(dict(case,statistic=variant),src)
        src['B']['feature']='CHARGE_BILL'
        with self.assertRaises(ValueError):
            f.validate_statistic(dict(case,statistic=fields),src)
        f.validate_statistic(dict(case,status=d.PART),src)
