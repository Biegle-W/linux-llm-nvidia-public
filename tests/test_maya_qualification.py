import json
from pathlib import Path
import sys
import unittest
import tempfile
from daily_engine_update import Updater
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from update_native_builders import build_registered_test_executables

class MayaQualificationBuildTests(unittest.TestCase):
    def test_cuda_mmq_reference_preserves_hip_and_older_devices(self):
        from update_native_builders import configure_maya_mmq_reference
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src = root / 'tests/glm_dsa/glmd_mmq_ids_test.cu'
            src.parent.mkdir(parents=True)
            hip = '#if defined(MAYA_USE_HIP)\n    // HIP; CUDA builds keep the V100 (dp4a) model\n    select_hip();\n'
            src.write_text(hip + '#endif\n    for (int t = 0; t < 64; ++t) {\n')
            self.assertTrue(configure_maya_mmq_reference(root))
            result = src.read_text()
            self.assertIn('select_hip();\n#else', result)
            self.assertIn('props.major * 10 + props.minor >= 75', result)
            self.assertFalse(configure_maya_mmq_reference(root))
            self.assertEqual(result, src.read_text())
            src.write_text(hip + '#endif\n')
            with self.assertRaisesRegex(RuntimeError, 'Review changed'):
                configure_maya_mmq_reference(root)

    def test_missing_registered_tests_are_built_without_skipping_present_tests(self):
        listing={'tests':[{'name':'cpu_missing'},{'name':'gpu_present','command':['/build/gpu_present']},{'name':'cpu_missing'}]}
        with patch('update_native_builders.subprocess.check_output',return_value=json.dumps(listing)), patch('update_builders.run') as run:
            self.assertEqual(build_registered_test_executables(Path('/build'),Path('/log'),{}),['cpu_missing'])
            self.assertEqual(run.call_args.args[0],['cmake','--build',Path('/build'),'--parallel','2','--target','cpu_missing'])
    def test_no_missing_targets_does_not_rebuild(self):
        with patch('update_native_builders.subprocess.check_output',return_value=json.dumps({'tests':[{'name':'ok','command':['/build/ok']}]})),patch('update_builders.run') as run:
            self.assertEqual(build_registered_test_executables(Path('/build'),Path('/log'),{}),[])
            run.assert_not_called()
    def test_invalid_missing_target_fails_closed(self):
        with patch('update_native_builders.subprocess.check_output',return_value=json.dumps({'tests':[{'name':'--target'}]})),patch('update_builders.run') as run:
            with self.assertRaises(RuntimeError):build_registered_test_executables(Path('/build'),Path('/log'),{})
            run.assert_not_called()

class LocalResultsTests(unittest.TestCase):
    def test_local_results_never_publish_or_modify_ledger(self):
        with tempfile.TemporaryDirectory() as d:
            u=Updater.__new__(Updater);u.local_only=True;u.run_dir=Path(d)
            with patch('update_publish.publish') as publish:
                u.publish([{'component':'maya','status':'unchanged'}])
                publish.assert_not_called()
            data=json.loads((Path(d)/'report.json').read_text())
            self.assertEqual(data['results'][0]['status'],'unchanged')
            self.assertEqual(sorted(p.name for p in Path(d).iterdir()),['report.json'])
    def test_local_run_refuses_pending_remote_publication(self):
        u=Updater.__new__(Updater);u.local_only=True;u.state={'publication_owned':['docs/x.md']}
        with patch('update_publish.publish') as publish:
            with self.assertRaisesRegex(RuntimeError,'pending remote publication'):u.run(manual=True)
            publish.assert_not_called()

if __name__=='__main__':unittest.main()
