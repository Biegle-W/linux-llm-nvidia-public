"""Shared authenticated API gateway (LAN/Tailscale). Identical on the AMD and NVIDIA servers.

It checks the client network and the API key, then forwards to the loopback model hub, which
owns all model state. Responses requests that declare a web-search tool go through the local
search bridge (shared_web_search.py), whose model turns also go through the hub. The external key
never reaches a worker; the hub receives it only where router/server.json asks for it.
"""
import argparse
import hmac
import http.client
import ipaddress
import json
import select
import signal
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from shared_transport import clean_error_body, relay_sse, sse_error
import shared_web_search as web_search

MAX_BODY = 32 * 1024 * 1024
POST_PATHS = ('/v1/chat/completions', '/v1/completions', '/v1/responses', '/router/select', '/router/unload')


class Handler(BaseHTTPRequestHandler):
    """self.server carries: key (str), allowed (networks), config (router/server.json)."""
    protocol_version = 'HTTP/1.1'
    timeout = 60

    def log_message(self, fmt, *args):
        # Never log credentials, query strings or request/response bodies.
        if self.server.config.get('log_requests', True):
            print(self.client_address[0], self.command, urlsplit(self.path).path, flush=True)

    def send_json(self, status, value):
        body = json.dumps(value).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Connection', 'close')
        if status in (429, 503):
            self.send_header('Retry-After', '5')
        if status == 401:
            self.send_header('WWW-Authenticate', 'Bearer realm="local-llm"')
        self.end_headers()
        self.wfile.write(body)
        self.close_connection = True

    def error_json(self, status, message, code):
        return self.send_json(status, {'error': {'message': str(message).replace(self.server.key, '[redacted]'),
                                                 'type': 'invalid_request_error' if status < 500 else 'backend_error',
                                                 'code': code}})

    def authorized(self):
        try:
            address = ipaddress.ip_address(self.client_address[0])
        except ValueError:
            self.error_json(403, 'Invalid client address.', 'network_denied')
            return False
        if not any(address in subnet for subnet in self.server.allowed):
            self.error_json(403, 'Client network is not allowed.', 'network_denied')
            return False
        values = self.headers.get_all('Authorization') or []
        supplied = values[0][7:].encode() if len(values) == 1 and values[0].startswith('Bearer ') else b''
        if not supplied or not hmac.compare_digest(supplied, self.server.key.encode()):
            self.error_json(401, 'A valid local LLM API key is required.', 'invalid_api_key')
            return False
        return True

    def hub_headers(self):
        """Headers for loopback hub calls; the key goes along only where the hub requires it."""
        if self.server.config.get('hub_requires_key'):
            return {'Authorization': 'Bearer ' + self.server.key}
        return {}

    def do_GET(self):
        if not self.authorized():
            return
        path = urlsplit(self.path).path
        if path not in ('/health', '/v1/models') and not path.startswith('/v1/models/'):
            return self.error_json(404, 'Unknown endpoint.', 'not_found')
        self.relay('GET', path, None)

    def do_POST(self):
        if not self.authorized():
            return
        path = urlsplit(self.path).path
        if path not in POST_PATHS:
            return self.error_json(404, 'Unknown endpoint.', 'not_found')
        values = self.headers.get_all('Content-Length') or []
        if self.headers.get('Transfer-Encoding') or len(values) != 1:
            return self.error_json(400, 'Use one Content-Length header; chunked bodies are unsupported.', 'bad_request')
        try:
            length = int(values[0])
        except ValueError:
            return self.error_json(400, 'Invalid Content-Length.', 'bad_request')
        if not 0 < length <= MAX_BODY:
            return self.error_json(413, 'Request must be between 1 byte and 32 MiB.', 'body_size')
        self.connection.settimeout(60)
        try:
            body = self.rfile.read(length)
        except (OSError, TimeoutError):
            return self.error_json(400, 'Incomplete request body.', 'bad_request')
        if len(body) != length:
            return self.error_json(400, 'Incomplete request body.', 'bad_request')
        if path == '/v1/responses':
            try:
                data = json.loads(body)
            except (ValueError, UnicodeDecodeError):
                data = None
            if isinstance(data, dict) and isinstance(data.get('model'), str):
                bridge = web_search.handles(data)
                print('Responses local-search bridge:', 'selected' if bridge else 'unused', flush=True)
                if bridge:
                    return web_search.serve(self, data, self.server.config['hub_port'], self.hub_headers())
        self.relay('POST', path, body)

    def relay(self, method, path, body):
        connection = http.client.HTTPConnection('127.0.0.1', self.server.config['hub_port'], timeout=86400)
        finished, disconnected = threading.Event(), threading.Event()
        started = stream = False
        secrets = (self.server.key,)
        try:
            connection.connect()
            upstream = connection.sock

            def watch_client():
                # Propagate external disconnects even while waiting for hub headers.
                while not finished.wait(.25):
                    try:
                        readable, _, _ = select.select([self.connection], [], [], 0)
                        if not readable or self.connection.recv(1, socket.MSG_PEEK):
                            continue
                    except OSError:
                        pass
                    disconnected.set()
                    try:
                        upstream.shutdown(socket.SHUT_RDWR)
                    except OSError:
                        pass
                    return
            threading.Thread(target=watch_client, daemon=True).start()
            headers = self.hub_headers()
            if body is not None:
                headers['Content-Type'] = 'application/json'
            connection.request(method, path, body, headers)
            response = connection.getresponse()
            content_type = response.getheader('Content-Type', 'application/json')
            stream = 'text/event-stream' in content_type.lower()
            self.send_response(response.status)
            self.send_header('Content-Type', content_type)
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Connection', 'close')
            retry = response.getheader('Retry-After')
            if retry and '\r' not in retry and '\n' not in retry:
                self.send_header('Retry-After', retry)
            self.end_headers()
            started = True
            self.close_connection = True

            def output(chunk):
                self.wfile.write(chunk)
                self.wfile.flush()
            if response.status >= 400:
                output(clean_error_body(response.read(MAX_BODY + 1), secrets))
            elif stream:
                relay_sse(response, output, secrets, responses=path == '/v1/responses')
            else:
                while chunk := response.read1(65536):
                    output(chunk)
        except (BrokenPipeError, ConnectionResetError):
            self.close_connection = True
        except (OSError, http.client.HTTPException):
            if disconnected.is_set():
                return
            if not started:
                self.error_json(503, 'The local model hub is not reachable.', 'hub_unavailable')
            elif stream:
                try:
                    self.wfile.write(sse_error({'message': 'Model hub stream interrupted.', 'code': 'hub_unavailable',
                                                'status': 503}, secrets, responses=path == '/v1/responses'))
                    self.wfile.flush()
                except OSError:
                    pass
            self.close_connection = True
        finally:
            finished.set()
            connection.close()


def load_access(path, config):
    """Read the private access file: key, listeners and (optionally) allowed client networks."""
    access = json.loads(Path(path).read_text())
    key_file = Path(access['key_file'])
    if config.get('key_owner_only') and key_file.stat().st_mode & 0o077:
        raise SystemExit('API key must be owner-only.')
    key = key_file.read_text().strip()
    if len(key) < 32:
        raise SystemExit('Refusing to run without a strong API key.')
    allowed = [ipaddress.ip_network(n) for n in access.get('allowed_subnets') or config['default_allowed_subnets']]
    # Binding is explicit: no wildcard sockets, public IPv4 or public IPv6.
    for address in access['listen']:
        ip = ipaddress.ip_address(address)
        if ip.version != 4 or not any(ip in n for n in allowed):
            raise SystemExit('Listeners must be IPv4 addresses inside the allowed private networks.')
    return access, key, allowed


def main(config, argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, default=Path(config['root']) / config['access_config'])
    args = parser.parse_args(argv)
    access, key, allowed = load_access(args.config, config)
    web_search.configure(config.get('web_search', {}))
    config = dict(config, hub_port=access.get('hub_port', config['hub_port']))
    port = access.get('port', config['api_port'])
    ThreadingHTTPServer.daemon_threads = True
    servers, stopped = {}, threading.Event()
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, lambda *_: stopped.set())
    try:
        while not stopped.is_set():
            for address in access['listen']:
                if address in servers:
                    continue
                try:
                    server = ThreadingHTTPServer((address, port), Handler)
                except OSError as error:
                    # Tailscale may get its address after the user service starts.
                    print('Waiting for listener', address, 'errno', error.errno, flush=True)
                    continue
                server.key, server.allowed, server.config = key, allowed, config
                servers[address] = server
                threading.Thread(target=server.serve_forever, daemon=True).start()
                print('Local LLM API listening on', address, port, flush=True)
            stopped.wait(5)
    finally:
        for server in servers.values():
            server.shutdown()
            server.server_close()
