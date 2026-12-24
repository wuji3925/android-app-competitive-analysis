"""Exercise three real legacy column layouts on isolated synthetic batches."""
from pathlib import Path
import tempfile
import unittest

from scripts import ledgers, session as s


class Ledgers(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.app = self.base/'竞品知识库/样本'
        self.batch = self.app/'evidence/one'
        self.batch.mkdir(parents=True)
        self.csv = self.batch/'manifest.csv'
        self.package = self.app/'versions/1/packages/trial/r01'
        (self.package/'screens').mkdir(parents=True)
        (self.package/'README.md').write_text('固定包')
        (self.batch/'README.md').write_text('[本次样本](../../versions/1/packages/trial/r01/README.md)')
        self.raw = self.package/'screens/E1.png'
        self.raw.write_bytes(b'fixture')
        self.sha = s.file_sha(self.raw)
        self.csv.write_text('id,state,kind,file,sha256,source,time\n'
                            f'E1,S1,screen,screens/E1.png,{self.sha},example,2026-01-01\n')

    def test_mixed_ledgers_and_repeated_local_ids(self):
        for name, header, row in [
                ('two', 'evidence_id,topic,relative_path,sha256', f'E1,试驾,screenshots/E1.png,{self.sha}'),
                ('two/r02', 'id,feature,step,parent,previous,source,file,sha256',
                 f'E1,F1,0001,-,-,example,screenshots/E1.png,{self.sha}')]:
            p = self.app/'evidence'/name
            (p/'screenshots').mkdir(parents=True)
            (p/'screenshots/E1.png').write_bytes(self.raw.read_bytes())
            (p/'manifest.csv').write_text(header+'\n'+row+'\n', encoding='utf-8-sig')
        result = ledgers.audit(self.base)
        self.assertEqual(result['references'], 3)
        self.assertEqual(result['unique_files'], 1)
        self.assertEqual(result['formats'], {'import': 1, 'capture': 1, 'gallery': 1})

    def test_missing_modified_or_unlisted(self):
        extra = self.raw.with_name('unexpected.png')
        extra.write_bytes(b'unlisted')
        with self.assertRaisesRegex(ValueError, '未登记'):
            ledgers.audit(self.base)
        extra.unlink()
        self.raw.write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, '摘要'):
            ledgers.audit(self.base)

    def test_reject_unknown_columns_and_duplicate(self):
        self.csv.write_text(self.csv.read_text()+self.csv.read_text().splitlines(True)[1])
        with self.assertRaisesRegex(ValueError, '重复'):
            ledgers.audit(self.base)
        self.csv.write_text('id,file\nE1,x\n')
        with self.assertRaisesRegex(ValueError, '未识别'):
            ledgers.audit(self.base)

    def test_reject_other_app(self):
        outside = self.app.parent/'另一个App/versions/1/r01'
        (outside/'screens').mkdir(parents=True)
        (outside/'README.md').write_text('wrong')
        (outside/'screens/E1.png').write_bytes(self.raw.read_bytes())
        (self.batch/'README.md').write_text('[其他](../../../另一个App/versions/1/r01/README.md)')
        with self.assertRaisesRegex(ValueError, '越界'):
            ledgers.audit(self.base)

    def test_outside_original_directory_and_missing_source(self):
        original = self.csv.read_text()
        self.csv.write_text(original.replace('screens/E1.png', 'README.md'))
        with self.assertRaisesRegex(ValueError, '原件目录'):
            ledgers.audit(self.base)
        self.csv.write_text(original.replace(',example,', ',,'))
        with self.assertRaisesRegex(ValueError, '必填值'):
            ledgers.audit(self.base)

    def test_ambiguous_header(self):
        self.csv.write_text(self.csv.read_text().replace('id,state', 'id,id'))
        with self.assertRaisesRegex(ValueError, '列名重复'):
            ledgers.audit(self.base)
