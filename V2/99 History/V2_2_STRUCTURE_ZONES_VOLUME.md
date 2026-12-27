# V2.2 — Structure, zones and volume

- Chat: Build
- Type: Implementation
- Status: authorized by the owner on 2026-12-27 while ChatGPT is unavailable. ChatGPT still has to review
  this scope, and what it corrects is changed afterwards. Criteria 1 to 4, 7 and 8 are delivered; 5, 6 and 9 are open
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
| 4. Visual review | Charts that the owner compares with TradingView |
| 5. Audit | ChatGPT, then the owner's acceptance |

Input: final candles and indicators of schema `market`. Output: new tables in the same schema, updated
by the same automatic job. Code: `V2/02 Data Platform/market/structure.py`, table `market.structure`,
view `market.reading`.

**Out of scope:** publishing or spacing alerts (V2.3), hits, misses, targets reached or returns (V2.4),
the web, orders, and any new threshold. RSI, MACD and moving averages stay as context: rule 1.0 does not
use them.

## Decisions carried in

| Matter | How it is handled |
| --- | --- |
| The list was chosen in 2026 | Every summary of past data says so: survivorship bias, no mandate-level claim |
| Little volume | The Memo's floor, a seven-day mean of USD 50M, is a **label** here and excludes nobody. Counts are given with and without the assets below it. Whether they may issue signals is an owner decision for V2.3 |
| Monero | Its candles are of the perpetual contract. It is labelled, because its volume is not spot volume |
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

## Gates

Dated entries only. `By` names who gave the gate, not who typed it.

| Gate | Date | By | Statement |
| --- | --- | --- | --- |
| Scoped | 2026-12-27 | Claude (Build) | Plan approved by the owner; scope pending ChatGPT's review |
| Authorized | 2026-12-27 | Owner | "apruebo el plan del bloque 2 [...] lo apruebo, vamos adelante" and, asked for the authorization while ChatGPT is unavailable, "Entonces sigamos con el siguiente". 29 assets, no spending |
| Delivered | — | — | Not given |
| Accepted | — | — | Not given |

## Acceptance criteria

`Delivery` is Open or Done; Done needs a link to an existing evidence file. `Audit` is Pending, Verified
or Rejected and must match the audit record. All are mandatory.

| # | Criterion | Evidence | Delivery | Audit |
| --- | --- | --- | --- | --- |
| 1 | The condition of every candle of the 29 assets, on both timeframes, equals the frozen reference, broken trends and their recovery included. Candles without enough history say so | [Evidence](V2_2_EVIDENCE.md) | Done | Pending |
| 2 | For every candle, the support and the resistance zone that rule 1.0 would use equal the frozen reference: edges, pivots and touches. No zone is also a stated result | [Evidence](V2_2_EVIDENCE.md) | Done | Pending |
| 3 | Every reaction is stored with side, condition, zone, volume ratio and distance, and equals the frozen reference. For BTC and ETH before 2026 the research cases are 71/192 and 82/188 on 4h, and 11/57 and 10/32 on 1D | [Evidence](V2_2_EVIDENCE.md) | Done | Pending |
| 4 | No later candle is used: at 20 cut-off dates per timeframe, fixed before the test, everything recomputed without the later candles is identical | [Evidence](V2_2_EVIDENCE.md) | Done | Pending |
| 5 | A second implementation, written from the text of rule 1.0 and not from the reference code, gives the same conditions, zones and reactions on six assets fixed in advance. Every difference is explained; an unexplained one fails | — | Open | Pending |
| 6 | The automatic job adds the new candles by itself and recomputes what a corrected candle changes. Running it twice changes nothing | — | Open | Pending |
| 7 | One report shows, per asset and timeframe: first usable date, share of candles in each condition, reactions with high and ordinary volume, and the labels of little volume and perpetual contract | [Evidence](V2_2_EVIDENCE.md) | Done | Pending |
| 8 | Visual review: charts of six assets on both timeframes, with dates fixed in advance and without any candle after the one judged. The owner compares them with TradingView and his remarks are recorded. A remark never changes a parameter here: that needs a new rule version | [Charts](V2_2_VISUAL_REVIEW.html), and his answer in the execution log | Done | Pending |
| 9 | No hit, miss, target reached or return is computed, 2026 included. No order, no paid service, V1 and governance flags unchanged | — | Open | Pending |

## Audit record

One row per verdict. `Criteria` is a number, a list (1, 3) or All. `Verdict` is Verified or Rejected. The
latest row for a criterion applies.

| Date | Auditor | Criteria | Verdict | Notes |
| --- | --- | --- | --- | --- |

## Owner acceptance

Not given.
