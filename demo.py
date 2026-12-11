"""Run the fictional checkout demo, selecting Codex explicitly (not interactively)."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, help='New directory; defaults to a unique repo-local demo directory')
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    if args.output_dir:
        work = args.output_dir.resolve()
        work.mkdir(parents=True, exist_ok=False)
    else:
        base = root / '.session-handoff'
        base.mkdir(exist_ok=True)
        work = Path(tempfile.mkdtemp(prefix='demo-', dir=base))
    prefix = [sys.executable, str(root / 'session_handoff.py'), '--store', str(work / 'sessions.sqlite3')]
    for command in [
        ['import', str(root / 'fixtures/codex-export.json'), str(root / 'fixtures/hermes-export.json')],
        ['search', 'export'],
        ['handoff', 'codex-export', '--output', str(work / 'HANDOFF.md')],
    ]:
        result = subprocess.run(prefix + command, capture_output=True, text=True, encoding='utf-8', check=True)
        print(json.dumps(json.loads(result.stdout), indent=2))
    # ASCII-safe console on Windows; the actual artifact is always UTF-8.
    text = (work / 'HANDOFF.md').read_text(encoding='utf-8')
    print(text.encode(sys.stdout.encoding or 'utf-8', errors='backslashreplace').decode(sys.stdout.encoding or 'utf-8'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
