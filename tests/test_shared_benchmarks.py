"""benchmarks/shared: this server matches the shared model set and benchmark definitions. No model, no GPU."""
import importlib.util
import io
import sys
import tempfile
import unittest
import urllib.error
from unittest.mock import patch
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import benchmark_models
import engine_update

spec = importlib.util.spec_from_file_location('check_shared', ROOT / 'benchmarks/shared/check_shared.py')
check_shared = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_shared)
SHARED = ROOT / 'benchmarks/shared/tooluse-short-manifest.json'


class SharedBenchmarkTests(unittest.TestCase):
    def test_nvidia_matches_shared_definitions(self):
        # The harness manifest lives outside the repo; on a machine without it, check against the shared copy.
        manifest = None if check_shared.NVIDIA_HARNESS_MANIFEST.exists() else SHARED
        errors, _ = check_shared.check('nvidia', ROOT, manifest)
        self.assertEqual(errors, [])

    def test_shared_items(self):
        ids = check_shared.tooluse_ids(SHARED)
        self.assertEqual(len(ids), 55)
        self.assertEqual(sum(core for _, core in ids), 49)


class RankLifecycleTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        (self.root / 'data').mkdir()
        (self.root / 'router').mkdir()
        (self.root / 'data/local-api-key').write_text('fixture')
        (self.root / 'router/server.json').write_text('{"api_port":10100}')
        self.start_patch(benchmark_models, 'ROOT', self.root)
        self.health = self.start_patch(engine_update, '_router_health')
        self.verify = self.start_patch(engine_update, '_require_idle_gpus_and_router')
        self.send = self.start_patch(benchmark_models.OPENER, 'open')
        self.worker = dict(active_model='internal', active_api_name='shared', busy=False,
                           queued=0, inflight=0, switching=False, loading_model=None,
                           admission_active=False, idle_unloading_model=None)
        self.idle = dict(self.worker, active_model=None, active_api_name=None)

    def start_patch(self, target, attr, *args):
        patcher = patch.object(target, attr, *args)
        self.addCleanup(patcher.stop)
        return patcher.start()

    def test_admission_is_read_only(self):
        benchmark_models.rank_idle()
        self.verify.assert_called_once_with(self.root)
        self.send.assert_not_called()

    def test_transient_busy_and_delayed_gpu_release(self):
        self.health.side_effect = [dict(self.worker, inflight=1), self.worker,
                                   self.worker, self.idle, self.idle]
        self.send.side_effect = [urllib.error.HTTPError('test', 409, 'busy', {}, None),
                                 io.BytesIO(b'{"status":"unloaded"}')]
        self.verify.side_effect = [RuntimeError('GPU settling'), None]
        benchmark_models.rank_idle('shared', attempts=5, delay=0)
        self.assertEqual(self.send.call_count, 2)
        self.assertEqual(self.verify.call_count, 2)

    def test_preserve_other_workers_and_queued_requests(self):
        for state in (dict(self.worker, active_api_name='other'), dict(self.worker, queued=1),
                      dict(self.worker, gpu_reserved=True), dict(self.worker, switching=True)):
            self.health.return_value = state
            with self.assertRaises(RuntimeError):
                benchmark_models.rank_idle('shared', attempts=1)
        self.send.assert_not_called()

    def test_reservation_blocks_both_phases(self):
        (self.root / 'data/GPU-LOCK').touch()
        self.health.return_value = self.worker
        for name in (None, 'shared'):
            with self.assertRaises(RuntimeError):
                benchmark_models.rank_idle(name, attempts=1)
        self.send.assert_not_called()

    def test_unverified_release_stops_chain(self):
        self.health.return_value = self.worker
        self.send.side_effect = lambda *a, **kw: io.BytesIO(b'{"status":"unloaded"}')
        with self.assertRaisesRegex(RuntimeError, 'did not return'):
            benchmark_models.rank_idle('shared', attempts=3, delay=0)
        self.send.assert_called_once()

    def test_conflict_retry_is_bounded(self):
        self.health.return_value = self.worker
        self.send.side_effect = [urllib.error.HTTPError('test', 409, 'busy', {}, None)
                                 for _ in range(3)]
        with self.assertRaisesRegex(RuntimeError, 'retry limit'):
            benchmark_models.rank_idle('shared', attempts=6, delay=0)
        self.assertEqual(self.send.call_count, 3)

    def test_rejected_unload_is_not_success(self):
        self.health.return_value = self.worker
        self.send.return_value = io.BytesIO(b'{"status":"failed"}')
        with self.assertRaisesRegex(RuntimeError, 'Unexpected unload'):
            benchmark_models.rank_idle('shared', attempts=1)


if __name__ == '__main__':
    unittest.main()
