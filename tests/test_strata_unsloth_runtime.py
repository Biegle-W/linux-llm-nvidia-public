"""Reject changed runtime bytes and unqualified Unsloth launch settings."""
import hashlib,json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import strata_unsloth_runtime as rt
from inference_swap_guard import WorkerWatch
from storage_policy import verify_storage
from unittest.mock import patch

class Runtime(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.profile={'id':rt.PROFILE,'engine':'Strata','allocated_context':8192,'selected_settings':{'gpu':[0,1],'experts':6,'cpu_store_decimal_gb':36}}
        names=['engine/strata-dsv41','source/serve/server.py','pack/ds4.txt','pack/tensors.txt','pack/engram.bin','pack/tokenizer/vocab.json','profile-2.00.bin']
        self.hashes={}
        for n in names:
            rel=rt.RUNTIME+'/'+n;p=self.root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b'pinned fixture');self.hashes[rel]=hashlib.sha256(p.read_bytes()).hexdigest()
        self.manifest={'schema':1,'profile':rt.PROFILE,'runtime_directory':rt.RUNTIME,'engine_version':rt.ENGINE_VERSION,'signature_verified':True,'sha256':self.hashes}
        (self.root/'config').mkdir();self.save()
    def save(self):(self.root/'config/deepseek-unsloth-runtime.json').write_text(json.dumps(self.manifest))
    def test_32gb_store_is_bounded(self):
        self.profile['selected_settings']['cpu_store_decimal_gb']=16
        self.assertEqual(rt.build_config(self.profile,self.root/rt.RUNTIME)['env']['DS4_STORE_GB'],'16')
    def test_96gb_store_is_bounded_and_preserves_six_experts(self):
        self.profile['selected_settings']['cpu_store_decimal_gb']=64
        config=rt.build_config(self.profile,self.root/rt.RUNTIME)
        self.assertEqual(config['env']['DS4_STORE_GB'],'64')
        self.assertEqual(config['args'][config['args'].index('--experts')+1],'6')
    def test_pinned_fixture(self):self.assertEqual(rt.verify(self.profile,self.root),self.root/rt.RUNTIME)
    def test_changed_runtime_refused(self):
        (self.root/rt.RUNTIME/'engine/strata-dsv41').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'file/hash'):rt.verify(self.profile,self.root)
    def test_incomplete_manifest_refused(self):
        self.hashes.pop(rt.RUNTIME+'/pack/ds4.txt');self.save()
        with self.assertRaisesRegex(ValueError,'incomplete'):rt.verify(self.profile,self.root)
    def test_missing_trust_evidence_refused(self):
        self.manifest['signature_verified']=False;self.save()
        with self.assertRaisesRegex(ValueError,'identity'):rt.verify(self.profile,self.root)
    def test_symlink_escape_refused(self):
        p=self.root/rt.RUNTIME/'engine/strata-dsv41';p.unlink();outside=self.root/'outside';outside.write_bytes(b'pinned fixture');p.symlink_to(outside)
        with self.assertRaisesRegex(ValueError,'file/hash'):rt.verify(self.profile,self.root)
    def test_config_preserves_context_without_credentials(self):
        c=rt.build_config(self.profile,self.root/rt.RUNTIME);self.assertEqual(c['args'][c['args'].index('--max-context')+1],'8192');self.assertNotIn('api_key',c);self.assertEqual(c['env']['STRATA_DS4_SLOT_DIR'],str(self.root/'data/strata-unsloth/ds4-slots'))
    def test_3060_main_placement_refused(self):
        self.profile['selected_settings']['gpu']=[0,1,2]
        with self.assertRaises(ValueError):rt.build_config(self.profile,self.root/rt.RUNTIME)
    def test_wrong_engine_refused(self):
        self.profile['engine']='Maya'
        with self.assertRaisesRegex(ValueError,'identity'):rt.verify(self.profile,self.root)
    def test_changed_gpu_order_refused_before_config_write(self):
        inventory='0, NVIDIA GeForce RTX 3060\n1, NVIDIA GeForce RTX 3080\n2, NVIDIA GeForce RTX 3080 Ti\n'
        with patch('strata_unsloth_runtime.subprocess.check_output',return_value=inventory):
            with self.assertRaisesRegex(ValueError,'GPU identities/order'):rt.prepare_config(self.profile,self.root)
        self.assertFalse((self.root/'data/router/unsloth-source.json').exists())
    def test_main_pair_only_accepted(self):
        pair='0, NVIDIA GeForce RTX 3080 Ti\n1, NVIDIA GeForce RTX 3080\n'
        with patch('strata_unsloth_runtime.subprocess.check_output',return_value=pair):
            target=rt.prepare_config(self.profile,self.root)
            self.assertEqual(json.loads(target.read_text())['gpu'],[0,1])
        with patch('strata_unsloth_runtime.subprocess.check_output',return_value=pair+'2, NVIDIA GeForce RTX 3060\n'):
            with self.assertRaisesRegex(ValueError,'GPU identities/order'):rt.prepare_config(self.profile,self.root)
    def test_missing_or_reindexed_main_pair_refused(self):
        for inventory in ['0, NVIDIA GeForce RTX 3080 Ti\n','1, NVIDIA GeForce RTX 3080 Ti\n0, NVIDIA GeForce RTX 3080\n']:
            with patch('strata_unsloth_runtime.subprocess.check_output',return_value=inventory):
                with self.assertRaisesRegex(ValueError,'GPU identities/order'):rt.prepare_config(self.profile,self.root)
    def test_guard_policy_bounded(self):
        g=WorkerWatch('/unused',rt.PROFILE,'fixture').guard
        self.assertEqual((g.write_limit,g.combined_limit,g.pressure_limit),(128,160,15))

class SharedStorage(unittest.TestCase):
    def setUp(self):
        from profile_catalog import get_profile
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.profiles = [get_profile(name) for name in (rt.PROFILE, 'deepseek-maya')]
        storage = self.profiles[0]['storage']
        self.assertEqual(storage, self.profiles[1]['storage'])
        self.assertEqual(len(storage['file_transports']), 5)
        self.assertEqual(set(storage['file_transports'].values()), {'nvme'})
        folder = self.root / storage['checkpoint_directory']
        folder.mkdir(parents=True)
        for name in storage['file_transports']:
            (folder / name).write_bytes(b'fixture')

    def verify(self, last_device, last_transport='nvme', error=None):
        for profile in self.profiles:
            replies = ['/dev/core', 'disk nvme'] + ['/dev/core'] * 3 + [last_device, 'disk ' + last_transport]
            with self.subTest(profile=profile['id']), patch('storage_policy.subprocess.check_output', side_effect=replies):
                if error:
                    with self.assertRaisesRegex(RuntimeError, error):
                        verify_storage(profile, self.root)
                else:
                    self.assertEqual(verify_storage(profile, self.root)['weight_files'], 5)

    def test_deepseek_engines_must_share_checkpoint(self):
        from profile_catalog import validate_catalog
        self.profiles[1]['storage']['checkpoint_directory'] = 'other'
        with self.assertRaisesRegex(ValueError, 'share one checkpoint'):
            validate_catalog({'schema': 1, 'profiles': self.profiles})

    def test_registry_rejects_old_split(self):
        from profile_catalog import validate_catalog
        files = self.profiles[0]['storage']['file_transports']
        files[max(files)] = 'sata'
        with self.assertRaisesRegex(ValueError, 'five NVMe shards'):
            validate_catalog({'schema': 1, 'profiles': self.profiles})

    def test_all_five_shards_on_one_nvme(self):
        self.verify('/dev/core')

    def test_engram_on_sata_refused(self):
        self.verify('/dev/other', 'sata', 'requires nvme')

    def test_second_nvme_refused(self):
        self.verify('/dev/other', error='one NVMe device')

    def test_missing_shard_policy_refused(self):
        self.profiles[0]['storage']['file_transports'].popitem()
        with self.assertRaisesRegex(RuntimeError, 'explicit per-file'):
            verify_storage(self.profiles[0], self.root)


if __name__ == '__main__':
    unittest.main()
