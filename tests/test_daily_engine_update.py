"""No-GPU promotion, durable rollback and reservation regressions."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from update_policy import compare_short
from update_transaction import Transaction, write_json
from daily_update_owner import allowed_reservation, owner_valid


def short_good():
    return {'qualification':'short-dsh-v1','profile':'test','context':32768,'fixture_sha256':'fixed','settings_sha256':'settings','hardware_sha256':'hardware','prompt_tokens':6000,'output_tokens':40,'cached_tokens':0,'prefill_tps':100,'decode_tps':50,'ttft_s':2,'checks':dict.fromkeys(['tool','tool_result','followup','unload'],True),'resources_passed':True,'telemetry_samples':2}


class PromotionTests(unittest.TestCase):
    def test_short_policy_promotes_small_slowdown_and_rejects_severe_or_broken(self):
        baseline=short_good(); candidate=short_good(); candidate.update(prefill_tps=80,decode_tps=40,ttft_s=3)
        res=compare_short(baseline,candidate)
        self.assertTrue(res['passed']); self.assertTrue(res['warnings'])
        candidate['decode_tps']=24.9
        res=compare_short(baseline,candidate)
        self.assertFalse(res['passed']); self.assertTrue(res['speed_only_failure'])
        bad=short_good(); bad['cached_tokens']=None
        self.assertFalse(compare_short(baseline,bad)['passed'])


class TransactionTests(unittest.TestCase):
    def test_process_restart_rolls_back_provisional_files_and_mode(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);target=root/'runtime';target.write_bytes(b'old');target.chmod(0o755)
            candidate=root/'candidate';candidate.write_bytes(b'new');journal=root/'transaction.json'
            t=Transaction(journal);t.begin('test','rev',{});t.file(target,candidate)
            self.assertEqual(target.read_bytes(),b'new')
            Transaction(journal).rollback();self.assertEqual(target.read_bytes(),b'old')
            self.assertEqual(target.stat().st_mode & 0o777,0o755)

    def test_distinct_journals_cannot_overwrite_a_shared_preimage_slot(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);first=root/'first';first.write_bytes(b'original-first');second=root/'second';second.write_bytes(b'original-second');candidate=root/'candidate';candidate.write_bytes(b'new')
            transaction=Transaction(root/'first.json');transaction.begin('first','rev',{});transaction.file(first,candidate);transaction.commit()
            next_transaction=Transaction(root/'second.json');next_transaction.begin('second','rev',{})
            with self.assertRaisesRegex(RuntimeError,'Preimage slot already exists'):next_transaction.file(second,candidate)
            self.assertEqual((root/'preimages/0').read_bytes(),b'original-first');self.assertEqual(second.read_bytes(),b'original-second')

    def test_committed_candidate_is_not_rolled_back_on_restart(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);target=root/'runtime';target.write_bytes(b'old');candidate=root/'candidate';candidate.write_bytes(b'new')
            t=Transaction(root/'wal.json');t.begin('test','rev',{});t.file(target,candidate);t.commit()
            Transaction(root/'wal.json').rollback();self.assertEqual(target.read_bytes(),b'new')

    def test_directory_swap_restores_original_and_retains_rejected_candidate(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);target=root/'production';target.mkdir();(target/'version').write_text('old')
            candidate=root/'candidate';candidate.mkdir();(candidate/'version').write_text('new')
            t=Transaction(root/'job'/'wal.json');t.begin('test','rev',{});t.directory(target,candidate)
            Transaction(root/'job'/'wal.json').rollback();self.assertEqual((target/'version').read_text(),'old')
            self.assertEqual((root/'production.rejected-job'/'version').read_text(),'new')

    def test_recovery_after_first_directory_rename(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);target=root/'production';target.mkdir();(target/'version').write_text('old')
            backup=root/'backup';os.rename(target,backup)
            journal=root/'wal.json';write_json(journal,{'phase':'prepared','actions':[{'kind':'directory','target':str(target),'backup':str(backup),'candidate':str(root/'candidate')}]})
            Transaction(journal).rollback();self.assertEqual((target/'version').read_text(),'old')

    def test_external_runtime_edits_and_bad_preimages_are_preserved(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);target=root/'runtime';target.write_bytes(b'old');candidate=root/'candidate';candidate.write_bytes(b'new')
            t=Transaction(root/'wal.json');t.begin('test','rev',{});t.file(target,candidate);target.write_bytes(b'external')
            with self.assertRaisesRegex(RuntimeError,'External'): t.rollback()
            self.assertEqual(target.read_bytes(),b'external')


class ReservationTests(unittest.TestCase):
    def test_foreign_or_changed_reservation_is_never_authorized(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/'GPU-LOCK';owner={'owner':'nvidia-daily-update','nonce':'a'*48,'pid':123,'start_ticks':'1'}
            p.write_text(json.dumps({'owner':'other'}))
            with patch('daily_update_owner.owner_valid',return_value=True):
                self.assertFalse(allowed_reservation(p,owner));p.write_text(json.dumps(owner));self.assertTrue(allowed_reservation(p,owner))
                self.assertFalse(allowed_reservation(p,dict(owner,nonce='b'*48)))
            self.assertFalse(owner_valid(owner));self.assertFalse(owner_valid({'owner':'other'}))

    def test_actual_python_test_process_is_not_a_daily_updater(self):
        ticks=(Path('/proc')/str(os.getpid())/'stat').read_text().split(') ',1)[1].split()[19]
        self.assertFalse(owner_valid({'owner':'nvidia-daily-update','nonce':'a'*48,'pid':os.getpid(),'start_ticks':ticks}))



class UpdaterIntegrationTests(unittest.TestCase):
    def prepare(self,root):
        from daily_engine_update import Updater
        from unittest.mock import Mock
        u=Updater.__new__(Updater);u.root=root;u.run_dir=root/'run';u.run_dir.mkdir();u.state_path=root/'state.json';u.state={'rejected':{}};u.owner={'owner':'test'}
        u.manager=Mock();u.clear_own_latch=Mock();u.policy={'components':[]}
        (root/'config').mkdir();write_json(root/'config/daily-update-versions.json',{'test':{'source_commit':'old'}})
        target=root/'production';target.write_bytes(b'old');candidate=root/'candidate';candidate.write_bytes(b'new')
        from update_transaction import sha
        receipt={'files':[{'target':str(target),'candidate':str(candidate),'sha256':sha(candidate)}],'directories':[]}
        component={'id':'test','profiles':['test']}
        return u,target,receipt,component

    def test_overlapping_receipt_is_rejected_before_baseline_or_mutation(self):
        from unittest.mock import Mock
        with tempfile.TemporaryDirectory()as temp:
            root=Path(temp);u,target,receipt,component=self.prepare(root)
            bundle=root/'bundle';bundle.mkdir();nested=bundle/'engine';nested.write_bytes(b'original')
            replacement=root/'replacement-bundle';replacement.mkdir();(replacement/'engine').write_bytes(b'new-directory')
            receipt['files'][0]['target']=str(nested)
            receipt['directories']=[{'target':str(bundle),'candidate':str(replacement)}]
            u.qualify=Mock()
            with patch('daily_engine_update.kernel_tests')as kernels:
                with self.assertRaisesRegex(RuntimeError,'overlaps'):u.process(component,'revision',receipt)
            u.qualify.assert_not_called();kernels.assert_not_called()
            self.assertEqual(nested.read_bytes(),b'original');self.assertTrue(replacement.is_dir())
            self.assertNotIn('pending',u.state);self.assertEqual(list((root/'run').rglob('transaction.json')),[])

    def test_success_commits_only_after_all_gates_and_updates_version(self):
        from unittest.mock import Mock
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);u,target,receipt,component=self.prepare(root)
            u.qualify=Mock(side_effect=[{'test':short_good()},{'test':short_good()}])
            with patch('daily_engine_update.kernel_tests'):
                result=u.process(component,'new-revision',receipt)
            self.assertEqual(result['status'],'promoted');self.assertEqual(target.read_bytes(),b'new')
            self.assertNotIn('pending',u.state)
            self.assertEqual(json.loads((root/'config/daily-update-versions.json').read_text())['test']['source_commit'],'new-revision')
            self.assertEqual(json.loads(next((root/'run/test').glob('activation-*/transaction.json')).read_text())['phase'],'committed')

    def test_failed_candidate_is_restored_and_smoked_before_pending_clears(self):
        from unittest.mock import Mock
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);u,target,receipt,component=self.prepare(root);bad=short_good();bad['checks']['tool']=False
            u.qualify=Mock(side_effect=[{'test':short_good()},{'test':bad}])
            with patch('daily_engine_update.kernel_tests'),patch('profile_catalog.get_profile',return_value={'id':'test'}),patch('daily_engine_update.ShortQualification') as q:
                with self.assertRaisesRegex(RuntimeError,'paired'):u.process(component,'bad-revision',receipt)
                q.return_value.run.assert_called_once()
            self.assertEqual(target.read_bytes(),b'old');self.assertNotIn('pending',u.state)
            self.assertEqual(json.loads((root/'config/daily-update-versions.json').read_text())['test']['source_commit'],'old')

    def test_failed_production_does_not_install_or_blacklist_upstream(self):
        from unittest.mock import Mock
        from daily_engine_update import BaselineFailed
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);u,target,receipt,component=self.prepare(root);u.qualify=Mock(side_effect=RuntimeError('baseline failed'))
            with self.assertRaises(BaselineFailed):u.process(component,'new-revision',receipt)
            self.assertEqual(target.read_bytes(),b'old');self.assertNotIn('pending',u.state);self.assertEqual(u.state['rejected'],{})
            from daily_engine_update import Interrupted
            u.qualify=Mock(side_effect=Interrupted('terminal closed during baseline'))
            with self.assertRaises(Interrupted):u.process(component,'new-revision',receipt)
            self.assertEqual(target.read_bytes(),b'old');self.assertNotIn('pending',u.state)

    def test_interrupt_rolls_back_provisional_runtime(self):
        from unittest.mock import Mock
        from daily_engine_update import Interrupted
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);u,target,receipt,component=self.prepare(root);u.qualify=Mock(side_effect=[{'test':short_good()},Interrupted('stop')])
            with patch('daily_engine_update.kernel_tests'),patch('profile_catalog.get_profile',return_value={'id':'test'}),patch('daily_engine_update.ShortQualification'):
                with self.assertRaises(Interrupted):u.process(component,'new-revision',receipt)
            self.assertEqual(target.read_bytes(),b'old');self.assertNotIn('pending',u.state)

    def test_terminal_hangup_rolls_back_and_checks_restored_production(self):
        import signal
        from daily_engine_update import Interrupted,install_interrupt_handlers
        with tempfile.TemporaryDirectory()as temp:
            root=Path(temp);u,target,receipt,component=self.prepare(root)
            def hangup():os.kill(os.getpid(),signal.SIGHUP)
            def qualify(component,label):
                if label=='production':return {'test':short_good()}
                hangup()
            u.qualify=qualify
            previous=install_interrupt_handlers()
            try:
                with patch('daily_engine_update.kernel_tests'),patch('profile_catalog.get_profile',return_value={'id':'test'}),patch('daily_engine_update.ShortQualification')as restored:
                    with self.assertRaises(Interrupted):u.process(component,'new-revision',receipt)
                    restored.return_value.run.assert_called_once()
                    self.assertTrue(restored.call_args.kwargs['recovery'])
            finally:
                for sig,handler in previous.items():signal.signal(sig,handler)
            self.assertEqual(target.read_bytes(),b'old');self.assertNotIn('pending',u.state)
            journal=next((root/'run/test').glob('activation-*/transaction.json'))
            self.assertEqual(json.loads(journal.read_text())['phase'],'rolled-back')

    def test_publication_includes_only_the_promoted_runtime_manifests(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);u,_,_,_=self.prepare(root);(root/'docs').mkdir()
            (root/'docs/DAILY-ENGINE-UPDATES.md').write_text('# Updates\n')
            rows=[{'component':'sglang','status':'promoted','revision':'a'*40},
                  {'component':'maya-deepseek','status':'rejected-production-preserved','revision':'b'*40}]
            with patch('update_publish.publish') as publish:
                u.publish(rows)
                self.assertEqual(publish.call_args.args[1],['docs/DAILY-ENGINE-UPDATES.md','config/daily-update-versions.json','config/sglang-runtime.json'])

    def test_deferred_publication_is_a_warning_and_resumes_next_run(self):
        import contextlib,io
        from update_publish import PublicationDeferred
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);u,_,_,_=self.prepare(root);(root/'docs').mkdir()
            (root/'docs/DAILY-ENGINE-UPDATES.md').write_text('# Updates\n')
            rows=[{'component':'sglang','status':'unchanged','revision':'a'*40}]
            err=io.StringIO()
            with patch('update_publish.publish',side_effect=PublicationDeferred('Unrelated unpublished files preserved; push deferred')),contextlib.redirect_stderr(err):
                u.publish(rows)  # no exception: the run succeeds
            self.assertIn('WARNING: publication deferred',err.getvalue())
            saved=json.loads(u.state_path.read_text())
            self.assertIn('docs/DAILY-ENGINE-UPDATES.md',saved['publication_owned'])  # retried next run
            self.assertEqual(saved['last_deferral']['stage'],'publication')
            with patch('update_publish.publish'):
                u.publish(rows)
            saved=json.loads(u.state_path.read_text())
            self.assertNotIn('publication_owned',saved);self.assertNotIn('last_deferral',saved)

    def test_held_pending_publication_skips_engine_work_and_escalates(self):
        import contextlib,io
        from update_publish import PublicationDeferred
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);u,_,_,_=self.prepare(root)
            u.state.update(publication_owned=['docs/DAILY-ENGINE-UPDATES.md'],publication_hashes={})
            held=PublicationDeferred('Unrelated unpublished files preserved; push deferred')
            with patch('update_publish.publish',side_effect=held),patch('update_publish.git',return_value='')as git,contextlib.redirect_stderr(io.StringIO()):
                self.assertFalse(u.resume_publication());self.assertFalse(u.resume_publication())
                git.assert_not_called()  # engine work never starts behind a held push
                with self.assertRaisesRegex(RuntimeError,'held for 3 runs in a row'):u.resume_publication()
            saved=json.loads(u.state_path.read_text())
            self.assertEqual(saved['publication_owned'],['docs/DAILY-ENGINE-UPDATES.md'])
            self.assertEqual((saved['last_deferral']['runs'],saved['last_deferral']['stage']),(3,'pending publication'))

    def test_resumed_publication_clears_the_hold_and_dirty_tree_still_defers(self):
        import contextlib,io
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);u,_,_,_=self.prepare(root)
            u.state.update(publication_owned=['docs/DAILY-ENGINE-UPDATES.md'],publication_hashes={},last_deferral={'stage':'publication','reason':'x','at':'t','first_at':'t','runs':2})
            with patch('update_publish.publish')as publish,patch('update_publish.git',return_value=''):
                self.assertTrue(u.resume_publication())
            publish.assert_called_once()
            saved=json.loads(u.state_path.read_text())
            for key in ('publication_owned','publication_hashes','last_deferral'):self.assertNotIn(key,saved)
            with patch('update_publish.git',return_value=' M scripts/other.py'),contextlib.redirect_stderr(io.StringIO()):
                self.assertFalse(u.resume_publication())
            self.assertEqual(json.loads(u.state_path.read_text())['last_deferral']['stage'],'engine work')

    def test_clean_run_restarts_the_hold_count(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);u,_,_,_=self.prepare(root)
            u.state['last_deferral']={'stage':'engine work','reason':'x','at':'t','first_at':'t','runs':2}
            with patch('update_publish.git',return_value=''):self.assertTrue(u.resume_publication())
            self.assertNotIn('last_deferral',json.loads(u.state_path.read_text()))

    def test_external_edit_to_pending_publication_still_fails(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);u,_,_,_=self.prepare(root);(root/'docs').mkdir();(root/'docs/x.md').write_text('edited')
            u.state.update(publication_owned=['docs/x.md'],publication_hashes={'docs/x.md':'0'*64})
            with patch('update_publish.publish')as publish:
                with self.assertRaisesRegex(RuntimeError,'External publication edit'):u.resume_publication()
            publish.assert_not_called()

    def test_real_publication_errors_still_fail(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);u,_,_,_=self.prepare(root);(root/'docs').mkdir()
            (root/'docs/DAILY-ENGINE-UPDATES.md').write_text('# Updates\n')
            with patch('update_publish.publish',side_effect=RuntimeError('Export byte identity mismatch: x')):
                with self.assertRaisesRegex(RuntimeError,'byte identity'):u.publish([{'component':'sglang','status':'unchanged','revision':'a'*40}])

    def test_normal_router_cannot_bypass_an_updater_reservation(self):
        from unittest.mock import Mock
        import worker_manager
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);(root/'data').mkdir();lock=root/'data/GPU-LOCK';owner={'owner':'nvidia-daily-update','nonce':'a'*48,'pid':1,'start_ticks':'1'};lock.write_text(json.dumps(owner))
            w=worker_manager.Workers.__new__(worker_manager.Workers);w.wait_native_idle=Mock();w.active='test';w.backend_models=Mock(return_value=[{'id':'test'}]);w.detect=Mock(return_value='test');w.touch_activity=Mock()
            with patch.object(worker_manager,'ROOT',root),patch('daily_update_owner.owner_valid',return_value=True):
                with self.assertRaises(worker_manager.RouterError):w.start('test')
                w.start('test',allowed_lock=owner)
                with self.assertRaises(worker_manager.RouterError):w.start('test',allowed_lock=dict(owner,nonce='b'*48))


class RecoveryIntegrationTests(unittest.TestCase):
    prepare=UpdaterIntegrationTests.prepare
    def pending(self,root):
        u,target,receipt,component=self.prepare(root)
        u.base=root/'private';u.base.mkdir();u.reservation=root/'GPU-LOCK'
        old={'owner':'nvidia-daily-update','pid':999999,'start_ticks':'1','nonce':'b'*48}
        u.reservation.write_text(json.dumps(old));u.policy={'components':[component]}
        t=Transaction(root/'provisional'/'transaction.json');t.begin('test','new',old);t.file(target,receipt['files'][0]['candidate'])
        u.state['pending']={'journal':str(t.path),'owner':old};write_json(u.state_path,u.state)
        return u,target,old

    def test_stale_provisional_worker_is_restored_and_smoked_before_release(self):
        with tempfile.TemporaryDirectory() as temp:
            u,target,old=self.pending(Path(temp))
            with patch('daily_engine_update.owner_valid',return_value=False),patch('profile_catalog.get_profile',return_value={'id':'test'}),patch('daily_engine_update.ShortQualification') as q:
                u.recover();q.return_value.run.assert_called_once();self.assertTrue(q.call_args.kwargs['recovery'])
            self.assertEqual(target.read_bytes(),b'old');self.assertFalse(u.reservation.exists());self.assertNotIn('pending',u.state)

    def test_live_updater_and_foreign_reservation_are_preserved(self):
        with tempfile.TemporaryDirectory() as temp:
            u,target,old=self.pending(Path(temp))
            with patch('daily_engine_update.owner_valid',return_value=True):
                with self.assertRaisesRegex(RuntimeError,'existing updater'):u.recover()
            self.assertEqual(target.read_bytes(),b'new')
            u.reservation.write_text(json.dumps({'owner':'other-task'}))
            with patch('daily_engine_update.owner_valid',return_value=False):
                with self.assertRaisesRegex(RuntimeError,'Another reservation'):u.recover()
            self.assertEqual(json.loads(u.reservation.read_text()),{'owner':'other-task'})

    def test_failed_recovery_smoke_keeps_the_reservation(self):
        with tempfile.TemporaryDirectory() as temp:
            u,target,old=self.pending(Path(temp))
            with patch('daily_engine_update.owner_valid',return_value=False),patch('profile_catalog.get_profile',return_value={'id':'test'}),patch('daily_engine_update.ShortQualification') as q:
                q.return_value.run.side_effect=RuntimeError('smoke failed')
                with self.assertRaisesRegex(RuntimeError,'smoke failed'):u.recover()
            self.assertEqual(target.read_bytes(),b'old');self.assertTrue(u.reservation.exists());self.assertIn('pending',u.state)


class NativeCoverageTests(unittest.TestCase):
    def test_native_tests_cover_both_cards_and_reject_skips(self):
        from update_builders import kernel_tests
        from unittest.mock import Mock
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            def completed(command,log,**kwargs):Path(log).write_text('100% tests passed')
            with patch('update_builders.subprocess.check_output',return_value='Test #1: kernel_parity\nTotal Tests: 1'),patch('update_builders.run',side_effect=completed) as run:
                kernel_tests({'ctest':str(root)},root)
                self.assertEqual([c.kwargs['env']['CUDA_VISIBLE_DEVICES'] for c in run.call_args_list],['0','1'])
            def skipped(command,log,**kwargs):Path(log).write_text('***Skipped')
            with patch('update_builders.subprocess.check_output',return_value='Test #1: kernel_parity\nTotal Tests: 1'),patch('update_builders.run',side_effect=skipped):
                with self.assertRaisesRegex(RuntimeError,'skipped'):kernel_tests({'ctest':str(root)},root)

class CommitIdentityTests(unittest.TestCase):
    def test_nightly_commit_overrides_personal_environment_identity(self):
        from update_publish import commit
        with patch.dict(os.environ,{'GIT_AUTHOR_NAME':'personal','GIT_AUTHOR_EMAIL':'personal@example.invalid'}),patch('update_publish.subprocess.run') as run:
            commit(Path('/repository'),'Update',['config/pin.json'])
            env=run.call_args.kwargs['env']
            self.assertEqual(env['GIT_AUTHOR_NAME'],'LLM Maintenance')
            self.assertEqual(env['GIT_COMMITTER_NAME'],'LLM Maintenance')
            self.assertEqual(env['GIT_AUTHOR_EMAIL'],'llm-maintenance@example.invalid')
            self.assertEqual(env['GIT_COMMITTER_EMAIL'],'llm-maintenance@example.invalid')


class MemoryEventTests(unittest.TestCase):
    def test_soft_throttle_does_not_hide_hard_failure_or_missing_counters(self):
        from update_short_qualification import check_memory_events
        self.assertEqual(check_memory_events('high 530\nmax 0\noom 0\noom_kill 0\n')['high'],530)
        for name in ('max','oom','oom_kill'):
            values={'high':530,'max':0,'oom':0,'oom_kill':0};values[name]=1
            with self.assertRaises(RuntimeError):check_memory_events('\n'.join(k+' '+str(v) for k,v in values.items()))
        with self.assertRaises(RuntimeError):check_memory_events('high 0\n')
        with self.assertRaises(ValueError):check_memory_events('high unknown\nmax 0\noom 0\noom_kill 0\n')


class CatalogCoverageTests(unittest.TestCase):
    def fixture(self):
        catalog={'profiles':[{'id':'dense','engine':'HyperQwen-vLLM'}, {'id':'deepseek-unsloth-strata','engine':'Strata','runtime_manifest':'config/deepseek-unsloth-runtime.json'}]}
        policy={'components':[{'profiles':['dense']}], 'pinned_profiles':[{'profile':'deepseek-unsloth-strata','reason':'Independent qualified runtime snapshot'}]}
        return catalog,policy
    def test_pinned_custom_profile_preserves_managed_coverage(self):
        from daily_engine_update import validate_update_coverage
        catalog,policy=self.fixture();validate_update_coverage(catalog,policy)
        policy.pop('pinned_profiles');catalog['profiles'].pop();validate_update_coverage(catalog,policy)
    def test_missing_duplicate_unknown_and_empty_reasons_fail_closed(self):
        from daily_engine_update import validate_update_coverage
        for change in ['missing','duplicate','unknown','reason','managed']:
            catalog,policy=self.fixture()
            if change=='missing':policy['pinned_profiles']=[]
            if change=='duplicate':policy['components'][0]['profiles'].append('deepseek-unsloth-strata')
            if change=='unknown':policy['pinned_profiles'][0]['profile']='unknown'
            if change=='reason':policy['pinned_profiles'][0]['reason']=' '
            if change=='managed':catalog['profiles'][1]['engine']='Maya'
            with self.subTest(change=change),self.assertRaises(RuntimeError):validate_update_coverage(catalog,policy)
    def test_review_catalog_policy_pair_has_complete_coverage(self):
        from daily_engine_update import validate_update_coverage
        root=Path(__file__).resolve().parents[1]
        validate_update_coverage(json.loads((root/'config/maintained-profiles.json').read_text()),json.loads((root/'config/daily-update.json').read_text()))

if __name__=='__main__':unittest.main()

class ShortHarnessPolicy(unittest.TestCase):
    def test_default_short_protocol_is_accepted_and_long_suite_is_separate(self):
        from types import SimpleNamespace
        from daily_engine_update import validate_qualification_policy
        policy={'validation':{'default':'short-actual-harness-tool-call-then-unload','full_context_stress_requires_explicit_user_request':True}}
        validate_qualification_policy(SimpleNamespace(allow_full_context_tests=False),policy)
        with self.assertRaisesRegex(RuntimeError,'separately'):
            validate_qualification_policy(SimpleNamespace(allow_full_context_tests=True),policy)
        with self.assertRaisesRegex(RuntimeError,'short actual DSH'):
            validate_qualification_policy(SimpleNamespace(allow_full_context_tests=False),{'validation':{}})
