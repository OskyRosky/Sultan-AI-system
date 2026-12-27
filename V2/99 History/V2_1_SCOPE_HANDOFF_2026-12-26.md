# V2.1 Corrected Scope — Handoff for Re-audit, 2026-12-26

From Claude (General) to Oscar and ChatGPT. It replaces the first handoff of the same
name, which is in commit `53bf7f6`. **Nothing is authorized.** Stage A was not run.

Read: [scope](V2_1_DATA_AND_FEATURES.md), [local evidence](V2_1_LOCAL_EVIDENCE.md),
[V2.0 record](V2_0_PLANNING_AND_DECISIONS.md).

## Each finding and where it was corrected

Criteria were renumbered: A for Stage A, B for Stage B.

| Audit point | Before | Now |
| --- | --- | --- |
| 1. Verdicts | — | V2.0 audit record: criterion 3 Verified, criterion 7 Rejected |
| 2. O-3, volume | O-3 | Definition of volume; A4; counts reproduced in the evidence, §4 |
| 3. Final candles | 6 | Definition of final candle; B4 |
| 3. V1 reproducibility | 10 | B9, original inputs. B10, reconciled inputs |
| 4. Pilot of five withdrawals | 1 | A1 |
| 4. CoinMarketCap | 2 | A2 |
| 4. Monthly review and stop | — | A3, A5 |
| 5. O-1 to O-7 | Table | Effect and deadline for each; O-2 timetable and notice cases |
| 6. Freshness | 8 | B6 for 4h, B7 for daily |
| 6. PostgreSQL and overlap | 11 | B12, B13. All criteria are mandatory; optional checks are listed apart |
| 7. Stage A authorized alone | — | "Authorization by stage" table, enforced by the board |

## New findings by Claude

- **P-11.** Two 4-hour candles per asset, 2026-05-10 20:00 and 2026-05-11 00:00, were
  never read after closing. The D2 diagnostic also picks repeated versions by file name,
  so it reads five wrong candles per asset in May 2026. D2's counts end in 2025 and are
  not affected. The diagnostic was left unchanged because its fingerprint is frozen.
- **P-12.** CoinMarketCap's published terms, commercial and personal, require destroying all
  content when the plan ends. One paid month followed by cancellation does not work without
  a written exception.
- **P-13.** If past spread, supply concentration and notices cannot be recovered, no past
  date would be fully eligible, BTC and ETH included.
- **Correction to a figure.** 104 daily cases used the volume of a day at the instant it
  ended. With the O-2 timetable it is 103. 465 does not change.

## Checks run, from `V2/99 History/`

| Command | Result |
| --- | --- |
| `python3 -B diagnostic_v2_1_inputs.py` | Ran; output summarized in the local evidence |
| `python3 -B build_status_board.py --check` | Exact match |
| `python3 -B test_status_board_rules.py` | 36 cases, 0 unexpected. Seven of the nine new ones cover the stages |
| `python3 -B diagnostic_d2_signal_rules.py --counts` | 135 checks passed; 71/192, 82/188, 11/57 and 10/32 |
| Fingerprints of the D2 rule and diagnostic | Unchanged since commit `53bf7f6` |

`build_status_board.py` gained the stage rules. It is a planning tool, not product code.
The tests take criterion 7 as re-audited to exercise the rest of the cycle; that happens
only in temporary copies.

## For the auditor

1. Criterion 7 of V2.0: is the corrected scope complete and testable?
2. V2.0 reads **Returned** with criterion 7 as Rejected and marked as resubmitted. The
   cycle returns a criterion to Pending only when the whole block is delivered again,
   and criteria 5 and 6 are still open. A Verified verdict takes it back to In progress.
3. These values are Claude's proposals: 60 seconds between the two reads, 95% over the
   whole week, and 12 months counted again after a relisting.
4. Is it right to use January 2026 for the monthly review? It reads no signal outcome.

Not checked: PostgreSQL, live requests to Binance or CoinMarketCap, the Binance archive, and
the listing dates of the pilot.

Do not authorize any stage. That is Oscar's decision.
