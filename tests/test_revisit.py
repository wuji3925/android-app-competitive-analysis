"""Independent evidence scope is maintained in the offline review queue."""
import csv
import tempfile
import unittest
from pathlib import Path

from scripts import demo, discovery as d, knowledge, revisit, session


class Revisit(unittest.TestCase):
    def test_exact_label_is_not_evidence(self):
        b = dict(controls={}, events=[], media={}, states={})
        def append(key, page, risk, status, **kw):
            b['states'][key] = dict(page=page)
            b['media'][key] = dict(state=key)
            b['controls'][key] = dict(name='查看详情', state=key, status=status, risk=risk,
                                      evidence=[key], **kw)
        append('a','P','L0',d.FULL)
        append('b','P','L0',d.TODO)
        append('c','Q','L0',d.TODO)
        append('d','P','L0',d.HUMAN)
        append('e','P','L0',d.NA)
        append('f','P','L3',d.TODO)
        append('g','P','L0',d.FULL,unmapped=True)
        groups = revisit.group_controls(b)
        self.assertEqual(len(groups),4)
        self.assertEqual(groups[0]['phase'],'同名异态待核')
        self.assertEqual([groups[0][n] for n in ('observed','pending')],[1,2])
        self.assertEqual([x['id'] for x in groups[0]['entries']],['a','b','g'])
        self.assertEqual([g['phase'] for g in groups[1:]],['先核原件','停在入口','停在入口'])
        self.assertEqual(b['controls']['b']['status'],d.TODO)
        self.assertEqual(sum(len(g['entries']) for g in groups),6)

    def test_anchors_do_not_infer_steps_for_breaks_or_stops(self):
        b = dict(features={},states=dict(S=dict(page='p')),edges={},media={})
        for eid,prev in [('E1','-'),('E2','E1'),('E3','E2'),('E4','-')]:
            b['media'][eid]=dict(state='S',previous=prev,parent='E1' if eid!='E1' else '-')
        b['edges']={'a':dict(before='E1',after='E2',id='a',cut=True),
                    'b':dict(before='E2',after='E3',id='b',safety_stop=True)}
        a=list(revisit.anchors(b))
        self.assertEqual(a[0][5],['E2'])
        self.assertEqual(a[3][3:5],('E1','-'))
        self.assertTrue(all(not x[6] for x in a))

    def test_end_to_end_offline(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            demo_data = demo.demo(root/'fixture')
            p=Path(demo_data['books'][0])
            dest=root/'queue'
            old=knowledge.verify(p)
            q=revisit.export(p,dest)
            data=d.read(dest/'revisit.json')
            self.assertEqual(data['digest'],old['digest'])
            self.assertTrue(data['synthetic'])
            self.assertEqual(old,knowledge.verify(p))
            self.assertTrue(q['controls']>0)
            for name,sha in data['files'].items():
                self.assertEqual(session.file_sha(dest/name),sha)
            with (dest/'frame-map.csv').open(encoding='utf-8-sig',newline='') as stream:
                self.assertEqual(len(list(csv.DictReader(stream))),old['verified_images'])
            for folder in (dest,p/'inner'):
                with self.assertRaises(ValueError):
                    revisit.export(p,folder)
