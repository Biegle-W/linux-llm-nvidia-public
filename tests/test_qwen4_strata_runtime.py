"""Exercise the Qwen4-35B-A3B signed Strata (DFlash2) launch with small fixture files and no GPU."""
from contextlib import ExitStack
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from qwen4_strata_runtime import MANIFEST, PROFILE, SETTINGS, launch_command, prepare_config
from profile_catalog import get_profile


class Qwen4StrataRuntime(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.profile = get_profile(PROFILE)
        self.pins = json.loads((ROOT / MANIFEST).read_text())
        self.manifest = self.root / MANIFEST
        self.manifest.parent.mkdir()
        self.weights = self.root / self.profile['storage']['checkpoint_directory']
        for row in self.pins['files']:
            path = self.weights / row['file']
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b'trial')
            row['bytes'] = 5
        for group, key in (('engine', 'engine_directory'), ('library', 'library_directory'),
                           ('tokenizer', 'tokenizer_directory')):
            folder = self.root / self.pins[key]
            hashes = self.pins[group + '_files_sha256']
            for name in hashes:
                (folder / name).parent.mkdir(parents=True, exist_ok=True)
                (folder / name).write_bytes(name.encode())
                hashes[name] = hashlib.sha256(name.encode()).hexdigest()
        control = self.root / self.pins['engine_directory'] / 'terminal'
        (control / 'COMMIT').write_text(self.pins['engine_commit'])
        (control / 'VERSION').write_text(self.pins['control_version'])
        self.save()

    def save(self, pins=None):
        self.manifest.write_text(json.dumps(self.pins if pins is None else pins))

    def test_daily_coverage(self):
        policy = json.loads((ROOT / 'config/daily-update.json').read_text())
        strata = next(c for c in policy['components'] if c['id'] == 'strata')
        self.assertEqual(strata['profiles'].count(PROFILE), 1)
        self.assertIn(MANIFEST, policy['publication_files']['strata'])
        self.assertEqual([p['profile'] for p in policy['pinned_profiles']], ['deepseek-v4.1-flash-strata', 'glimmer-1.5-llamacpp'])

    def test_prior_release_package_requires_matching_digest_and_origin(self):
        from update_native_builders import strata_release_asset
        url = 'https://github.com/Niko1221/Strata/releases/download/v0.2.30/strata-q4-lite.tar.gz'
        pkg = dict(url=url, sha256='a' * 64)
        asset = dict(browser_download_url=url, name='strata-q4-lite.tar.gz', digest='sha256:' + pkg['sha256'])
        with patch('urllib.request.urlopen') as fetch:
            fetch.return_value.__enter__.return_value.read.return_value = json.dumps({'assets': [asset]})
            self.assertEqual(strata_release_asset([], pkg), asset)
            self.assertTrue(fetch.call_args.args[0].endswith('/releases/tags/v0.2.30'))
            with self.assertRaises(RuntimeError):
                strata_release_asset([], dict(pkg, sha256='b' * 64))
            with self.assertRaises(RuntimeError):
                strata_release_asset([], dict(pkg, url=url.replace('github.com', 'example.org')))
            self.assertEqual(fetch.call_count, 2)

    def test_control_only_update_preserves_qwen4_and_checks_identity(self):
        from update_native_builders import stage_qwen4
        engine = self.root / self.pins['engine_directory']
        candidate = engine.parent
        control = candidate / 'test-control'
        (engine / 'terminal').rename(control)
        (candidate / 'current').symlink_to(control.name)
        (engine / 'terminal').symlink_to('../current')
        lib = self.root / self.pins['library_directory']
        (lib / 'engine-component.json').write_bytes(b'manifest')
        pkg = dict(shape='q4_lite', platform='linux-x86_64', backend='cuda', variant='cuda13',
                   version='1.2.3', build_id='build', manifest_sha256=hashlib.sha256(b'manifest').hexdigest())
        feed = dict(control=dict(version=self.pins['control_version']), sequence=200, shape_engines=dict(packages=[pkg]))
        receipt = {'files': []}
        args = (self.root, self.root, candidate, receipt, feed, 'v1.2.3')
        with self.assertRaises(RuntimeError):
            stage_qwen4(*args, 'bad')
        stage_qwen4(*args, self.pins['engine_commit'])
        result = json.loads(Path(receipt['files'][0]['candidate']).read_text())
        self.assertEqual(result['engine_files_sha256'], self.pins['engine_files_sha256'])
        self.assertEqual(result['files'], self.pins['files'])
        self.assertEqual(result['feed_sequence'], 200)
        (lib / 'engine-component.json').write_bytes(b'changed')
        with self.assertRaises(RuntimeError):
            stage_qwen4(*args, self.pins['engine_commit'])

    def test_select_q4_for_current_control_only_when_unambiguous(self):
        from update_native_builders import strata_shape_package
        old = dict(shape='q4_lite', platform='linux-x86_64', backend='cuda', variant='cuda13',
                   version='0.1.79', min_runtime=None)
        new = dict(old, version='0.1.83', min_runtime='0.1.81')
        feed = dict(control=dict(version='0.1.83'), shape_engines=dict(packages=[new, old]))
        self.assertEqual(strata_shape_package(feed, 'q4_lite'), new)
        feed['shape_engines']['packages'].reverse()
        self.assertEqual(strata_shape_package(feed, 'q4_lite'), new)
        for packages in ([old, old], [new, new], [old, dict(new, min_runtime='0.1.84')],
                         [old, dict(new, min_runtime='unknown')]):
            feed['shape_engines']['packages'] = packages
            with self.assertRaises(RuntimeError):
                strata_shape_package(feed, 'q4_lite')

    def test_registry_matches_the_trial_arm(self):
        self.assertEqual(self.profile['selected_settings'], SETTINGS)
        self.assertEqual((self.profile['allocated_context'], self.profile['launch']), (131072, ['qwen4']))
        self.assertEqual(self.profile['storage']['access'], 'ram-resident')
        self.assertEqual(self.profile['storage']['required_transport'], 'sata')

    def test_sata_preflight_includes_nested_weights(self):
        from storage_policy import verify_storage

        def lookup(command, **kwargs):
            if command[0] == 'findmnt':
                return '/dev/other' if command[-1].endswith('.pack') else '/dev/weights'
            return 'disk nvme' if command[-1] == '/dev/other' else 'disk sata'

        with patch('storage_policy.subprocess.check_output', side_effect=lookup):
            with self.assertRaisesRegex(RuntimeError, 'requires sata'):
                verify_storage(self.profile, self.root)

    def test_config_matches_trial(self):
        config = prepare_config(self.profile, self.root)
        args = config['args']
        self.assertFalse([a for a in args if a.startswith(('--spec', '--mtp', '--draft'))])
        self.assertEqual(args[args.index('--kv') + 1], 'int8')
        self.assertEqual(args[args.index('--expert-cache') + 1], 'auto')
        self.assertEqual(args[args.index('--max-context') + 1], '131072')
        self.assertEqual((config['drafting'], config['draft_tap']), ('dflash2', 'block-input'))
        self.assertEqual(config['draft_model'], str(self.weights / 'dflash2/dflash2-qwen4-q8.pack'))
        self.assertEqual((config['gpu'], config['layer_split'], config['parallel']), ([0, 1], 'auto', 1))
        self.assertEqual(config['env']['STRATA_MTP_STAGE0'], '1')
        self.assertNotIn('--layer-split', args)

    def test_drift_is_refused(self):
        for change in ('engine', 'size', 'settings', 'publisher', 'commit', 'drafter'):
            with self.subTest(change=change):
                pins, profile = deepcopy(self.pins), deepcopy(self.profile)
                if change == 'engine':
                    pins['engine_files_sha256']['packages/q4lite/strata'] = '0' * 64
                elif change == 'size':
                    pins['files'][0]['bytes'] = 6
                elif change == 'settings':
                    profile['selected_settings']['draft_tap'] = 'output'
                elif change == 'publisher':
                    pins['files'][1]['publisher_sha256_matched'] = False
                elif change == 'drafter':
                    pins['files'] = [row for row in pins['files'] if not row['file'].startswith('dflash2/')]
                else:
                    pins['engine_commit'] = 'f' * 40
                self.save(pins)
                with self.assertRaises((ValueError, OSError)):
                    prepare_config(profile, self.root)
        self.save()

    def test_launch_command_uses_the_build_control(self):
        command, cwd, environment = launch_command(self.profile, '/fixture.json', self.root)
        engine = self.root / self.pins['engine_directory']
        self.assertEqual(command, [str(engine / 'terminal/python/bin/python3'), '-W', 'ignore', str(engine / 'terminal/strata.py'),
                                   'serve', '--profile', '/fixture.json', '--offline'])
        self.assertEqual(cwd, str(engine / 'terminal'))
        self.assertTrue(environment['XDG_STATE_HOME'].startswith(str(self.root / 'data/strata-qwen4')))

    def test_supervised_launch(self):
        import inference_policy
        import serve_router_moe as launcher
        from profile_catalog import budget_limit_string

        group = self.root / 'llm-router-worker.service'
        group.mkdir()
        for name, value in self.profile['worker_memory_gib'].items():
            filename = 'memory.swap.max' if name == 'swap' else 'memory.' + name
            (group / filename).write_text(budget_limit_string(value))
        proc = self.root / 'cgroup'
        proc.write_text('0::/llm-router-worker.service')
        def path(value):
            return {'/proc/self/cgroup': proc, '/sys/fs/cgroup': self.root}.get(value, Path(value))
        key = self.root / 'data/local-api-key'
        key.parent.mkdir()
        key.write_text('fixture')
        key.chmod(0o600)
        adapter = self.root / inference_policy.PROFILE_NATIVE_SOURCES[PROFILE]
        adapter.write_text('# Managed NVIDIA idle reservation\n# idle_activity_path idle_lock_path')
        self.pins['engine_files_sha256']['terminal/serve/server.py'] = hashlib.sha256(adapter.read_bytes()).hexdigest()
        self.save()
        (self.root / 'config/inference-policy.json').write_bytes((ROOT / 'config/inference-policy.json').read_bytes())
        target = self.root / 'data/router' / (PROFILE + '-runtime.json')
        with ExitStack() as stack:
            mock = lambda *a, **kw: stack.enter_context(patch(*a, **kw))
            mock('pair_p2p_health.require_verified_pair')
            mock('profile_catalog.require_host_capacity')
            mock('sys.argv', ['supervisor', 'qwen4'])
            stack.enter_context(patch.dict(os.environ))
            mock('os.umask')
            mock('signal.signal')
            mock('serve_router_moe.ROOT', self.root)
            mock('serve_router_moe.Path', side_effect=path)
            mock('serve_router_moe.verify_storage')
            mock('serve_router_moe.telemetry_enabled', return_value=False)
            mock('serve_router_moe.apply_native_idle', side_effect=lambda c, p: inference_policy.apply_native_idle(c, p, self.root))
            mock('qwen4_strata_runtime.prepare_config', wraps=lambda p: prepare_config(p, self.root))
            mock('qwen4_strata_runtime.launch_command', wraps=lambda p, t: launch_command(p, t, self.root))
            popen = mock('serve_router_moe.subprocess.Popen', return_value=Mock(returncode=0, poll=lambda: 0))
            with self.assertRaises(SystemExit) as result:
                launcher.main()
        self.assertEqual(result.exception.code, 0)
        engine = self.root / self.pins['engine_directory']
        popen.assert_called_once_with([str(engine / 'terminal/python/bin/python3'), '-W', 'ignore', str(engine / 'terminal/strata.py'),
                                       'serve', '--profile', str(target), '--offline'],
                                      start_new_session=True, cwd=str(engine / 'terminal'))
        config = json.loads(target.read_text())
        self.assertEqual(config['env']['NCCL_P2P_DISABLE'], '1')
        self.assertEqual((config['host'], config['port'], config['parallel'], config['reasoning_effort']),
                         ('127.0.0.1', 10000, 1, 'none'))
        self.assertEqual(config['idle_unload_s'], 600)
        self.assertIn(PROFILE, config['idle_activity_path'])
        self.assertEqual(target.stat().st_mode & 0o777, 0o600)


if __name__ == '__main__':
    unittest.main()
