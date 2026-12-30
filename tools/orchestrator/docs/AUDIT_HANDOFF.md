# Security audit of the orchestrator, version 2

- Adapted by Claude on 2026-12-29 with the owner's authorization. Version 1 is in `_local/archive/orchestrator-v2-before-adaptation`, with its handoff here as `AUDIT_HANDOFF_V1.md`.
- Why: the owner wants everything in one project folder. "Outside the repository" becomes one exception with seven controls. The rules are in `PROTOCOL.md`.
- Audit only. Do not run `run`, `check`, `connect`, `authorize`, `approve` nor `accept`.

| What had to be corrected | How | Where | Test |
| --- | --- | --- | --- |
| Authorization state and gates | The state is the sum of the changes noted in the journal. A gate, an acceptance, a connection need the line of the owner | `Run.note`, `settle`, `state`, `opened`, `accepted` | `Integrity` |
| Register of connected workspaces | A journal of its own, chained; the seal of what was authorized | `registry`, `authorize`, `seal` | `Zone` |
| Missing or modified versions | Every version of the journal has to be there, and no other | `Run.problems` | `Evidence`, `Integrity` |
| Failing checks that did not stop a stage | `checks_ok` is needed to pass; and all of them again at the end | `audit`, `finish` | `Integrity` |
| Interpreter, checks and paths that a job could choose | Names from a closed list; fingerprint of the interpreter; checks beside the job, sealed | `PYTHONS`, `READS`, `tools`, `trusted`, `run_checks` | `Zone` |
| Claude's access outside was only noticed afterwards | Rules of macOS around its process | `box`, `boxed`, `walls` | `test_real.py` |
| Variables that changed the program for the tests | Removed. The tests patch it from outside, in `tests/simulated.py` | `program`, `person`, `bundled`, `extra_usage`, `usage` | `test_no_variable_opens_anything` |

| The seven controls | Where |
| --- | --- |
| 1, 2, 3, 5 | `zone`, `workspace` |
| 4 | `snapshot`, `clean` |
| 6 | `away`, `bench`, `box`, `codex_reads`, `sandboxed`, `call` |
| 7 | `repository`, `untouched`, `steady` |

Results are in `TEST_LOG.txt`. The limits are in `PROTOCOL.md`, "What it cannot do".
