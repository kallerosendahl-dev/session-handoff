# Use case: decisions across branches

A new branch needs a few facts from other branches. It needs what an earlier branch already decided, and sometimes what a newer branch decided after the split. It needs those facts as short, cited statements. The rest of those conversations can stay where they are.

This is the situation the demo is for. You import each branch's document, search, choose one session id, and write a handoff for that session alone.

## Earlier branch

You open a child session to implement something the parent already settled. The parent confirmed the format and named the next step. The child should start from those two lines, each pointing back to the parent message they came from.

Search may return other sessions that share a word with the parent. You choose the parent id. The handoff then contains that session's confirmed decisions and next steps, with references like `[codex-export:3]`. Proposals the parent never confirmed stay out. So does another session that only happened to match the query.

The fixtures in this repo are that case. Both `codex-export` and `hermes-export` match `export`. Selecting `codex-export` keeps the inventory decision (UTF-8 CSV with a header row) and the quoting test for `brass, "small"` and `blå`. The Hermes reading-list session is a different branch of the same word, and it does not appear in the file.

`python demo.py` runs this path as a script: import both fixtures, show both hits, select `codex-export`, write one handoff.

## Newer branch

You branched an hour ago. Since then another session continued the work: it confirmed a detail, or it recorded the next step your branch still lacks. That newer session is a second document. Import it into the same store, search again, and choose its id yourself when more than one session matches.

Write that handoff to a new file. The file you already wrote for the earlier branch stays as it was. Each file names the session and the message number, so a line from the newer branch stays distinguishable from a line from the parent.

The tool writes one session per file. To carry both the earlier and the newer branch, keep both files and read them as separate sources.

## Commands

From the checkout, with one demo JSON document per branch:

```
python session_handoff.py import parent.json newer.json
python session_handoff.py search export
python session_handoff.py handoff PARENT-ID --output HANDOFF-earlier.md
python session_handoff.py handoff NEWER-ID --output HANDOFF-newer.md
```

On Windows, `python` is the usual interpreter name. Put `--store PATH` before the subcommand when these calls should share a store other than `.session-handoff/sessions.sqlite3`. Quote a multi-word query as one argument.

A branch that only contains proposals produces `Inga bekräftade beslut hittades.` and `Inget nästa steg anges i sessionen.` The handoff does not invent a task for it.

## What this covers

The documents are the fictional demo format in the README. You point the CLI at those files. The same sequence is what you want when each git branch, or each child session in a session tree, has its own exported document: bring across the decision and the next step, and leave the transcript on the branch it came from.
