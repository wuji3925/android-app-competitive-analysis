import base64
import io
import tempfile
import unittest
from pathlib import Path
from scripts import screens

PNG = base64.b64decode(
    'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk'
    '+A8AAQUBAScY42YAAAAASUVORK5CYII=')


class Screens(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.src = self.root / 'input.png'
        self.src.write_bytes(PNG)

    def add(self, uid='E1', **kwargs):
        info = dict(id=uid, section='03-爱车', task='查车况', feature='CAR-01', branch='01-主线',
                    page='爱车首页', state='离线', parent='-', previous='-', action='进入', notification='none')
        info.update(kwargs)
        return screens.add(self.root, self.src, **info)

    def test_original(self):
        r = self.add()
        self.assertEqual(r['file'], 'screenshots/03-爱车/CAR-01_查车况/01-主线/0001_爱车首页_离线_E1.png')
        self.assertEqual((self.root/r['file']).read_bytes(), PNG)

    def test_checkout_line_endings_only_for_generated_maps(self):
        r = self.add()
        self.add('E2', parent='E1', previous='E1')
        p = self.root/'screen-map.csv'
        original = p.read_bytes()
        crlf = original.replace(b'\n', b'\r\n')
        p.write_bytes(crlf)
        self.assertEqual(len(screens.load(self.root)), 2)
        self.assertEqual(p.read_bytes(), crlf)
        for bad in (crlf.replace(b'\r\n', b'\n', 1), crlf.replace(b'section', b'"section"', 1)):
            p.write_bytes(bad)
            with self.assertRaisesRegex(ValueError, '索引不一致'):
                screens.load(self.root)
        p.write_bytes(crlf)
        (self.root/r['file']).write_bytes(PNG+b'\r\n')
        with self.assertRaisesRegex(ValueError, '摘要不符'):
            screens.load(self.root)

    def test_branch_return(self):
        self.add()
        self.add('E2', parent='E1', previous='E1', page='状态')
        self.add('E3', parent='E2', previous='E2', branch='02-胎压')
        self.add('E4', parent='E1', previous='E3', page='状态', action='返回')
        self.add('E5', parent='E2', previous='E2', branch='03-电量')
        rows = screens.load(self.root)
        self.assertEqual(rows[1]['next'], 'E3 E5')
        self.assertEqual(rows[3]['step'], '0003')
        self.assertEqual(rows[3]['parent'], 'E1')
        self.assertIn('href="#E3"', (self.root/'screen-map.html').read_text())

    def test_bad_references(self):
        self.add()
        for uid, kw in [('E1',{}),('E2',dict(previous='E3')),('E2',dict(parent='E2')),
                        ('E2',dict(page='../x')),('E2',dict(notification='auto'))]:
            with self.assertRaises(ValueError):
                self.add(uid, **kw)
        self.assertEqual(len(screens.load(self.root)),1)

    def test_integrity(self):
        r = self.add()
        (self.root/r['file']).write_bytes(b'invalid')
        with self.assertRaises(ValueError):
            screens.load(self.root)

    def test_mask_limits(self):
        for value in ('0,0,1,1','0,0,2,1','auto',''):
            with self.assertRaises(ValueError):
                screens.prepare(PNG, value)

    def test_notification_pixels(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest('notification fallback requires Pillow')
        buf = io.BytesIO()
        Image.new('RGBA',(10,20),'white').save(buf,format='PNG')
        im = Image.open(io.BytesIO(screens.prepare(buf.getvalue(),'1,2,9,6')))
        for y in range(20):
            for x in range(10):
                self.assertEqual(im.getpixel((x,y)), (48,52,56,255) if 1<=x<9 and 2<=y<6 else (255,)*4)
