# SPDX-License-Identifier: GPL-3.0-only
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from z8cardwav.cli import build, identity, llvm_folder
from tools.package_source import validate, package

ROOT = Path(__file__).resolve().parents[1]


class GuardTests(unittest.TestCase):
    def test_output_version_is_caller_controlled(self):
        for version in ('00.00', '01.00', '03.11', '04.18', '04.21', '04.22', '04.23', '99.99'):
            with self.subTest(version=version):
                self.assertEqual(identity(version, 'w0'), (version + '.w0').encode('ascii'))
        for version in ('../04.23', '４.２３', '4.23', '04.230', '04.23\0'):
            with self.subTest(version=version), self.assertRaises(ValueError):
                identity(version, 'w0')

    def test_unknown_firmware_does_not_create_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            stock = tmp / 'unknown.bin'
            stock.write_bytes(b'not Nikon firmware')
            with patch('z8cardwav.cli.llvm_folder', return_value='unused'):
                with self.assertRaisesRegex(ValueError, 'official Nikon'):
                    build(stock, tmp / 'output')
            self.assertFalse((tmp / 'output').exists())
            self.assertEqual(stock.read_bytes(), b'not Nikon firmware')

    def test_optimized_python_cannot_build(self):
        result = subprocess.run([sys.executable, '-O', '-m', 'z8cardwav', 'build', 'missing.bin',
                                 'build/never-created'], cwd=ROOT, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Do not use Python -O', result.stderr)

    def test_incomplete_toolchain_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, 'Missing LLVM tool'):
                llvm_folder(tmp)

    def test_firmware_sources_keep_pinned_identity(self):
        provenance = json.loads((ROOT / 'z8cardwav/source-provenance.json').read_text())
        for name, entry in provenance['files'].items():
            with self.subTest(name=name):
                data = (ROOT / 'z8cardwav/firmware' / name).read_bytes()
                self.assertEqual(hashlib.sha256(data).hexdigest(), entry['adapted_sha256'])


class ReleaseTests(unittest.TestCase):
    def fixture(self, root, name, data):
        p = root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        (root / 'source-manifest.json').write_text(json.dumps({
            'files': {name: hashlib.sha256(data).hexdigest()}}), encoding='utf-8')

    def test_manifest_rejects_private_binary_and_traversal_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            for name in ('firmware.bin', 'build/firmware.py', '../outside.py', 'C:/secret.py', 'a\\secret.py'):
                with self.subTest(name=name):
                    (tmp / 'source-manifest.json').write_text(json.dumps({'files': {name: '0'*64}}))
                    with self.assertRaises(ValueError):
                        validate(tmp)

    def test_manifest_rejects_binary_disguised_as_source_and_tampering(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            self.fixture(tmp, 'a.py', b'\0private')
            with self.assertRaisesRegex(ValueError, 'Binary'):
                validate(tmp)
            self.fixture(tmp, 'a.py', b'print(1)\n')
            (tmp / 'a.py').write_bytes(b'print(2)\n')
            with self.assertRaisesRegex(ValueError, 'SHA256'):
                validate(tmp)

    def test_archive_excludes_unlisted_firmware_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            self.fixture(tmp, 'safe.py', b'print(1)\n')
            (tmp / 'firmware.bin').write_bytes(b'private firmware')
            output = tmp / 'source.zip'
            self.assertEqual(package(output, tmp), 2)
            with zipfile.ZipFile(output) as archive:
                self.assertEqual(set(archive.namelist()),
                                 {'z8-card-wav/safe.py', 'z8-card-wav/source-manifest.json'})
            before = output.read_bytes()
            with self.assertRaises(FileExistsError):
                package(output, tmp)
            self.assertEqual(output.read_bytes(), before)

    def test_current_release_manifest(self):
        self.assertGreater(len(validate(ROOT)), 20)


if __name__ == '__main__':
    unittest.main()
