"""Error-preserving loopback transport contracts (shared_transport.py)."""
import http.client
import json
import unittest

import fixture  # noqa: F401  (puts router/shared on sys.path)
import shared_transport as tr


class Response:
    def __init__(self, chunks): self.chunks = iter(chunks)
    def read1(self, _): return next(self.chunks, b'')


class TransportTests(unittest.TestCase):
    def relay(self, data, split=1, secrets=()):
        out = []
        tr.relay_sse(Response([data[i:i+split] for i in range(0, len(data), split)]), out.append, secrets)
        return b''.join(out)

    def test_tool_call_and_alias_events_unchanged_at_every_chunk_boundary(self):
        data = b'data: {"model":"alias","choices":[{"delta":{"tool_calls":[{"function":{"arguments":"{}"}}]}}]}\n\ndata: [DONE]\n\n'
        for split in range(1, len(data)+1): self.assertEqual(self.relay(data, split), data)

    def test_crlf_stream_and_keepalive_unchanged(self):
        data = b': loading\r\n\r\ndata: {"choices":[]}\r\n\r\ndata: [DONE]\r\n\r\n'
        self.assertEqual(self.relay(data), data)

    def test_http_error_preserves_code_type_status(self):
        e = tr.error_payload(b'{"error":{"message":"too long","code":"context_length","type":"invalid_request_error"}}', 422)
        self.assertEqual((e['code'], e['type'], e['status']), ('context_length', 'invalid_request_error', 422))

    def test_plaintext_error_and_private_paths_redacted(self):
        e = tr.error_payload(b'failed /root/person/log.txt Bearer secret', 503)
        self.assertIn('failed', e['message']); self.assertNotIn('/root', e['message']); self.assertNotIn('secret', e['message'])

    def test_stream_error_keeps_fields_redacts_split_secret_and_finishes(self):
        data = b'data: {"error":{"message":"bad TOPSECRET","code":"overloaded","status":429}}\n\ndata: {"choices":[]}\n\n'
        out = self.relay(data, secrets=('TOPSECRET',))
        self.assertIn(b'overloaded', out); self.assertIn(b'429', out); self.assertNotIn(b'TOPSECRET', out)
        self.assertNotIn(b'choices', out); self.assertEqual(out.count(b'[DONE]'), 1)

    def test_event_error_plaintext_is_preserved(self):
        out = self.relay(b'event: error\ndata: backend exploded\n\n')
        self.assertIn(b'backend exploded', out); self.assertIn(b'502', out)

    def test_named_error_event_preserves_top_level_status(self):
        for data in [b'event: error\ndata: {"message":"busy","code":"limit","status":429}\n\n',
                     b'data: {"error":{"message":"busy","code":"limit"},"status":429}\n\n']:
            out = self.relay(data)
            error = json.loads(out.split(b'\n\n')[0][6:])['error']
            self.assertEqual((error['status'], error['code']), (429, 'limit'))

    def test_openai_error_object_with_numeric_code_keeps_status(self):
        out = self.relay(b'data: {"object":"error","message":"bad prompt","code":400}\n\n')
        error = json.loads(out.split(b'\n\n')[0][6:])['error']
        self.assertEqual((error['status'], error['code']), (400, 400))

    def test_truncated_stream_is_failure(self):
        with self.assertRaises(http.client.HTTPException): self.relay(b'data: {"choices":[]}\n\n')

    def test_json_body_redaction_preserves_valid_json(self):
        out = tr.clean_error_body(b'{"error":{"message":"/root/person/file api_key=secret TOPSECRET"}}', ('TOPSECRET',))
        self.assertNotIn(b'TOPSECRET', out); self.assertNotIn(b'api_key=secret', out); json.loads(out)


if __name__ == '__main__':
    unittest.main()
