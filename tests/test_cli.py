import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / 'session_handoff.py'


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.work = Path(self.tmp.name)
        self.store = self.work / 'sessions.sqlite3'

    def cli(self, *args, ok=True) -> Any:
        result = subprocess.run([sys.executable, str(CLI), '--store', str(self.store), *map(str, args)],
                                capture_output=True, text=True, encoding='utf-8', timeout=10)
        if ok:
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn('Traceback', result.stderr)
        return result

    def fixture(self, name='one', **updates):
        doc = dict(version=1, id=name, agent='codex', title='Export demo',
                   messages=[dict(kind='text', text='Fictional export discussion')])
        doc.update(updates)
        path = self.work / (name + '.json')
        path.write_text(json.dumps(doc), encoding='utf-8')
        return path

    def test_import_persists_and_reimport_is_idempotent(self):
        path = self.fixture()
        self.assertEqual(self.cli('import', path)['imported'], ['one'])
        self.assertTrue(self.store.is_file())
        self.assertEqual(self.cli('import', path)['unchanged'], ['one'])

    def test_search_is_literal_case_insensitive_and_returns_both_agents(self):
        self.cli('import', self.fixture('one'), self.fixture('two', agent='hermes'))
        hits = self.cli('search', 'EXPORT')['matches']
        self.assertEqual([hit['id'] for hit in hits], ['one', 'two'])
        self.assertEqual(hits[1]['agent'], 'hermes')
        self.assertIn('export', hits[0]['excerpts'][0]['text'].lower())
        self.assertEqual(self.cli('search', '%')['matches'], [])
        self.cli('search', '  ', ok=False)

    def test_handoff_uses_only_selected_session_with_evidence(self):
        selected = self.fixture('one', messages=[
            dict(kind='proposal', text='Maybe XML instead'),
            dict(kind='confirmed_decision', text='Use UTF-8 CSV.'),
            dict(kind='next_step', text='Test a field with commas and quotes.')])
        other = self.fixture('two', agent='hermes', messages=[
            dict(kind='confirmed_decision', text='HERMES_ONLY use JSON.')])
        self.cli('import', selected, other)
        output = self.work / 'HANDOFF.md'
        self.assertEqual(self.cli('handoff', 'one', '--output', output)['session_id'], 'one')
        text = output.read_text(encoding='utf-8')
        self.assertIn('Use UTF-8 CSV. [one:2]', text)
        self.assertIn('Test a field with commas and quotes. [one:3]', text)
        self.assertNotIn('HERMES_ONLY', text)
        self.assertNotIn('Maybe XML', text)
        self.cli('handoff', 'missing', '--output', self.work / 'missing.md', ok=False)
        self.assertFalse((self.work / 'missing.md').exists())
        self.cli('handoff', 'one', '--output', output, ok=False)
        self.assertEqual(output.read_text(encoding='utf-8'), text)

    def test_proposal_only_has_honest_empty_states(self):
        self.cli('import', self.fixture(messages=[dict(kind='proposal', text='Vi skulle kunna exportera till CSV')]))
        output = self.work / 'HANDOFF.md'
        self.cli('handoff', 'one', '--output', output)
        text = output.read_text(encoding='utf-8')
        self.assertIn('Inga bekräftade beslut hittades.', text)
        self.assertIn('Inget nästa steg anges i sessionen.', text)
        self.assertNotIn('Vi skulle kunna', text)

    def test_invalid_documents_are_rejected_without_partial_import(self):
        valid = self.fixture('valid')
        for update in [dict(version=2), dict(id='../escape'), dict(agent='unknown'),
                       dict(messages=[dict(kind='decision', text='Not explicit')]),
                       dict(messages=[dict(kind='next_step', text='')]), dict(messages='bad'),
                       dict(title=None), dict(messages=[dict(kind='text', text='line\nbreak')])]:
            with self.subTest(update=update):
                invalid = self.fixture('invalid', **update)
                self.cli('import', valid, invalid, ok=False)
                self.assertEqual(self.cli('search', 'Export')['matches'], [])
        invalid = self.work / 'malformed.json'
        for raw in ['[]', '{', '{}', 'null']:
            invalid.write_text(raw, encoding='utf-8')
            self.cli('import', invalid, ok=False)
        self.cli('import', self.work / 'absent.json', ok=False)

    def test_conflicting_id_rolls_back_batch(self):
        self.cli('import', self.fixture('existing'))
        self.cli('import', self.fixture('new'), self.fixture('existing', title='Changed'), ok=False)
        self.assertEqual([x['id'] for x in self.cli('search', 'Export')['matches']], ['existing'])

    def test_checkout_demo_generates_a_readable_selected_handoff(self):
        result = subprocess.run([sys.executable, str(ROOT / 'demo.py'), '--output-dir', str(self.work / 'demo')],
                                capture_output=True, text=True, encoding='utf-8', timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        text = (self.work / 'demo' / 'HANDOFF.md').read_text(encoding='utf-8')
        self.assertIn('brass, "small"', text)
        self.assertIn('blå', text)
        self.assertNotIn('HERMES_ONLY', text)
        self.assertIn('hermes-export', result.stdout)

    def test_title_only_search_and_empty_store(self):
        self.assertEqual(self.cli('search', 'export')['matches'], [])
        self.cli('import', self.fixture(messages=[]))
        self.assertEqual(self.cli('search', 'export')['matches'][0]['excerpts'], [])

    def test_filesystem_and_store_errors_are_actionable(self):
        self.cli('import', self.fixture())
        self.cli('handoff', 'one', '--output', self.work / 'absent' / 'HANDOFF.md', ok=False)
        self.store.write_bytes(b'not a SQLite database')
        self.cli('search', 'export', ok=False)
        bad = self.work / 'bad-encoding.json'
        bad.write_bytes(b'\xff')
        self.store = self.work / 'fresh.sqlite3'
        self.cli('import', bad, ok=False)


if __name__ == '__main__':
    unittest.main()
