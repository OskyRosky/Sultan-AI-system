# V2.4 — Historical evaluation of the signals

- Chat: Build
- Type: Implementation
- Status: scope for review by ChatGPT and the owner. **Not authorized. Nothing is built and no outcome has been looked at**
- Phase: see `MASTER_STATUS.md` §9 (the only place where the phase is recorded)
- Rule: [rule 1.0](V2_D2_RULE_1_0.md), frozen: sections 2 to 5 and 7. This document adds only what the rule leaves open

## The question

**Do signals with high volume reach their target more often than the same reactions with ordinary volume?**

It is the only question with a verdict, asked four times: 4h bullish, 4h bearish, 1D bullish and 1D bearish. The answer may be no, or that there
is not enough evidence. Both are valid results, and V2 can close with them (decision of 2026-12-27).

**It does not say that the signals earn money.** There are no costs, sizes, stops, orders or returns here.

**Out of scope:** changing the rule or any threshold, searching for better parameters, new indicators, profit and loss, Sharpe, drawdown,
portfolio, the Memo's promotion gate, LLM, paper trading and the web.

## What rule 1.0 already fixes

| Matter | Rule |
| --- | --- |
| Case | The first reaction of an asset, timeframe and side, of either volume. Later ones within 120 hours are left out |
| Window | Five calendar days from publication: 30 candles on 4h, 5 on 1D. Only closes count |
| Hit | A close reaches the target or beyond, before any close beyond the invalidation |
| Miss | A close goes beyond the invalidation first. A close exactly on it is not a miss |
| Unresolved | The window closed and neither happened. It counts as a case and not as a hit |
| Left out | A missing candle in the window; the number is reported. The window still open |
| Comparison | Hits of high minus ordinary volume inside bands of distance (0.70 and 1.00 ATR), weighted by the high-volume cases |
| Interval | 98.75%, 10,000 draws of whole months, all assets of a month together, generator and seed fixed |
| Favorable | At least 10 points, and the whole interval above 0 |
| Unfavorable | The whole interval below 10 points |
| Inconclusive | Anything else, or too few cases |
| Development | Windows that end by 2026-01-01 00:00 UTC. 2026 is reserved and opened once |

## What was open, and is proposed here

These decisions change the answer, so they are taken **before** any outcome is seen.

| ID | Question | Proposal | Why |
| --- | --- | --- | --- |
| E-1 | Which cases enter the four verdicts | Spot assets with enough volume at the moment of the case, USD 50M a day over the seven days before, and 12 months of history. The others are measured apart and **get no verdict** | The Memo asks for both conditions. The owner decided that little volume is measured apart. Mixing them would let the small assets decide |
| E-2 | What the reserved year is | Cases published from 2026-01-01 whose window ends by 2027-01-01 00:00 UTC. Opened once, after the development result is audited, by a dated decision of the owner | A whole year, with an end fixed in advance. It cannot be complete before 31 December at 18:00 Costa Rica |
| E-3 | How 2026 is read | The same calculation on its own cases. "Consistent" only if development was favorable and the 2026 estimate is above 0. With too few cases it says so | The rule asks for the estimate and does not say with which bands |
| E-4 | What a person is told about a signal | Never "this signal has x%". It says what happened to similar ones: "of N issued signals like this one, x% reached the target, y% were invalidated, z% neither", with its interval, period and warning of bias. Fewer than 30: "not enough cases" | A share of the past is not the probability of the next one |
| E-5 | What happens with new signals | From 2027-01-01 each issued signal is followed, and its result is written down when its window closes. It is a record apart and changes no verdict | These assets were chosen before those dates, so it is the only evidence here without survivorship bias |

## Two risks found while preparing this

**1. The reserved year can be seen by accident.** The database already has the signals of 2026 and their candles. A chart that shows a signal of
2026 with the price of the following days shows its outcome. Therefore:

- The code refuses to measure a window that ends after 2026-01-01 until the opening is written down.
- The web does not mark the signals of 2026 on a chart with later prices until then ([scope](V2_7_WEB.md)).
- **The reserve is not intact, and the report will say so:** the owner follows these assets every day, and conditions, zones and counts of 2026 have been
  shown. What has not been calculated by anybody is a hit or a miss.

**2. The assets were chosen in 2026, knowing that they survived.** It affects every number of the past. High and ordinary volume suffer it alike, so
the difference between both is less exposed than the share of hits, but nobody can say by how much. No result supports a claim about the
mandate or the universe of D1.

## How much can be learned

Counted on 2026-12-29 with the frozen reference and **without any outcome**: 8,434 cases, 7,147 of them in development; 36 left out for a missing candle and 22 that
cross into 2026. High / ordinary volume:

| Development cases | 4h bullish | 4h bearish | 1D bullish | 1D bearish |
| --- | --- | --- | --- | --- |
| **For the verdicts (E-1)** | 258 / 809 | 244 / 742 | 54 / 215 | 46 / 149 |
| Difference that could be detected | 13 points | 13 points | 29 points | 33 points |
| All 29, only described | 721 / 2,350 | 691 / 2,047 | 153 / 609 | 133 / 407 |
| Little volume, only described | 415 / 1,369 | 407 / 1,123 | 88 / 352 | 84 / 230 |
| Monero, only described | 27 / 87 | 20 / 106 | 4 / 24 | 2 / 23 |
| BTC and ETH, only described | 71 / 186 | 79 / 187 | 11 / 57 | 10 / 32 |
| **2026, for the verdicts** | 32 / 74 | 26 / 67 | 2 / 20 | 3 / 15 |

The detectable difference is the one found four times out of five if the cases were independent. They are not: between 12% and 25% share their candle with
another asset, so the real one is larger.

**What to expect, said before looking:** 4h can give an answer if the improvement is large. **1D will most likely be inconclusive**, and 2026 cannot judge 1D. Adding
the small assets would lower the figures to about 8 and 17 points, and would answer another question.

## Method

| Step | How |
| --- | --- |
| Source | Definitive candles and `market.structure_final`, the same as the signals. Cases by the text of the rule, checked against the frozen reference |
| Groups | Volume class and history as they were at the moment of each case. Spacing first and groups after, so that no group changes which reaction came first |
| Verdicts | Four, one for each comparison, with the group of E-1. No other table uses the words favorable or unfavorable |
| Descriptions | Share of hits, misses and unresolved, with a 95% interval by months, for each group, year and band, and for the signals **issued** on screen, which are not the same as the cases (P-08) |
| Second calculation | The four comparisons are repeated with `compare()` of the frozen reference. They must be identical |
| Sensitivity, fixed now | Without BTC and ETH; leaving out one asset at a time; only the first case of each 4h or daily candle among all assets. They describe how firm the result is and never replace it |
| Not done | Trying other targets, windows, bands, thresholds or groups. An idea born from the results is a new rule version, with other data |

## Implementation sequence

| Step | Result | Gate before the next one |
| --- | --- | --- |
| 1. Examples | Cases worked by hand: hit, miss, exact on each level, unresolved, last candle, missing candle, crossing into 2026 | Written before the code |
| 2. Code, blind | `outcomes.py` and `evaluation.py`, tested **only with invented prices**. The lock of 2026 | All tests, and the frozen reference reproduced on invented cases |
| 3. Registration | The fingerprints of the code, of the candles and of the list of cases, and the counts of each group, written down. ChatGPT audits it and Oscar commits | **No real outcome before that commit** |
| 4. Development | One run on 2017 to 2025. The result is written as it comes out | ChatGPT's audit |
| 5. Opening of 2026 | One run, not before 2027-01-01 and after the owner's dated decision | ChatGPT's audit |
| 6. Database | Results for the web, and the follow-up of new signals from 2027 (E-5) as a last step of the daily job | 48 hours without affecting the collection |
| 7. Report and acceptance | One page that a person without statistics can read, and the technical one behind it | The owner |

If an error is found after step 4, it is corrected, both results are published, and the reason is explained. A run is never repeated in silence.

## Gates

Dated entries only. `By` names who gave the gate, not who typed it.

| Gate | Date | By | Statement |
| --- | --- | --- | --- |
| Scoped | 2026-12-29 | Claude (Build) | Drafted at the owner's request; pending ChatGPT's and the owner's review |
| Authorized | — | — | Not given |
| Delivered | — | — | Not given |
| Accepted | — | — | Not given |

## Acceptance criteria

`Delivery` is Open or Done; Done needs a link to an existing evidence file. `Audit` is Pending, Verified
or Rejected and must match the audit record. All are mandatory.

| # | Criterion | Evidence | Delivery | Audit |
| --- | --- | --- | --- | --- |
| 1 | The cases equal those of the frozen reference in asset, candle, side, volume and distance, on the 29 assets and both timeframes, and the counts are those of this document for the same candles | — | Open | Pending |
| 2 | Hit, miss and unresolved follow section 3 of the rule in every example worked by hand, on both sides and timeframes, exact levels and last candle included. An independent second calculation gives the same result on every real case | — | Open | Pending |
| 3 | A case enters only with its whole window closed and definitive. Missing candles, windows that cross into 2026 and open ones are left out and counted. Nothing after the window is read | — | Open | Pending |
| 4 | Group, volume class and history are those known at the moment of the case, and spacing comes before grouping. A test catches the use of later data | — | Open | Pending |
| 5 | Estimate, weights, bands, interval and verdict of the four comparisons are identical to `compare()` of the frozen reference, on invented and on real cases, and the example of section 4 of the rule gives 11.5 points | — | Open | Pending |
| 6 | The method finds what is there and nothing else: on invented data with a known improvement, and with none, the share of right and wrong verdicts is reported and agrees with 98.75% | — | Open | Pending |
| 7 | Registration: code, candles, cases and decisions E-1 to E-5 were fixed, audited and committed before the first real outcome. The dates of the commits prove it | — | Open | Pending |
| 8 | The lock works: without the written opening, no function gives an outcome of a window that ends after 2026-01-01, not even by asking for it directly. There was one development run and one opening, both recorded | — | Open | Pending |
| 9 | Four verdicts and no more. Every other table is marked as a description, and no text recommends an asset, a side or a parameter because of its result | — | Open | Pending |
| 10 | Sensitivity checks are the three fixed here, all published, whatever they say | — | Open | Pending |
| 11 | The report states, next to each result: number of cases, interval, survivorship bias, what was seen of 2026, and that it is not profitability. Inconclusive is shown as such and never as "almost" | — | Open | Pending |
| 12 | What a signal says about similar ones follows E-4, comes from issued signals, and is "not enough cases" below 30 | — | Open | Pending |
| 13 | New signals are followed from 2027 on: open, hit, miss or unresolved, with definitive candles only. The record only grows, corrections included, and a failure does not touch candles nor signals | — | Open | Pending |
| 14 | Everything can be repeated with one command and gives the same bytes. The rule, the signals, V1 and the governance flags are unchanged. No order, no spending | — | Open | Pending |

## Audit record

One row per verdict. `Criteria` is a number, a list (1, 3) or All. `Verdict` is Verified or Rejected. The
latest row for a criterion applies.

| Date | Auditor | Criteria | Verdict | Notes |
| --- | --- | --- | --- | --- |

## Owner acceptance

Not given.
