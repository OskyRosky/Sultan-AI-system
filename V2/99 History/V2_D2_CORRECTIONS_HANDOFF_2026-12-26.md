# D2 Corrections Handoff — 2026-12-26

From Claude (General) to Oscar and ChatGPT. D2 is OPEN. The current proposal is "Rule
1.0-draft" in [the D2 paper](V2_D2_MULTIPLE_TESTING_OPTIONS.md); it replaces the draft
described in `V2_D2_REVIEW_HANDOFF_2026-12-26.md`. Visual:
[V2_D2_SIGNAL_VISUAL.html](V2_D2_SIGNAL_VISUAL.html).

## Requested changes

| # | Done | Where |
| --- | --- | --- |
| 1 | The separating close must belong to a candle strictly between the touches. The defect was real: the first draft accepted adjacent touches with distant closes | `separated` in [the diagnostic](diagnostic_d2_signal_rules.py); 13 touch checks, both directions |
| 2 | Bands 0.70 and 1.00 ATR, boundary, weights, sparse and empty groups, interval and seed | Paper §4; `compare`, run only on invented results |
| 3 | Separate five-day spacing for screen and comparison | Paper §2; `screen_alerts`, `research_cases` |
| 4 | Exact meaning of favorable, no claim of profitability, 2026 wording and disclosure | Paper §5 |
| 5 | Checks and counts rerun | Below and paper §6 |
| 6 | Visual regenerated and byte-identical: the three examples behave as labelled, so nothing needed changing | `V2_D2_SIGNAL_VISUAL.html` |

Recorded in the decision log: provisional acceptance of the visual, separate from D2;
Motor C outside the first delivery by explicit owner preference.

## Commands run, from `V2/99 History/`

| Command | Result |
| --- | --- |
| `python3 diagnostic_d2_signal_rules.py --visual` | 61 checks, 0 failed; visual unchanged |
| `python3 diagnostic_d2_signal_rules.py --counts` | Table below |
| `python3 diagnostic_d2_case_count.py` | Published counts reproduced: 172/344 and 157/355 |
| `python3 build_status_board.py --check` | Exact match: 3 of 7 delivered, 3 of 7 verified, 0 of 8 blocks accepted, 0 authorized |
| `python3 test_status_board_rules.py` | 26 cases, 0 unexpected |

Claude also wrote a second implementation of paper §§1 and 2 without reusing the rule
code. Every reaction, research case and screen alert matched for BTC and ETH. It was a
temporary script and is not in the repository; an independent one from the auditor
would be stronger evidence. §§3 and 4 have no second implementation.

## Counts, BTC and ETH 4h, no outcomes computed

| | Bullish high | Bullish ordinary | Bearish high | Bearish ordinary |
| --- | --- | --- | --- | --- |
| Research, all | 98 | 228 | 101 | 233 |
| Research, window ends in 2025 | 98 | 227 | 99 | 233 |
| Research, no missing candle either | 98 | 222 | 96 | 233 |
| Screen, all | 148 | — | 158 | — |
| Screen, window ends in 2025 | 147 | — | 156 | — |
| Screen, no missing candle either | 146 | — | 153 | — |

The strict separating close moved the draft from 97/232 and 101/234 to 98/228 and
101/233. Paper §6 attributes every other change to its rule. Nothing was tuned.

## Limitations and points to audit

1. 108 of the 306 screen alerts are not research cases (P-08), because they follow
   another reaction within five days. The comparison evaluates first reactions only.
   Giving each volume group its own spacing would include them, at the cost of
   overlapping cases. Claude kept the first-reaction rule and asks for a view.
2. The missing-candle exclusion is Claude's addition. It removes eight cases, all in
   the source gaps of 2018 to 2020.
3. The minimum of 10 cases per group, the 5% limit on discarded draws and the weights
   by high-volume cases are conventions chosen in advance, not derived.
4. BTC and ETH alone detect differences of about 19 to 21 points at best. An
   inconclusive result is the likeliest one.
5. The examples show ranging markets only. All thresholds are starting values, and
   whether the signals work is unknown.
6. The band boundaries use BTC and ETH distances and stay fixed for other assets.

No product code, governance-flag change, commit or push. Build and Web remain
unauthorized.

## Audit requested

Confirm findings A-14 and A-15 as corrected or not, try to reproduce §§1 to 4 from the
paper alone, and say whether any step can still be read in two ways. D2 is Oscar's.

## Addendum: decisions by Oscar after this handoff, 2026-12-26

- Two timeframes for every asset: 4 hours and 1 day.
- Order execution, with its buy and sell rules, belongs to V3.
- The web must show volume, zones and the price action behind each signal.

D2 paper §7 now proposes how daily candles work, and §8 has the new recommended
wording; it replaces the wording audited above. `python3
diagnostic_d2_signal_rules.py --daily` gives 12/59 bullish and 11/40 bearish daily
cases (high/ordinary) for BTC and ETH. No outcome was computed.

Please also check: the ten-day window, keeping daily results descriptive, and whether
"buy and sell rules belong to V3" matches what Oscar told you.
