"""Tela MiniMax H3 entry: pinned engine, scoped RAM exception, shared guards, launcher."""
import ast
import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / 'config/tela-runtime.json').read_text())


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TelaEntryTests(unittest.TestCase):
    def test_engine_and_ffmpeg_are_pinned_inside_runtimes(self):
        self.assertEqual(CONFIG['version'], 'v0.5.1')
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
        self.assertIn('diffusion_models/' + CONFIG['serve_checkpoint'], files)
        self.assertIn('diffusion_models/' + CONFIG['modes']['video']['request']['model'], files)
        lora = next(o for o in CONFIG['modes']['video']['request']['options'] if o.startswith('lora='))
        self.assertIn('loras/' + lora.split('=', 1)[1].split(':')[0], files)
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

    def test_desktop_launcher_runs_the_guarded_coordinator(self):
        installer = load('install_shortcut_test', 'scripts/install_comfy_shortcut.py')
        text = installer.tela_content()
        self.assertIn('Name=Tela MiniMax H3', text)
        self.assertIn('scripts/visible_terminal.py" foreground', text)
        self.assertIn('scripts/tela_run.py" --serve --foreground-backend', text)
        self.assertEqual(CONFIG['desktop_launcher'], 'Tela MiniMax H3.desktop')

    def test_engine_update_tracking(self):
        policy = json.loads((ROOT / 'config/daily-update.json').read_text())
        row = next(e for e in policy['monitored_engines'] if e['id'] == 'tela')
        self.assertEqual(row['installed_release'], CONFIG['version'])
        self.assertEqual(row['upstream'], 'https://github.com/sfumato-ai/tela.git')


if __name__ == '__main__':
    unittest.main()
