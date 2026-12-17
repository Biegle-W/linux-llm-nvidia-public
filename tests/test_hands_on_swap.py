"""A hands-on swap survives its own after-check, an orphaned one is restored, and commit never passes an undone swap.

December 11, 2026: `engine_update.py swap` put Maya 1.2.11 in, the after-check (`--smoke-current`) started the
updater's recovery, which saw a pending swap with a dead owner and rolled it back a second later; `commit` then
reported success. Everything here runs in a temporary install root: no GPU, no router, no production path.
"""
import json
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'network'))

import daily_engine_update
import engine_update
from update_transaction import Transaction, boot_id, hands_on_live, sha


class ScratchInstall:
    """A small install root: one engine binary, one config file and one runtime folder, with a staged candidate."""

    def __init__(self, root):
        self.root = Path(root)
        (self.root / 'data/daily-update').mkdir(parents=True)
        (self.root / 'config').mkdir()
        self.binary = self.root / 'runtimes/engine/maya'; self.binary.parent.mkdir(parents=True); self.binary.write_bytes(b'engine 1.2.9')
        self.config = self.root / 'config/maya-runtime.json'; self.config.write_text('{"source_commit": "old"}\n')
        self.tree = self.root / 'runtimes/project'; self.tree.mkdir(); (self.tree / 'VERSION').write_text('1.2.9\n')
        stage = self.root / 'runtimes/manual/v1.2.11'; (stage / 'source').mkdir(parents=True)
        (stage / 'source/VERSION').write_text('1.2.11\n')
        (stage / 'maya').write_bytes(b'engine 1.2.11'); (stage / 'maya-runtime.json').write_text('{"source_commit": "new"}\n')
        self.receipt = stage / 'build-receipt.json'
        self.receipt.write_text(json.dumps({
            'component': 'maya', 'revision': 'f' * 40,
            'files': [{'target': str(self.binary), 'candidate': str(stage / 'maya'), 'sha256': sha(stage / 'maya'), 'expected_old_sha256': sha(self.binary)},
                      {'target': str(self.config), 'candidate': str(stage / 'maya-runtime.json'), 'sha256': sha(stage / 'maya-runtime.json'), 'expected_old_sha256': sha(self.config)}],
            'directories': [{'target': str(self.tree), 'candidate': str(stage / 'source')}]}))
        self.tx = self.root / 'data/update/tx'
        self.state_path = self.root / 'data/daily-update/state.json'

    def swap(self, **kwargs):
        return engine_update.apply_swap(self.root, self.receipt, self.tx, check_live=False, **kwargs)

    def state(self):
        return json.loads(self.state_path.read_text())

    def installed(self):
        return self.binary.read_bytes(), json.loads(self.config.read_text())['source_commit'], (self.tree / 'VERSION').read_text().strip()

    def updater(self):
        """The updater as `--smoke-current` and the recover service build it, on this root, without a router."""
        u = daily_engine_update.Updater.__new__(daily_engine_update.Updater)
        u.root = self.root; u.base = self.root / 'data/daily-update'; u.state_path = self.state_path
        u.state = self.state(); u.reservation = self.root / 'data/GPU-LOCK'
        u.owner = {'owner': 'nvidia-daily-update', 'pid': 1, 'start_ticks': '1', 'nonce': 'c' * 48}
        u.manager = Mock(); u.stop_worker = Mock(); u.clear_recovery_latch = Mock()
        u.policy = {'components': [{'id': 'maya', 'profiles': ['glm-maya', 'deepseek-maya']}]}
        return u


NEW = (b'engine 1.2.11', 'new', '1.2.11')
OLD = (b'engine 1.2.9', 'old', '1.2.9')


class NewRuntimeTests(unittest.TestCase):
    def test_new_directory_commit_and_rollback(self):
        for commit in (True, False):
            with tempfile.TemporaryDirectory() as tmp:
                install = ScratchInstall(tmp)
                install.tree.rename(install.tree.with_name('old'))
                install.swap()
                tx = Transaction(install.tx / 'transaction.json')
                self.assertEqual(tx.installed_mismatches(), [])
                if commit:
                    tx.commit()
                    self.assertTrue(install.tree.is_dir())
                else:
                    tx.rollback()
                    self.assertFalse(install.tree.exists())
                    self.assertTrue((install.receipt.parent / 'source').is_dir())

    def test_integrity_under_reservation(self):
        for group in ('protected_files', 'artifacts'):
            with tempfile.TemporaryDirectory() as tmp:
                install = ScratchInstall(tmp)
                receipt = json.loads(install.receipt.read_text())
                receipt[group] = [{'path': str(install.config), 'sha256': 'invalid'}]
                install.receipt.write_text(json.dumps(receipt))
                with self.assertRaisesRegex(RuntimeError, group):
                    install.swap()
                self.assertFalse((install.root / 'data/GPU-LOCK').exists())
                self.assertEqual(install.binary.read_bytes(), b'engine 1.2.9')


class HandsOnSwapTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.install = ScratchInstall(self.temp.name)

    def recover(self, updater):
        with patch('daily_engine_update.owner_valid', return_value=False), \
                patch('profile_catalog.get_profile', side_effect=lambda name: {'id': name}), \
                patch('daily_engine_update.ShortQualification') as smoke:
            updater.recover()
        return smoke

    def test_after_check_recovery_leaves_the_swap_of_a_live_run_in_place(self):
        # The December 11 sequence: swap, then the after-check starts the updater, whose first step is recovery.
        self.install.swap()
        self.assertEqual(self.install.installed(), NEW)
        self.assertTrue(hands_on_live(self.install.state()['pending']))
        updater = self.install.updater()
        smoke = self.recover(updater)
        self.assertEqual(self.install.installed(), NEW)                 # the swap survived
        smoke.assert_not_called(); updater.stop_worker.assert_not_called()
        self.assertIn('pending', self.install.state())
        self.assertFalse((self.install.root / 'data/GPU-LOCK').exists())
        self.assertEqual(Transaction(self.install.tx / 'transaction.json').data['phase'], 'prepared')
        # ... and the commit that follows the checks really promotes what is installed.
        self.assertEqual(engine_update.commit_swap(self.install.root, self.install.tx)['status'], 'committed')
        self.assertEqual(self.install.installed(), NEW)
        self.assertNotIn('pending', self.install.state())

    def test_recovery_also_clears_a_stale_reservation_without_touching_the_live_swap(self):
        self.install.swap()
        stale = {'owner': 'nvidia-daily-update', 'pid': 999999, 'start_ticks': '1', 'nonce': 'd' * 48}
        state = self.install.state(); state['reservation_owner'] = stale; self.install.state_path.write_text(json.dumps(state))
        (self.install.root / 'data/GPU-LOCK').write_text(json.dumps(stale))
        self.recover(self.install.updater())
        self.assertEqual(self.install.installed(), NEW)
        state = self.install.state()
        self.assertIn('pending', state); self.assertNotIn('reservation_owner', state)
        self.assertFalse((self.install.root / 'data/GPU-LOCK').exists())

    def test_swap_orphaned_by_a_reboot_is_rolled_back_and_production_checked(self):
        self.install.swap()
        state = self.install.state(); state['pending']['hands_on']['boot_id'] = 'another-boot'
        self.install.state_path.write_text(json.dumps(state))
        updater = self.install.updater()
        smoke = self.recover(updater)
        self.assertEqual(self.install.installed(), OLD)
        self.assertEqual(smoke.return_value.run.call_count, 2)          # both profiles of the component
        self.assertTrue(all(call.kwargs['recovery'] for call in smoke.call_args_list))
        self.assertNotIn('pending', self.install.state())
        self.assertFalse((self.install.root / 'data/GPU-LOCK').exists())
        self.assertTrue((self.install.root / 'runtimes/project.rejected-tx').is_dir())   # the candidate is kept aside

    def test_swap_whose_lease_ran_out_is_rolled_back(self):
        self.install.swap(lease_hours=1)
        self.assertFalse(hands_on_live(self.install.state()['pending'], now=time.time() + 3601))
        state = self.install.state(); state['pending']['hands_on']['lease_until'] = time.time() - 1
        self.install.state_path.write_text(json.dumps(state))
        self.recover(self.install.updater())
        self.assertEqual(self.install.installed(), OLD)
        self.assertNotIn('pending', self.install.state())

    def test_pending_without_a_hands_on_mark_is_recovered_as_before(self):
        self.install.swap()
        state = self.install.state(); state['pending'].pop('hands_on'); self.install.state_path.write_text(json.dumps(state))
        self.recover(self.install.updater())
        self.assertEqual(self.install.installed(), OLD)

    def test_commit_fails_on_a_swap_that_recovery_undid(self):
        self.install.swap()
        Transaction(self.install.tx / 'transaction.json').rollback()     # what recovery did on December 11
        self.assertEqual(self.install.installed(), OLD)
        with self.assertRaisesRegex(RuntimeError, 'Nothing to commit: this transaction is rolled-back'):
            engine_update.commit_swap(self.install.root, self.install.tx)
        self.assertEqual(Transaction(self.install.tx / 'transaction.json').data['phase'], 'rolled-back')

    def test_commit_fails_when_an_installed_file_does_not_match_the_staged_hash(self):
        self.install.swap()
        self.install.binary.write_bytes(b'engine 1.2.9')                 # the old binary is back, the journal still says prepared
        with self.assertRaisesRegex(RuntimeError, 'production does not match the swap: file is not the installed candidate'):
            engine_update.commit_swap(self.install.root, self.install.tx)
        self.assertEqual(Transaction(self.install.tx / 'transaction.json').data['phase'], 'prepared')
        self.assertIn('pending', self.install.state())                   # still provisional: roll back or repair

    def test_commit_fails_when_the_installed_tree_is_not_the_staged_one(self):
        self.install.swap()
        tree = self.install.tree
        tree.rename(tree.with_name('project.moved')); tree.with_name('project.before-tx').rename(tree)
        with self.assertRaisesRegex(RuntimeError, 'directory swap is not in place'):
            engine_update.commit_swap(self.install.root, self.install.tx)
        other = tree.with_name('project.other'); other.mkdir()
        tree.rename(tree.with_name('project.before-tx')); other.rename(tree)
        with self.assertRaisesRegex(RuntimeError, 'directory is not the installed candidate'):
            engine_update.commit_swap(self.install.root, self.install.tx)

    def test_second_commit_is_a_no_op_and_a_second_swap_needs_the_first_one_settled(self):
        self.install.swap()
        with self.assertRaisesRegex(RuntimeError, 'Another provisional update is pending'):
            engine_update.apply_swap(self.install.root, self.install.receipt, self.install.root / 'data/update/tx2', check_live=False)
        engine_update.commit_swap(self.install.root, self.install.tx)
        self.assertEqual(engine_update.commit_swap(self.install.root, self.install.tx)['status'], 'committed')
        self.assertEqual(self.install.installed(), NEW)

    def test_rollback_command_restores_production_and_clears_the_mark(self):
        self.install.swap()
        engine_update.rollback_swap(self.install.root, self.install.tx, check_live=False)
        self.assertEqual(self.install.installed(), OLD)
        self.assertNotIn('pending', self.install.state())

    def test_scheduled_run_refuses_to_start_over_a_live_hands_on_swap(self):
        self.install.swap()
        updater = self.install.updater(); updater.resume_publication = Mock(return_value=True)
        with patch('daily_engine_update.owner_valid', return_value=False):
            with self.assertRaisesRegex(RuntimeError, 'hands-on provisional update is in progress'):
                updater.run(manual=True)
        self.assertEqual(self.install.installed(), NEW)

    def test_hands_on_mark_is_bound_to_this_boot_and_its_lease(self):
        mark = {'hands_on': {'boot_id': boot_id(), 'lease_until': time.time() + 60}}
        self.assertTrue(hands_on_live(mark))
        self.assertFalse(hands_on_live(mark, boot='another-boot'))
        self.assertFalse(hands_on_live(mark, now=time.time() + 61))
        for bad in (None, {}, {'hands_on': True}, {'hands_on': {'boot_id': boot_id()}}, {'hands_on': {'boot_id': boot_id(), 'lease_until': 'x'}}):
            self.assertFalse(hands_on_live(bad))


if __name__ == '__main__':
    unittest.main()
