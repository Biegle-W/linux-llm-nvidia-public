"""One real DSH read/result/follow-up on an exclusively owned guarded worker."""
import hashlib
import json
import secrets
import tempfile
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
from update_transaction import write_json


def check_memory_events(text):
    """Parse cgroup v2 memory.events and fail closed on hard-limit or OOM events."""
    values = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) == 2:
            values[parts[0]] = int(parts[1])
    for key in ('high', 'max', 'oom', 'oom_kill'):
        if key not in values:
            raise RuntimeError('Missing cgroup memory.events counter: ' + key)
    if any(values[key] > 0 for key in ('max', 'oom', 'oom_kill')):
        raise RuntimeError('Hard memory limit or OOM event recorded: ' + json.dumps(values))
    return values


def paging_sample(cgroup):
    """Optional worker counters for diagnosing slow file-backed model reads."""
    try:
        stats = dict(line.split() for line in (cgroup / 'memory.stat').read_text().splitlines())
        return {key: int(stats[key]) for key in ('file', 'pgmajfault', 'workingset_refault_file')}
    except (OSError, KeyError, ValueError):
        return {}


def fingerprint(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def stop_owned_with_retry(manager,owner,timeout=120):
    """Wait only for transient owned-worker states; never bypass ownership."""
    from worker_manager import RouterError
    deadline=time.monotonic()+timeout
    while True:
        try:
            manager.stop_owned(allowed_lock=owner)
            return
        except RouterError as error:
            if error.code not in ('backend_busy','backend_state_unknown','resources_busy') or time.monotonic()>=deadline:
                raise
            time.sleep(2)


class ShortQualification:
    def __init__(self,root,profile,output,manager,owner,*,recovery=False):
        self.root,self.p,self.out=Path(root),profile,Path(output)
        self.manager,self.owner=manager,owner
        self.recovery=recovery
        self.out.mkdir(parents=True,exist_ok=False)
        record=self.out.parents[1]/'fixtures'/(profile['id']+'.json')
        if record.exists():
            self.fixture=Path(json.loads(record.read_text())['directory'])
            if not self.fixture.name.startswith('nvidia-daily-tool-') or self.fixture.parent!=Path('/tmp') or self.fixture.stat().st_uid!=os.getuid():
                raise RuntimeError('Unexpected fixed DSH fixture ownership')
        else:
            # A workspace inside the repository imports AGENTS.md into the model's
            # prompt. Keep the actual tool fixture outside the repository instead.
            self.fixture=Path(tempfile.mkdtemp(prefix='nvidia-daily-tool-',dir='/tmp'))
            proof=self.fixture/'proof.txt';proof.write_text('NVIDIA_TOOL_OK_'+secrets.token_hex(16)+'\n');proof.chmod(0o600)
            write_json(record,{'directory':str(self.fixture)})

    def run_tool(self,command):
        # A terminal may be gone during rollback or ExecStopPost. Verification of
        # restored production must not depend on candidate visibility permission.
        if not self.recovery and sys.stdout.isatty():
            command=[sys.executable,str(self.root/'scripts/visible_terminal.py'),'foreground','--title',
                     'Daily engine short DSH check: '+self.p['id'],'--',*command]
            subprocess.run(command,check=True,timeout=900)
        else:
            if not self.recovery:
                settings=json.loads((self.root/'config/daily-update.json').read_text())
                if settings.get('scheduled_visibility')!='guarded-headless':raise RuntimeError('Headless scheduled qualification is not authorized')
            with (self.out/'coordinator.log').open('w')as log:
                subprocess.run(command,check=True,timeout=900,stdout=log,stderr=subprocess.STDOUT)

    def run(self):
        from daily_update_owner import allowed_reservation
        from worker_manager import unit_property,DENSE_UNIT,MOE_UNIT
        from inference_swap_guard import WorkerWatch
        reservation=self.root/'data/GPU-LOCK'
        if not allowed_reservation(reservation,self.owner,self.root):raise RuntimeError('Missing exact updater reservation')
        errors=[];samples=[];stop=threading.Event();monitor=None
        unit=DENSE_UNIT if self.p['id'].startswith('qwen27b-') else MOE_UNIT
        try:
            self.manager.start(self.p['id'],allowed_lock=self.owner)
            invocation=unit_property(unit,'InvocationID');group=unit_property(unit,'ControlGroup')
            if not invocation or not group.endswith('/'+unit):raise RuntimeError('Wrong updater worker identity')
            cg=Path('/sys/fs/cgroup')/group.lstrip('/')
            key=(self.root/'data/local-api-key').read_text().strip()
            watch=WorkerWatch(cg,self.p['id'],key,latch=False)
            def sample():
                if not allowed_reservation(reservation,self.owner,self.root) or unit_property(unit,'InvocationID')!=invocation:
                    raise RuntimeError('Qualification ownership changed')
                reason=watch.step()
                if reason:raise RuntimeError('Retained worker resource guard: '+reason)
                events=check_memory_events((cg/'memory.events').read_text())
                samples.append({'time':time.time(),'memory_events':events, **paging_sample(cg)})
            sample()
            def observe():
                while not stop.wait(2):
                    try:sample()
                    except Exception as error:errors.append(type(error).__name__+': '+str(error));return
            monitor=threading.Thread(target=observe,daemon=True);monitor.start()
            backend=self.manager.backend_models()[0]['id']
            command=[sys.executable,str(self.root/'scripts/smoke_dsh_tools.py'),
                '--model',self.p['id'],'--require-followup','--updater-owner-file',str(reservation),
                '--backend-model',backend,'--fixture',str(self.fixture),'--output',str(self.out/'dsh')]
            self.run_tool(command)
            sample()
            if errors:raise RuntimeError(errors[0])
            state=json.loads((self.out/'dsh/state.json').read_text())
            if not (state.get('phase')=='pass' and state.get('strict_final_format') and state.get('followup_passed')):
                raise RuntimeError('Incomplete actual DSH tool/result/followup')
            metrics=json.loads((self.out/'dsh/tool-benchmark.json').read_text())
            hardware=subprocess.check_output(['nvidia-smi','--query-gpu=name,memory.total,driver_version','--format=csv,noheader'],text=True)
            hardware+=next(x for x in Path('/proc/meminfo').read_text().splitlines()if x.startswith('MemTotal:'))
            # Operational settings, not runtime hashes, must match across a pair.
            settings={k:v for k,v in self.p.items()if k in ('id','allocated_context','cli_args','selected_settings','worker_memory_gib','server_args','environment')}
            result={**metrics,'qualification':'short-dsh-v1','profile':self.p['id'],'context':self.p['allocated_context'],
                    'settings_sha256':fingerprint(settings),'hardware_sha256':fingerprint(hardware),'fixture_sha256':fingerprint((self.fixture/'proof.txt').read_text()),
                    'checks':{'tool':True,'tool_result':True,'followup':True},'resources_passed':True,
                    'telemetry_samples':len(samples),'full_context_stress':False,'recovery_verification':self.recovery}
        finally:
            stop.set()
            if monitor:monitor.join(timeout=10)
            write_json(self.out/'resource-samples.json',{'samples':samples,'errors':errors})
            # Parent owns unloading/recovery; preserve the reservation on any failure.
            stop_owned_with_retry(self.manager,self.owner)
        result['checks']['unload']=True
        write_json(self.out/'qualification.json',result)
        return result
