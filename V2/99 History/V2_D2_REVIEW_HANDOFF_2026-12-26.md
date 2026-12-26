# D2 Review Handoff — 2026-12-26

From Claude (General) to Oscar and ChatGPT. D2 is OPEN. The proposal is the last
section of [the D2 paper](V2_D2_MULTIPLE_TESTING_OPTIONS.md); the visual is
[V2_D2_SIGNAL_VISUAL.html](V2_D2_SIGNAL_VISUAL.html).

## Answers to the review

| Question | Answer |
| --- | --- |
| Would the script count the illustrated examples? | Yes. The candles are synthetic, and both the current and the proposed rule trigger once, at the marked candle, with the same zone |
| Can adjacent equal lows count as two reactions? | Yes today. Proposed: price must close at least 1 ATR away between them |
| 0.5 or 0.25 ATR? | Grouping radius 0.25, zone height 0.5. The earlier text was wrong; worked example in the paper |
| Is every mixed structure ranging? | Yes today. Proposed: bounded range or indeterminate; indeterminate never signals |
| How was the displayed zone chosen? | Only one qualified in each example. Proposed for real cases: nearest to the previous close, fixed before the candle opens |

## Found while reviewing

- High-volume cases close farther from the zone, so their target is farther (P-06).
  The proposal compares cases at similar distance.
- An ordinary-volume case silences a confirmed signal for five days (P-07).

## Checks run, from `V2/99 History/`

| Command | Result |
| --- | --- |
| `python3 build_status_board.py --check` | Exact match: 3 of 7 delivered, 3 of 7 verified, 0 of 8 blocks accepted, 0 authorized |
| `python3 test_status_board_rules.py` | 26 cases, 0 unexpected |
| `python3 diagnostic_d2_signal_rules.py` | 27 checks, 0 failed |
| `python3 diagnostic_d2_signal_rules.py --counts` | Reproduces 172/344 and 157/355; proposed rule gives 97/232 and 101/234 |

The visual was opened in Chromium, light at desktop width and dark at phone width.
Not tested in Safari.

## Limitations

- Both examples are ranging markets. Signals in rising or falling markets are not
  illustrated. Pivots confirm late, so a market can still read "rising" while price
  is already breaking its last low.
- One outcome is a hit and the other a miss, by design. They say nothing about how
  often signals work. No real outcome was computed.
- Thresholds are starting values. The 0.2% cost is an assumption.
- 2026: neither diagnostic reads signals or outcomes there. Earlier today Claude did
  compute the BTC and ETH return correlation (0.80) on data running to 2026-06-07.
  It is not a signal outcome, but the period is not entirely unseen. Nobody can
  certify from these files that no other analysis looked at it.
- The proposed five-day silence change is written, not implemented.

## Pending from Oscar

Visual approval, D2, and whether Motor C stays outside the first delivery as his
explicit preference. Nothing here authorizes Build or Web.
