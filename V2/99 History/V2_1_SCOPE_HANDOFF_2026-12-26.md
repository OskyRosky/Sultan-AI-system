# D2 Record and V2.1 Scope Handoff — 2026-12-26

From Claude (General) to Oscar and ChatGPT. Oscar approved D2 as rule 1.0 today. V2.1 is
a draft for review. No block is authorized.

## What was done

| Change | Where |
| --- | --- |
| D2 recorded as decided, with the exact approved wording and rationale | `V2_DECISION_LOG.md` |
| Rule 1.0 frozen as an exact copy, with fingerprints | [V2_D2_RULE_1_0.md](V2_D2_RULE_1_0.md) |
| V2.0 criterion 3 Done, audit Pending. Criterion 7 Done, audit Pending, because the V2.1 draft now exists | [V2.0 record](V2_0_PLANNING_AND_DECISIONS.md) |
| V2.1 scope, seven owner decisions and twelve acceptance criteria | [V2.1 record](V2_1_DATA_AND_FEATURES.md) |
| V2.1 phase Scoped, not authorized | `MASTER_STATUS.md` rev 0.14 |

## Checks run, from `V2/99 History/`

| Command | Result |
| --- | --- |
| `python3 build_status_board.py --check` | Exact match: 5 of 7 delivered, 3 of 7 verified, 0 of 8 blocks accepted, 0 authorized |
| `python3 test_status_board_rules.py` | 27 cases, 0 unexpected. Its scenarios were adapted to the new state and one was added: V2.1 cannot start without authorization |
| `python3 diagnostic_d2_signal_rules.py` | 135 checks, 0 failed; file unchanged since approval |

The facts in the V2.1 starting point were read from the V1 code, logs and curated files.
PostgreSQL, CoinMarketCap and the Binance archive were not reached.

## Audit requested

1. V2.0 criterion 3: is D2 recorded with the exact approved wording, and is the frozen
   copy identical to the reviewed section at commit `7dd0a7f`?
2. V2.0 criterion 7: are the V2.1 scope and criteria complete, testable and free of work
   that belongs to later blocks?
3. O-1 to O-7 in the V2.1 record: is any proposal wrong or missing? O-3, which volume the
   USD 50M floor measures, matters most, because it decides how many assets qualify.
4. Are the 95% within 30 minutes over seven days, and the five retired assets, reasonable
   thresholds? They are Claude's proposals.

Do not authorize V2.1. That is Oscar's decision.
