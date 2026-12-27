"""Coverage crosswalk uses real files for a synthetic demo, never a device."""
import copy
import csv
import json
import tempfile
import unittest
from pathlib import Path
from urllib.parse import unquote

from scripts import coverage_map as cm, demo, discovery as d, knowledge, session


def fixture():
    return dict(
        controls={'A':dict(state='S1', evidence=['E1'])},
        media={'E1':dict(state='S1', sha256='x'), 'E2':dict(state='S1', sha256='y', previous='E1', event='O1')},
        edges={'T1':dict(id='T1', src='S1', dst='S1', before='E1', after='E2',
                         event='O1', entry='A', kind='open')},
        event_policy='required',
        events=[dict(id='O1', phase='observed', before='E1', before_sha='x',
                     after='E2', after_sha='y', entry='A', kind='open')])


class Reading(unittest.TestCase):
    def test_scroll_samples_do_not_imply_an_end(self):
        for topic in ('水平滚动', '垂直滚动'):
            for code, label in [('sample','局部抽样'),('repeat','连续重复'),('end','已见末端'), ('','待核')]:
                self.assertEqual(cm.grade(topic,'verified',code),label)
            self.assertEqual(cm.grade(topic, '缺滑动回执', 'end'), '待核')
            self.assertEqual(cm.grade(topic, 'blocked', 'sample'), '受阻')
        self.assertEqual(cm.grade('搜索入口','na',''), '不适用')
        self.assertEqual(cm.grade('搜索入口','verified',''), '有实证')

    def test_same_state_page_feedback_is_kept(self):
        proof = cm.proof_index(fixture())['A'][0]
        self.assertEqual(proof['event'], 'O1')
        self.assertTrue(proof['within'])
        self.assertEqual(proof['via'], '现场回执')

    def test_mismatched_receipts_are_not_steps(self):
        for k, v in [('entry','other'),('phase','unchanged'),('phase','interrupted'),
                     ('phase','uncertain'),('before','other'),('after','other'),
                     ('before_sha','other'),('after_sha','other'),('kind','inspect')]:
            book = fixture()
            book['events'][0][k] = v
            self.assertFalse(cm.proof_index(book))
        for patch in (dict(previous='E0'),dict(event='O2'),dict(state='S2')):
            book = fixture()
            book['media']['E2'].update(patch)
            self.assertFalse(cm.proof_index(book))

    def test_later_side_effects_breaks_and_changing_the_source(self):
        for kind,key,v in [('controls','A',dict(safety_stop=dict(seen='E2'))),
                           ('edges','T1',dict(cut=True)),('edges','T1',dict(safety_stop=True)),
                           ('edges','T1',dict(src='S3')),('controls','A',dict(evidence=['E2']))]:
            book = fixture()
            book[kind][key].update(v)
            self.assertFalse(cm.proof_index(book))

    def test_no_event_inference_from_filenames(self):
        book = fixture()
        book.update(events=[],event_policy='declared')
        self.assertFalse(cm.proof_index(book))
        book['edges']['T1'].update(log_ref='line-1',event=None)
        self.assertEqual(cm.proof_index(book)['A'][0]['via'], '历史日志')

    def test_notes_are_data(self):
        data = {'text':'</script><img src=x onerror=fail()><script>bad()'}
        result = cm.html(data)
        self.assertNotIn('<img src=', result)
        original = result.split('id="source">',1)[1].split('</script>',1)[0]
        self.assertEqual(json.loads(original), data)
        self.assertIn("default-src 'none'", result)


class Output(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.holder=tempfile.TemporaryDirectory()
        cls.base=Path(cls.holder.name)
        cls.books=list(map(Path, demo.demo(cls.base/'测试 # 脚本 & 文件夹')["books"]))

    @classmethod
    def tearDownClass(cls):
        cls.holder.cleanup()

    def test_synthetic_roundtrip(self):
        out=self.base/'目录 %'
        snapshot=[knowledge.verify(p) for p in self.books]
        result=cm.export(self.books, out)
        self.assertEqual([knowledge.verify(p) for p in self.books],snapshot)
        self.assertEqual(result['sources'],d.read(out/'manifest.json')['sources'])
        for filename, sha in d.read(out/'manifest.json')['files'].items():
            self.assertEqual(sha,session.file_sha(out/filename))
        html=(out/'index.html').read_text(encoding='utf-8')
        data=json.loads(html.split('id="source">',1)[1].split('</script>',1)[0])
        for p,record in zip(self.books,data['books']):
            self.assertEqual((out/unquote(record['href'])).resolve(),(p/'index.html').resolve())
            self.assertTrue(record['synthetic'])
        for name,key in [('pages','pages'),('controls','controls')]:
            with (out/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:
                n=len(list(csv.DictReader(f)))
            self.assertEqual(n,sum(len(knowledge.load_book(b)[key]) for b in self.books))
        with self.assertRaises(ValueError):
            cm.export(self.books,out)

    def test_do_not_hide_duplicate_inputs_or_write_inside_a_book(self):
        p=self.books[0]
        out=self.base/'should not exist'
        with self.assertRaisesRegex(ValueError,'重复'):
            cm.export([p,p],out)
        self.assertFalse(out.exists())
        with self.assertRaisesRegex(ValueError,'冻结包'):
            cm.export([p],p/'sub')

    def test_wrong_control_state_cannot_borrow_sibling_evidence(self):
        b=copy.deepcopy(knowledge.load_book(self.books[0]))
        entry=next(iter(b['controls'].values()))
        sibling=next(k for k,v in b['media'].items() if v['state']!=entry['state'])
        entry['evidence']=[sibling]
        with self.assertRaisesRegex(ValueError,'引用与页面状态'):
            cm.collect(b,'index.html')
