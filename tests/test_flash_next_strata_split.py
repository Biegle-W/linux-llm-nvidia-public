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
    def test_runtime_replace_preserves_private_permissions(self):
        from tempfile import TemporaryDirectory
        from serve_router_moe import write_runtime
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / 'runtime.json'
            path.write_text('{}')
            path.chmod(0o644)
            write_runtime(path, {'sample': True})
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            self.assertEqual(json.loads(path.read_text()), {'sample': True})
            self.assertEqual(list(path.parent.iterdir()), [path])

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
            verify_flash_next_runtime(dict(cfg, args=[], user_args=['--expert-profile='+str(ep)]), root)
            with self.assertRaises(ValueError):
                verify_flash_next_runtime(dict(cfg, user_args=['--expert-profile='+str(ep)]), root)
            with self.assertRaises(ValueError):
                verify_flash_next_runtime(cfg, root / 'missing')
            exe.write_bytes(b'tampered')
            with self.assertRaises(ValueError):
                verify_flash_next_runtime(cfg, root)
            exe.write_bytes(b'strata-bin')
            ep.write_bytes(b'tampered-ep')
            with self.assertRaises(ValueError):
                verify_flash_next_runtime(cfg, root)


class FlashNextDailyTests(unittest.TestCase):
    def setUp(self):
        self.package = dict(platform='linux-x86_64', backend='cuda', variant='cuda13',
                            archs=['sm_86'], format='tar.gz')
        self.feed = dict(engine=dict(packages=[self.package]), sequence=160)

    def test_daily_coverage(self):
        daily = json.loads((ROOT / 'config/daily-update.json').read_text())
        component = next(c for c in daily['components'] if c['id'] == 'strata')
        self.assertIn('flash-next-strata', component['profiles'])
        self.assertIn('config/flash-next-strata-runtime.json', daily['publication_files']['strata'])

    def test_signed_target(self):
        from update_native_builders import flash_package
        self.feed['engine']['packages'].append(dict(self.package, variant='cuda12'))
        self.assertEqual(flash_package(self.feed), self.package)
        self.package['archs'] = ['sm_120']
        with self.assertRaises(RuntimeError):
            flash_package(self.feed)

    def test_reuse_and_replacement(self):
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from update_native_builders import FLASH_RUNTIME, prepare_flash, sha
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'config').mkdir()
            (root / FLASH_RUNTIME).write_text(json.dumps(dict(engine_directory='engine', feed_sequence=159)))
            engine = root / 'engine'
            engine.mkdir()
            path = engine / 'engine-component.json'
            path.write_bytes(b'package')
            self.package['manifest_sha256'] = sha(path)
            selected = {}
            prepare_flash(root, self.feed, [], root, selected)
            self.assertEqual(selected, {'reuse_flash': str(engine)})
            self.package['manifest_sha256'] = 'changed'
            with patch('update_native_builders.strata_release_asset', return_value={}), \
                    patch('update_native_builders.download', return_value='archive'):
                selected = {}
                prepare_flash(root, self.feed, [], root, selected)
                self.assertEqual(selected, {'flash': 'archive'})
            self.feed['sequence'] = 159
            with self.assertRaises(RuntimeError):
                prepare_flash(root, self.feed, [], root, {})


if __name__ == '__main__':
    unittest.main()
