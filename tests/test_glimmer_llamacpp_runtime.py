"""Offline checks for the Muse Glimmer 1.5 llama.cpp command, receipts and router integration."""
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import glimmer_llamacpp_runtime as runtime
from daily_engine_update import validate_update_coverage
from llamacpp_worker import verify_receipts, verify_runtime_files, worker_environment
from profile_catalog import get_profile, load_catalog


class GlimmerRuntime(unittest.TestCase):
    def setUp(self):
        self.profile = get_profile(runtime.PROFILE)
        self.pins = json.loads((ROOT / runtime.MANIFEST).read_text())

    def test_measured_command_and_registry_changes(self):
        cmd = runtime.build_command(self.profile, self.pins, port=10007)
        weights = ROOT / self.pins['checkpoint_directory']
        self.assertEqual(cmd, [
            str(ROOT / self.pins['binary']), '-m', str(weights / runtime.MODEL),
            '-ngl', '99', '-sm', 'layer', '--tensor-split', '13,9', '-c', '65536', '-np', '1', '-fa', 'on',
            '-ctk', 'f16', '-ctv', 'f16', '--jinja', '--temp', '1.0', '--top-p', '0.95', '--top-k', '64',
            '--chat-template-kwargs', '{"reasoning_effort":"low"}',
            '-md', str(weights / runtime.DRAFTER), '--spec-type', 'draft-dflash2', '-ngld', 'all',
            '--spec-draft-n-max', '8', '--no-webui', '--host', '127.0.0.1', '--port', '10007',
            '--alias', runtime.PROFILE, '--api-key-file', str(ROOT / 'data/local-api-key'), '--metrics'])
        for change in ({'allocated_context': 16384}, {'weight_quant': 'Q8_0'}, {'engine': 'Maya'}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                runtime.build_command(dict(self.profile, **change), self.pins)
        for key, value in (('split_mode', 'tensor'), ('drafting', 'draft-mtp'), ('gpu', [0])):
            profile = deepcopy(self.profile)
            profile['selected_settings'][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                runtime.build_command(profile, self.pins)

    def test_worker_uses_pinned_libraries_on_both_cards(self):
        with patch.object(runtime, 'serve') as worker:
            runtime.main(self.profile)
        args = worker.call_args.kwargs
        self.assertIs(args['command_builder'], runtime.build_command)
        self.assertEqual(args['receipt_files'], (runtime.MODEL, runtime.DRAFTER))
        self.assertEqual(args['placement_lines'], runtime.PLACEMENT_LINES)
        with patch.dict(os.environ, {'GGML_CUDA_P2P': '1', 'LD_LIBRARY_PATH': '/existing'}, clear=True):
            env = worker_environment(args['library_dirs'])
        self.assertEqual(env['CUDA_VISIBLE_DEVICES'], '0,1')
        self.assertEqual(env['NCCL_P2P_DISABLE'], '1')
        self.assertNotIn('GGML_CUDA_P2P', env)
        self.assertEqual(env['LD_LIBRARY_PATH'].split(os.pathsep),
                         [str(ROOT / runtime.RUNTIME), str(ROOT / runtime.CUDA_LIBRARIES), '/existing'])

    def test_binary_and_eight_library_hashes(self):
        digest = hashlib.sha256(b'fixture').hexdigest()
        libs = dict.fromkeys(self.pins['runtime_files_sha256'], digest)
        self.assertEqual(len(libs), 8)
        pins = dict(self.pins, binary_sha256=digest, runtime_files_sha256=libs)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / runtime.RUNTIME).mkdir(parents=True)
            for name in [pins['binary'], *libs]:
                (root / name).write_bytes(b'fixture')
            verify_runtime_files(root, pins)
            for name in [pins['binary'], *libs]:
                with self.subTest(name=name):
                    (root / name).write_bytes(b'drift')
                    with self.assertRaisesRegex(ValueError, 'SHA-256'):
                        verify_runtime_files(root, pins)
                    (root / name).write_bytes(b'fixture')
        libs.popitem()
        with self.assertRaisesRegex(ValueError, 'runtime'):
            runtime.build_command(self.profile, pins)

    def test_checkpoint_sizes_and_publisher_receipts(self):
        self.assertEqual([(row['file'], row['bytes']) for row in self.pins['files']],
                         [(runtime.MODEL, 15686273120), (runtime.DRAFTER, 1883987232)])
        self.assertEqual(self.profile['storage']['checkpoint_directory'], self.pins['checkpoint_directory'])
        self.assertEqual((self.profile['storage']['access'], self.profile['storage']['required_transport']),
                         ('gpu-resident', 'sata'))
        expected = (runtime.MODEL, runtime.DRAFTER)
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            rows = [dict(row, bytes=1) for row in self.pins['files']]
            for name in expected:
                (folder / name).write_bytes(b'x')
            verify_receipts(folder, rows, expected)
            for invalid in (self.pins['files'], rows[:1], [dict(rows[0], publisher_sha256_matched=False), rows[1]]):
                with self.subTest(receipts=invalid), self.assertRaises(ValueError):
                    verify_receipts(folder, invalid, expected)

    def test_updater_pins_the_engine_and_launcher_knows_the_route(self):
        policy = json.loads((ROOT / 'config/daily-update.json').read_text())
        validate_update_coverage(load_catalog(), policy)
        self.assertFalse(any(runtime.PROFILE in c['profiles'] for c in policy['components']))
        monitored = next(e for e in policy['monitored_engines'] if e['id'] == 'llamacpp')
        self.assertEqual(monitored['installed_release'], self.pins['release'])
        unapproved = dict(policy, pinned_profiles=[{'profile': 'glm-maya', 'reason': 'x'}])
        with self.assertRaises(RuntimeError):
            validate_update_coverage(load_catalog(), unapproved)
        with tempfile.TemporaryDirectory() as tmp:
            temp = Path(tmp)
            (temp / 'scripts').mkdir()
            shell = temp / 'scripts/start_model.sh'
            shell.write_bytes((ROOT / 'scripts/start_model.sh').read_bytes())
            (temp / 'scripts/router_client.py').write_text('import sys; print(" ".join(sys.argv[1:]))')
            for command, model in (('glimmer', runtime.PROFILE), ('nano', 'mistral-5-nano-maya')):
                self.assertEqual(subprocess.check_output(['bash', str(shell), command], text=True).strip(),
                                 '--model ' + model)


if __name__ == '__main__':
    unittest.main()
