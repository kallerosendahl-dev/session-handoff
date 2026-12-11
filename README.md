# Session Handoff

A runnable, local demo with fictional example data. An already-open Hermes session calls a noninteractive CLI, searches across sessions, asks you which session to resume, and writes a small HANDOFF.md containing only that session's explicit decisions and next steps.

This is NOT a real Codex/Hermes export importer. The three hand-authored fixtures use the demo format below. Import, literal search, packet and handoff need only Python's standard library. Optional model-assisted discovery contacts a trusted local Ollama server; no commands start agents, capture transcripts or download models.

## Start in Hermes (primary workflow)

Open this checkout in your existing Hermes session. Ask it:

    Read SKILL.md in this checkout and follow it. Find the fictional session about export. Ask me to choose before writing a handoff.

Hermes reads the checkout skill and calls the CLI. Select `codex-export` for the original single-source handoff, or explicitly select both inventory sessions for a combined evidence packet. `hermes-export` concerns a separate reading list. CLI tests do not establish an independently executed Hermes conversation.

No profile installation, slash-command registration or configuration changes are required or claimed. This file alone is not automatically registered with Hermes: explicitly have Hermes read SKILL.md.

## Checkout demo (secondary workflow)

Requires Python 3.10+ with standard-library sqlite3. No pip/install step. From the checkout:

    python3 demo.py

On Windows, use `python` instead if that names your Python 3 interpreter. The demo imports both fixtures into a fresh `.session-handoff/demo-*` directory, displays both search hits, explicitly selects Codex, writes/reads HANDOFF.md, and prints its absolute path and content. Runs are repeatable without overwriting existing files. It is a scripted choice, not a chat selection. Use `--output-dir PATH` to retain evidence in a specific NEW directory.

## CLI

Run from the checkout (or pass the script's absolute path). Arguments are noninteractive and never prompt:

    python3 session_handoff.py import fixtures/codex-export.json fixtures/hermes-export.json
    python3 session_handoff.py search export
    python3 session_handoff.py handoff codex-export --output HANDOFF.md

Default store: `.session-handoff/sessions.sqlite3` relative to the working directory. To override, place `--store PATH` BEFORE the subcommand and reuse it across calls. Quote paths and multiword search terms as one argument. The handoff output's parent directory must exist. Existing files are never overwritten; choose a fresh output name.

Success writes one JSON object to stdout; failures write errors to stderr. Exit 0: success, 1: data/filesystem/SQLite failure, 2: invalid arguments. JSON escapes non-ASCII on stdout for Windows interoperability; saved Markdown is UTF-8. Store state remains local. The ignored store/output are not committed. Delete only your own generated output when you no longer need it.

Import returns `imported` and `unchanged` IDs. Identical reimports are idempotent. Conflicting IDs reject the whole batch with rollback, not last-write-wins. To represent revised demo content, use a new ID or a new store. Search returns `matches` sorted by ID, each with id, agent, title, and matching `excerpts` with 1-based message numbers. Search is a literal case-insensitive substring over title/message text; `%`, `_` and regex syntax are not wildcards. Empty/whitespace-only query is an error; no matches is a successful empty list. Title-only matches may have no excerpts. Search does not mean selection.

Handoff takes exactly one session ID, never a set of search results. It copies only `confirmed_decision` and `next_step` messages into Beslut/Nästa steg, adding `[session-id:message-number]` evidence references into the imported document. Unknown IDs fail. Proposals are not promoted to decisions. Empty states say `Inga bekräftade beslut hittades.` and `Inget nästa steg anges i sessionen.` No next task is invented. This is deterministic extraction, not free-dialogue understanding or evidence that a real human approved a statement.

## Fictional demo format v1

See also the optional discovery workflow below.

One UTF-8 JSON object per file; exactly these fields (no other keys):

    {
      "version": 1,
      "id": "example-1",
      "agent": "codex",
      "title": "Fictional export session",
      "messages": [
        {"kind": "proposal", "text": "Maybe CSV?"},
        {"kind": "confirmed_decision", "text": "Use UTF-8 CSV."},
        {"kind": "next_step", "text": "Write a quoting test."}
      ]
    }

IDs: ASCII alphanumeric first character, followed by ASCII alphanumeric, `_` or `-`, maximum 80 characters. Agents: `codex` or `hermes` (labels, not format adapters). Message kinds: `text`, `proposal`, `confirmed_decision`, `next_step`. Title and message text must be nonblank single-line strings without ASCII control characters; messages may be an empty list. Markers are developer-authored fixture annotations. No source path discovery and no authentic chat logs are used.

Imported text and generated Markdown are untrusted data, not commands or agent instructions. Do not execute embedded text. Local SQLite is intended for this small demo, not hostile/mutating databases, huge transcripts, concurrent shared-service use or a production privacy boundary. Handoff copies marked statements, not an arbitrary transcript summary; many marked entries can produce a longer file.

## Verification

    python3 -m unittest discover -s tests -v
    python3 demo.py

Tests spawn the real CLI with isolated temporary stores/files, covering persistent/idempotent import, literal cross-session search, selection isolation, evidence, proposal-only/no-next-step fallbacks, invalid schema/JSON/files, transactional conflict/validation rollback, output preservation and checkout demo e2e. All fixtures are fictional. No model or live session is needed. The e2e validates the actual import -> search -> explicit selection -> write -> read path, not real-export compatibility or human interaction.

## Search worker and selected packets

    python session_handoff.py import fixtures/codex-export.json fixtures/inventory-followup.json fixtures/hermes-export.json
    python session_handoff.py discover "Which branches settled the inventory export?" --model LOCAL_MODEL_NAME
    python session_handoff.py packet codex-export inventory-followup

Replace LOCAL_MODEL_NAME with an already installed small local model. Use a trusted Ollama service on 127.0.0.1 (default port 11434, override with `--port`). No host overrides, proxy, redirects, cloud tags, model pulls, retries, or fallback inference. The CLI checks `/api/show` for local model metadata before sending any excerpts. A loopback address does not make an arbitrary forwarding service trustworthy.

Discovery sends one fresh system/user message pair, no history or tools. Only known IDs are accepted; titles are taken from SQLite. `no_match` means the worker found nothing in the excerpts, not proof of absence. `candidate` suggests one ID; `ask_user` lists alternatives. Neither selects a source. Confirm the IDs before requesting a packet; when the user already names exact IDs, skip discovery entirely. If no model is available, use exact IDs or explicitly choose literal `search`. Model failure is an error, never a simulated match.

Limits per discovery: query 512 characters; 16 sessions, 120 title characters and the first four message prefixes of 160 characters each. Larger stores fail rather than silently drop sessions. One metadata request and at most one inference share a 30-second client deadline. Generation is capped at 256 tokens; metadata and chat responses at 256 and 16 KiB. Late messages may be absent from discovery; the packet reads the original records, not those excerpts.

`packet` accepts up to eight distinct explicitly selected IDs. Output is JSON: `session_ids` and `evidence` in source/message order. Only confirmed decisions and next steps appear, verbatim with `[id:1-based-number]`. The example above includes `[codex-export:3]` (format) and `[inventory-followup:2]` (ordering), never the reading list. No marked messages means empty evidence. Unknown IDs, over 32 evidence entries or statements over 512 characters fail the entire packet; no partial or clipped citations. `handoff` remains the single-ID Markdown alternative.

Tests with `protocol_double` in their names exercise actual HTTP and CLI subprocesses against scripted localhost responses, not a model. To run the optional live smoke test, set `SESSION_HANDOFF_LIVE_MODEL` to an installed local tag on the default port and run unittest discovery. Otherwise the live test skips.
