"""Exercise the Mistral 5 Nano maya-nemochonk launch with small fixture files and no GPU."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from mistral5_nano_runtime import MANIFEST, PROFILE, SETTINGS, SHARDS, prepare_config, release_file_cache
from daily_engine_update import validate_update_coverage
from inference_swap_guard import SSD_STREAMING_PROFILES, WorkerWatch
from profile_catalog import get_profile, load_catalog


class Mistral5NanoRuntime(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.profile = get_profile(PROFILE)
        self.pins = json.loads((ROOT / MANIFEST).read_text())
        self.manifest = self.root / MANIFEST
        self.manifest.parent.mkdir()
        self.weights = self.root / self.profile['storage']['checkpoint_directory']
        self.weights.mkdir(parents=True)
        for row in self.pins['files']:
            (self.weights / row['file']).write_bytes(b'trial')
            row['bytes'] = 5
        for group, key in (('engine', 'engine_directory'), ('tokenizer', 'tokenizer_directory')):
            folder = self.root / self.pins[key]
            hashes = self.pins[group + '_files_sha256']
            for name in hashes:
                (folder / name).parent.mkdir(parents=True, exist_ok=True)
                (folder / name).write_bytes(name.encode())
                hashes[name] = hashlib.sha256(name.encode()).hexdigest()
        self.save()

    def save(self, pins=None):
        self.manifest.write_text(json.dumps(self.pins if pins is None else pins))

    def test_registry_and_receipts(self):
        real = json.loads((ROOT / MANIFEST).read_text())
        self.assertEqual(self.profile['selected_settings'], SETTINGS)
        self.assertEqual(tuple(row['file'] for row in real['files']), SHARDS)
        self.assertEqual(sum(row['bytes'] for row in real['files']), self.profile['storage']['base_weight_bytes'])
        self.assertEqual((self.profile['storage']['access'], self.profile['storage']['required_transport']),
                         ('ram-resident', 'sata'))
        self.assertNotIn(PROFILE, SSD_STREAMING_PROFILES)
        guard = WorkerWatch('/unused', PROFILE, 'test', latch=False).guard
        self.assertEqual((guard.write_limit, guard.combined_limit, guard.pressure_limit), (1, 8, 10))

    def test_generated_launch_matches_the_qualified_settings(self):
        config = prepare_config(self.profile, self.root)
        engine = self.root / 'runtimes/project-maya'
        self.assertEqual(config['exe'], str(engine / 'build/maya-nemochonk'))
        self.assertEqual(config['cwd'], str(engine))
        self.assertEqual(config['args'], ['--serve', '--backend', 'cuda', '--model', str(self.weights / SHARDS[0]),
                                          '--max-context', '32768', '--kv', 'f16', '--gpus', '0,1',
                                          '--drafting', 'auto', '--reserve-gb', '1.0'])
        self.assertEqual(config['tokenizer'], str(self.weights / 'tokenizer'))
        self.assertEqual(config['chat_template'], str(self.weights / 'tokenizer/chat_template.jinja'))
        self.assertEqual((config['gpu'], config['model_name'], config['web_ui']), ([0, 1], PROFILE, False))
        self.assertEqual(config['sampling'], {'temperature': 1.0, 'top_p': 1.0, 'min_p': 0.005})
        self.assertNotIn('api_key', config)

    def test_drift_is_refused(self):
        for change in ({'allocated_context': 65536}, {'engine': 'Strata'}, {'runtime_manifest': 'config/other.json'}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                prepare_config(dict(self.profile, **change), self.root)
        profile = deepcopy(self.profile)
        profile['selected_settings']['vram_reserve_gb'] = 0.4
        with self.assertRaisesRegex(ValueError, 'settings'):
            prepare_config(profile, self.root)
        (self.weights / SHARDS[1]).write_bytes(b'longer than the receipt')
        with self.assertRaisesRegex(ValueError, 'size'):
            prepare_config(self.profile, self.root)
        (self.weights / SHARDS[1]).write_bytes(b'trial')
        for folder, name in (('runtimes/project-maya', 'build/maya-nemochonk'), ('runtimes/project-maya', 'serve/server.py'),
                             (self.pins['tokenizer_directory'], 'chat_template.jinja')):
            path = self.root / folder / name
            original = path.read_bytes()
            path.write_bytes(b'drift')
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'hash mismatch'):
                prepare_config(self.profile, self.root)
            path.write_bytes(original)
        pins = deepcopy(self.pins)
        pins['files'][0]['publisher_sha256_matched'] = False
        self.save(pins)
        with self.assertRaisesRegex(ValueError, 'receipt'):
            prepare_config(self.profile, self.root)
        pins = deepcopy(self.pins)
        pins['tokenizer_directory'] = 'runtimes/project-maya'
        self.save(pins)
        with self.assertRaisesRegex(ValueError, 'beside the weights'):
            prepare_config(self.profile, self.root)

    def test_page_cache_release_is_file_only_and_thresholded(self):
        group = self.root / 'group'
        group.mkdir()
        gib = 1024 ** 3
        for active, inactive, expected in ((gib, gib // 2, None), (gib, gib, f'{2 * gib} swappiness=0'),
                                           (30 * gib, 2 * gib, f'{32 * gib} swappiness=0')):
            (group / 'memory.stat').write_text(f'anon {40 * gib}\nfile {active + inactive + gib}\nshmem {gib}\n'
                                               f'active_file {active}\ninactive_file {inactive}\n')
            (group / 'memory.reclaim').unlink(missing_ok=True)
            with self.subTest(active=active, inactive=inactive):
                self.assertEqual(release_file_cache(group), 0 if expected is None else active + inactive)
                self.assertEqual((group / 'memory.reclaim').read_text() if expected else None, expected)
        (group / 'memory.reclaim').unlink()
        (group / 'memory.reclaim').mkdir()
        with self.assertRaises(OSError):
            release_file_cache(group)
        source = (ROOT / 'scripts/serve_router_moe.py').read_text()
        self.assertIn("if profile['id'] == 'mistral-5-nano-maya':\n        from mistral5_nano_runtime import release_file_cache", source)
        self.assertIn('if release_file_cache:\n                    release_file_cache(cgroup_base)', source)

    def test_daily_coverage_follows_maya(self):
        policy = json.loads((ROOT / 'config/daily-update.json').read_text())
        validate_update_coverage(load_catalog(), policy)
        maya = next(c for c in policy['components'] if c['id'] == 'maya')
        self.assertEqual(maya['profiles'].count(PROFILE), 1)
        self.assertIn(MANIFEST, policy['publication_files']['maya'])


if __name__ == '__main__':
    unittest.main()
