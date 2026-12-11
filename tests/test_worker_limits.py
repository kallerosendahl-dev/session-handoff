"""Deterministic worker boundary tests: no inference or HTTP server."""
import json
import sqlite3
import threading
import unittest
from unittest.mock import patch

import search_worker as worker


class LimitTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.db.execute('CREATE TABLE sessions (id TEXT PRIMARY KEY, document TEXT)')

    def insert(self, sid, msg_count, size):
        doc = dict(id=sid, title='t' * 180, messages=[dict(kind='next_step', text='x' * size)] * msg_count)
        self.db.execute('INSERT INTO sessions VALUES (?, ?)', (sid, json.dumps(doc)))

    def test_packet_rejects_overflow_without_partial_evidence(self):
        self.insert('one', 32, 512)
        self.insert('two', 1, 1)
        self.insert('three', 1, 513)
        self.assertEqual(len(worker.packet(self.db, ['one'])['evidence']), 32)
        for ids in [['one', 'two'], ['three']]:
            with self.assertRaises(ValueError):
                worker.packet(self.db, ids)

    def test_discovery_input_bounds(self):
        self.insert('one', 5, 161)
        with patch.object(worker, 'local_chat', return_value={'ids': []}) as chat:
            worker.discover(self.db, 'query', 'local', 11434)
            row = json.loads(chat.call_args.args[2][1]['content'])['sessions'][0]
            self.assertEqual(row, dict(id='one', title='t' * 120, excerpts=['x' * 160] * 4))
            for i in range(16):
                self.insert(str(i), 0, 0)
            for query, model, port in [('q', 'local', 11434), (' '*5, 'local', 1), ('x'*513, 'local', 1),
                                       ('q', 'name:cloud', 1), ('q', 'http://server', 1), ('q', 'local', 0)]:
                with self.assertRaises(ValueError):
                    worker.discover(self.db, query, model, port)
            self.assertEqual(chat.call_count, 1)

    def test_deadline_bounds_stalled_metadata_request(self):
        release = threading.Event()
        def stalled(*args):
            release.wait(5)
            return {}
        try:
            with patch.object(worker, 'post', stalled), patch.object(worker, 'DEADLINE', 0.05):
                with self.assertRaisesRegex(ValueError, 'timed out'):
                    worker.local_chat(1, 'local', [])
        finally:
            release.set()
