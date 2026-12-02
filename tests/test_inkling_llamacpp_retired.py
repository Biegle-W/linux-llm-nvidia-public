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


class InklingLlamaCppRetired(unittest.TestCase):
    retired = ('inkling-llamacpp',)

    def test_catalog_and_router_reject_retired_id(self):
        ids = {p['id'] for p in load_catalog()['profiles']}
        driver = router_driver.Driver('k' * 40, workers=SimpleNamespace(active=None))
        routes, names = driver.catalog(), shared_names.api_names(ROOT, 'nvidia')
        listed = set(routes) | set(shared_names.public_ids(routes, names).values())
        for model in self.retired:
            with self.subTest(model=model):
                self.assertNotIn(model, ids)
                self.assertNotIn(model, listed)
                self.assertIsNone(shared_names.resolve(model, routes, names, driver.aliases()))

    def test_saved_local_selections_move_to_strata(self):
        profiles = load_catalog()['profiles']
        for provider in (configure.ROUTER_ID, 'nvidia-vllm-offload', 'custom-local'):
            stored = {provider: {'baseURL': configure.ROUTER_URL,
                                 'models': [{'id': model} for model in self.retired]}}
            routes = configure.selection_routes(stored, profiles)
            updated = configure.router_providers(stored, profiles)
            for model in self.retired:
                with self.subTest(provider=provider, model=model):
                    selected = {'provider': provider, 'model': model}
                    self.assertEqual(configure.migrate_selection(selected, routes=routes),
                                     {'provider': configure.ROUTER_ID, 'model': 'inkling-strata'})
                    external = {'provider': 'external', 'model': model}
                    self.assertEqual(configure.migrate_selection(external, routes=routes), external)
                    for entry in updated.values():
                        self.assertNotIn(model, [m['id'] for m in entry['models']])

    def test_launcher_rejects_retired_id(self):
        result = subprocess.run(['bash', ROOT / 'scripts/start_model.sh', 'inkling-llamacpp'],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn('Usage:', result.stderr)
