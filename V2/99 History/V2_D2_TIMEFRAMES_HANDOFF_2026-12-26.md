# D2 Timeframes Handoff — 2026-12-26

From Claude (General) to Oscar and ChatGPT. D2 is OPEN. It covers Oscar's clarification
that the first delivery supports 4-hour and daily candles, and continues
[the corrections handoff](V2_D2_CORRECTIONS_HANDOFF_2026-12-26.md). Proposal: "Rule
1.0-draft" in [the D2 paper](V2_D2_MULTIPLE_TESTING_OPTIONS.md). Visual:
[V2_D2_SIGNAL_VISUAL.html](V2_D2_SIGNAL_VISUAL.html).

Its counts are the pre-correction baseline. Finding P-09 was corrected afterwards:
continue in [V2_D2_P09_HANDOFF_2026-12-26.md](V2_D2_P09_HANDOFF_2026-12-26.md).

## What changed

| Point | Where |
| --- | --- |
| Decided scope and proposed rule shown side by side | Paper, start of the rule |
| Same rule on both timeframes; UTC boundaries; buy and sell meaning | Paper §§1 and 3 |
| Five days for both: 30 four-hour candles, 5 daily candles | Paper §§2, 3 and 7 |
| Candle counts against elapsed time | Paper §7 |
| Four comparisons, 98.75% intervals in place of 97.5% | Paper §4 |
| One band left after merging is now inconclusive; the four-hour counts are unaffected | Paper §4 |
| Daily context uses only the last closed day | Paper §7; `daily_context` |
| Web and V2.1 data requirements | `MASTER_STATUS.md` rev 0.13, §§5 and 9 |
| Buy and sell signal rules stay in V2; only orders belong to V3 | Decision log, corrected row |
| Visual: timeframe in every title and one 4h plus 1D example. Its hidden synthetic history was changed so the daily view rises; the marked candles and levels are the same | Visual |

An earlier proposal by Claude, ten days and no formal result for daily candles, is
withdrawn. Commit `cb957a8` was made while this work was in progress: it holds the new
diagnostic and visual together with that withdrawn text. Audit the current files, not
that commit.

## Commands run, from `V2/99 History/`

| Command | Result |
| --- | --- |
| `python3 diagnostic_d2_signal_rules.py --counts --visual` | 76 checks, 0 failed |
| `python3 diagnostic_d2_case_count.py` | 172/344 and 157/355 reproduced |
| `python3 build_status_board.py --check` | Exact match: 3 of 7 delivered, 3 of 7 verified, 0 of 8 blocks accepted, 0 authorized |
| `python3 test_status_board_rules.py` | 26 cases, 0 unexpected |

A temporary second implementation of the signal and spacing rules matched every
reaction, research case and alert on both timeframes. It is not in the repository.

## Counts, BTC and ETH, no outcomes computed

| | Bullish high | Bullish ordinary | Bearish high | Bearish ordinary |
| --- | --- | --- | --- | --- |
| 4h research, all | 98 | 228 | 101 | 233 |
| 4h research, after both exclusions | 98 | 222 | 96 | 233 |
| 4h alerts, all / after both exclusions | 148 / 146 | — | 158 / 153 | — |
| 1D research, all and after exclusions | 14 | 71 | 14 | 45 |
| 1D alerts, all and after exclusions | 20 | — | 15 | — |

Four-hour incomplete windows: 3 research cases cross into 2026 and 8 have a missing
candle. Daily: none of either.

## Limitations and points to audit

1. P-09: a market can read rising after closing below its last confirmed low. It affects
   42 of 193 four-hour alerts issued with the trend. Claude recommends calling that state
   indeterminate, before D2 is decided. It would change the verified counts, so it was
   not applied.
2. Both daily comparisons are inconclusive by rule with BTC and ETH alone.
3. Splitting the 5% among four comparisons widens the four-hour intervals: about 21 and
   22 points detectable at best, against 19 and 21 before.
4. Five daily closes may leave many daily cases unresolved. Not measured.
5. `compare` has run only on invented results.
6. The daily zone history is 120 days, so new assets need 150 daily candles before
   their first daily signal.

No product code, governance change, commit or push. Build and Web remain unauthorized.
