import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from serve_router_moe import require_flash_next_split, verify_flash_next_runtime


def selected():
    catalog = json.loads((ROOT / 'config/maintained-profiles.json').read_text())
    return next(p for p in catalog['profiles'] if p['id'] == 'flash-next-strata')


def config():
    return {'gpu': [1, 0], 'layer_split': '29', 'gpu_order': 'as_given',
            'args': ['--spec', '4', '--resident-experts', '--trim-stage-weights', '--ple-io', 'direct']}


class FlashNextSplitTest(unittest.TestCase):
    def test_registry_selects_reviewed_split(self):
        s = selected()['selected_settings']
        self.assertEqual((s['gpu'], s['layer_split'], s['gpu_order'], s['trim_stage_weights']),
                         ([1, 0], '29', 'as_given', True))

    def test_matching_preset_accepted(self):
        require_flash_next_split(config(), selected())

    def test_drift_refused(self):
        changes = [('gpu', [0, 1]), ('layer_split', 'auto'), ('layer_split', '23'), ('gpu_order', None)]
        for field, value in changes:
            c = config(); c[field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                require_flash_next_split(c, selected())
        c = config(); c['args'] = [a for a in c['args'] if a != '--trim-stage-weights']
        with self.assertRaises(ValueError):
            require_flash_next_split(c, selected())
        c = config(); c['args'] += ['--layer-split', '20']
        with self.assertRaises(ValueError):
            require_flash_next_split(c, selected())

    def test_table_read_mode_drift_refused(self):
        self.assertEqual(selected()['selected_settings']['ple_io'], 'direct')
        for args in (['--trim-stage-weights'], ['--trim-stage-weights', '--ple-io', 'ram'],
                     ['--trim-stage-weights', '--ple-io', 'direct', '--ple-io', 'direct'],
                     ['--trim-stage-weights', '--ple-io']):
            c = config(); c['args'] = args
            with self.subTest(args=args), self.assertRaises(ValueError):
                require_flash_next_split(c, selected())

    def test_overrides_outside_plain_args_refused(self):
        for extra in ('--ple-io=ram', '--ple-io ram', '--layer-split=20'):
            c = config(); c['args'] += [extra]
            with self.subTest(args=extra), self.assertRaises(ValueError):
                require_flash_next_split(c, selected())
        for user in (['--ple-io', 'ram'], ['--layer-split', '20'], ['--trim-stage-weights']):
            c = config(); c['user_args'] = user
            with self.subTest(user_args=user), self.assertRaises(ValueError):
                require_flash_next_split(c, selected())
        c = config(); c['user_args'] = ['--spec', '4']
        require_flash_next_split(c, selected())

    def test_runtime_manifest_binary_and_profile_hashes_enforced(self):
        import hashlib, tempfile
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            eng_dir = root / 'runtimes/strata-qwen/0.1.65'
            eng_dir.mkdir(parents=True)
            exe = eng_dir / 'strata'; exe.write_bytes(b'strata-bin')
            ep = root / 'runtimes/strata-qwen/expert-profile.bin'; ep.write_bytes(b'ep-bin')
            (root / 'config').mkdir()
            (root / 'config/flash-next-strata-runtime.json').write_text(json.dumps({
                'engine_directory': 'runtimes/strata-qwen/0.1.65',
                'engine_binary_sha256': hashlib.sha256(b'strata-bin').hexdigest(),
                'expert_profile': 'runtimes/strata-qwen/expert-profile.bin',
                'expert_profile_sha256': hashlib.sha256(b'ep-bin').hexdigest(),
            }))
            cfg = {'exe': str(exe), 'args': ['--expert-profile', str(ep)]}
            verify_flash_next_runtime(cfg, root)
            exe.write_bytes(b'tampered')
            with self.assertRaises(ValueError):
                verify_flash_next_runtime(cfg, root)
            exe.write_bytes(b'strata-bin')
            ep.write_bytes(b'tampered-ep')
            with self.assertRaises(ValueError):
                verify_flash_next_runtime(cfg, root)


if __name__ == '__main__':
    unittest.main()
