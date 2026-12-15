import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from deepseek_1214 import ROUTES, MANIFEST, BASE
from profile_catalog import get_profile
from storage_policy import verify_storage
from inference_swap_guard import WorkerWatch
from dsh import configure


class Release(unittest.TestCase):
    def test_production_pair(self):
        manifest = json.loads((ROOT / MANIFEST).read_text())
        profiles = [get_profile(name) for name in ROUTES]
        self.assertEqual(profiles[0]['storage'], profiles[1]['storage'])
        self.assertEqual(len(manifest['weights']), 7)
        self.assertEqual(sum(f['bytes'] for f in manifest['weights'].values()), 231473769984)
        saved = {configure.ROUTER_ID: {'models': [{'id': 'deepseek-maya'}]}}
        updated = configure.router_providers(saved, profiles)
        self.assertEqual({m['id'] for m in updated[configure.ROUTER_ID]['models']}, set(ROUTES))
        for p in profiles:
            self.assertEqual(p['allocated_context'], 32768)
            self.assertEqual(p['storage']['checkpoint_directory'], BASE + '/IQ1_M')
            self.assertEqual(p['storage']['file_transports'], dict.fromkeys(manifest['weights'], 'nvme'))
            self.assertEqual(WorkerWatch('/unused', p['id'], 'test').guard.pressure_limit, 15)

    def test_split_nvme_rejected(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            p = get_profile(next(iter(ROUTES)))
            folder = Path(tmp) / p['storage']['checkpoint_directory']
            folder.mkdir(parents=True)
            for name in p['storage']['file_transports']:
                (folder / name).touch()
            def output(cmd, **kwargs):
                if cmd[0] == 'lsblk':
                    return 'disk nvme'
                return '/dev/second' if '00003-of' in cmd[-1] else '/dev/first'
            with patch('storage_policy.subprocess.check_output', side_effect=output):
                with self.assertRaisesRegex(RuntimeError, 'one NVMe'):
                    verify_storage(p, Path(tmp))
