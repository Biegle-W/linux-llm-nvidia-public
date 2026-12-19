"""Request-state telemetry, ownership and launch checks shared by llama.cpp router workers."""
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'scripts'), str(ROOT / 'network')]
from inference_swap_guard import LLAMACPP_PROFILES, TelemetryError, WorkerWatch, llama_requests_busy
from profile_catalog import get_profile, load_catalog, worker_budget
import llamacpp_worker as worker
import worker_manager as m

PROFILE = 'glimmer-1.5-llamacpp'


def gauges(processing, deferred):
    return f'llamacpp:requests_processing {processing}\nllamacpp:requests_deferred {deferred}\n'


class LlamaCppWorkerWatch(unittest.TestCase):
    def test_native_busy_gauges_require_complete_finite_telemetry(self):
        for a, b, expect in [(0, 0, False), (1, 0, True), (0, 1, True)]:
            self.assertEqual(llama_requests_busy(gauges(a, b)), expect)
        for text in ['', 'llamacpp:requests_processing 0', gauges('nan', 0), gauges(0, -1), 'x' * (2 * 1024 * 1024 + 1)]:
            with self.subTest(text=text[:60]), self.assertRaises((ValueError, TelemetryError)):
                llama_requests_busy(text)

    def test_every_llamacpp_profile_is_watched_through_metrics(self):
        routes = {p['id'] for p in load_catalog()['profiles'] if p.get('native_request_protocol') == 'llama.cpp'}
        self.assertEqual(routes, set(LLAMACPP_PROFILES))
        self.assertEqual({p['id'] for p in load_catalog()['profiles'] if p['engine'] == 'llama.cpp'}, routes)

    def test_selected_budget_and_watch_are_scoped(self):
        self.assertEqual(worker_budget(get_profile(PROFILE)),
                         {'high': 87.76984786987305, 'max': 89.76984786987305, 'swap': None})
        w = WorkerWatch('/unused', PROFILE, 'fixture', latch=False)
        self.assertEqual((w.guard.write_limit, w.guard.combined_limit, w.guard.window_s, w.guard.pressure_limit,
                          w.guard.bad_samples), (1, 8, 30, 10, 3))
        for running, queued, phase in [(0, 0, 'idle'), (1, 0, 'inference'), (0, 1, 'inference')]:
            with patch.object(w, 'get', return_value=gauges(running, queued)):
                self.assertEqual(w.phase(), phase)
        for text in ['', 'vllm:num_requests_running 0', gauges('NaN', 0), gauges(0, -1)]:
            with patch.object(w, 'get', return_value=text), self.assertRaises(TelemetryError):
                w.phase()
        with patch.object(w, 'get', side_effect=OSError):
            with self.assertRaises(TelemetryError):
                w.phase()

    def test_busy_or_unknown_owned_worker_is_preserved_on_unload(self):
        for text, code in [(gauges(1, 0), 'backend_busy'), ('', 'backend_state_unknown')]:
            with tempfile.TemporaryDirectory() as d:
                root = Path(d)
                w = m.Workers.__new__(m.Workers)
                w.active, w.key = PROFILE, 'fixture'

                def prop(unit, key):
                    if unit != m.MOE_UNIT:
                        return 'inactive'
                    return {'ActiveState': 'active', 'ExecStart': str(root / 'scripts/serve_router_moe.py'),
                            'InvocationID': 'owned'}.get(key, '')
                with patch.object(m, 'ROOT', root), patch.object(m, 'unit_property', side_effect=prop), \
                        patch.object(m.OPENER, 'open', return_value=io.BytesIO(text.encode())) as api, \
                        patch.object(m.subprocess, 'run') as stop:
                    with self.assertRaises(m.RouterError) as e:
                        w.stop_owned()
                    self.assertEqual(e.exception.code, code)
                    self.assertTrue(api.call_args.args[0].full_url.endswith('/metrics'))
                    stop.assert_not_called()

    def test_switch_waits_for_queued_llamacpp_requests(self):
        with tempfile.TemporaryDirectory() as tmp:
            w = m.Workers.__new__(m.Workers)
            w.active, w.key = PROFILE, 'fixture'
            w.wait_native_idle = lambda progress: None
            w.detect = lambda: None
            progress, stopped = [], []

            class Done(Exception):
                pass

            def stop(**kw):
                stopped.append(True)
                raise Done()
            w.stop_owned = stop
            responses = [io.BytesIO(gauges(0, n).encode()) for n in (1, 0)]
            with patch.object(m, 'ROOT', Path(tmp)), patch.object(m.OPENER, 'open', side_effect=responses) as api, \
                    patch.object(m.time, 'sleep') as sleep, self.assertRaises(Done):
                w.start('next', lambda: progress.append(True))
            self.assertTrue(all(call.args[0].full_url.endswith('/metrics') for call in api.call_args_list))
            self.assertEqual((len(progress), len(stopped), api.call_count), (1, 1, 2))
            sleep.assert_called_once_with(1)

    def test_placement_proof_needs_context_and_required_lines(self):
        drafter = (r"adding speculative implementation 'draft-dflash2'",)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'engine.log'
            p.write_bytes(b"token: \xc4\xff\nsrv load_model: initializing, n_slots = 1, n_ctx_slot = 65536\n"
                          b"adding speculative implementation 'draft-dflash2'\n")
            self.assertTrue(worker.native_placement_proof(p, 65536, drafter))
            self.assertFalse(worker.native_placement_proof(p, 6553, drafter))
            self.assertFalse(worker.native_placement_proof(p, 65536, (r"'draft-mtp'",)))
            p.write_bytes(b'n_ctx_slot = 65536\n')
            self.assertTrue(worker.native_placement_proof(p, 65536))
            self.assertFalse(worker.native_placement_proof(p, 65536, drafter))

    def test_key_permissions_and_empty_keys_fail_before_launch(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'key'
            p.write_text('fixture')
            p.chmod(0o600)
            self.assertEqual(worker.read_private_key(p), 'fixture')
            p.chmod(0o644)
            with self.assertRaises(RuntimeError):
                worker.read_private_key(p)
            p.chmod(0o600)
            p.write_text('  ')
            with self.assertRaises(RuntimeError):
                worker.read_private_key(p)


if __name__ == '__main__':
    unittest.main()
