# SPDX-License-Identifier: GPL-2.0-only
"""Run on Linux with Python 3, e2fsprogs, gzip and device-tree-compiler."""
import gzip
import re
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'scripts'


class Deployment(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.d = Path(temp.name)

    def command(self, *args, ok=True):
        result = subprocess.run(args, cwd=self.d, capture_output=True)
        self.assertEqual(result.returncode == 0, ok, result.stderr)

    def test_pair(self):
        overlay = self.d / 'overlay'
        self.command('dtc', '-@', '-I', 'dts', '-O', 'dtb', '-o', overlay,
                     ROOT / 'dts/board.dtso')
        good = overlay.read_bytes()
        wrong = good.replace(struct.pack('>I', 0x10008), struct.pack('>I', 0x10009))
        self.assertNotEqual(good, wrong)
        stock = self.d / 'stock'
        template = self.d / 'template'
        select = ('python3', SCRIPTS / 'dtbo-template.py', stock, template)

        def table(indices):
            parts = [good if i in indices else wrong for i in range(13)]
            offset = 32 + 13 * 32
            entries = bytearray()
            for i, part in enumerate(parts):
                entries.extend(struct.pack('>8I', len(part), offset, i, 1, 2, 3, 4, 5))
                offset += len(part)
            return struct.pack('>8I', 0xd7b7ab1e, offset, 32, 32, 13, 32, 4096, 0) + entries + b''.join(parts)

        for bad in (table([]), table([1, 7]), table([2])[:-1], b''):
            stock.write_bytes(bad)
            self.command(*select, ok=False)
            self.assertFalse(template.exists())
        stock.write_bytes(table([9]))
        self.command(*select)
        self.command(*select, ok=False)
        data = template.read_bytes()
        self.assertEqual(struct.unpack_from('>8I', data, 32), (len(good), 4096, 9, 1, 2, 3, 4, 5))
        self.assertEqual(data[4096:4096+len(good)], good)
        (self.d / 'base.dts').write_text('''/dts-v1/;
        / { model = "Lenovo Legion Y700 - TB-9707F";
            compatible = "lenovo,tb9707f", "qcom,sm8250";
            memory { reg = <0 0 0 0>; }; soc: soc {}; };''')
        boot = bytearray(4096)
        boot[:8] = b'ANDROID!'
        struct.pack_into('<5I', boot, 24, 0, 0, 0, 4096, 2)
        struct.pack_into('<IQIIQ', boot, 1632, 0, 0, 1660, 0, 0x1f00000)
        (self.d / 'boot').write_bytes(boot)
        (self.d / 'Image').write_bytes(bytes(56) + b'ARM\x64')
        (self.d / 'rd').write_bytes(gzip.compress(b'test'))
        pack = ('sh', SCRIPTS / 'pack-boot.sh', 'boot', 'template', 'Image',
                'rd', 'base', 'overlay', 'out')
        dtc = ('dtc', '-O', 'dtb', '-o', 'base', 'base.dts')
        self.command(*dtc)
        self.command(*pack, ok=False)
        self.command(*dtc, '-@')
        overlay.write_bytes(wrong)
        self.command(*pack, ok=False)
        overlay.write_bytes(good)
        template.write_bytes(data.replace(good, wrong))
        self.command(*pack, ok=False)
        template.write_bytes(data)
        out = self.d / 'out'
        out.mkdir()
        self.command(*pack, ok=False)
        out.rmdir()
        self.command(*pack)
        self.assertEqual(sorted(p.name for p in out.iterdir()), ['boot.img', 'dtbo.img'])
        self.assertEqual((out / 'dtbo.img').read_bytes(), data)
        default = (out / 'boot.img').read_bytes()
        base_args = b'androidboot.hardware=qcom androidboot.usbcontroller=a600000.dwc3'
        self.assertEqual(default[64:576].rstrip(b'\0'), base_args)
        self.command(*pack[:-1], 'armada', '--armada')
        pair = self.d / 'armada'
        armada = (pair / 'boot.img').read_bytes()
        self.assertEqual(armada[64:576].rstrip(b'\0'),
                         base_args + b' fbcon=rotate:1 msm.eviction_can_block=N')
        self.assertEqual(default[:64] + default[576:], armada[:64] + armada[576:])
        self.assertEqual((pair / 'dtbo.img').read_bytes(), data)
        self.command(*pack, ok=False)

    def test_docs(self):
        for suffix in ('.md', '.en.md'):
            readme = (ROOT / ('README' + suffix)).read_text()
            for token in ('persist', '12 GB', 'TB-9707F_Firmware', 'docs/deployment.md',
                          'docs/bringup.md', 'config/y700.config', 'dts/README.md'):
                self.assertIn(token, readme)
            for link in re.findall(r'\]\(([^)]+)\)', readme):
                if not link.startswith('https://'):
                    self.assertTrue((ROOT / link).exists(), link)
        dts = (ROOT / 'dts/sm8250-lenovo-tb9707f.dtsi').read_text()
        doc = (ROOT / 'docs/deployment.md').read_text()
        for name in ['qcom/sm8250/slpi.mbn'] + [
                f'spk{i}_fast_switch_{scene}.txt' for i in (1, 2)
                for scene in ('music', 'voicecall', 'ringtone')]:
            self.assertIn(name, dts)
            self.assertIn(name, doc)


if __name__ == '__main__':
    unittest.main()
