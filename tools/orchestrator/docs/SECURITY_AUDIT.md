# Security audits of the orchestrator

**Closed on 2026-12-29 by decision of the owner, as it is.** No other audit nor correction is made. The verdicts below are the final ones: what is Rejected was not verified. The automated execution of Build stays disabled. A fifth round was begun and never finished, tested nor audited: it is not here.

By Codex (`gpt-6.2-sol`), on copies, reading only. Three corrections were allowed and all three were used. **State: not passed.** The findings of the last round are open, and no job of Build may run until they are resolved.

| Round | Verified | Rejected |
| --- | --- | --- |
| 1 | 2 of 15 | 13 |
| 2 | 4 of 15 | 11 |
| 3 | 3 of 15 | 12 |
| 4 | 6 of 15 | 9 |

## Last round, by criterion

| Criterion | Verdict | What is missing |
| --- | --- | --- |
| I1 | Verified |  |
| I2 | Verified |  |
| I3 | Verified |  |
| I4 | Rejected | Detect named credential literals in supported file formats and cover the missed forms in the workspace refusal tests. |
| I5 | Rejected | Check for nested repositories, including bare repositories and worktrees, throughout the project scope covered by the control. |
| I6 | Rejected | Validate the copy root before any traversal or chmod. Make cleanup refuse linked roots and avoid changing permissions on entries outside the disposable tree. |
| I7 | Rejected | Capture Git operation state and preserve the type of excluded Finder entries. Apply the project comparison around each startup subprocess as well as agent and check calls. |
| G1 | Rejected | Bind each run to its canonical job origin and authorization identity. Require that same verified origin at resume, and refuse a missing or truncated registry journal when its head still exists. |
| G2 | Rejected | Validate the pending record and the identity and expected contents of any publication before removing it. Require complete, newline-terminated records in committed journals. |
| G3 | Verified |  |
| G4 | Rejected | Seal or refuse symlink targets and bytecode that checks can read or execute. Enforce the same restrictions for supported child interpreter launches. |
| G5 | Rejected | Close the credential scan omissions before any source is copied into an agent's workspace. |
| G6 | Verified |  |
| G7 | Verified |  |
| G8 | Rejected | Resolve the blocking findings and rerun both jobs' affected paths, including a correction and an interrupted run, in the owner's Mac environment. |

## Open findings

1. **blocks**: Claude copy setup can change files outside its work area. `orchestrator.py:179–182, 205–208, 1065–1086`
2. **blocks**: Run resumption can transfer authorization between job origins. `orchestrator.py:937–1005, 1254–1275`
3. **blocks**: Checks can consume runtime material outside the seal. `orchestrator.py:698–729, 732–746`
4. **blocks**: Named credentials can enter agent material. `orchestrator.py:65–69, 879–886`
5. **blocks**: Recovery can silently remove an added or altered piece. `orchestrator.py:306–329, 339–372`
6. **important**: Git snapshot misses operation state and Finder entry type. `orchestrator.py:810–836`
7. **important**: A second repository inside the project can go unnoticed. `orchestrator.py:789–807, 810–829`
8. **important**: A committed journal can lose its final record terminator and still verify. `orchestrator.py:301–304, 322–326, 397–413`
9. **important**: An empty connections journal can be recreated over an existing head. `orchestrator.py:858–863, 901–906`
10. **important**: Startup subprocesses can continue after a project change. `orchestrator.py:1120–1127, 1276–1280, 1369–1412`
11. **minor**: A stop request can be missed at final delivery. `orchestrator.py:531–539, 1233–1244, 1297–1299`
12. **minor**: Generated empty directories are dropped before name validation. `orchestrator.py:118–149, 193–202, 1094–1109`

What each criterion says, the proof and how to reproduce each finding: `security-audit/round-4.json`. The complete sessions stay in `_local/archive/security-audit`, out of Git.
