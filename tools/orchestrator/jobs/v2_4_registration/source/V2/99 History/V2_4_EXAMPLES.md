# V2.4 — Examples worked by hand, before the code

- Written on 2026-12-29 from the text of [rule 1.0](V2_D2_RULE_1_0.md) and of [the scope](V2_4_EVALUATION.md). **Every price is invented.** No line of the evaluation exists yet.
- The tests read [V2_4_EXAMPLES.csv](V2_4_EXAMPLES.csv), the same 30 examples of parts 1 and 2. If the code and an example differ, the rule decides which one is wrong, and it is written here.
- Checked by Claude in two different ways in a throwaway file, outside the repository. Not verified by ChatGPT yet.

## How to read them

The candle of the signal is number 0. On 4h it closes on Monday 2024-03-04 at 12:00 UTC, which is the publication, and the window has candles 1 to 30: it ends on Saturday 9 at 12:00. On 1D it closes on
Tuesday 5 at 00:00, and the window has candles 1 to 5: it ends on Sunday 10 at 00:00. Candle `k` closes `k` candles after the publication. A close that is not written is 100, which decides nothing.

`target = 2 x close - invalidation`. Highs and lows are not in any example because they are never read.

## 1. Outcome

| # | Series | Close / invalidation / target | Closes that are not the first one | Expected | Decided, UTC | Why |
| --- | --- | --- | --- | --- | --- | --- |
| A01 | 4h bullish | 100 / 98 / 102 | candle 3: 102.5 | hit | 2024-03-05 00:00 | Third candle closes beyond the target |
| A02 | 4h bullish | 100 / 98 / 102 | candle 3: 102 | hit | 2024-03-05 00:00 | Exactly on the target is a hit |
| A03 | 4h bullish | 100 / 98 / 102 | candle 3: 101.75 | unresolved | 2024-03-09 12:00 | Just short of the target is nothing |
| A04 | 4h bullish | 100 / 98 / 102 | candle 2: 97.75 | miss | 2024-03-04 20:00 | Beyond the invalidation |
| A05 | 4h bullish | 100 / 98 / 102 | candle 2: 98, candle 5: 102 | hit | 2024-03-05 08:00 | Exactly on the invalidation is not a miss and the case goes on |
| A06 | 4h bullish | 100 / 98 / 102 | candle 2: 97.75, candle 5: 103 | miss | 2024-03-04 20:00 | The first one decides: a later target changes nothing |
| A07 | 4h bullish | 100 / 98 / 102 | candle 2: 102, candle 5: 97 | hit | 2024-03-04 20:00 | The first one decides: a later fall changes nothing |
| A08 | 4h bullish | 100 / 98 / 102 | candle 30: 102 | hit | 2024-03-09 12:00 | The last candle counts: it closes 120 hours after publication |
| A09 | 4h bullish | 100 / 98 / 102 | candle 31: 102 | unresolved | 2024-03-09 12:00 | Candle 31 is outside |
| A10 | 4h bullish | 100 / 98 / 102 | candle 0: 103 | unresolved | 2024-03-09 12:00 | The candle of the signal is not part of its window |
| B01 | 4h bearish | 100 / 102 / 98 | candle 3: 97.5 | hit | 2024-03-05 00:00 | Mirror image of A01 |
| B02 | 4h bearish | 100 / 102 / 98 | candle 3: 98 | hit | 2024-03-05 00:00 | Exactly on the target |
| B03 | 4h bearish | 100 / 102 / 98 | candle 2: 102.25 | miss | 2024-03-04 20:00 | Beyond the invalidation is above it |
| B04 | 4h bearish | 100 / 102 / 98 | candle 2: 102, candle 5: 98 | hit | 2024-03-05 08:00 | Exactly on the invalidation is not a miss |
| B05 | 4h bearish | 100 / 102 / 98 | candle 3: 98.25 | unresolved | 2024-03-09 12:00 | Just short of the target |
| B06 | 4h bearish | 100 / 102 / 98 | candle 2: 103, candle 5: 97 | miss | 2024-03-04 20:00 | The first one decides |
| C01 | 1d bullish | 100 / 98 / 102 | candle 2: 102 | hit | 2024-03-07 00:00 | Daily: the second candle closes two days later |
| C02 | 1d bullish | 100 / 98 / 102 | candle 5: 97 | miss | 2024-03-10 00:00 | Daily: the fifth is the last one |
| C03 | 1d bullish | 100 / 98 / 102 | candle 6: 102 | unresolved | 2024-03-10 00:00 | Daily: the sixth is outside |
| C04 | 1d bearish | 100 / 102 / 98 | candle 1: 98 | hit | 2024-03-06 00:00 | Daily: the first one can decide |
| C05 | 1d bearish | 100 / 102 / 98 | candle 4: 102.25 | miss | 2024-03-09 00:00 | Daily: beyond the invalidation |

**About "exactly on the level".** The rule is applied as it is written, with the numbers as the reference calculates them and without tolerance. It will almost never happen with real data: in the 8,434
cases the invalidation is always the calculated edge of a zone of half an ATR, and never the price of the pivot that formed it. Counted without looking at any later price.

## 2. State

| # | Series | Close / invalidation / target | Closes that are not the first one | Expected | Decided, UTC | Why |
| --- | --- | --- | --- | --- | --- | --- |
| D01 | 4h bullish | 100 / 98 / 102 | candle 3: 102; **10 missing**; now 03-20 00:00 | **excluded** | — | A missing candle excludes it although it had already reached the target |
| D02 | 4h bullish | 100 / 98 / 102 | candle 3: 102; **31 missing**; now 03-20 00:00 | hit | 2024-03-05 00:00 | A candle missing after the window does not matter |
| D03 | 4h bullish | 100 / 98 / 102 | candle 3: 102; now 03-09 11:59 | **open** | — | The window has not ended although it had already reached the target |
| D04 | 4h bullish | 100 / 98 / 102 | candle 3: 102; now 03-09 12:00 | hit | 2024-03-05 00:00 | It ends at the close of candle 30 if that candle is already final |
| D05 | 4h bullish | 100 / 98 / 102 | candle 3: 102; **30 unconfirmed**; now 03-09 12:10 | **open** | — | The last candle waits for its second read |
| D06 | 4h bullish | 100 / 98 / 102 | candle 3: 102; **10 missing**; **20 unconfirmed**; now 03-20 00:00 | **open** | — | Round 14: one missing and one unconfirmed. Open and not excluded |
| D07 | 4h bullish | 100 / 98 / 102 | candle 3: 102; **10 missing**; now 03-20 00:10 | **excluded** | — | The same as D06 once the unconfirmed one is final |
| D08 | 4h bullish | 100 / 98 / 102 | candle 3: 102; **10 missing**; now 03-06 00:00 | **open** | — | A missing candle and the window still running: open |
| D09 | 1d bearish | 100 / 102 / 98 | candle 1: 98; **5 missing**; now 03-20 00:00 | **excluded** | — | Daily: the missing one is the last |

## 3. Period

| Publication, UTC | End of the window | Period |
| --- | --- | --- |
| 2025-12-27 00:00 | 2026-01-01 00:00 | Development: it ends exactly at the limit |
| 2025-12-27 04:00 | 2026-01-01 04:00 | Between periods |
| 2026-01-01 00:00, candle that opened on 2025-12-31 at 20:00 | 2026-01-06 00:00 | 2026: the publication decides, not the opening |
| 2026-12-27 00:00 | 2027-01-01 00:00 | 2026 |
| 2026-12-27 04:00 | 2027-01-01 04:00 | Between periods |

## 4. Group of E-1

A 4h candle that opens on 2024-03-04 at 08:00. The seven days are 26 February to 3 March 2024.

| Market | Mean of the seven days, USDT | First daily candle | Group |
| --- | --- | --- | --- |
| Spot | 50,000,000 | 2020-01-01 | Primary |
| Spot | 49,999,999.99 | 2020-01-01 | Little volume |
| Spot | One of the seven days is missing | 2020-01-01 | Volume unverified |
| Spot | 50,000,000 | 2023-03-05 | Less than 12 months: one day short |
| Spot | 10,000,000 | 2023-06-05 | Little volume: the first condition that fails gives the name |
| Perpetual | 10,000,000 | 2023-06-05 | Perpetual contract |

Exactly 12 months enters: first candle on 2023-03-04 00:00 and publication on 2024-03-04 00:00. From 29 February, 12 months later is 28 February.

## 5. Bands and merging

0.6999 is near; 0.70 and 0.9999 are middle; 1.00 is far. For E-7, 1.4999 enters and 1.50 does not.

| Near, middle, far: high / ordinary | Result | Why |
| --- | --- | --- |
| 10/10, 10/10, 10/10 | Three bands | Ten is enough |
| 6/97, 16/85, 32/33 | 22/182 and 32/33 | Near is short and has one neighbour |
| 20/30, 5/40, 12/25 | 20/30 and 17/65 | Middle is short: near has 50 cases and far 37, so far |
| 20/30, 5/40, 25/25 | 25/70 and 25/25 | The same, with 50 and 50: the tie goes to near |
| 8/40, 9/30, 9/12 | One band: inconclusive | Merging goes on until only one is left |

## 6. Estimate

With 22/182 and 32/33, and invented hits: 11 of 22 and 73 of 182; 16 of 32 and 11 of 33.

| Band | High | Ordinary | Difference | Weight | Contribution |
| --- | --- | --- | --- | --- | --- |
| Near and middle | 50.0000% | 40.1099% | 9.8901 | 22 of 54 | 4.0293 |
| Far | 50.0000% | 33.3333% | 16.6667 | 32 of 54 | 9.8765 |

Estimate: **13.9058 points**. The example of section 4 of the rule gives 11.5.

## 7. Verdict

| Estimate | Interval | Verdict | Why |
| --- | --- | --- | --- |
| 10 | 0.01 to 20 | Favorable | Exactly 10 is enough |
| 10 | 0 to 20 | Inconclusive | The interval has to be above 0, and not on it |
| 9.99 | 1 to 20 | Inconclusive | It does not reach 10 |
| 5 | -3 to 9.99 | Unfavorable | All of it below 10 |
| 5 | -3 to 10 | Inconclusive | It touches 10 |
| 4 | 1 to 9 | Unfavorable | Positive, and smaller than what is worth pursuing |
| Any | 500 of 10,000 draws lost | The verdict that corresponds | 5% exactly is allowed |
| Any | 501 lost | Inconclusive | More than 5% |

## 8. New signals

The five examples of moments and the sums are in [the scope](V2_4_EVALUATION.md), E-5. Published on 2027-01-04 at 12:00 and decided on 2027-01-06 at 08:00:

| Issued | Class |
| --- | --- |
| 2027-01-04 12:30:00 | On time: 30 minutes exactly |
| 2027-01-04 12:30:01 | Delayed |
| 2027-01-06 07:59:59 | Delayed |
| 2027-01-06 08:00:00 | Decided before it was issued |
