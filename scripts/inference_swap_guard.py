"""Observe owned-cgroup swap churn; loading and parked pages are not violations."""
from collections import deque
import json
import math
import os
from pathlib import Path
import signal
import subprocess
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
PAGE_BYTES = os.sysconf('SC_PAGE_SIZE')
MIB = 1024 ** 2
# User-approved headless-server free-memory floor per card; swap limits are separate.
GPU_FREE_MIB = 256

def dense_gpu_free_mib(profile_id):
    return GPU_FREE_MIB

# Explicit maintained SSD-streaming profiles; unknown/dense profiles fail closed.
SSD_STREAMING_PROFILES = frozenset({
    'deepseek-v4.1-flash-maya', 'deepseek-v4.1-flash-strata', 'flash-next-strata', 'glm-maya',
    'hy4-flash-strata',
})
# Bounded per-profile allowance above the recorded 12–13% full-PSI peaks.
PRESSURE_15_PROFILES = frozenset({'flash-next-strata', 'deepseek-v4.1-flash-strata', 'deepseek-v4.1-flash-maya'})


class TelemetryError(RuntimeError):
    pass


# llama.cpp workers report request state through Prometheus gauges instead of a native status page.
LLAMACPP_PROFILES = frozenset({'glimmer-1.5-llamacpp'})


def llama_requests_busy(text):
    """Both native processing and deferred gauges are required; other engines stay separate."""
    if len(text) > 2 * 1024 * 1024:
        raise TelemetryError('Worker telemetry too large')
    values = []
    for name in ('llamacpp:requests_processing', 'llamacpp:requests_deferred'):
        found = [float(line.rsplit(' ', 1)[1]) for line in text.splitlines()
                 if line.startswith(name + ' ') or line.startswith(name + '{')]
        if not found or any(not math.isfinite(v) or v < 0 for v in found):
            raise TelemetryError('Valid llama.cpp processing/deferred gauges required')
        values.extend(found)
    return any(v > 0 for v in values)


def terminate_process_group(child, term_timeout=20, kill_timeout=10):
    """Stop a start_new_session child process group with SIGKILL escalation."""
    if child is None:
        return
    pid = getattr(child, 'pid', None)
    if child.poll() is None:
        if pid is not None:
            try:
                os.killpg(pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
        else:
            child.terminate()
    try:
        child.wait(timeout=term_timeout)
    except subprocess.TimeoutExpired:
        if pid is not None:
            try:
                os.killpg(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        else:
            child.kill()
        try:
            child.wait(timeout=kill_timeout)
        except subprocess.TimeoutExpired:
            pass


def parse_gpu_telemetry(raw, expected_cards=2):
    """Parse `temperature.gpu,memory.free` CSV lines from nvidia-smi, failing closed."""
    cards = []
    for line in raw.splitlines():
        if not line.strip():
            continue
        parts = [part.strip() for part in line.split(',')]
        if len(parts) != 2:
            raise TelemetryError('Malformed nvidia-smi telemetry row')
        temp, free = float(parts[0]), float(parts[1])
        if not (math.isfinite(temp) and math.isfinite(free)) or free < 0 or temp < -50:
            raise TelemetryError('Non-finite or out-of-range GPU telemetry')
        cards.append([temp, free])
    if expected_cards is not None and len(cards) != expected_cards:
        raise TelemetryError(f'Expected GPU telemetry for {expected_cards} cards, got {len(cards)}')
    return cards


def swap_guard_from_policy(policy):
    """Construct SwapGuard using config/comfy-runtime.json guard_policy fields."""
    return SwapGuard(
        window_s=policy.get('swap_window_s', 30),
        write_mib_s=policy.get('swap_write_MiB_s', 1),
        combined_mib_s=policy.get('swap_combined_MiB_s', 8),
        pressure_pct=policy.get('active_full_PSI_percent', 10),
        bad_samples=policy.get('bad_samples', 3),
    )


class SwapGuard:
    """A violation latches for this worker invocation until explicitly reloaded."""
    def __init__(self, window_s=30, write_mib_s=1, combined_mib_s=8,
                 pressure_pct=10, bad_samples=3):
        self.window_s, self.write_limit = window_s, write_mib_s
        self.combined_limit, self.pressure_limit = combined_mib_s, pressure_pct
        self.bad_samples = bad_samples
        self.history = deque()
        self.pressure_bad = self.missing = 0
        self.violation = None
        self.last_rates = None

    def fail(self, reason):
        self.violation = self.violation or reason
        return self.violation

    def unavailable(self, reason):
        self.missing += 1
        if self.missing >= self.bad_samples:
            self.fail('Inference telemetry unavailable: ' + reason)
        return self.violation

    def sample(self, now, phase, swap_in_pages, swap_out_pages, pressure_pct):
        if self.violation:
            return self.violation
        self.missing = 0
        if phase != 'inference':
            self.history.clear()
            self.pressure_bad = 0
            self.last_rates = None
            return None
        if self.history:
            last = self.history[-1]
            if now <= last[0] or swap_in_pages < last[1] or swap_out_pages < last[2]:
                return self.fail('Inference counter/time continuity lost')
        self.history.append((now, swap_in_pages, swap_out_pages))
        while len(self.history) > 2 and self.history[1][0] <= now - self.window_s:
            self.history.popleft()
        first = self.history[0]
        duration = now - first[0]
        if duration >= self.window_s:
            self.pressure_bad = self.pressure_bad + 1 if pressure_pct > self.pressure_limit else 0
            if self.pressure_bad >= self.bad_samples:
                return self.fail('Sustained full-memory pressure during inference')
            read = (swap_in_pages - first[1]) * PAGE_BYTES / MIB / duration
            write = (swap_out_pages - first[2]) * PAGE_BYTES / MIB / duration
            self.last_rates = {'window_s': duration, 'read_mib_s': read,
                               'write_mib_s': write, 'combined_mib_s': read + write}
            if write > self.write_limit or read + write > self.combined_limit:
                return self.fail('Sustained owned-worker swap churn during inference')
        return None


def read_cgroup(group):
    values = dict(line.split() for line in (group / 'memory.stat').read_text().splitlines())
    pressure = {}
    for line in (group / 'memory.pressure').read_text().splitlines():
        fields = line.split()
        if not fields:
            raise TelemetryError('Missing pressure fields')
        pressure[fields[0]] = dict(part.split('=') for part in fields[1:])
    try:
        if not math.isfinite(float(pressure['full']['avg10'])):
            raise ValueError('Nonfinite pressure')
        return {'swap_in_pages': int(values['pswpin']), 'swap_out_pages': int(values['pswpout']),
                'pressure_pct': float(pressure['full']['avg10']),
                'swap_current_bytes': int((group / 'memory.swap.current').read_text())}
    except (KeyError, ValueError) as error:
        raise TelemetryError('Missing or invalid owned-cgroup swap/pressure counters') from error


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_args, **_kwargs):
        return None


class WorkerWatch:
    def __init__(self, group, profile, key, *, evidence=None, phase_file=None, latch=True):
        self.group, self.profile, self.key = Path(group), profile, key
        # SSD-streaming profiles may evict cold anonymous pages as file caches
        # warm. Keep their bounded I/O policy separate from dense defaults.
        self.policy = ({'write_mib_s': 128, 'combined_mib_s': 160}
                       if profile in SSD_STREAMING_PROFILES else {})
        if profile in PRESSURE_15_PROFILES:
            self.policy['pressure_pct'] = 15
        self.guard, self.ready = SwapGuard(**self.policy), False
        self.evidence = Path(evidence) if evidence else ROOT / 'data/router' / (profile + '-swap-guard.jsonl')
        self.phase_file = Path(phase_file) if phase_file else None
        self.latch = latch
        self.last_phase = 'loading'
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())

    def get(self, path):
        request = urllib.request.Request('http://127.0.0.1:10000' + path,
                                         headers={'Authorization': 'Bearer ' + self.key})
        with self.opener.open(request, timeout=1.5) as response:
            data = response.read(2 * 1024 * 1024 + 1)
        if len(data) > 2 * 1024 * 1024:
            raise TelemetryError('Worker telemetry exceeds the bounded response size')
        return data.decode()

    def phase(self):
        if self.phase_file and self.phase_file.exists():
            phase = json.loads(self.phase_file.read_text())['phase']
            if phase in ('loading', 'warmup', 'idle'):
                return 'loading' if phase == 'warmup' else phase
        try:
            if self.profile in LLAMACPP_PROFILES:
                busy = llama_requests_busy(self.get('/metrics'))
            elif self.profile.startswith('qwen27b-'):
                text = self.get('/metrics')
                name = ('sglang:num_running_reqs' if self.profile.endswith('sglang')
                        else 'vllm:num_requests_running')
                values = [float(line.rsplit(' ', 1)[1]) for line in text.splitlines()
                          if line.startswith(name + '{') or line.startswith(name + ' ')]
                if not values or not all(math.isfinite(value) for value in values):
                    raise TelemetryError('Running-request gauge missing')
                busy = any(value > 0 for value in values)
            else:
                status = json.loads(self.get('/status'))
                if type(status.get('busy')) is not bool:
                    raise TelemetryError('Native busy status missing')
                busy = status['busy'] or bool(status.get('compute_active')) or bool(status.get('queued'))
                if status.get('loading'):
                    return 'loading'
                if status.get('loaded') is False and not busy:
                    return 'unloaded'
                stage = str(status.get('phase') or '').lower()
                if busy and any(word in stage for word in ('loading', 'encoding image', 'vision encoder')):
                    return 'loading'
            self.ready = True
            return 'inference' if busy else 'idle'
        except (OSError, ValueError) as error:
            if not self.ready:
                return 'loading'
            raise TelemetryError('Owned worker request-state telemetry unavailable') from error

    def step(self):
        now = time.monotonic()
        row = {'time': time.time(), 'profile': self.profile,
               'limits': {'window_s': self.guard.window_s,
                          'write_mib_s': self.guard.write_limit,
                          'combined_mib_s': self.guard.combined_limit,
                          'pressure_pct': self.guard.pressure_limit}}
        try:
            phase = self.phase()
            self.last_phase = phase
            counters = read_cgroup(self.group)
            reason = self.guard.sample(now, phase, counters['swap_in_pages'],
                                       counters['swap_out_pages'], counters['pressure_pct'])
            row.update(phase=phase, **counters)
        except (OSError, ValueError, TelemetryError) as error:
            reason = self.guard.unavailable(str(error))
            row.update(phase='unknown', telemetry_error=str(error))
        row.update(rates=self.guard.last_rates, violation=reason)
        self.evidence.parent.mkdir(parents=True, exist_ok=True)
        if self.evidence.exists() and self.evidence.stat().st_size > 5 * MIB:
            self.evidence.replace(self.evidence.with_suffix('.jsonl.1'))
        with self.evidence.open('a') as stream:
            stream.write(json.dumps(row) + '\n')
        self.evidence.chmod(0o600)
        if reason and self.latch:
            self._write_latch(row)
        return reason

    def _write_latch(self, row):
        path = ROOT / 'data/router/guard-stops' / (self.profile + '.json')
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(row, indent=2) + '\n')
        path.chmod(0o600)

    def record_latch(self, reason, extra=None):
        """Latch a supervisor-detected violation without re-polling worker HTTP telemetry."""
        violation = self.guard.fail(reason)
        row = {'time': time.time(), 'profile': self.profile, 'phase': self.last_phase,
               'limits': {'window_s': self.guard.window_s,
                          'write_mib_s': self.guard.write_limit,
                          'combined_mib_s': self.guard.combined_limit,
                          'pressure_pct': self.guard.pressure_limit},
               'rates': self.guard.last_rates, 'violation': violation}
        if extra:
            row.update(extra)
        self.evidence.parent.mkdir(parents=True, exist_ok=True)
        with self.evidence.open('a') as stream:
            stream.write(json.dumps(row) + '\n')
        self.evidence.chmod(0o600)
        if self.latch:
            self._write_latch(row)
        return violation
