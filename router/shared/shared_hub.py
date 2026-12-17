"""Shared loopback model hub: one active model, fair FIFO admission and lifecycle controls.

This file is identical on the AMD and NVIDIA servers. Everything that depends on the
hardware lives in the server's driver (AMD: dsh/router_driver.py, NVIDIA:
network/router_driver.py) and in router/server.json.

A driver provides:
  catalog()                  -> {route: entry}; entry keys: name, context, backend, engine,
                                owned_by, endpoints (set of POST paths), and optionally quant,
                                input, request_defaults
  aliases()                  -> {legacy id: route}
  current()                  -> the route already serving when the hub starts, or None
  ensure(route, progress)    -> start or switch to route (raises HubError); progress() may raise
                                OSError when the client went away
  stop(idle)                 -> stop the owned worker; True when it stopped
  upstream(route, data)      -> (port, body dict, headers dict, timeout seconds)
  loaded(route), available() -> catalog flags; must not start or load anything
  latched(route), clear_latch(route) -> safety-guard stop latches
  reserved()                 -> owner of a GPU reservation, or None
  activity(path)             -> context manager around each POST (inference activity tracking)
  admitted(route), released(route) -> admission hooks
  health()                   -> extra /health fields
  start_idle(hub)            -> start the idle-unload watcher; returns an object with .status

Admission: one active model. Requests for it may share its capacity only while nobody waits
in front of them, so a queued switch is never starved. The queue is bounded by count and
bytes; a full queue answers 429 with Retry-After. Cancelled, expired and failed waiters are
always removed. Idle unload and /router/unload only run when nothing is active or queued.
"""
from collections import deque
from contextlib import contextmanager
import hmac
import http.client
import json
import select
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit

from contextlib import ExitStack
from shared_transport import ClientWatch, clean_text, clean_error_body, error_payload, sse_error, relay_sse
import shared_names

MAX_BODY = 32 * 1024 * 1024
KEEPALIVE = 10
INFERENCE_PATHS = ('/v1/chat/completions', '/v1/completions', '/v1/responses')
CONTROL_PATHS = ('/router/select', '/router/unload')


class HubError(Exception):
    def __init__(self, status, message, code):
        super().__init__(message)
        self.status, self.code = status, code


class Hub:
    def __init__(self, driver, *, max_queued=8, max_queued_bytes=MAX_BODY, wait_timeout=900,
                 capacity=1, idle_timeout=600):
        if max_queued < 1 or max_queued_bytes < 1 or capacity < 1 or wait_timeout <= 0:
            raise ValueError('Admission limits must be positive')
        self.driver = driver
        self.cond = threading.Condition()
        self.max_queued, self.max_queued_bytes = max_queued, max_queued_bytes
        self.wait_timeout, self.capacity, self.idle_timeout = wait_timeout, capacity, idle_timeout
        self.waiters = deque()
        self.queued_bytes = 0
        self.active = self.loading = None
        self.inflight = 0
        self.switching = False
        self.idle = None

    def snapshot(self):
        with self.cond:
            return {'status': 'ok', 'active_model': self.active, 'loading_model': self.loading,
                    'switching': self.switching, 'busy': self.inflight > 0, 'inflight': self.inflight,
                    'admission_active': self.inflight > 0 or self.switching,
                    'queued': len(self.waiters), 'queued_bytes': self.queued_bytes,
                    'max_queued': self.max_queued, 'max_queued_bytes': self.max_queued_bytes,
                    'max_inflight': self.capacity, 'same_model_concurrency': self.capacity > 1,
                    'queue_timeout_seconds': self.wait_timeout,
                    'idle_timeout_seconds': self.idle_timeout}

    def acquire(self, route, progress=lambda: None, body_bytes=0, timeout=None, select_model=False):
        """FIFO admission; only a contiguous same-model cohort may share capacity."""
        deadline = time.monotonic() + (self.wait_timeout if timeout is None else timeout)
        ticket = object()
        queued = claimed = granted = False
        progress()
        try:
            with self.cond:
                immediate = not self.waiters and not self.switching and (
                    self.inflight == 0 or self.active == route and self.inflight < self.capacity
                    and not select_model)
                if not immediate and (len(self.waiters) >= self.max_queued
                                      or self.queued_bytes + body_bytes > self.max_queued_bytes):
                    raise HubError(429, 'The inference queue is full; retry later.', 'queue_full')
                self.waiters.append((ticket, body_bytes))
                self.queued_bytes += body_bytes
                queued = True
            while True:
                progress()  # Socket checks and writes never hold the admission condition.
                with self.cond:
                    if time.monotonic() >= deadline:
                        raise HubError(503, 'Inference queue wait expired; retry later.', 'queue_timeout')
                    at_head = self.waiters[0][0] is ticket
                    joins = (self.active == route and self.inflight < self.capacity
                             and self.inflight > 0 and not select_model)
                    if at_head and not self.switching and (self.inflight == 0 or joins):
                        self.waiters.popleft()
                        self.queued_bytes -= body_bytes
                        queued = False
                        if self.inflight:
                            self.inflight += 1
                            granted = True
                            self.cond.notify_all()
                            self.driver.admitted(route)
                            return
                        self.switching = claimed = True
                        self.loading = route
                        break
                    self.cond.wait(min(.25, max(0, deadline - time.monotonic())))
            # Latch checks, readiness probes and launcher waits run outside the condition.
            if select_model:
                self.driver.clear_latch(route)
            elif self.driver.latched(route):
                raise HubError(409, 'A safety guard stopped this model. Review its guard log, then '
                               'select it again with POST /router/select.', 'safety_guard_latched')
            self.driver.ensure(route, progress)
            progress()
            with self.cond:
                self.active = route
                self.inflight += 1
                granted = True
            self.driver.admitted(route)
        finally:
            with self.cond:
                if queued:
                    self.waiters.remove((ticket, body_bytes))
                    self.queued_bytes -= body_bytes
                if claimed:
                    self.switching = False
                    if not granted:
                        self.loading = None
                self.cond.notify_all()

    def response_started(self):
        with self.cond:
            self.loading = None

    def release(self):
        with self.cond:
            if self.inflight <= 0:
                raise RuntimeError('No inference admission is held')
            self.inflight -= 1
            if not self.inflight:
                self.loading = None
            route = self.active
            self.cond.notify_all()
        self.driver.released(route)

    @contextmanager
    def exclusive(self):
        """Yield True while nothing is active, switching or queued; the queue waits meanwhile."""
        with self.cond:
            free = not (self.inflight or self.switching or self.waiters)
            if free:
                self.switching = True
        try:
            yield free
        finally:
            if free:
                with self.cond:
                    self.switching = False
                    self.cond.notify_all()

    def rediscover(self, route):
        with self.cond:
            self.active = route
            self.loading = None

    def forget(self):
        """The worker is gone (idle unload or an explicit unload)."""
        with self.cond:
            self.active = self.loading = None

    def unload(self, idle=False):
        with self.exclusive() as free:
            if not free:
                if idle:
                    return False
                raise HubError(409, 'A reply or model switch is active; retry later.', 'backend_busy')
            stopped = self.driver.stop(idle=idle)
            if stopped:
                self.forget()
            return stopped

    def unload_idle(self):
        """The idle watcher's entry point; never interrupts queued or active work."""
        return self.unload(idle=True)


def apply_request_defaults(data, entry):
    """Apply an entry's request defaults while keeping explicit per-request values."""
    body = dict(data)
    for key, default in (entry.get('request_defaults') or {}).items():
        if isinstance(default, dict):
            actual = body.get(key)
            if actual is None:
                actual = {}
            if not isinstance(actual, dict):
                raise HubError(400, 'Invalid request options: ' + key, 'bad_request')
            body[key] = dict(default, **actual)
        elif key not in body:
            body[key] = default
    return body


class Handler(BaseHTTPRequestHandler):
    """Loopback HTTP surface of the hub. self.server carries: hub, driver, config, key."""
    protocol_version = 'HTTP/1.1'
    timeout = 60

    def log_message(self, fmt, *args):
        # Method and path only: never bodies, credentials or query strings.
        if self.server.config.get('log_requests', True):
            print(self.command, urlsplit(self.path).path, flush=True)

    @property
    def hub(self):
        return self.server.hub

    @property
    def driver(self):
        return self.server.hub.driver

    def secrets(self):
        return (self.server.key,) if self.server.key else ()

    def send_json(self, status, value):
        body = json.dumps(value).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        if status in (429, 503):
            self.send_header('Retry-After', '5')
        if status == 401:
            self.send_header('WWW-Authenticate', 'Bearer realm="local-llm"')
        self.end_headers()
        self.wfile.write(body)

    def error_json(self, status, message, code):
        self.send_json(status, {'error': {'message': clean_text(message, self.secrets()), 'code': code,
                                          'type': 'invalid_request_error' if status < 500 else 'backend_error'}})

    def authorized(self):
        """The hub listens on loopback only. Where the server config asks for it, it also needs the key."""
        if not self.server.config.get('hub_requires_key'):
            return True
        values = self.headers.get_all('Authorization') or []
        supplied = values[0][7:].encode() if len(values) == 1 and values[0].startswith('Bearer ') else b''
        if not supplied or not hmac.compare_digest(supplied, self.server.key.encode()):
            self.error_json(401, 'A valid local API key is required.', 'invalid_api_key')
            return False
        return True

    # Catalog -------------------------------------------------------------------------------

    def names(self):
        return shared_names.api_names(self.server.config['root'], self.server.config['server'])

    def catalog(self):
        """The catalog as clients see it: shared API names as ids, internal route ids in 'route'."""
        routes = self.driver.catalog()
        ids = shared_names.public_ids(routes, self.names())
        snapshot = self.hub.snapshot()
        available = self.driver.available()
        models = {}
        for route, entry in routes.items():
            loaded = (route == snapshot['active_model'] and snapshot['loading_model'] is None
                      and self.driver.loaded(route))
            model = {'id': ids[route], 'object': 'model', 'created': 0, 'owned_by': entry['owned_by'],
                     'name': entry['name'], 'route': route, 'backend': entry['backend'],
                     'engine': entry['engine'], 'context_length': entry['context'],
                     'context_window': entry['context'], 'max_model_len': entry['context'],
                     'loaded': loaded, 'backend_available': route in available if available is not None else loaded,
                     'auto_start': True}
            for key in ('quant', 'input'):
                if key in entry:
                    model[key] = entry[key]
            models[ids[route]] = model
        return models

    def resolve(self, name):
        return shared_names.resolve(name, self.driver.catalog(), self.names(), self.driver.aliases())

    def health(self):
        state = self.hub.snapshot()
        routes = self.driver.catalog()
        ids = shared_names.public_ids(routes, self.names())
        reserved = self.driver.reserved()
        state.update(server=self.server.config['server'],
                     active_api_name=ids.get(state['active_model']),
                     active_backend=routes.get(state['active_model'], {}).get('backend'),
                     gpu_reserved=bool(reserved), models=len(routes),
                     latched=sorted(ids[r] for r in routes if self.driver.latched(r)),
                     idle_state=getattr(self.hub.idle, 'status', 'not started'))
        state.update(self.driver.health())
        return state

    def do_GET(self):
        self.close_connection = True
        if not self.authorized():
            return
        path = urlsplit(self.path).path
        if path == '/health':
            # Health never probes a worker, loads a model or counts as activity.
            return self.send_json(200, self.health())
        if path == '/v1/models':
            return self.send_json(200, {'object': 'list', 'data': list(self.catalog().values())})
        if path.startswith('/v1/models/'):
            identifier = unquote(path.removeprefix('/v1/models/'))
            route = self.resolve(identifier)
            model = next((m for m in self.catalog().values() if m['route'] == route), None)
            return self.send_json(200, model) if model else self.error_json(404, 'Unknown model.', 'model_not_found')
        self.error_json(404, 'Unknown endpoint.', 'not_found')

    # Requests ------------------------------------------------------------------------------

    def read_body(self):
        values = self.headers.get_all('Content-Length') or []
        if self.headers.get('Transfer-Encoding') or len(values) != 1:
            raise HubError(400, 'Use one Content-Length header; chunked bodies are unsupported.', 'bad_request')
        try:
            length = int(values[0])
        except ValueError:
            raise HubError(400, 'Invalid Content-Length.', 'bad_request') from None
        if not 0 < length <= MAX_BODY:
            raise HubError(413, 'Request must be between 1 byte and 32 MiB.', 'body_size')
        self.connection.settimeout(60)
        try:
            body = self.rfile.read(length)
        except (OSError, TimeoutError):
            raise HubError(400, 'Incomplete request body.', 'bad_request') from None
        if len(body) != length:
            raise HubError(400, 'Incomplete request body.', 'bad_request')
        try:
            data = json.loads(body)
        except (ValueError, UnicodeDecodeError):
            raise HubError(400, 'Invalid JSON request.', 'bad_request') from None
        if not isinstance(data, dict):
            raise HubError(400, 'A JSON object is required.', 'bad_request')
        return data, len(body)

    def do_POST(self):
        if not self.authorized():
            return
        path = urlsplit(self.path).path
        if path not in INFERENCE_PATHS + CONTROL_PATHS:
            return self.error_json(404, 'Unknown endpoint.', 'not_found')
        self.close_connection = True
        with self.driver.activity(path):
            try:
                self.post(path)
            except HubError as error:
                self.error_json(error.status, str(error), error.code)
            except (BrokenPipeError, ConnectionResetError):
                pass

    def post(self, path):
        data, size = self.read_body()
        if path == '/router/unload':
            self.hub.unload()
            return self.send_json(200, {'status': 'unloaded'})
        requested = data.get('model')
        route = self.resolve(requested)
        if route is None:
            raise HubError(404, 'Unknown or retired model. Use GET /v1/models.', 'model_not_found')
        entry = self.driver.catalog()[route]
        if path == '/router/select':
            try:
                self.hub.acquire(route, self.check_client, select_model=True)
            except OSError:
                return
            try:
                self.hub.response_started()
            finally:
                self.hub.release()
            return self.send_json(200, {'status': 'ready', 'model': requested, 'route': route,
                                        'context_window': entry['context']})
        if path not in entry['endpoints']:
            raise HubError(400, entry['engine'] + ' supports ' + ' and '.join(
                {'/v1/chat/completions': 'chat completions', '/v1/completions': 'completions',
                 '/v1/responses': 'Responses'}[p] for p in INFERENCE_PATHS if p in entry['endpoints']) + '.',
                'unsupported_endpoint')
        if 'stream' in data and not isinstance(data['stream'], bool):
            raise HubError(400, 'stream must be a boolean.', 'bad_request')
        if path == '/v1/chat/completions':
            data = apply_request_defaults(data, entry)
        if data.get('stream'):
            return self.stream(route, requested, path, data, size)
        try:
            self.hub.acquire(route, self.check_client, body_bytes=size)
        except OSError:
            return
        try:
            self.forward(route, requested, path, data)
        finally:
            self.hub.release()

    def check_client(self):
        readable, _, _ = select.select([self.connection], [], [], 0)
        if readable and not self.connection.recv(1, socket.MSG_PEEK):
            raise ConnectionResetError('Client disconnected')

    def open_upstream(self, stack, route, path, data):
        port, body, headers, timeout = self.driver.upstream(route, data)
        watch = ClientWatch(self.connection)
        stack.callback(watch.done.set)
        watch.start()
        connection = http.client.HTTPConnection('127.0.0.1', port, timeout=timeout)
        stack.enter_context(watch.connected(connection))
        connection.request('POST', path, json.dumps(body).encode(),
                           dict(headers, **{'Content-Type': 'application/json'}))
        return stack.enter_context(connection.getresponse())

    def forward(self, route, requested, path, data):
        stack = ExitStack()
        started = False
        try:
            response = self.open_upstream(stack, route, path, data)
            self.hub.response_started()
            limit = 32 * 1024 * 1024
            payload = response.read(limit + 1)
            if len(payload) > limit:
                raise HubError(502, 'Backend response exceeds 32 MiB', 'response_too_large')
            if response.status >= 400:
                payload = clean_error_body(payload, self.secrets())
            else:
                payload = shared_names.rename_body(payload, requested)
            self.send_response(response.status)
            self.send_header('Content-Type', response.getheader('Content-Type', 'application/json'))
            self.send_header('Content-Length', str(len(payload)))
            self.send_header('Cache-Control', 'no-store')
            retry = response.getheader('Retry-After')
            if retry and '\r' not in retry and '\n' not in retry:
                self.send_header('Retry-After', retry)
            self.end_headers()
            started = True
            self.wfile.write(payload)
        except HubError as error:
            if not started:
                self.error_json(error.status, str(error), error.code)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except (OSError, http.client.HTTPException):
            if not started:
                self.error_json(503, 'Backend connection failed; see its launcher log.', 'backend_unavailable')
        finally:
            stack.close()

    def stream(self, route, requested, path, data, size):
        # Loading keep-alives need early HTTP headers; later failures travel as SSE errors.
        responses = path == '/v1/responses'
        self.send_response(200)
        self.send_header('Content-Type', 'text/event-stream')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Connection', 'close')
        self.end_headers()
        lock = threading.Lock()

        def write(chunk):
            with lock:
                self.wfile.write(chunk)
                self.wfile.flush()

        label = requested if isinstance(requested, str) else route
        last = [time.monotonic()]

        def progress():
            self.check_client()
            if time.monotonic() - last[0] >= KEEPALIVE:
                write(f': loading {label}\n\n'.encode())
                last[0] = time.monotonic()

        acquired = False
        first = threading.Event()
        stack = ExitStack()
        try:
            self.hub.acquire(route, progress, body_bytes=size)
            acquired = True

            def keepalive():
                while not first.wait(KEEPALIVE):
                    try:
                        write(f': loading {label}\n\n'.encode())
                    except OSError:
                        return
            threading.Thread(target=keepalive, daemon=True).start()
            response = self.open_upstream(stack, route, path, data)
            self.hub.response_started()
            if response.status >= 400 or 'text/event-stream' not in response.getheader('Content-Type', '').lower():
                first.set()
                status = response.status if response.status >= 400 else 502
                return write(sse_error(error_payload(response.read(65536), status, self.secrets()),
                                       responses=responses))

            def output(chunk):
                first.set()
                write(shared_names.rename_frame(chunk, label))
            relay_sse(response, output, self.secrets(), responses=responses)
        except HubError as error:
            try:
                write(sse_error({'message': str(error), 'code': error.code, 'status': error.status},
                                self.secrets(), responses=responses))
            except OSError:
                pass
        except (BrokenPipeError, ConnectionResetError):
            pass
        except (OSError, http.client.HTTPException):
            try:
                write(sse_error({'message': 'Backend stream interrupted.', 'code': 'backend_unavailable',
                                 'status': 503}, responses=responses))
            except OSError:
                pass
        finally:
            first.set()
            try:
                stack.close()
            finally:
                if acquired:
                    self.hub.release()


def make_hub(driver, config):
    queue = config.get('queue', {})
    max_queued = queue.get('max_queued', 8)
    if max_queued == 'catalog':
        max_queued = max(1, len(driver.catalog()))
    return Hub(driver, max_queued=max_queued,
               max_queued_bytes=queue.get('max_queued_bytes', MAX_BODY),
               wait_timeout=queue.get('wait_timeout_s', 900), capacity=queue.get('capacity', 1),
               idle_timeout=config.get('idle_timeout_s', 600))


def serve(driver, config, key=None, port=None, stop=None):
    """Run the hub on 127.0.0.1 until SIGTERM/SIGINT (or until stop is set)."""
    import signal
    hub = make_hub(driver, config)
    hub.active = driver.current()
    hub.idle = driver.start_idle(hub)
    ThreadingHTTPServer.daemon_threads = True
    server = ThreadingHTTPServer(('127.0.0.1', port or config['hub_port']), Handler)
    server.hub, server.config, server.key = hub, config, key or ''
    stop = stop or threading.Event()
    if threading.current_thread() is threading.main_thread():
        for sig in (signal.SIGTERM, signal.SIGINT):
            signal.signal(sig, lambda *_: stop.set())
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f'Model hub ({config["server"]}) on 127.0.0.1:{server.server_port}; active model: '
          f'{hub.active or "none"}.', flush=True)
    try:
        stop.wait()
    finally:
        if hub.idle is not None and hasattr(hub.idle, 'done'):
            hub.idle.done.set()
        # Workers keep running; they are owned by their launchers or units, not the hub.
        server.shutdown()
        server.server_close()
    return server
