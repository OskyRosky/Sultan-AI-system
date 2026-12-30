# Audit of the orchestrator

- Built by Claude on 2026-12-29. Not audited yet. The version for the audit is this one: since the first, the isolation of the checks and the door for other folders. The owner's twelve requirements are the criteria.
- Audit only: change nothing. The tests use no network nor allowance. Do not run `check --live` nor `run`: the pilot is the owner's.

```bash
python3 -m unittest discover -s tests
```

"Simulated" means tested with invented agents that take the same arguments. "Real program" means tried with Claude Code 2.1.186 or Codex 0.141.0, on Linux and without an account.

| # | Requirement | Where | Tested |
| --- | --- | --- | --- |
| 1 | Outside the trading repository | This folder; `connected`, `clean`, `connect` | Simulated |
| 2 | Isolated copies, restricted files | `copy`, `codex_reads`, `claude_command` | Simulated. Codex: real program, it does not read outside |
| 3 | No secrets, hooks, plugins, MCP nor configuration | `environment`, both commands | Simulated. Arguments accepted by the real programs |
| 4 | Auditor read-only | `codex_reads`; fingerprint before and after | Simulated, and real program |
| 5 | Sign-in checked without showing it | `preflight` | Simulated. On the Mac: pending |
| 6 | No paid usage | `preflight`, `ask_claude`, `forced_login_method` | Simulated. Credits of Codex: the owner looks |
| 7 | Stop when the allowance ends | `ALLOWANCE`, `Stop("allowance")` | Simulated. **The exact words of a real limit have not been seen** |
| 8 | Versioned handoffs, immutable evidence | `Run`, `schemas/` | Simulated, eight alterations |
| 9 | Three corrections | `MAX_CORRECTIONS` | Simulated |
| 10 | Interruption, failure, progress, stop | `start`, `call`, `status` | Simulated, killing it for real |
| 11 | Owner's gates | `owner`, `gate`, `connect` | Simulated |
| — | Checks that run code of an agent | `sandboxed` | Real program: it reads nothing outside, no network. The 41 tests of Block 4 pass inside it |
| 12 | No commit, push nor deployment | There is no such code | Search for `git` |

Questions that matter most: can an agent write a verdict, or change a version, without being noticed? Is there a path to a paid call? Is there an ending that says "delivered" without every criterion Verified?

If a real limit came with other words, it would count as a failure: two calls and a stop, also without paying.
