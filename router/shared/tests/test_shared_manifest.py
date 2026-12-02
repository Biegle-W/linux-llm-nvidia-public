"""router/shared/ must be byte-identical on the AMD and NVIDIA servers.

MANIFEST.json records the sha256 of every shared file. After changing a shared file, copy the whole
folder to the other repository and run: python3 router/shared/tests/test_shared_manifest.py --update
"""
import hashlib
import json
from pathlib import Path
import sys
import unittest

SHARED = Path(__file__).resolve().parents[1]
MANIFEST = SHARED / 'MANIFEST.json'


def current():
    files = sorted(p for p in SHARED.rglob('*') if p.is_file() and '__pycache__' not in p.parts
                   and p != MANIFEST)
    return {str(p.relative_to(SHARED)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}


class ManifestTest(unittest.TestCase):
    def test_shared_files_match_the_manifest(self):
        recorded = json.loads(MANIFEST.read_text())['sha256']
        self.assertEqual(current(), recorded,
                         'router/shared/ differs from MANIFEST.json: keep it identical on both servers')


if __name__ == '__main__':
    if sys.argv[1:] == ['--update']:
        MANIFEST.write_text(json.dumps({'note': 'sha256 of every file in router/shared/; identical on both servers',
                                        'sha256': current()}, indent=2) + '\n')
        print('Updated', MANIFEST)
    else:
        unittest.main()
