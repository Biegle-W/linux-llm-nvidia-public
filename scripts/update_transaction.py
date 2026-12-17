"""Durable candidate activation. Uncommitted changes recover to production."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import time


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def boot_id():
    return Path('/proc/sys/kernel/random/boot_id').read_text().strip()


def hands_on_live(pending, now=None, boot=None):
    """True while a hands-on swap (engine_update.py swap) is still being worked on.

    Its swap process exits before the after-checks run, so its owner is never a live process. The run counts as
    alive on the boot that made the swap and until its lease ends; after a reboot or an expired lease it is an
    orphan and recovery restores production as for any interrupted update."""
    mark = (pending or {}).get('hands_on')
    if not isinstance(mark, dict):
        return False
    try:
        return mark['boot_id'] == (boot_id() if boot is None else boot) and (time.time() if now is None else now) < float(mark['lease_until'])
    except (KeyError, TypeError, ValueError, OSError):
        return False


def validate_target_layout(files,directories):
    """Mixed file/directory targets must be disjoint, including path aliases."""
    resolved_directories=[Path(path).resolve() for path in directories]
    for path in files:
        target=Path(path).resolve()
        if any(target.is_relative_to(directory) for directory in resolved_directories):
            raise RuntimeError('File target overlaps a directory swap; split the transaction')


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    with tmp.open('w') as f:
        os.fchmod(f.fileno(), 0o600)
        json.dump(data, f, indent=2, allow_nan=False)
        f.write('\n'); f.flush(); os.fsync(f.fileno())
    os.replace(tmp, path)
    fsync_dir(path.parent)


def fsync_dir(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try: os.fsync(fd)
    finally: os.close(fd)


def replace_file(source, target, mode):
    target = Path(target)
    tmp = target.with_name(target.name + '.update-tmp')
    with Path(source).open('rb') as src, tmp.open('wb') as out:
        shutil.copyfileobj(src, out)
        os.fchmod(out.fileno(), mode); out.flush(); os.fsync(out.fileno())
    os.replace(tmp, target); fsync_dir(target.parent)


class Transaction:
    def __init__(self, journal):
        self.path = Path(journal)
        self.data = json.loads(self.path.read_text()) if self.path.exists() else {'phase': 'empty', 'actions': []}

    def begin(self, component, revision, owner):
        if self.data['phase'] not in ('empty', 'committed', 'rolled-back'):
            raise RuntimeError('Unrecovered provisional runtime')
        self.data = {'phase': 'prepared', 'component': component, 'revision': revision, 'owner': owner, 'started_unix':time.time(), 'actions': []}
        write_json(self.path, self.data)

    def file(self, target, candidate):
        raw_target, raw_candidate = Path(target), Path(candidate)
        if raw_target.is_symlink() or raw_candidate.is_symlink():
            raise RuntimeError('File target/candidate must not be a symlink')
        target, candidate = raw_target.resolve(), raw_candidate.resolve()
        validate_target_layout([target],[a['target'] for a in self.data['actions'] if a['kind']=='directory'])
        backup = self.path.parent / 'preimages' / str(len(self.data['actions']))
        backup.parent.mkdir(mode=0o700, exist_ok=True)
        if backup.exists() or backup.is_symlink():
            raise RuntimeError('Preimage slot already exists; use a unique transaction directory')
        shutil.copy2(target, backup)
        with backup.open('rb') as f: os.fsync(f.fileno())
        mode = stat.S_IMODE(target.stat().st_mode)
        action = {'kind': 'file', 'target': str(target), 'backup': str(backup),
                  'old_sha': sha(target), 'new_sha': sha(candidate), 'mode': mode}
        self.data['actions'].append(action); write_json(self.path, self.data)
        replace_file(candidate, target, mode)

    def directory(self, target, candidate):
        target, candidate = Path(target), Path(candidate)
        validate_target_layout([a['target'] for a in self.data['actions'] if a['kind']=='file'],[target])
        if target.is_symlink() or candidate.is_symlink():
            raise RuntimeError('Environment directory must not be a symlink')
        backup = target.with_name(target.name + '.before-' + self.path.parent.name)
        if not candidate.is_dir() or (target.exists() and not target.is_dir()):
            raise RuntimeError('Expected runtime directories')
        if backup.exists() or backup.is_symlink(): raise RuntimeError('Environment preimage already exists')
        identity = candidate.stat()
        action = {'kind': 'directory', 'target': str(target), 'backup': str(backup), 'candidate': str(candidate),
                  'existed': target.exists(), 'candidate_identity': [identity.st_dev, identity.st_ino]}
        self.data['actions'].append(action); write_json(self.path, self.data)
        if action['existed']:
            os.rename(target, backup); fsync_dir(target.parent)
        os.rename(candidate, target); fsync_dir(target.parent)

    def installed_mismatches(self):
        """What production holds that is not what this transaction installed (empty when the swap is in place)."""
        latest = {}
        for action in self.data['actions']:
            latest[action['target']] = action   # a target written twice is judged by its last write
        problems = []
        for target, action in latest.items():
            path = Path(target)
            if action['kind'] == 'file':
                if not path.is_file() or sha(path) != action['new_sha']:
                    problems.append('file is not the installed candidate: ' + target)
            else:
                identity = action.get('candidate_identity')
                if path.is_symlink() or not path.is_dir() or (action.get('existed', True) and not Path(action['backup']).is_dir()):
                    problems.append('directory swap is not in place: ' + target)
                elif identity is not None:
                    found = path.stat()
                    if [found.st_dev, found.st_ino] != identity:
                        problems.append('directory is not the installed candidate: ' + target)
        return problems

    def commit(self):
        """Promote a provisional swap. Refuses a journal that was rolled back, and one whose files are no longer installed."""
        if self.data['phase'] == 'committed': return
        if self.data['phase'] != 'prepared':
            raise RuntimeError('Nothing to commit: this transaction is ' + self.data['phase'] + ' (production was restored or never changed)')
        problems = self.installed_mismatches()
        if problems:
            raise RuntimeError('Refusing to commit, production does not match the swap: ' + '; '.join(problems))
        self.data['phase'] = 'committed'; write_json(self.path, self.data)

    def rollback(self):
        if self.data['phase'] in ('empty', 'committed', 'rolled-back'): return
        for action in reversed(self.data['actions']):
            target, backup = Path(action['target']), Path(action['backup'])
            if action['kind'] == 'file':
                if not backup.is_file() or sha(backup) != action['old_sha']:
                    raise RuntimeError('Rollback preimage changed')
                if target.exists() and sha(target) not in (action['old_sha'], action['new_sha']):
                    raise RuntimeError('External runtime edit preserved; manual recovery required')
                replace_file(backup, target, action['mode'])
            elif not action.get('existed', True):
                if target.is_symlink():
                    raise RuntimeError('External runtime link preserved')
                if target.exists():
                    found = target.stat()
                    candidate = Path(action['candidate'])
                    if ([found.st_dev, found.st_ino] != action['candidate_identity']
                            or candidate.exists() or candidate.is_symlink()):
                        raise RuntimeError('External runtime edit preserved; manual recovery required')
                    os.rename(target, candidate)
                    fsync_dir(target.parent)
                    fsync_dir(candidate.parent)
            elif backup.exists():
                failed = target.with_name(target.name + '.rejected-' + self.path.parent.name)
                if target.exists():
                    if failed.exists(): raise RuntimeError('Rejected runtime already preserved')
                    os.rename(target, failed)
                os.rename(backup, target); fsync_dir(target.parent)
        self.data['phase'] = 'rolled-back'; write_json(self.path, self.data)
