"""NVIDIA driver for the shared model hub (router/shared/shared_hub.py).

Everything here is specific to this server: the maintained profile registry, the two owned
systemd worker units (worker_manager.Workers), each entry's worker RAM budget, the private
worker port 10000 and its key, guard-stop latches written by scripts/inference_swap_guard.py,
the GPU reservation file and the idle probe of native engines.
"""
from contextlib import nullcontext
import json
from pathlib import Path
import sys
import threading
import time

NETWORK = Path(__file__).resolve().parent
ROOT = NETWORK.parent
sys.path.insert(0, str(NETWORK))
sys.path.insert(0, str(ROOT / 'router/shared'))
from worker_manager import Workers, RouterError, profiles  # noqa: E402
from shared_hub import HubError  # noqa: E402

WORKER_PORT = 10000
RESERVATION = ROOT / 'data/GPU-LOCK'
LATCHES = ROOT / 'data/router/guard-stops'
# Old saved selections remain usable, but never opt a request into search.
LEGACY_MODEL_ALIASES = {'qwen27b-hyperqwen-search': 'qwen27b-hyperqwen'}
CHAT_AND_RESPONSES = frozenset(('/v1/chat/completions', '/v1/responses'))
ALL_ENDPOINTS = CHAT_AND_RESPONSES | {'/v1/completions'}
IDLE_TICK_SECONDS = 5


def hub_error(error):
    return HubError(error.status, str(error), error.code)


class Driver:
    server = 'nvidia'

    def __init__(self, key, workers=None, idle_timeout=None):
        self.key = key
        self.workers = workers if workers is not None else Workers(key, idle_timeout=idle_timeout)

    # Catalog ---------------------------------------------------------------------------

    def catalog(self):
        rows = {}
        for route, p in profiles().items():
            entry = {'name': p.get('display_name') or p['model'] + ' / ' + p['engine'],
                     'context': p['allocated_context'], 'backend': p['engine'].lower(),
                     'engine': p['engine'], 'owned_by': 'local-nvidia', 'quant': p['weight_quant'],
                     'request_defaults': p.get('request_defaults', {}),
                     'endpoints': CHAT_AND_RESPONSES if p['engine'] in ('Strata', 'Maya') else ALL_ENDPOINTS}
            if 'input_modalities' in p:
                entry['input'] = p['input_modalities']
            rows[route] = entry
        return rows

    def aliases(self):
        return dict(LEGACY_MODEL_ALIASES)

    def current(self):
        return self.workers.active

    def loaded(self, route):
        """Native engines may unload their weights while the worker stays up."""
        w = self.workers
        if w.loading is not None or w.active != route:
            return False
        return any(m.get('status', {}).get('value') != 'unloaded' for m in w.backend_models())

    def available(self):
        return None  # backend_available mirrors 'loaded' here.

    # Lifecycle -------------------------------------------------------------------------

    def ensure(self, route, progress):
        try:
            self.workers.start(route, progress)
        except RouterError as error:
            raise hub_error(error) from error

    def stop(self, idle=False):
        try:
            self.workers.stop_owned()
        except RouterError as error:
            raise hub_error(error) from error
        return True

    def upstream(self, route, data):
        models = self.workers.backend_models()
        if not models:
            raise HubError(503, 'Worker is not ready.', 'backend_unavailable')
        return WORKER_PORT, dict(data, model=models[0]['id']), {'Authorization': 'Bearer ' + self.key}, 7200

    # Guards and status -----------------------------------------------------------------

    def latched(self, route):
        return (LATCHES / (route + '.json')).exists()

    def clear_latch(self, route):
        try:
            self.workers.wait_native_idle()
        except RouterError as error:
            raise hub_error(error) from error
        if RESERVATION.exists():
            raise HubError(503, 'GPUs are reserved; an explicit reload is blocked.', 'gpu_reserved')
        (LATCHES / (route + '.json')).unlink(missing_ok=True)

    def reserved(self):
        try:
            return json.loads(RESERVATION.read_text()).get('owner', 'unknown')
        except FileNotFoundError:
            return None
        except (OSError, ValueError, AttributeError):
            return 'unknown'

    def activity(self, path):
        return nullcontext()

    def admitted(self, route):
        self.workers.busy = True

    def released(self, route):
        self.workers.touch_activity()
        self.workers.busy = False

    def health(self):
        w = self.workers
        return {'idle_unloading_model': getattr(w, 'idle_unloading', None),
                'idle_for_s': max(0, time.monotonic() - w.last_activity)}

    def start_idle(self, hub):
        return IdleLoop(hub, self.workers).start()


class IdleLoop:
    """Every five seconds: if nothing is active or queued, let the workers check their idle deadline."""

    def __init__(self, hub, workers):
        self.hub, self.workers = hub, workers
        self.done = threading.Event()
        self.status = 'waiting'

    def tick(self):
        with self.hub.exclusive() as free:
            if not free:
                self.status = 'request active or queued'
                return False
            if getattr(self.workers, 'loading', None) is None and callable(getattr(self.workers, 'detect', None)):
                detected = self.workers.detect()
                if detected != self.workers.active:
                    self.workers.active = detected
                    if detected is None:
                        self.hub.forget()
                    else:
                        self.workers.touch_activity()
                if detected is not None and self.hub.active != detected:
                    self.hub.rediscover(detected)
            stopped = self.workers.idle_tick(held=True)
            if stopped:
                self.hub.forget()
                self.status = 'unloaded'
            elif not self.workers.active:
                self.status = 'no managed worker'
            else:
                self.status = 'timeout not reached or worker busy'
            return stopped

    def start(self):
        def run():
            while not self.done.wait(IDLE_TICK_SECONDS):
                try:
                    self.tick()
                except Exception as error:
                    # Missing state never justifies stopping a possibly active worker.
                    self.status = 'deferred: ' + type(error).__name__
        threading.Thread(target=run, daemon=True).start()
        return self
