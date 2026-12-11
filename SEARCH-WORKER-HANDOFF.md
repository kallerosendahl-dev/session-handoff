# Search worker verification and review handoff

Base: `fbd0b36`. Run `python -m unittest discover -s tests -v` from the checkout. Run `python demo.py` for the original single-source path; the README's three-fixture example exercises the new packet command.

Verification in this checkout: 16 tests discovered, 15 passed, one skipped.

- Real model: none. `test_real_model_inventory_discovery` skipped. The configured loopback Ollama port (11434) refused connections; no model was downloaded or paid endpoint used. Model relevance and compatibility with a live server remain unverified.
- Ollama protocol double: both `test_protocol_double_discovery_then_selection` and `test_protocol_double_rejects_untrusted_responses` passed. These use real CLI processes and real loopback HTTP, but scripted model replies.
- No inference: nine existing CLI tests, the selected-packet subprocess test and three worker limit tests passed. The limit tests include bounded/stalled test collaborators, not an inference engine.
- Manual CLI: the original demo wrote a single-source handoff; selecting `codex-export inventory-followup` produced exactly four statements with citations `[codex-export:3]`, `[codex-export:4]`, `[inventory-followup:2]`, `[inventory-followup:3]`. The reading-list decoy contributed nothing.
- `USE-CASE.md` remained untracked and unchanged (SHA-256 `ddf0a4bb775f227186ce7f37dd04ccc514bf9ae919fee7edead6966a88032641`). No profile edits or task-board operations.

Independent QA and code review requested from the maintainer; neither is represented by the automated tests. Review the loopback/model trust assumptions and fail-closed paths, then run the opt-in live discovery case on a trusted already-installed small model. No real-model result or independent sign-off is claimed here.
