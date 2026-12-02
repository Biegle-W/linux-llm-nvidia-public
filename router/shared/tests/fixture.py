"""CPU-only fixtures for the shared router: a fake driver and a gateway -> hub -> backend chain."""
from contextlib import contextmanager
import http.client
import ipaddress
import json
from pathlib import Path
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch

SHARED = Path(__file__).resolve().parents[1]
ROOT = SHARED.parents[1]
sys.path.insert(0, str(SHARED))
import shared_gateway  # noqa: E402
import shared_hub  # noqa: E402
import shared_names  # noqa: E402

KEY = 'fixture-external-secret-' + 'x' * 16
NAMES = {'shared-chat': 'fixture-chat', 'shared-native': 'fixture-native'}
ALL = frozenset(('/v1/chat/completions', '/v1/completions', '/v1/responses'))
CHAT_AND_RESPONSES = frozenset(('/v1/chat/completions', '/v1/responses'))


def until(predicate, timeout=3):
    end = time.monotonic() + timeout
    while not predicate():
        if time.monotonic() > end:
            raise AssertionError('Timed out waiting for fixture state')
        time.sleep(.005)


class FakeDriver:
    server = 'fixture'

    def __init__(self):
        self.port = None
        self.ensure_calls, self.stop_calls, self.activity_paths = [], [], []
        self.ensure_error = None
        self.ensure_hook = None
        self.latches, self.cleared = set(), []
        self.reservation = None
        self.admits = self.releases = 0
        self.worker_headers = {}
        self.routes = {
            'fixture-chat': {'name': 'Fixture chat', 'context': 4096, 'backend': 'vllm', 'engine': 'vLLM',
                             'owned_by': 'local-vllm', 'endpoints': ALL, 'quant': 'Q4'},
            'fixture-native': {'name': 'Fixture native', 'context': 8192, 'backend': 'maya', 'engine': 'Maya',
                               'owned_by': 'local-maya', 'endpoints': CHAT_AND_RESPONSES,
                               'request_defaults': {'temperature': 0.6, 'chat_template_kwargs': {'thinking': True}}},
        }

    def catalog(self):
        return {k: dict(v) for k, v in self.routes.items()}

    def aliases(self):
        return {'old-chat': 'fixture-chat'}

    def current(self):
        return None

    def ensure(self, route, progress):
        self.ensure_calls.append(route)
        if self.ensure_hook:
            self.ensure_hook(route, progress)
        if self.ensure_error:
            raise self.ensure_error

    def stop(self, idle=False):
        self.stop_calls.append(idle)
        return True

    def upstream(self, route, data):
        return self.port, dict(data, model='worker-' + route), dict(self.worker_headers), 30

    def loaded(self, route):
        return True

    def available(self):
        return None

    def latched(self, route):
        return route in self.latches

    def clear_latch(self, route):
        self.cleared.append(route)
        self.latches.discard(route)

    def reserved(self):
        return self.reservation

    @contextmanager
    def activity(self, path):
        self.activity_paths.append(path)
        yield

    def admitted(self, route):
        self.admits += 1

    def released(self, route):
        self.releases += 1

    def health(self):
        return {'fixture_extra': True}

    def start_idle(self, hub):
        return None


class HttpFixture:
    """Mixin for unittest.TestCase: self.gateway, self.hub_server, self.backend, self.driver, self.hub."""
    hub_requires_key = False
    driver_class = FakeDriver

    def make_driver(self):
        return self.driver_class()

    def setUp(self):
        self.driver = self.make_driver()
        self.hub = shared_hub.Hub(self.driver, max_queued=4, wait_timeout=5)
        names = patch.object(shared_names, 'api_names', side_effect=lambda *_: dict(NAMES))
        names.start()
        self.addCleanup(names.stop)
        self.config = {'server': 'fixture', 'root': str(ROOT), 'hub_requires_key': self.hub_requires_key,
                       'log_requests': False, 'web_search': {}}
        self.hub_server = self.server(shared_hub.Handler)
        self.hub_server.hub, self.hub_server.config, self.hub_server.key = self.hub, self.config, KEY
        self.config['hub_port'] = self.hub_server.server_port
        self.gateway = self.server(shared_gateway.Handler)
        self.gateway.key, self.gateway.config = KEY, self.config
        self.gateway.allowed = [ipaddress.ip_network('127.0.0.0/8')]
        owner = self
        self.calls = []
        self.backend_status, self.backend_type = 200, 'application/json'
        self.payload = b'{"model":"worker-fixture-chat","choices":[]}'

        class Backend(BaseHTTPRequestHandler):
            def log_message(*_):
                pass

            def do_POST(inner):
                owner.headers = dict(inner.headers)
                owner.body = inner.rfile.read(int(inner.headers['Content-Length']))
                owner.path = inner.path
                owner.calls.append((json.loads(owner.body), owner.headers))
                inner.send_response(owner.backend_status)
                inner.send_header('Content-Type', owner.backend_type)
                inner.send_header('Content-Length', str(len(owner.payload)))
                inner.send_header('Retry-After', '7')
                inner.end_headers()
                inner.wfile.write(owner.payload)
        self.backend = self.server(Backend)
        self.driver.port = self.backend.server_port

    def server(self, handler):
        s = ThreadingHTTPServer(('127.0.0.1', 0), handler)
        s.daemon_threads = True
        threading.Thread(target=s.serve_forever, daemon=True).start()
        self.addCleanup(s.server_close)
        self.addCleanup(s.shutdown)
        return s

    def request(self, method='POST', path='/v1/chat/completions', data=None, auth=True, hub=False, key=KEY):
        s = self.hub_server if hub else self.gateway
        c = http.client.HTTPConnection('127.0.0.1', s.server_port, timeout=5)
        headers = {'Content-Type': 'application/json'}
        if auth:
            headers['Authorization'] = 'Bearer ' + key
        body = json.dumps(data or {'model': 'shared-chat', 'messages': []}) if method == 'POST' else None
        c.request(method, path, body, headers)
        r = c.getresponse()
        result = (r.status, dict(r.getheaders()), r.read())
        c.close()
        return result
