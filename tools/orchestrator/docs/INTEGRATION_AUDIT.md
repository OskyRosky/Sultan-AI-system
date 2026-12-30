# Audits of the integration in Git

**Closed on 2026-12-29 by decision of the owner, as it is.** No other audit nor correction is made. The verdicts below are the final ones: what is Rejected was not verified. The automated execution of Build stays disabled.

By Codex (`gpt-6.2-sol`), reading only. Three corrections were allowed and all three were used. **State: 4 of 7 verified.** What is open is below.

| Round | Verified | Rejected |
| --- | --- | --- |
| 1 | 2 of 7 | 5 |
| 2 | 4 of 7 | 3 |
| 3 | 3 of 7 | 4 |
| 4 | 4 of 7 | 3 |

| Criterion | Verdict in the last round | What is missing |
| --- | --- | --- |
| N1 | Verified |  |
| N2 | Verified |  |
| N3 | Rejected | Hold a lock shared with job startup before any installation writes. Refuse links before resolving them and keep copy operations bound to the directories that were checked. Validate every existing manifest and distinguish an interrupted install from a manual deletion before restoring the program. |
| N4 | Rejected | Keep personal details, private configuration and operational evidence in the ignored local backup. Use sanitized job inputs in the tracked tree. Preserve the accepted pilot and account explicitly for sensitive copies already in Git history under the owner's history restriction. |
| N5 | Verified |  |
| N6 | Rejected | Specify an interpreter location the program accepts on the target Mac and include a way to confirm both job interpreters. Identify the existing local configuration, logs and secrets that need preservation or recreation, including those outside the root `data/` and `logs/` directories. |
| N7 | Verified |  |

What each criterion says is in the evidence of `integration-audit/round-4.json`. Complete sessions: `_local/archive/integration-audit`, out of Git.
