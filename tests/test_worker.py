"""CLI integration. The HTTP server is an Ollama protocol double, not inference."""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


class WorkerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = Path(tmp.name) / 'sessions.db'
        self.cli('import', *sorted((ROOT / 'fixtures').glob('*.json')))

    def cli(self, *args, fail=False) -> Any:
        p = subprocess.run([sys.executable, str(ROOT / 'session_handoff.py'), '--store',
                            str(self.store), *map(str, args)], capture_output=True, timeout=35)
        if fail:
            self.assertNotEqual(p.returncode, 0)
            self.assertNotIn(b'Traceback', p.stderr)
            self.assertEqual(p.stdout, b'')
            return p.stderr
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout)

    def test_selected_packet_without_model(self):
        ids = ['codex-export', 'inventory-followup']
        packet = self.cli('packet', *ids)
        expected = []
        for sid in ids:
            doc = json.loads((ROOT / 'fixtures' / (sid + '.json')).read_text(encoding='utf-8'))
            expected.extend(dict(kind=m['kind'], text=m['text'], citation=f'[{sid}:{i}]')
                            for i, m in enumerate(doc['messages'], 1)
                            if m['kind'] in ('confirmed_decision', 'next_step'))
        self.assertEqual(packet, dict(session_ids=ids, evidence=expected))
        self.cli('packet', ids[0], 'missing', fail=True)
        self.cli('packet', ids[0], ids[0], fail=True)

    @unittest.skipUnless(os.getenv('SESSION_HANDOFF_LIVE_MODEL'), 'no explicitly configured live local model')
    def test_real_model_inventory_discovery(self):
        hits = self.cli('discover', 'Find both inventory export sessions, not the reading list.',
                        '--model', os.environ['SESSION_HANDOFF_LIVE_MODEL'])
        self.assertEqual(hits['status'], 'ask_user')
        self.assertEqual({x['id'] for x in hits['candidates']}, {'codex-export', 'inventory-followup'})

    def server(self):
        calls = []
        state: dict[str, Any] = dict(ids=[], remote=False, status=200)

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                calls.append((self.path, body))
                self.send_response(state['status'])
                self.send_header('Location', '/redirect-target')
                self.end_headers()
                if self.path == '/api/show':
                    result: dict[str, Any] = dict(model_info={'general.architecture': 'fictional'})
                    if state['remote']:
                        result['remote_model'] = 'hosted'
                else:
                    result = dict(done=True, message=dict(role='assistant', content=json.dumps(
                        state.get('answer', dict(ids=state['ids'])))))
                self.wfile.write(json.dumps(result).encode())

            def log_message(self, format, *args):
                pass

        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return state, calls, ['discover', 'inventory export', '--model', 'fictional:local',
                              '--port', str(server.server_port)]

    def test_protocol_double_discovery_then_selection(self):
        state, calls, args = self.server()
        state['ids'] = ['codex-export', 'inventory-followup']
        hits = self.cli(*args)
        self.assertEqual(hits['status'], 'ask_user')
        self.assertEqual([x['id'] for x in hits['candidates']], state['ids'])
        self.assertNotIn('evidence', hits)
        packet = self.cli('packet', *state['ids'])
        self.assertEqual(packet['session_ids'], state['ids'])
        self.assertNotIn('HERMES_ONLY', json.dumps(packet))
        self.assertEqual([path for path, _ in calls], ['/api/show', '/api/chat'])
        body = calls[-1][1]
        self.assertEqual([m['role'] for m in body['messages']], ['system', 'user'])
        self.assertNotIn('tools', body)
        self.assertIs(body['stream'], False)
        self.assertIn('hermes-export', body['messages'][1]['content'])
        state['ids'] = []
        self.assertEqual(self.cli(*args), dict(status='no_match', candidates=[]))
        state['ids'] = ['hermes-export']
        self.assertEqual(self.cli(*args)['status'], 'candidate')

    def test_protocol_double_rejects_untrusted_responses(self):
        state, calls, args = self.server()
        for answer in [dict(ids=['unknown']), dict(ids=['codex-export'] * 2),
                       dict(ids=['codex-export'], facts='invented prose')]:
            state['answer'] = answer
            self.cli(*args, fail=True)
        calls.clear()
        state['remote'] = True
        self.cli(*args, fail=True)
        self.assertEqual([p for p, _ in calls], ['/api/show'])
        calls.clear()
        state['status'] = 307
        self.cli(*args, fail=True)
        self.assertEqual([p for p, _ in calls], ['/api/show'])
