"""Shared router contracts: admission, lifecycle controls, catalog, health and HTTP transport."""
from contextlib import closing
import http.client
import json
import socket
import threading
import unittest
from unittest.mock import patch

from fixture import FakeDriver, HttpFixture, KEY, until
import shared_hub as sh
import shared_names


class AdmissionTests(unittest.TestCase):
    def setUp(self):
        self.d = FakeDriver()
        self.h = sh.Hub(self.d, max_queued=3, max_queued_bytes=20, wait_timeout=5)
        self.errors, self.threads = [], []
        self.addCleanup(self.cleanup)

    def cleanup(self):
        for t in self.threads:
            t.join(3)
        self.assertFalse(any(t.is_alive() for t in self.threads))

    def waiter(self, route, action=lambda: None, **kwargs):
        def run():
            try:
                self.h.acquire(route, **kwargs)
                try:
                    action()
                finally:
                    self.h.release()
            except BaseException as e:
                self.errors.append(e)
        t = threading.Thread(target=run, daemon=True)
        t.start()
        self.threads.append(t)
        return t

    def test_fifo_switch_cannot_be_starved_by_later_same_model_traffic(self):
        self.h.acquire('A')
        order = []
        self.waiter('B', lambda: order.append('B'))
        until(lambda: self.h.snapshot()['queued'] == 1)
        for _ in range(2):
            self.waiter('A', lambda: order.append('A'))
        until(lambda: self.h.snapshot()['queued'] == 3)
        self.h.release()
        until(lambda: len(order) == 3)
        self.assertEqual(order, ['B', 'A', 'A'])
        self.assertEqual(self.errors, [])

    def test_queue_count_backpressure(self):
        self.h.max_queued = 1
        self.h.acquire('A')
        self.waiter('A')
        until(lambda: self.h.snapshot()['queued'] == 1)
        try:
            with self.assertRaises(sh.HubError) as e:
                self.h.acquire('B')
            self.assertEqual((e.exception.status, e.exception.code), (429, 'queue_full'))
        finally:
            self.h.release()

    def test_queue_aggregate_body_budget(self):
        self.h.acquire('A')
        self.waiter('A', body_bytes=15)
        until(lambda: self.h.snapshot()['queued'] == 1)
        try:
            with self.assertRaises(sh.HubError):
                self.h.acquire('A', body_bytes=6)
            self.assertEqual(self.h.snapshot()['queued_bytes'], 15)
        finally:
            self.h.release()
        until(lambda: self.h.snapshot()['queued_bytes'] == 0)

    def test_timeout_removes_waiter(self):
        self.h.acquire('A')
        self.waiter('B', timeout=.03, body_bytes=10)
        until(lambda: self.errors)
        self.assertEqual(self.errors[0].code, 'queue_timeout')
        self.assertEqual(self.h.snapshot()['queued_bytes'], 0)
        self.h.release()

    def test_cancelled_head_does_not_block_successor(self):
        cancelled = threading.Event()

        def progress():
            if cancelled.is_set():
                raise ConnectionResetError()
        self.h.acquire('A')
        self.waiter('B', progress=progress, body_bytes=7)
        until(lambda: self.h.snapshot()['queued'] == 1)
        self.waiter('A')
        until(lambda: self.h.snapshot()['queued'] == 2)
        cancelled.set()
        until(lambda: self.errors)
        self.assertIsInstance(self.errors[0], ConnectionResetError)
        self.assertEqual(self.h.snapshot()['queued_bytes'], 0)
        self.h.release()
        until(lambda: self.h.snapshot()['queued'] == 0)

    def test_idle_cannot_overtake_queued_work(self):
        with self.h.cond:
            self.h.waiters.append((object(), 0))
        self.assertFalse(self.h.unload_idle())
        self.assertFalse(self.h.switching)
        self.h.waiters.clear()
        self.assertEqual(self.d.stop_calls, [])

    def test_idle_cannot_stop_active_or_loading(self):
        self.h.acquire('A')
        self.assertFalse(self.h.unload_idle())
        self.h.release()
        self.h.switching = True
        self.assertFalse(self.h.unload_idle())
        self.h.switching = False
        self.assertEqual(self.d.stop_calls, [])

    def test_idle_unload_stops_and_forgets_the_active_model(self):
        self.h.acquire('A')
        self.h.release()
        self.assertTrue(self.h.unload_idle())
        self.assertEqual(self.d.stop_calls, [True])
        self.assertIsNone(self.h.snapshot()['active_model'])

    def test_explicit_unload_is_refused_while_busy(self):
        self.h.acquire('A')
        with self.assertRaises(sh.HubError) as e:
            self.h.unload()
        self.assertEqual((e.exception.status, e.exception.code), (409, 'backend_busy'))
        self.h.release()
        self.assertTrue(self.h.unload())
        self.assertEqual(self.d.stop_calls, [False])

    def test_exclusive_section_holds_new_requests_until_it_ends(self):
        done = threading.Event()
        with self.h.exclusive() as free:
            self.assertTrue(free)
            self.waiter('A', done.set)
            until(lambda: self.h.snapshot()['queued'] == 1)
            self.assertFalse(done.is_set())
        self.assertTrue(done.wait(2))

    def test_progress_does_not_hold_condition(self):
        entered, resume = threading.Event(), threading.Event()

        def progress():
            entered.set()
            resume.wait(2)
        self.waiter('A', progress=progress)
        self.assertTrue(entered.wait(2))
        self.assertEqual(self.h.snapshot()['inflight'], 0)
        resume.set()

    def test_start_failure_releases_claim_and_queue_recovers(self):
        self.d.ensure_error = sh.HubError(503, 'failed', 'backend_start_failed')
        with self.assertRaises(sh.HubError):
            self.h.acquire('B')
        self.assertFalse(self.h.switching)
        self.assertIsNone(self.h.loading)
        self.d.ensure_error = None
        self.h.acquire('A')
        self.h.release()

    def test_same_model_joins_without_a_new_start_and_switch_drains(self):
        self.h.capacity = 2
        self.h.acquire('A')
        self.h.acquire('A')
        self.assertEqual(self.d.ensure_calls, ['A'])
        done = threading.Event()
        self.waiter('B', done.set)
        until(lambda: self.h.snapshot()['queued'] == 1)
        self.h.release()
        self.assertFalse(done.is_set())
        self.h.release()
        self.assertTrue(done.wait(2))

    def test_loading_visible_until_backend_headers_and_release_clears(self):
        self.h.acquire('A')
        self.assertEqual(self.h.snapshot()['loading_model'], 'A')
        self.h.response_started()
        self.assertIsNone(self.h.snapshot()['loading_model'])
        self.h.release()
        self.assertIsNone(self.h.snapshot()['loading_model'])

    def test_release_without_admission_fails(self):
        with self.assertRaises(RuntimeError):
            self.h.release()

    def test_latched_model_is_not_reloaded_until_selected(self):
        self.d.latches.add('A')
        with self.assertRaises(sh.HubError) as e:
            self.h.acquire('A')
        self.assertEqual((e.exception.status, e.exception.code), (409, 'safety_guard_latched'))
        self.assertEqual(self.d.ensure_calls, [])
        self.h.acquire('A', select_model=True)
        self.h.release()
        self.assertEqual((self.d.cleared, self.d.ensure_calls), (['A'], ['A']))

    def test_select_waits_for_an_active_same_model_reply(self):
        self.h.capacity = 2
        self.h.acquire('A')
        done = threading.Event()
        self.waiter('A', done.set, select_model=True)
        until(lambda: self.h.snapshot()['queued'] == 1)
        self.assertFalse(done.is_set())
        self.h.release()
        self.assertTrue(done.wait(2))

    def test_hooks_track_admission(self):
        self.h.acquire('A')
        self.h.release()
        self.assertEqual((self.d.admits, self.d.releases), (1, 1))

    def test_make_hub_reads_queue_settings(self):
        h = sh.make_hub(self.d, {'queue': {'max_queued': 'catalog', 'max_queued_bytes': 99, 'wait_timeout_s': 7},
                                 'idle_timeout_s': 600})
        self.assertEqual((h.max_queued, h.max_queued_bytes, h.wait_timeout, h.capacity), (2, 99, 7, 1))


class NamesTests(unittest.TestCase):
    def test_resolve_order_and_unknown(self):
        routes = {'r1': {}, 'r2': {}}
        names = {'shared-1': 'r1', 'stale': 'gone'}
        self.assertEqual(shared_names.resolve('r2', routes, names), 'r2')
        self.assertEqual(shared_names.resolve('shared-1', routes, names), 'r1')
        self.assertEqual(shared_names.resolve('legacy', routes, names, {'legacy': 'r2'}), 'r2')
        self.assertIsNone(shared_names.resolve('stale', routes, names))
        self.assertIsNone(shared_names.resolve(None, routes, names))

    def test_real_shared_file_maps_both_servers(self):
        from fixture import ROOT
        catalog = json.loads((ROOT / 'benchmarks/shared/models.json').read_text())
        expected = catalog['api_names']
        self.assertTrue(expected)
        for server in ('amd', 'nvidia'):
            names = shared_names.api_names(ROOT, server)
            self.assertEqual(names, {key: pair[server] for key, pair in expected.items()})
            self.assertEqual(len(set(names.values())), len(expected), server)

    def test_frames_renamed_and_other_lines_unchanged(self):
        raw = b'data: {"model":"internal","choices":[]}\n\n'
        self.assertEqual(json.loads(shared_names.rename_frame(raw, 'shared')[6:])['model'], 'shared')
        done = b'data: [DONE]\n\n'
        self.assertEqual(shared_names.rename_frame(done, 'shared'), done)
        event = b'event: response.completed\ndata: {"type":"response.completed","response":{"model":"internal"}}\n\n'
        out = shared_names.rename_frame(event, 'shared')
        self.assertTrue(out.startswith(b'event: response.completed\n'))
        self.assertIn(b'"model": "shared"', out)
        crlf = b'data: {"model":"internal"}\r\n\r\n'
        self.assertTrue(shared_names.rename_frame(crlf, 'shared').endswith(b'}\r\n\r\n'))
        self.assertEqual(shared_names.rename_body(b'not json', 'x'), b'not json')
        raw = b'{"id":"resp_1","output":[]}'
        self.assertIs(shared_names.rename_body(raw, 'x'), raw)  # no model field: bytes untouched


class HttpTests(HttpFixture, unittest.TestCase):
    def test_health_requires_authentication_and_network(self):
        self.assertEqual(self.request('GET', '/health', auth=False)[0], 401)
        self.assertEqual(self.request('GET', '/health', key='wrong-key-' + 'y' * 30)[0], 401)
        with patch.object(self.gateway, 'allowed', []):
            self.assertEqual(self.request('GET', '/health')[0], 403)

    def test_health_is_consistent_sanitized_and_starts_nothing(self):
        self.driver.reservation = '/root/private/reservation'
        a, b = self.request('GET', '/health'), self.request('GET', '/health', hub=True)
        self.assertEqual(json.loads(a[2]), json.loads(b[2]))
        state = json.loads(a[2])
        self.assertTrue(state['gpu_reserved'])
        self.assertNotIn(b'/root', a[2])
        for key in ('active_model', 'loading_model', 'busy', 'inflight', 'queued', 'max_queued',
                    'max_inflight', 'idle_timeout_seconds', 'latched', 'server', 'fixture_extra'):
            self.assertIn(key, state)
        self.assertEqual((self.driver.ensure_calls, self.driver.activity_paths), ([], []))

    def test_catalog_lists_shared_names_with_routes_and_both_field_sets(self):
        status, _, body = self.request('GET', '/v1/models')
        self.assertEqual(status, 200)
        models = {m['id']: m for m in json.loads(body)['data']}
        self.assertEqual(set(models), {'shared-chat', 'shared-native'})
        m = models['shared-chat']
        self.assertEqual(m['route'], 'fixture-chat')
        for key in ('context_length', 'context_window', 'max_model_len', 'backend', 'engine', 'loaded',
                    'backend_available', 'auto_start', 'owned_by', 'name', 'quant'):
            self.assertIn(key, m)
        self.assertFalse(m['loaded'])
        self.assertEqual(json.loads(self.request('GET', '/v1/models/fixture-chat')[2])['id'], 'shared-chat')
        self.assertEqual(json.loads(self.request('GET', '/v1/models/old-chat')[2])['id'], 'shared-chat')
        self.assertEqual(self.request('GET', '/v1/models/unknown')[0], 404)
        self.assertEqual(self.driver.ensure_calls, [])

    def test_shared_name_route_and_alias_all_work_and_are_renamed_back(self):
        for model in ('shared-chat', 'fixture-chat', 'old-chat'):
            with self.subTest(model=model):
                status, _, data = self.request(data={'model': model, 'messages': []})
                self.assertEqual(status, 200)
                self.assertEqual(json.loads(self.body)['model'], 'worker-fixture-chat')
                self.assertEqual(json.loads(data)['model'], model)
        self.assertEqual(self.request(data={'model': 'unknown', 'messages': []})[0], 404)

    def test_external_credentials_never_reach_the_worker(self):
        self.request()
        self.assertNotIn('Authorization', self.headers)
        self.driver.worker_headers = {'Authorization': 'Bearer worker-only'}
        self.request()
        self.assertEqual(self.headers['Authorization'], 'Bearer worker-only')

    def test_request_defaults_endpoint_rules_and_stream_type(self):
        self.request(data={'model': 'shared-native', 'messages': [], 'chat_template_kwargs': {'extra': 1}})
        sent = json.loads(self.body)
        self.assertEqual(sent['temperature'], 0.6)
        self.assertEqual(sent['chat_template_kwargs'], {'thinking': True, 'extra': 1})
        self.request(data={'model': 'shared-native', 'messages': [], 'temperature': 0.1})
        self.assertEqual(json.loads(self.body)['temperature'], 0.1)
        status, _, body = self.request(path='/v1/completions', data={'model': 'shared-native', 'prompt': 'x'})
        self.assertEqual((status, json.loads(body)['error']['code']), (400, 'unsupported_endpoint'))
        status, _, _ = self.request(data={'model': 'shared-chat', 'stream': 'yes'})
        self.assertEqual(status, 400)
        self.assertEqual(self.request(path='/models/load')[0], 404)

    def test_backend_http_json_status_code_and_retry_after_survive(self):
        self.backend_status, self.payload = 422, b'{"error":{"message":"too long", "code":"context_length"}}'
        status, headers, data = self.request()
        self.assertEqual((status, headers['Retry-After']), (422, '7'))
        self.assertEqual(json.loads(data)['error']['code'], 'context_length')

    def test_backend_plaintext_status_detail_and_redaction(self):
        self.backend_status, self.backend_type = 503, 'text/plain'
        self.payload = ('out of memory /root/private/log Bearer worker-secret ' + KEY).encode()
        status, _, data = self.request()
        self.assertEqual(status, 503)
        self.assertIn(b'out of memory', data)
        for secret in [b'/root', b'worker-secret', KEY.encode()]:
            self.assertNotIn(secret, data)

    def test_streamed_http_error_keeps_status_code_and_done(self):
        self.backend_status = 429
        self.payload = b'{"error":{"message":"busy", "code":"limit", "type":"rate_limit_error"}}'
        status, _, data = self.request(data={'model': 'shared-chat', 'stream': True})
        self.assertEqual(status, 200)
        e = json.loads(data.split(b'\n\n')[0][6:])['error']
        self.assertEqual((e['status'], e['code'], e['type']), (429, 'limit', 'rate_limit_error'))
        self.assertEqual(data.count(b'[DONE]'), 1)
        until(lambda: self.hub.inflight == 0)

    def test_tool_sse_survives_both_hops_with_the_name_renamed(self):
        self.backend_type = 'text/event-stream'
        self.payload = (b'data: {"model":"worker-fixture-chat","choices":[{"delta":{"tool_calls":[{"id":"call_1",'
                        b'"function":{"name":"read_file","arguments":"{}"}}]}}]}\n\ndata: [DONE]\n\n')
        data = self.request(data={'model': 'shared-chat', 'stream': True})[2]
        first = json.loads(data.split(b'\n\n')[0][6:])
        self.assertEqual(first['model'], 'shared-chat')
        self.assertEqual(first['choices'][0]['delta']['tool_calls'][0]['function']['name'], 'read_file')
        self.assertTrue(data.endswith(b'data: [DONE]\n\n'))
        until(lambda: self.hub.inflight == 0)

    def test_error_inside_200_sse_preserves_code_and_redacts_external_key(self):
        self.backend_type = 'text/event-stream'
        self.payload = ('data: {"error":{"message":"' + KEY + '", "code":"native_failure", "status":500}}\n\n').encode()
        data = self.request(data={'model': 'shared-chat', 'stream': True})[2]
        self.assertNotIn(KEY.encode(), data)
        self.assertIn(b'native_failure', data)
        self.assertEqual(data.count(b'[DONE]'), 1)

    def test_stream_json_error_with_http_200_is_reported(self):
        self.payload = b'{"error":{"message":"native refused","code":"native_error"}}'
        data = self.request(data={'model': 'shared-chat', 'stream': True})[2]
        self.assertIn(b'native refused', data)
        self.assertEqual(data.count(b'[DONE]'), 1)

    def test_queue_full_has_retry_after(self):
        with patch.object(self.hub, 'acquire', side_effect=sh.HubError(429, 'retry', 'queue_full')):
            status, headers, data = self.request()
        self.assertEqual((status, headers['Retry-After']), (429, '5'))
        self.assertEqual(json.loads(data)['error']['code'], 'queue_full')

    def test_start_failure_is_an_error_not_a_forward(self):
        self.driver.ensure_error = sh.HubError(503, 'GPUs are reserved; no backend was started.', 'gpu_reserved')
        status, _, data = self.request()
        self.assertEqual((status, json.loads(data)['error']['code']), (503, 'gpu_reserved'))
        self.assertEqual(self.calls, [])
        data = self.request(data={'model': 'shared-chat', 'stream': True})[2]
        self.assertIn(b'gpu_reserved', data)
        self.assertEqual(self.calls, [])

    def test_select_preloads_and_clears_a_latch(self):
        self.driver.latches.add('fixture-chat')
        status, _, body = self.request(data={'model': 'shared-chat', 'stream': True})
        self.assertIn(b'safety_guard_latched', body)
        status, _, body = self.request(path='/router/select', data={'model': 'shared-chat'})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body), {'status': 'ready', 'model': 'shared-chat', 'route': 'fixture-chat',
                                            'context_window': 4096})
        self.assertEqual((self.driver.cleared, self.calls), (['fixture-chat'], []))
        self.assertEqual(self.request()[0], 200)
        models = {m['id']: m for m in json.loads(self.request('GET', '/v1/models')[2])['data']}
        self.assertTrue(models['shared-chat']['loaded'])

    def test_unload_endpoint(self):
        self.request()
        status, _, body = self.request(path='/router/unload', data={})
        self.assertEqual((status, json.loads(body)), (200, {'status': 'unloaded'}))
        self.assertEqual(self.driver.stop_calls, [False])
        self.hub.acquire('fixture-chat')
        try:
            status, _, body = self.request(path='/router/unload', data={})
            self.assertEqual((status, json.loads(body)['error']['code']), (409, 'backend_busy'))
        finally:
            self.hub.release()

    def test_activity_hook_wraps_posts_only(self):
        self.request('GET', '/v1/models')
        self.request()
        self.assertEqual(self.driver.activity_paths, ['/v1/chat/completions'])

    def test_external_stream_disconnect_removes_hub_waiter(self):
        self.hub.acquire('fixture-native')
        c = http.client.HTTPConnection('127.0.0.1', self.gateway.server_port)
        c.request('POST', '/v1/chat/completions', json.dumps({'model': 'shared-chat', 'stream': True}),
                  {'Authorization': 'Bearer ' + KEY})
        try:
            response = c.getresponse()
            self.assertEqual(response.status, 200)
            until(lambda: self.hub.snapshot()['queued'] == 1)
            response.close()
            c.close()
            until(lambda: self.hub.snapshot()['queued'] == 0)
        finally:
            self.hub.release()
            c.close()

    def test_external_nonstream_disconnect_removes_hub_waiter(self):
        self.hub.acquire('fixture-native')
        c = http.client.HTTPConnection('127.0.0.1', self.gateway.server_port)
        c.request('POST', '/v1/chat/completions', json.dumps({'model': 'shared-chat'}),
                  {'Authorization': 'Bearer ' + KEY})
        try:
            until(lambda: self.hub.snapshot()['queued'] == 1)
            c.close()
            until(lambda: self.hub.snapshot()['queued'] == 0)
        finally:
            self.hub.release()
            c.close()

    def test_external_disconnect_interrupts_active_worker(self):
        from http.server import BaseHTTPRequestHandler
        for stream, headers in ((False, False), (False, True), (True, True)):
            with self.subTest(stream=stream, headers=headers):
                entered, closed = threading.Event(), threading.Event()

                class Blocked(BaseHTTPRequestHandler):
                    def log_message(*_):
                        pass

                    def do_POST(inner):
                        inner.rfile.read(int(inner.headers['Content-Length']))
                        if headers:
                            inner.send_response(200)
                            inner.send_header('Content-Type', 'text/event-stream' if stream else 'application/json')
                            inner.end_headers()
                        entered.set()
                        inner.connection.settimeout(5)
                        if not inner.connection.recv(1):
                            closed.set()

                self.backend.RequestHandlerClass = Blocked
                c = http.client.HTTPConnection('127.0.0.1', self.gateway.server_port, timeout=5)
                with closing(c):
                    c.request('POST', '/v1/chat/completions', json.dumps({'model': 'shared-chat', 'stream': stream}),
                              {'Authorization': 'Bearer ' + KEY})
                    self.assertTrue(entered.wait(3))
                self.assertTrue(closed.wait(3))
                until(lambda: self.hub.snapshot()['inflight'] == 0)

    def test_framing_rules(self):
        for headers in ({'Content-Length': '2', 'Transfer-Encoding': 'chunked'}, {}):
            for port in (self.gateway.server_port, self.hub_server.server_port):
                s = socket.create_connection(('127.0.0.1', port), timeout=5)
                lines = ['POST /v1/chat/completions HTTP/1.1', 'Host: x', 'Authorization: Bearer ' + KEY]
                lines += [f'{k}: {v}' for k, v in headers.items()]
                s.sendall(('\r\n'.join(lines) + '\r\n\r\n{}').encode())
                self.assertIn(b' 400 ', s.recv(200))
                s.close()

    def test_hub_unavailable_is_reported(self):
        probe = socket.socket()
        probe.bind(('127.0.0.1', 0))
        unused = probe.getsockname()[1]
        probe.close()
        with patch.dict(self.config, {'hub_port': unused}):
            status, _, body = self.request()
        self.assertEqual((status, json.loads(body)['error']['code']), (503, 'hub_unavailable'))


class KeyedHubTests(HttpFixture, unittest.TestCase):
    hub_requires_key = True

    def test_hub_requires_the_key_and_the_gateway_supplies_it(self):
        self.assertEqual(self.request('GET', '/health', hub=True, auth=False)[0], 401)
        self.assertEqual(self.request('GET', '/health', hub=True)[0], 200)
        self.assertEqual(self.request()[0], 200)
        self.assertEqual(self.request(path='/router/unload', data={})[0], 200)


if __name__ == '__main__':
    unittest.main()
