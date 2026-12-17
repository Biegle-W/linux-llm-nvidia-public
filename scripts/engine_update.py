#!/usr/bin/env python3
"""Unified hands-on engine update CLI (check, smoke, stage, swap, commit, rollback).

Replaces copy-pasted ad-hoc shell kits under data/*-update-*/ with one checked-in,
transacted workflow using fcntl.flock, data/GPU-LOCK, Transaction pre-images,
fail-fast smoke validation, and compatibility with nvidia-daily-engine-update-recover.service.
"""
import argparse
import fcntl
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'network'))

from update_builders import build, latest_release, upstream
from update_policy import compare_short
from update_transaction import Transaction, boot_id, sha, validate_target_layout, write_json

# How long a hands-on swap may stay provisional before recovery treats it as abandoned (it also ends at a reboot).
HANDS_ON_LEASE_HOURS = 6


def _start_ticks(pid):
    return (Path('/proc') / str(pid) / 'stat').read_text().split(') ', 1)[1].split()[19]


def _make_owner():
    return {
        'owner': 'nvidia-daily-update',
        'pid': os.getpid(),
        'start_ticks': _start_ticks(os.getpid()),
        'nonce': secrets.token_hex(24),
    }


def _acquire_coordinator_lock(root=ROOT):
    base = Path(root) / 'data/daily-update'
    base.mkdir(mode=0o700, parents=True, exist_ok=True)
    fh = (base / 'coordinator.lock').open('a')
    fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    return fh


def _router_health(root=ROOT):
    key = (Path(root) / 'data/local-api-key').read_text().strip()
    port = 10100
    server_cfg = Path(root) / 'router/server.json'
    if server_cfg.is_file():
        server = json.loads(server_cfg.read_text())
        port = server.get('api_port', server.get('gateway', {}).get('port', 10100))
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    req = urllib.request.Request(
        f'http://127.0.0.1:{port}/health',
        headers={'Authorization': 'Bearer ' + key},
    )
    with opener.open(req, timeout=10) as resp:
        return json.load(resp)


def _require_idle_gpus_and_router(root=ROOT):
    unlock = subprocess.run(['gpu-unlock-health', 'status', '--brief'], capture_output=True, text=True)
    if unlock.returncode != 0 or 'VERIFIED' not in unlock.stdout:
        raise RuntimeError('GPU unlock not VERIFIED: ' + unlock.stdout.strip())
    health = _router_health(root)
    busy = ('active_model', 'loading_model', 'switching', 'busy', 'inflight', 'queued',
            'admission_active', 'idle_unloading_model')
    if any(health.get(k) for k in busy):
        raise RuntimeError('Router is not idle: ' + json.dumps({k: health.get(k) for k in busy}))
    used = [int(x.strip()) for x in subprocess.check_output(
        ['nvidia-smi', '--query-gpu=memory.used', '--format=csv,noheader,nounits'],
        text=True, timeout=10,
    ).splitlines() if x.strip()]
    if len(used) != 2 or any(u > 64 for u in used):
        raise RuntimeError(f'GPUs are not idle before swap/rollback (memory.used MiB={used})')


def _claim_gpu_lock(root, owner):
    lock_path = Path(root) / 'data/GPU-LOCK'
    fd = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, 'w') as fh:
        json.dump(owner, fh)
        fh.write('\n')
        fh.flush()
        os.fsync(fh.fileno())
    return lock_path


def _release_gpu_lock(lock_path, owner):
    try:
        if lock_path.exists() and json.loads(lock_path.read_text()) == owner:
            lock_path.unlink()
    except (OSError, ValueError):
        pass


def cmd_check(args, root=ROOT):
    policy = json.loads((Path(root) / 'config/daily-update.json').read_text())
    versions = json.loads((Path(root) / 'config/daily-update-versions.json').read_text())
    state_path = Path(root) / 'data/daily-update/state.json'
    state = json.loads(state_path.read_text()) if state_path.is_file() else {}
    rejected = state.get('rejected', {})
    rows = []
    for comp in policy['components']:
        installed = versions.get(comp['id'], {}).get('source_commit')
        rev = upstream(comp)
        row = {
            'component': comp['id'],
            'channel': comp.get('channel'),
            'installed': installed,
            'upstream': rev,
            'status': 'unchanged' if rev == installed else 'update-available',
        }
        if rejected.get(comp['id']) == rev:
            row['previously_rejected'] = True
        rows.append(row)
    monitored = []
    for m in policy.get('monitored_engines', []):
        entry = {'id': m['id'], 'channel': m.get('channel')}
        if m.get('channel') in ('stable', 'latest'):
            rel = latest_release(m)
            entry['installed'] = m.get('installed_release')
            entry['upstream'] = rel['tag_name']
            entry['status'] = 'unchanged' if rel['tag_name'] == m.get('installed_release') else 'update-available'
        else:
            rev = upstream(m)
            entry['installed'] = m.get('installed_commit')
            entry['upstream'] = rev
            entry['status'] = 'unchanged' if rev == m.get('installed_commit') else 'update-available'
        monitored.append(entry)
    out = {'components': rows, 'monitored_engines': monitored}
    print(json.dumps(out, indent=2))
    return 0


def cmd_smoke(args, root=ROOT):
    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = {'label': args.label, 'started': time.time(), 'results': {}, 'passed': False}
    updater = str(Path(root) / 'scripts/daily_engine_update.py')
    baselines = {}
    if args.label == 'after':
        before = json.loads((out_dir / 'before-summary.json').read_text())
        for profile in args.profiles:
            row = before['results'].get(profile, {})
            if not row.get('passed') or not row.get('metrics', {}).get('run_id'):
                raise ValueError('Missing completed baseline for ' + profile)
            baselines[profile] = row['metrics']['run_id']
    for idx, profile in enumerate(args.profiles, 1):
        out_json = out_dir / f'{args.label}-{idx}-{profile}.json'
        err_log = out_dir / f'{args.label}-{idx}-{profile}.err'
        command = [sys.executable, updater, '--smoke-current', profile]
        if profile in baselines:
            command.extend(['--baseline-run', baselines[profile]])
        proc = subprocess.run(
            command,
            cwd=str(root), capture_output=True, text=True,
        )
        out_json.write_text(proc.stdout)
        err_log.write_text(proc.stderr)
        ok = proc.returncode == 0 and bool(proc.stdout.strip())
        record = {'returncode': proc.returncode, 'stdout': str(out_json), 'stderr': str(err_log)}
        if ok:
            try:
                record['metrics'] = json.loads(proc.stdout.strip().splitlines()[-1])
                write_json(out_json, record['metrics'])
            except (ValueError, IndexError):
                ok = False
                record['error'] = 'Malformed JSON output from --smoke-current'
        record['passed'] = ok
        summary['results'][profile] = record
        write_json(out_dir / f'{args.label}-summary.json', summary)
        if not ok:
            summary['failed_profile'] = profile
            summary['finished'] = time.time()
            write_json(out_dir / f'{args.label}-summary.json', summary)
            print(json.dumps(summary, indent=2))
            return 1
    summary['passed'] = True
    summary['finished'] = time.time()
    write_json(out_dir / f'{args.label}-summary.json', summary)
    print(json.dumps(summary, indent=2))
    return 0


def cmd_compare(args):
    before = json.loads(Path(args.before).read_text())
    after = json.loads(Path(args.after).read_text())
    result = compare_short(before, after)
    print(json.dumps(result, indent=2))
    return 0 if result['passed'] else 1


def cmd_stage(args, root=ROOT):
    policy = json.loads((Path(root) / 'config/daily-update.json').read_text())
    comp = next((c for c in policy['components'] if c['id'] == args.component), None)
    if comp is None:
        raise SystemExit('Unknown component: ' + args.component)
    rev = args.revision or upstream(comp)
    receipt = build(root, comp, rev, Path(args.dir).resolve())
    print(json.dumps({'component': comp['id'], 'revision': rev, 'receipt': str(Path(args.dir).resolve() / 'build-receipt.json'),
                      'files': len(receipt['files']), 'directories': len(receipt['directories'])}, indent=2))
    return 0


def apply_swap(root, receipt_path, tx_dir, *, check_live=True, lease_hours=HANDS_ON_LEASE_HOURS):
    """Apply a build receipt through Transaction under coordinator lock + GPU-LOCK.

    The swap stays provisional until `commit` or `rollback`. This process ends before the after-checks start, so
    the pending record carries a hands-on mark (boot and lease): the updater's recovery leaves such a swap alone
    while its run is alive and restores production once it is orphaned (a reboot, or the lease ran out)."""
    root = Path(root).resolve()
    tx_dir = Path(tx_dir).resolve()
    tx_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    coord_lock = _acquire_coordinator_lock(root)
    owner = _make_owner()
    lock_path = None
    try:
        if check_live:
            _require_idle_gpus_and_router(root)
        lock_path = _claim_gpu_lock(root, owner)
        if check_live:
            _require_idle_gpus_and_router(root)
        receipt = json.loads(Path(receipt_path).read_text())
        state_path = root / 'data/daily-update/state.json'
        if state_path.is_file() and json.loads(state_path.read_text()).get('pending'):
            raise RuntimeError('Another provisional update is pending (' + str(json.loads(state_path.read_text())['pending'].get('journal'))
                               + '); commit or roll it back first')
        validate_target_layout(
            [a['target'] for a in receipt.get('files', [])],
            [a['target'] for a in receipt.get('directories', [])],
        )
        for action in receipt.get('files', []):
            if 'sha256' in action and sha(action['candidate']) != action['sha256']:
                raise RuntimeError('Candidate file hash changed since staging: ' + action['candidate'])
            if 'expected_old_sha256' in action and sha(action['target']) != action['expected_old_sha256']:
                raise RuntimeError('Production file changed since staging: ' + action['target'])
        for group in ('protected_files', 'artifacts'):
            for item in receipt.get(group, []):
                if sha(item['path']) != item['sha256']:
                    raise RuntimeError(group + ' changed since staging')
        journal = tx_dir / 'transaction.json'
        tx = Transaction(journal)
        tx.begin(receipt['component'], receipt['revision'], owner)
        state_path = root / 'data/daily-update/state.json'
        state = json.loads(state_path.read_text()) if state_path.is_file() else {'rejected': {}}
        if state.get('pending'):
            raise RuntimeError('Another provisional update is pending (' + str(state['pending'].get('journal')) + '); commit or roll it back first')
        state['pending'] = {'journal': str(journal), 'owner': owner, 'component': receipt['component'], 'revision': receipt['revision'],
                            'hands_on': {'boot_id': boot_id(), 'lease_until': time.time() + float(lease_hours) * 3600}}
        write_json(state_path, state)
        try:
            for action in receipt.get('files', []):
                tx.file(action['target'], action['candidate'])
            for action in receipt.get('directories', []):
                tx.directory(action['target'], action['candidate'])
        except BaseException:
            tx.rollback()
            state.pop('pending', None)
            write_json(state_path, state)
            raise
        return {'status': 'swapped-provisional', 'journal': str(journal), 'component': receipt['component'], 'revision': receipt['revision']}
    finally:
        if lock_path is not None:
            _release_gpu_lock(lock_path, owner)
        coord_lock.close()


def commit_swap(root, tx_dir):
    root = Path(root).resolve()
    tx_dir = Path(tx_dir).resolve()
    coord_lock = _acquire_coordinator_lock(root)
    try:
        journal = tx_dir / 'transaction.json'
        tx = Transaction(journal)
        # Raises when the journal was rolled back (for example by recovery) or production no longer holds the
        # installed candidate: a commit never reports success for a swap that is not in place.
        tx.commit()
        state_path = root / 'data/daily-update/state.json'
        if state_path.is_file():
            state = json.loads(state_path.read_text())
            if state.get('pending', {}).get('journal') == str(journal):
                state.pop('pending', None)
                write_json(state_path, state)
        return {'status': 'committed', 'journal': str(journal)}
    finally:
        coord_lock.close()


def rollback_swap(root, tx_dir, *, check_live=True):
    root = Path(root).resolve()
    tx_dir = Path(tx_dir).resolve()
    coord_lock = _acquire_coordinator_lock(root)
    owner = _make_owner()
    lock_path = None
    try:
        if check_live:
            _require_idle_gpus_and_router(root)
        lock_path = _claim_gpu_lock(root, owner)
        if check_live:
            _require_idle_gpus_and_router(root)
        journal = tx_dir / 'transaction.json'
        tx = Transaction(journal)
        tx.rollback()
        state_path = root / 'data/daily-update/state.json'
        if state_path.is_file():
            state = json.loads(state_path.read_text())
            if state.get('pending', {}).get('journal') == str(journal):
                state.pop('pending', None)
                write_json(state_path, state)
        return {'status': 'rolled-back', 'journal': str(journal)}
    finally:
        if lock_path is not None:
            _release_gpu_lock(lock_path, owner)
        coord_lock.close()


def main(argv=None):
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest='command', required=True)

    sub.add_parser('check', help='Check upstream revisions for all components and monitored engines')

    p_smoke = sub.add_parser('smoke', help='Run fail-fast short DSH validation checks')
    p_smoke.add_argument('--label', required=True, choices=['before', 'after'])
    p_smoke.add_argument('--out', required=True)
    p_smoke.add_argument('--profiles', nargs='+', required=True)

    p_cmp = sub.add_parser('compare', help='Compare paired before/after short DSH JSON files with update_policy.compare_short')
    p_cmp.add_argument('before')
    p_cmp.add_argument('after')

    p_stage = sub.add_parser('stage', help='Stage a component candidate in isolation')
    p_stage.add_argument('--component', required=True)
    p_stage.add_argument('--dir', required=True)
    p_stage.add_argument('--revision')

    p_swap = sub.add_parser('swap', help='Swap a staged receipt provisionally under GPU-LOCK + Transaction')
    p_swap.add_argument('--receipt', required=True)
    p_swap.add_argument('--tx-dir', required=True)
    p_swap.add_argument('--lease-hours', type=float, default=HANDS_ON_LEASE_HOURS,
                        help='Hours the swap may stay provisional before recovery treats it as abandoned')

    p_commit = sub.add_parser('commit', help='Commit a provisional Transaction after post-swap checks pass')
    p_commit.add_argument('--tx-dir', required=True)

    p_rb = sub.add_parser('rollback', help='Roll back a provisional Transaction under GPU-LOCK')
    p_rb.add_argument('--tx-dir', required=True)

    args = parser.parse_args(argv)
    if args.command == 'check':
        return cmd_check(args)
    if args.command == 'smoke':
        return cmd_smoke(args)
    if args.command == 'compare':
        return cmd_compare(args)
    if args.command == 'stage':
        return cmd_stage(args)
    if args.command == 'swap':
        print(json.dumps(apply_swap(ROOT, args.receipt, args.tx_dir, lease_hours=args.lease_hours), indent=2))
        return 0
    if args.command == 'commit':
        print(json.dumps(commit_swap(ROOT, args.tx_dir), indent=2))
        return 0
    if args.command == 'rollback':
        print(json.dumps(rollback_swap(ROOT, args.tx_dir), indent=2))
        return 0
    return 1


if __name__ == '__main__':
    sys.exit(main())
