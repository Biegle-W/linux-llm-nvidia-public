"""Unit tests for the unified hands-on engine update CLI, hardened guards, and privacy checks."""
import argparse
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'network'))

import engine_update
import router_client
import sync_public
from update_policy import compare_short
from update_transaction import Transaction, sha
import worker_manager


def sample_short():
    return {
        'qualification': 'short-dsh-v1',
        'profile': 'glm-maya',
        'context': 65536,
        'fixture_sha256': 'f',
        'settings_sha256': 's',
        'hardware_sha256': 'h',
        'prompt_tokens': 5700,
        'output_tokens': 40,
        'cached_tokens': 0,
        'prefill_tps': 200.0,
        'decode_tps': 14.0,
        'ttft_s': 28.0,
        'checks': {'tool': True, 'tool_result': True, 'followup': True, 'unload': True},
        'resources_passed': True,
        'telemetry_samples': 5,
    }


class AuditRemediationTests(unittest.TestCase):
    def test_router_client_accepts_both_shared_api_name_and_route_id(self):
        catalog = {'data': [{'id': 'qwen3.8-flash-next-strata', 'route': 'flash-next-strata', 'engine': 'Strata'}]}
        calls = []
        def fake_call(path, body=None):
            calls.append((path, body))
            if path == '/v1/models':
                return catalog
            return {'model': body['model'], 'context_window': 131072}
        with patch.object(router_client, 'call', side_effect=fake_call), \
             patch.object(sys, 'argv', ['router_client.py', '--engine', 'strata', '--model', 'flash-next-strata']):
            router_client.main()
        self.assertEqual(calls[-1], ('/router/select', {'model': 'flash-next-strata'}))

    def test_compare_short_fails_closed_on_missing_or_invalid_cached_tokens(self):
        base = sample_short()
        for bad_ct in (None, '0', -1, True):
            cand = sample_short()
            cand['cached_tokens'] = bad_ct
            cand['decode_tps'] = 1.0  # severe slowdown must not be masked
            res = compare_short(base, cand)
            self.assertFalse(res['passed'], bad_ct)
            self.assertTrue(any('invalid cached_tokens' in r for r in res['reasons']), res)

    def test_transaction_file_rejects_symlinks(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            real = root / 'real.bin'; real.write_bytes(b'old')
            link = root / 'link.bin'; link.symlink_to(real)
            cand = root / 'cand.bin'; cand.write_bytes(b'new')
            tx = Transaction(root / 'tx/transaction.json')
            tx.begin('test', 'rev', {})
            with self.assertRaisesRegex(RuntimeError, 'symlink'):
                tx.file(link, cand)
            self.assertEqual(real.read_bytes(), b'old')

    def test_engine_update_smoke_fails_fast_without_marking_passed(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / 'smoke'
            fail = Mock(returncode=1, stdout='', stderr='boom')
            with patch.object(engine_update.subprocess, 'run', return_value=fail) as run_mock:
                args = argparse.Namespace(label='before', out=str(out), profiles=['flash-next-strata', 'inkling-strata'])
                rc = engine_update.cmd_smoke(args, root=ROOT)
            self.assertEqual(rc, 1)
            self.assertEqual(run_mock.call_count, 1)  # stopped immediately on first failure
            summary = json.loads((out / 'before-summary.json').read_text())
            self.assertFalse(summary['passed'])
            self.assertEqual(summary['failed_profile'], 'flash-next-strata')

    def test_engine_update_transacted_swap_commit_and_rollback(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / 'data/daily-update').mkdir(parents=True)
            target = root / 'runtime.bin'; target.write_bytes(b'old-bin')
            cand = root / 'stage/runtime.bin'; cand.parent.mkdir(); cand.write_bytes(b'new-bin')
            receipt = root / 'stage/build-receipt.json'
            receipt.write_text(json.dumps({
                'component': 'maya', 'revision': 'a' * 40,
                'files': [{'target': str(target), 'candidate': str(cand),
                           'sha256': sha(cand), 'expected_old_sha256': sha(target)}],
                'directories': [],
            }))
            tx_dir = root / 'tx1'
            res = engine_update.apply_swap(root, receipt, tx_dir, check_live=False)
            self.assertEqual(res['status'], 'swapped-provisional')
            self.assertEqual(target.read_bytes(), b'new-bin')
            self.assertFalse((root / 'data/GPU-LOCK').exists())
            state = json.loads((root / 'data/daily-update/state.json').read_text())
            self.assertEqual(state['pending']['journal'], str(tx_dir / 'transaction.json'))
            engine_update.rollback_swap(root, tx_dir, check_live=False)
            self.assertEqual(target.read_bytes(), b'old-bin')
            state = json.loads((root / 'data/daily-update/state.json').read_text())
            self.assertNotIn('pending', state)
            # Now swap again and commit
            tx_dir2 = root / 'tx2'
            engine_update.apply_swap(root, receipt, tx_dir2, check_live=False)
            engine_update.commit_swap(root, tx_dir2)
            self.assertEqual(target.read_bytes(), b'new-bin')
            self.assertNotIn('pending', json.loads((root / 'data/daily-update/state.json').read_text()))

    def test_sync_public_privacy_blocks_sata_paths_tokens_and_private_context(self):
        for bad in ('/run/' + 'media/user/sharedSATA2/file', 'hf_' + 'A' * 24, 'host.example.' + 'ts.net',
                    '-----BEGIN ENCRYPTED ' + 'PRIVATE KEY-----'):
            self.assertIsNotNone(sync_public.BLOCK.search(bad), bad)
        s = '<!-- private-' + 'codex-context:start -->'
        e = '<!-- private-' + 'codex-context:end -->'
        cleaned = sync_public.strip_private_workflow(f'top\n{s}\nsecret1\n{e}\nend\n')
        self.assertNotIn('secret1', cleaned)
        self.assertIn('top', cleaned)
        self.assertIn('end', cleaned)

    def test_idle_tick_stops_native_unloaded_worker(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / 'data/router').mkdir(parents=True)
            w = worker_manager.Workers.__new__(worker_manager.Workers)
            w.key = 'k'; w.active = 'glm-maya'; w.busy = False; w.loading = None
            w.idle_timeout = 600; w.last_activity = 0.0; w.idle_unloading = None
            w._idle_probe = Mock(profile='glm-maya')
            w._idle_probe.phase.return_value = 'unloaded'
            w.stop_owned = Mock()
            with patch.object(worker_manager, 'ROOT', root), \
                 patch.object(worker_manager, 'claim_idle', return_value={'owner': 'idle'}), \
                 patch.object(worker_manager, 'release_idle'):
                self.assertTrue(w.idle_tick(now=700.0, held=True))
            w.stop_owned.assert_called_once()


if __name__ == '__main__':
    unittest.main()
