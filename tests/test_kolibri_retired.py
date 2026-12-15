import subprocess
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'network'), str(ROOT / 'scripts')]
import router  # noqa: F401  (puts router/shared on sys.path)
import router_driver
import shared_names
from dsh import configure
from profile_catalog import load_catalog


class KolibriRetired(unittest.TestCase):
    """Kolibri 1.1 was retired on 2026-12-05 at the owner's request."""
    retired = ('kolibri-llamacpp', 'kolibri-1.1-llamacpp')

    def test_catalog_and_router_reject_route_and_api_name(self):
        profiles = load_catalog()['profiles']
        self.assertNotIn('kolibri-llamacpp', {p['id'] for p in profiles})
        self.assertFalse([p['id'] for p in profiles if p['engine'] == 'llama.cpp'])
        driver = router_driver.Driver('k' * 40, workers=SimpleNamespace(active=None))
        routes, names = driver.catalog(), shared_names.api_names(ROOT, 'nvidia')
        listed = set(routes) | set(shared_names.public_ids(routes, names).values())
        for model in self.retired:
            with self.subTest(model=model):
                self.assertNotIn(model, listed)
                self.assertIsNone(shared_names.resolve(model, routes, names, driver.aliases()))

    def test_saved_local_selection_moves_to_plain(self):
        profiles = load_catalog()['profiles']
        stored = {configure.ROUTER_ID: {'baseURL': configure.ROUTER_URL,
                                        'models': [{'id': 'kolibri-llamacpp'}]}}
        routes = configure.selection_routes(stored, profiles)
        selected = {'provider': configure.ROUTER_ID, 'model': 'kolibri-llamacpp'}
        self.assertEqual(configure.migrate_selection(selected, routes=routes),
                         {'provider': configure.ROUTER_ID, 'model': configure.PLAIN})
        updated = configure.router_providers(stored, profiles)
        for entry in updated.values():
            self.assertNotIn('kolibri-llamacpp', [m['id'] for m in entry['models']])

    def test_launcher_and_runtime_files_are_gone(self):
        result = subprocess.run(['bash', ROOT / 'scripts/start_model.sh', 'kolibri'],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn('Usage:', result.stderr)
        for path in ('config/kolibri-llamacpp-runtime.json', 'scripts/kolibri_llamacpp_runtime.py',
                     'scripts/llamacpp_worker.py'):
            self.assertFalse((ROOT / path).exists(), path)


class DeepSeek1017Retired(unittest.TestCase):
    def test_retired_names_are_unroutable_and_saved_selections_migrate(self):
        driver = router_driver.Driver('k' * 40, workers=SimpleNamespace(active=None))
        routes, names = driver.catalog(), shared_names.api_names(ROOT, 'nvidia')
        profiles = load_catalog()['profiles']
        for model in ('deepseek-maya', 'deepseek-unsloth-strata',
                      'deepseek-v4.1-flash-maya', 'deepseek-v4.1-flash-strata'):
            with self.subTest(model=model):
                self.assertIsNone(shared_names.resolve(model, routes, names, driver.aliases()))
                stored = {configure.ROUTER_ID: {'baseURL': configure.ROUTER_URL,
                                                'models': [{'id': model}]}}
                selection = {'provider': configure.ROUTER_ID, 'model': model}
                updated = configure.migrate_selection(
                    selection, routes=configure.selection_routes(stored, profiles))
                self.assertEqual(updated['model'], configure.PLAIN)
                updated = configure.router_providers(stored, profiles)
                self.assertNotIn(model, [m['id'] for m in updated[configure.ROUTER_ID]['models']])

    def test_retired_shortcuts_are_rejected(self):
        for shortcut in ('strata-deepseek', 'maya-deepseek', 'strata-unsloth'):
            result = subprocess.run(['bash', ROOT / 'scripts/start_model.sh', shortcut],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)


if __name__ == '__main__':
    unittest.main()
