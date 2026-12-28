# V2.2 — Structure, zones and volume

- Chat: Build
- Type: Implementation
- Status: **accepted by the owner on 2026-12-27.** Nine of nine criteria Verified; the limits of criterion 5 are part of its text
- Phase: see `MASTER_STATUS.md` §9 (the only place where the phase is recorded)
- Rule: [rule 1.0](V2_D2_RULE_1_0.md), frozen. This block applies it and changes nothing in it

## Purpose

Read the chart of each asset as rule 1.0 says: market condition, support and resistance zones, price
reactions and their volume. For the owner's 29 assets, on 4-hour and daily candles.

## Steps

| Step | Result |
| --- | --- |
| 1. Condition | Rising, falling, ranging or indeterminate, for every candle |
| 2. Zones | The support and the resistance that rule 1.0 would use, known before the candle opens |
| 3. Reactions | Every price reaction at a zone, with high or ordinary volume |
| 4. Visual review | Charts that the owner looks at and answers |
| 5. Audit | ChatGPT, then the owner's acceptance |

Input: final candles and indicators of schema `market`. Output: new tables in the same schema, updated
by the same automatic job. Code: `V2/02 Data Platform/market/structure.py`, table `market.structure`,
views `market.reading` and `market.structure_final`, the only source allowed for signals.

**Out of scope:** publishing or spacing alerts (V2.3), hits, misses, targets reached or returns (V2.4),
the web, orders, and any new threshold. RSI, MACD and moving averages stay as context: rule 1.0 does not
use them.

## Decisions carried in

| Matter | How it is handled |
| --- | --- |
| The list was chosen in 2026 | Every summary of past data says so: survivorship bias, no mandate-level claim |
| Little volume | The Memo's floor, a mean of USD 50M over seven complete days in a row, is a **label** here and excludes nobody. Counts are given with and without the assets below it. If a day is missing, the volume is unverified. The owner decided on 2026-12-27 that these assets may issue signals, with a warning |
| Monero | Its candles are of the perpetual contract. Its volume is not compared with the spot floor: it gets its own label and is counted apart |
| Less than 150 earlier candles | Rule 1.0 needs them. The trend is followed from the first candle, because a break is remembered, but until then the row says `enough_history = false` and gives nothing else |
| Independent implementation | Written by an author who has seen neither the reference nor `structure.py`, on six fixed assets: [specification](V2_2_INDEPENDENT_IMPLEMENTATION.md) |
| Later candles | Tested on fixed dates and also candle by candle, so that no moment lies between two tests |
| 2026 | Conditions, zones and reactions are calculated, because the live screen needs them. What price did after a reaction is not looked at |

## Evidence at hand

Diagnostic of 2026-12-27, read-only: the frozen reference `diagnostic_d2_signal_rules.py` on the new
candle files, those that open before 2026. No outcome was computed.

| Research cases, high / ordinary volume | 4h bullish | 4h bearish | 1D bullish | 1D bearish |
| --- | --- | --- | --- | --- |
| BTC and ETH, approved with rule 1.0 | 71 / 192 | 82 / 188 | 11 / 57 | 10 / 32 |
| BTC and ETH, new files | 71 / 192 | 82 / 188 | 11 / 57 | 10 / 32 |
| 29 assets, new files | 723 / 2,375 | 700 / 2,067 | 154 / 610 | 134 / 407 |

Assets that move together add less evidence than their number suggests.

## Execution log

Kept by Claude (Build). Facts only; it records no verdict.

| Date | Step | Entry |
| --- | --- | --- |
| 2026-12-27 | 1 to 3 | `structure.py` written from the text of rule 1.0, by an author who had also read the reference code. On the 524,618 candles of the 29 assets: no difference from the frozen reference in condition, broken level, zones or reactions, and the same research cases as the table above. 5 tests of its own OK, among them recomputing without later candles. Rehearsed on a disposable PostgreSQL. Oscar then ran it on `sultan_ai`: 524,618 candles read, 522,963 with a condition, 19,868 reactions at a zone, the same totals as the rehearsal |
| 2026-12-27 | 4 | [Visual review](V2_2_VISUAL_REVIEW.html) prepared by `visual_review.py`: 24 charts of BTC, ETH, SOL, ADA, LINK and PEPE. Half end at the latest candle, half at one past reaction each, drawn with a fixed seed among those before 2026. Assets, dates and seed were written before any chart was drawn. Nothing after the judged candle is in the file. The owner's answer, the same day: he saw the charts, likes them and approves them ("lo apruebo, lo valido"). It is a general approval: he gave no answer chart by chart and named no zone to change, nor did he say that he compared them with TradingView |
| 2026-12-27 | 1 to 3 | `check_structure.py` run on the real candles: no difference from the reference, 1,126 recomputations without later candles all identical. [Evidence](V2_2_EVIDENCE.md) |
| 2026-12-27 | — | Criterion 5 asks for an implementation written from the text of the rule. `structure.py` was, but its author had read the reference code before. The auditor decides whether it counts or a separate one is needed |
| 2026-12-27 | 2 | Seen in the data: rule 1.0 names the nearest qualifying zone even when price has already gone through it, so a support can lie above the price. It cannot give a reaction then. The view marks it as lost; the rule is unchanged |
| 2026-12-27 | 1 to 3 | Automatic download of 14:10, the first scheduled one: 29 new candles saved, confirmed, and read by `structure.py` without anybody's help. Seen in the log of the owner's Mac. Evidence for criterion 6, still open |
| 2026-12-27 | 1 to 4 | Corrections after round 1: `structure.py` version 2 with `enough_history` and `volume_ratio`; `check_structure.py` with 14,500 candle-by-candle recomputations, right denominators and counts by volume; view `market.reading` with seven complete days in a row and Monero apart. 16 tests OK. No difference from the reference in 524,618 candles |
| 2026-12-27 | 3 | `verify_structure.py`, read-only, on a disposable PostgreSQL with the owner's 524,647 candles, taken from the state of his database: every stored value equals the calculated one; 19,871 reactions, none without condition, zone, volume ratio or distance. **Not run yet on `sultan_ai`** |
| 2026-12-27 | 1 to 4 | Round 3. F-07: the job confirms before it calculates, and nothing rests on a candle without its second read, its own or an earlier one; [evidence](V2_2_OPERATION_AND_SCOPE.md). F-11: the view gives no traded amount unless the seven days are complete, and `independent.py` refuses inputs that are not the frozen ones. Tests OK, also on a disposable PostgreSQL. Rehearsed there with 524,647 real candles: all equal, 19,871 reactions. **Not yet run on `sultan_ai`** |
| 2026-12-27 | 1 to 3 | `check_structure.py` repeated after the change: no difference, evidence file identical |
| 2026-12-27 | 4 | The owner withdrew the comparison with TradingView from criterion 8. His general approval of the charts, given the same day, is the answer recorded. The verdict of round 1 stays until ChatGPT gives another |
| 2026-12-27 | 1 to 3 | Oscar ran the update and `verify_structure.py` on `sultan_ai` at 16:54, with the code of round 3: 524,647 definitive candles, 0 waiting, 524,647 rows of structure, no different value; 19,871 reactions, none incomplete. `RESULT: OK` |
| 2026-12-27 | 1 to 3 | Criterion 5: a separate session of another model wrote the rule from the package. Zones, reactions, volume ratios, distances and the condition that judges each candle: no difference in 114,207 candles. Its isolation cannot be guaranteed, so the criterion is not claimed. A new text is proposed to the owner. Finding F-12: the stored condition is the one that judges the candle, not the one after its close. [Result](V2_2_INDEPENDENT_RESULT.md) |
| 2026-12-27 | 1 to 3 | Scheduled run of 18:10, alone and with the new order: 58 new candles, confirmed first and calculated afterwards, 29 assets up to date. Criterion 6 delivered |
| 2026-12-27 | 1 to 3 | F-12, after round 4: the cause of the last differences is the ATR, not a decimal. 568 candles; explained without remainder. `condition_after.py` and 5 tests. `structure.py`, its stored values and the other author's program unchanged. [Result](V2_2_INDEPENDENT_RESULT.md) |

## Gates

Dated entries only. `By` names who gave the gate, not who typed it.

| Gate | Date | By | Statement |
| --- | --- | --- | --- |
| Scoped | 2026-12-27 | Claude (Build) | Plan approved by the owner; scope pending ChatGPT's review |
| Authorized | 2026-12-27 | Owner | "apruebo el plan del bloque 2 [...] lo apruebo, vamos adelante" and, asked for the authorization while ChatGPT is unavailable, "Entonces sigamos con el siguiente". 29 assets, no spending |
| Delivered | 2026-12-27 | Claude (Build) | Nine criteria with their evidence, after five rounds of audit |
| Accepted | 2026-12-27 | Owner | "I accept Block 2 under the revised acceptance criteria" |

## Acceptance criteria

`Delivery` is Open or Done; Done needs a link to an existing evidence file. `Audit` is Pending, Verified
or Rejected and must match the audit record. All are mandatory.

| # | Criterion | Evidence | Delivery | Audit |
| --- | --- | --- | --- | --- |
| 1 | The condition of every candle of the 29 assets, on both timeframes, equals the frozen reference, broken trends and their recovery included. Candles with fewer than 150 earlier ones are marked `enough_history = false` and show no condition | [Evidence](V2_2_EVIDENCE.md), corrected after the rejection | Done | Verified |
| 2 | For every candle, the support and the resistance zone that rule 1.0 would use equal the frozen reference: edges, pivots and touches. No zone is also a stated result | [Evidence](V2_2_EVIDENCE.md) | Done | Verified |
| 3 | Every reaction is stored with side, condition, zone, volume ratio and distance, and equals the frozen reference. For BTC and ETH before 2026 the research cases are 71/192 and 82/188 on 4h, and 11/57 and 10/32 on 1D | [Evidence](V2_2_EVIDENCE.md); persistence in the execution log | Done | Verified |
| 4 | No later candle is used: at 20 cut-off dates per timeframe, fixed before the test, and candle by candle over 250 candles of every series, everything recomputed without the later candles is identical. The test catches deliberate leaks | [Evidence](V2_2_EVIDENCE.md), extended after the verdict | Done | Verified |
| 5 | A second implementation, written from the text of rule 1.0 by a separate session of another model, which received no code or result of the project, gives the same conditions, zones and reactions on six assets fixed in advance. What it received is declared, and its isolation is by instruction, not guaranteed. Every difference is explained; an unexplained one fails. Text changed by the owner on 2026-12-27 | [Result and limits](V2_2_INDEPENDENT_RESULT.md), [specification](V2_2_INDEPENDENT_IMPLEMENTATION.md) | Done | Verified |
| 6 | The automatic job adds the new candles by itself and recomputes what a corrected candle changes. Running it twice changes nothing | [Evidence](V2_2_OPERATION_AND_SCOPE.md), with the scheduled run of 18:10 | Done | Verified |
| 7 | One report shows, per asset and timeframe: candles without enough history, first usable date, share of **all** the candles in each condition, reactions with high and ordinary volume, and the labels of little volume and perpetual contract; and the totals with and without the assets of little volume | [Evidence](V2_2_EVIDENCE.md), corrected after the rejection | Done | Verified |
| 8 | Visual review: charts of six assets on both timeframes, with dates fixed in advance and without any candle after the one judged. The owner looks at them and his answer is recorded. The comparison with TradingView was withdrawn by the owner on 2026-12-27. A remark never changes a parameter here: that needs a new rule version | [Charts](V2_2_VISUAL_REVIEW.html); the owner's approval is in the execution log | Done | Verified |
| 9 | No hit, miss, target reached or return is computed, 2026 included. No order, no paid service, V1 and governance flags unchanged | [Evidence](V2_2_OPERATION_AND_SCOPE.md) | Done | Verified |

## Audit record

One row per verdict. `Criteria` is a number, a list (1, 3) or All. `Verdict` is Verified or Rejected. The
latest row for a criterion applies.

| Date | Auditor | Criteria | Verdict | Notes |
| --- | --- | --- | --- | --- |
| 2026-12-27 | ChatGPT | 2, 4 | Verified | Round 1, commit `d3addd4`, relayed by Oscar. Zones, pivots and touches agree and the examples of the rule were worked by hand. The 1,126 recomputations are identical; asks for tests between the cut-off dates |
| 2026-12-27 | ChatGPT | 1, 5, 7, 8 | Rejected | 1: candles with fewer than 150 earlier ones are not identified. 5: the author knew the reference code. 7: wrong denominator of the shares, and no counts with and without little volume. 8: the comparison with TradingView is not documented |
| 2026-12-27 | ChatGPT | 1, 2, 3, 4, 7, 8, 9 | Verified | Round 3, commit `18302c0`, relayed by Oscar. 1: minimum history. 3: the owner's run on PostgreSQL and an independent recalculation. 7: reports, conditions and volume. 8: new definition and the approval recorded. 9: to be confirmed again at closure |
| 2026-12-27 | ChatGPT | 6 | Verified | Round 4, commit `27bc92d`, relayed by Oscar. 58 candles confirmed and processed by the scheduled run, finished at 18:12 |
| 2026-12-27 | Owner | 5 | Verified | Accepted with its new text, "acknowledging that isolation was not guaranteed". ChatGPT had recommended it in round 4 |

Not in the table, because it has only two verdicts. Round 1: criterion 3 Not verified and scope Rejected. Round 2,
commit `44dee50`: only a summary reached this record. **Round 3: scope Verified; F-07 and F-11 Verified; criteria 5 and 6 Not
verified.** Round 4, commit `27bc92d`: criterion 5 Not
verified, for lack of the owner's approval of the new text; F-12 partly corrected, with an ATR that was missing in the explanation.
**Round 5, commit `30b5cb6`:** Oscar relayed its conclusion, technical green light for V2.3 without another round of corrections,
and not a table of verdicts. F-12 and the scope of V2.3 enter with that wording.

## Owner acceptance

2026-12-27, Oscar: "I accept Block 2 under the revised acceptance criteria and authorize Block 3 implementation at zero cost."
