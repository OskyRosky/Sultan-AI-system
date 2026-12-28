# V2.3 — Examples worked by hand

Written on 2026-12-27 from the text of rule 1.0 and the approved scope, **before the code**. `market/test_signals.py` checks each one.

## 1. Silence of 120 hours, same asset and timeframe

First signal, bullish, published on Monday 2026-03-02 00:00 UTC.

| # | Next reaction with high volume | Hours | Result |
| --- | --- | --- | --- |
| 1 | Bullish, Friday 6 March 20:00 | 116 | Silenced by the first |
| 2 | Bullish, Saturday 7 March 00:00 | 120 | Issued |
| 3 | Bullish, Saturday 7 March 04:00, without number 2 | 124 | Issued |
| 4 | Bearish, Monday 2 March 04:00 | 4 | Issued: other side |
| 5 | Bullish at 60 and at 124 hours | — | The one at 60 is silenced and does not restart the count: the one at 124 is issued |
| 6 | Bullish of ordinary volume at 0 and high at 4 | — | The ordinary one is no signal and silences nothing: the other is issued |
| 7 | Bullish and bearish on the same candle | 0 | Both issued, with the warning "both sides" |

## 2. Levels

Support zone 95 to 100, close 103: invalidation 95, target 103 + (103 - 95) = 111.
Resistance zone 100 to 105, close 97: invalidation 105, target 97 - (105 - 97) = 89.

## 3. Daily context of a bullish 4h signal published on Tuesday 10 March

| # | Published | Daily candle used | What it says | Label |
| --- | --- | --- | --- | --- |
| 1 | 08:00 | Monday 9 | Missing, although Sunday 8 is there | Unavailable: missing |
| 2 | 08:00 | Monday 9 | Stored and not confirmed | Unavailable: not confirmed |
| 3 | 08:00 | Monday 9 | 140 earlier candles | Unavailable: not enough history |
| 4 | 08:00 | Monday 9 | Issued both sides | No daily direction |
| 5 | 08:00 | Monday 9 | Issued bearish; condition rising | Disagree: the signal goes first |
| 6 | 08:00 | Monday 9 | Bearish silenced; condition rising | Agree |
| 7 | 08:00 | Monday 9 | No signal; falling | Disagree |
| 8 | 08:00 | Monday 9 | No signal; ranging or indeterminate | No daily direction |
| 9 | 00:00 | Monday 9, which closes at that moment | No signal; rising | Agree |
| 10 | Monday 9 at 20:00 | Sunday 8: Monday is still open | — | That of Sunday |

## 4. Volume warning

Mean of the traded amount of the seven UTC days before the day on which the candle opens. 49.9 million: little volume. 50 million: none.
A day missing or not confirmed: volume unverified. Monero: perpetual contract, not compared.

## 5. Corrections, bullish on 4h

A: Monday 2 March 00:00. B: Wednesday 4 March 12:00, 60 hours later. C: Saturday 7 March 04:00, 124 hours after A and 64 after B.

| Moment | A | B | C | Rows added |
| --- | --- | --- | --- | --- |
| First decisions | Issued | Silenced by A | Issued | 3 decisions |
| A correction removes A | Withdrawn | Issued, after a correction | Withdrawn: silenced by B | 3 events |
| Repeated | — | — | — | None |
| The correction is undone | Reinstated | Withdrawn: silenced by A | Reinstated | 3 events |
| The volume of A changes from 1.8 to 1.7 times | Revised | — | — | 1 event |
| The series has a candle not confirmed | — | — | — | None |

What was shown before the correction, read at that time, is still A and C.

## 6. A label that loses its confirmation

Added after round 6. Bullish 4h signal of Monday 2 March 08:00: context of Sunday 1, volume of 23 February to 1 March. Recorded: "agree" and
"enough volume".

| Moment | State | Context shown | Volume shown | Recorded |
| --- | --- | --- | --- | --- |
| Issued | Issued | Agree | Enough | Agree, enough |
| The candle of Sunday 1 is corrected and waits for its second read | Issued | Unavailable | Unverified | The same |
| It is final, and the signals have not been calculated with it | Issued | Unavailable | Unverified | The same |
| Calculated: nothing changes | Issued | Agree | Enough | The same |
| Instead, the corrected one is Saturday 21 February | Issued | Unavailable: the trend remembers | Enough: outside the seven days | The same |
| Instead, it is Monday 2 March | Issued | Agree | Enough | The same |
| Instead, it is a 4h candle before the signal | Not verified now | — | — | Issued |
