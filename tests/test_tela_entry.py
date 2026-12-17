"""Tela MiniMax H3 entry: pinned engine, scoped RAM exception, shared guards, launcher."""
import ast
import importlib.util
import json
from pathlib import Path
import sys
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / 'config/tela-runtime.json').read_text())


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TelaEntryTests(unittest.TestCase):
    def test_port_wait_is_bounded_and_refuses_listeners(self):
        with mock.patch('sys.path', [str(ROOT / 'scripts'), *sys.path]):
            launcher = load('tela_port_test', 'scripts/tela_run.py')
        busy = OSError(launcher.errno.EADDRINUSE, 'busy')
        with mock.patch.object(launcher.socket, 'socket') as sock, \
             mock.patch.object(launcher.subprocess, 'check_output') as states, \
             mock.patch.object(launcher.time, 'sleep') as sleep:
            bind = sock.return_value.__enter__.return_value.bind
            bind.side_effect = [busy, None]
            states.return_value = 'TIME-WAIT 0 0 127.0.0.1:8765 127.0.0.1:55001'
            launcher.check_port('127.0.0.1', 8765)
            sleep.assert_called_once_with(1)
            bind.side_effect = busy
            with mock.patch.object(launcher.time, 'monotonic', side_effect=[0, 71]):
                with self.assertRaises(OSError):
                    launcher.check_port('127.0.0.1', 8765)
            for output in ('', 'TIME-WAIT 0 0\nLISTEN 0 0', 'ESTAB 0 0'):
                states.return_value = output
                with self.assertRaises(OSError):
                    launcher.check_port('127.0.0.1', 8765)
            sleep.assert_called_once_with(1)

    def test_engine_and_ffmpeg_are_pinned_inside_runtimes(self):
        self.assertEqual(CONFIG['version'], 'v0.5.23')
        self.assertRegex(CONFIG['release_asset_sha256'], '^[0-9a-f]{64}$')
        self.assertEqual(set(CONFIG['binary_sha256']), {'bin/tela', 'lib/libtela.so'})
        self.assertTrue(CONFIG['runtime'].startswith('runtimes/tela/'))
        self.assertTrue(CONFIG['ffmpeg']['directory'].startswith('runtimes/tela/'))
        self.assertNotIn('.hermes', json.dumps(CONFIG))
        for value in list(CONFIG['binary_sha256'].values()) + list(CONFIG['ffmpeg']['sha256'].values()):
            self.assertRegex(value, '^[0-9a-f]{64}$')

    def test_weights_have_publisher_hashes_on_sata(self):
        self.assertEqual(CONFIG['checkpoint_directory'], 'models/tela-h3')
        self.assertEqual(CONFIG['required_transport'], 'sata')
        files = {row['file'] for row in CONFIG['files']}
        self.assertIn('diffusion_models/' + CONFIG['modes']['image']['request']['model'], files)
        self.assertIn('diffusion_models/' + CONFIG['modes']['video']['request']['model'], files)
        image, video = (CONFIG['modes'][key] for key in ('image', 'video'))
        for mode in (image, video):
            self.assertNotIn('quant', mode['request'])
            self.assertFalse(any(x.startswith('lora=') for x in mode['request'].get('options', [])))
            self.assertIn('dit=w4a8', mode['serve_args'])
        self.assertEqual(image['serve_args'][image['serve_args'].index('--lora') + 1], 'none')
        self.assertIn('vae-video-dec=int8', video['serve_args'])
        lora = video['serve_args'][video['serve_args'].index('--lora') + 1]
        self.assertIn('loras/' + lora.split(':')[0], files)
        self.assertTrue(lora.endswith(':1.0:branch'))
        for row in CONFIG['files']:
            self.assertRegex(row['sha256'], '^[0-9a-f]{64}$')
            self.assertGreater(row['bytes'], 0)
            self.assertTrue(row['source'].startswith('https://huggingface.co/'))

    def test_single_card_loopback_and_vram_budget(self):
        self.assertEqual(CONFIG['device']['cuda_visible_devices'], '0')
        self.assertTrue(CONFIG['listen'].startswith('127.0.0.1:'))
        budget = CONFIG['vram_budget']
        self.assertTrue(budget.endswith('gb'))
        # 12 GiB card shows 11,963 MiB free when idle; the budget must leave room for
        # the CUDA context and the 256 MiB floor (lowest seen 2,171 MiB free at 10gb).
        self.assertLessEqual(float(budget[:-2]) * 1024, 10240)
        self.assertEqual(CONFIG['modes']['video']['request']['frames'] % 17, 5)

    def test_ram_exception_is_scoped_to_tela_only(self):
        comfy = json.loads((ROOT / 'config/comfy-runtime.json').read_text())
        self.assertIs(comfy['cpu_weight_offload'], False)
        self.assertIn('This entry only', CONFIG['host_ram_streaming_exception']['scope'])
        self.assertIn('2026-12-07', CONFIG['host_ram_streaming_exception']['approved'])
        entries = json.loads((ROOT / 'config/comfy-video-entries.json').read_text())
        self.assertIs(entries['defaults']['CPU_weight_offload'], False)

    def test_worker_uses_shared_guards_and_idle_stop(self):
        source = (ROOT / 'scripts/tela_worker.py').read_text()
        ast.parse(source)
        for needle in ("swap_guard_from_policy(policy)", "policy['gpu_free_min_MiB']", "policy['host_available_min_GiB']",
                       "policy['temperature_max_C']", "policy['idle_unload_s']", "policy['bad_samples']",
                       "comfy_worker_budget(comfy)", "budget_limit_string(budget['max'])"):
            self.assertIn(needle, source)
        self.assertIn("tela['vram_budget']", source)
        self.assertIn("'COMFYUI_MODELS': 'off'", source)

    def test_coordinator_takes_the_shared_gpu_lock_and_verifies_hashes(self):
        source = (ROOT / 'scripts/tela_run.py').read_text()
        ast.parse(source)
        for needle in ("os.O_CREAT | os.O_EXCL", "data/GPU-LOCK", "verify_install(config)", "gpu-unlock-health",
                       "'llm-comfy-images.service'", "MemoryMax=", "systemctl', '--user', 'stop', UNIT"):
            self.assertIn(needle, source)

    def test_validation_runs_sequential_modes_and_stops_on_failure(self):
        with mock.patch('sys.path', [str(ROOT / 'scripts'), *sys.path]):
            launcher = load('tela_validation_test', 'scripts/tela_run.py')
        with mock.patch('sys.argv', ['tela_run.py', '--validate', '--foreground-backend']):
            with mock.patch.object(launcher.subprocess, 'run') as run:
                launcher.main()
                self.assertEqual([c.args[0][-2:] for c in run.call_args_list],
                                 [['--mode', 'image'], ['--mode', 'video']])
                for call in run.call_args_list:
                    self.assertTrue(call.kwargs['check'])
                    self.assertIn('--foreground-backend', call.args[0])
            with mock.patch.object(launcher.subprocess, 'run', side_effect=RuntimeError) as run:
                with self.assertRaises(RuntimeError):
                    launcher.main()
                self.assertEqual(run.call_count, 1)

    def test_desktop_launcher_runs_the_guarded_coordinator(self):
        installer = load('install_shortcut_test', 'scripts/install_comfy_shortcut.py')
        text = installer.tela_content()
        self.assertIn('Name=Tela MiniMax H3', text)
        self.assertIn('scripts/visible_terminal.py" foreground', text)
        self.assertIn('scripts/tela_run.py" --serve --foreground-backend', text)
        self.assertIn('Actions=Image;Video;', text)
        for mode in ('Image', 'Video'):
            action = text.split(f'[Desktop Action {mode}]')[1].split('[Desktop Action')[0]
            self.assertIn(f'--serve --foreground-backend --mode {mode.lower()}', action)
        self.assertEqual(CONFIG['desktop_launcher'], 'Tela MiniMax H3.desktop')

    def test_engine_update_tracking(self):
        policy = json.loads((ROOT / 'config/daily-update.json').read_text())
        row = next(e for e in policy['monitored_engines'] if e['id'] == 'tela')
        self.assertEqual(row['installed_release'], CONFIG['version'])
        self.assertEqual(row['upstream'], 'https://github.com/sfumato-ai/tela.git')


if __name__ == '__main__':
    unittest.main()
