# V2.4 — Historical evaluation of the signals

- Chat: Build
- Type: Implementation
- Status: the run of 2017 to 2025 is made, once, and reproduced with the same bytes: [first page](V2_4_FIRST_PAGE.md), [report](V2_4_REPORT.md). Nine criteria Verified. **2026 has not been looked at.** What is missing of the other five: [session 04, audit](2026-12-30_BLOCK_04_SESSION_04_AUDIT.md)
- Phase: see `MASTER_STATUS.md` §9 (the only place where the phase is recorded)
- Rule: [rule 1.0](V2_D2_RULE_1_0.md), frozen: sections 2 to 5 and 7. This document adds only what the rule leaves open
- Preparation: [examples](V2_4_EXAMPLES.md), [construction plan and state of each criterion](V2_4_PLAN.md), [contract for the web](V2_4_WEB_CONTRACT.md), [contract of the database as built](V2_4_DATABASE_CONTRACT.md)
- Evidence, both without outcomes: [cases and snapshot](V2_4_COUNTS.md) and [how the method behaves with invented data](V2_4_METHOD.md)

E-1 to E-7 are approved, with their words in `V2_DECISION_LOG.md`. Everything counted is linked to the file that counts it.

## The question

**Do reactions with high volume reach their target more often than the same reactions with ordinary volume?**

It is the only question with a verdict, asked four times: 4h bullish, 4h bearish, 1D bullish and 1D bearish. The answer may be no, or that there
is not enough evidence. Both are valid results, and V2 can close with them (decision of 2026-12-27).

**It does not say that the signals earn money.** There are no costs, sizes, stops, orders or returns here.

**Out of scope:** changing the rule or any threshold, searching for better parameters, new indicators, profit and loss, Sharpe, drawdown,
portfolio, the Memo's promotion gate, LLM, paper trading and the web.

## What rule 1.0 already fixes

| Matter | Rule |
| --- | --- |
| Case | The first reaction of an asset, timeframe and side, of either volume. Later ones within 120 hours are left out |
| Window | Five calendar days from publication, which is the close of the candle: 30 candles on 4h, 5 on 1D. Only closes count |
| Hit | A close reaches the target or beyond, before any close beyond the invalidation |
| Miss | A close goes beyond the invalidation first. A close exactly on it is not a miss |
| Unresolved | The window closed and neither happened. It counts as a case and not as a hit |
| Comparison | Hits of high minus ordinary volume inside bands of distance (0.70 and 1.00 ATR), weighted by the high-volume cases |
| Interval | 98.75%, 10,000 draws of whole months, all assets of a month together, generator and seed fixed |
| Favorable | At least 10 points, and the whole interval above 0 |
| Unfavorable | The whole interval below 10 points. **The improvement may still be positive, but smaller than what is worth pursuing** |
| Inconclusive | Anything else, one band left after merging, or more than 5% of the draws lost |

## Data

### Snapshot

| Matter | Fixed value |
| --- | --- |
| Moment of the cut | **2026-12-27 16:00 UTC.** A candle is in if it had closed by then |
| Last candles | 4h: the one that opens 2026-12-27 12:00. 1D: 2026-12-26 |
| Universe | 29 assets chosen by the owner: 28 of Binance spot and XMRUSDT perpetual; 58 series |
| Fingerprints | One for each series up to 2026 and another for the whole: [V2_4_SNAPSHOT.csv](V2_4_SNAPSHOT.csv). Its SHA-256 and the one of the list of cases are in [V2_4_COUNTS.md](V2_4_COUNTS.md) |
| Reference implementation | `diagnostic_d2_signal_rules.py`, SHA-256 `8c864c691b066e9041e2a84878db9d32c8b68678b7456ccfb00801433193d4bb`, with `CORRECTED` |
| Repeat it | `python3 -B "V2/99 History/diagnostic_v2_4_cases.py"`, about ten seconds. The same candles give the same bytes |

The evaluation reads the files of the snapshot, not the live database. Before running it checks the 58 fingerprints and that each candle has the same values in
`market.candles`. **One difference stops it.** The candles stay outside Git, so whoever repeats it needs the owner's files.

### Which state a case is in

| State | Meaning | Is it counted? |
| --- | --- | --- |
| Complete | Its window closed and none of its candles is missing | Yes, in its period |
| Incomplete | The window is still open | No. Reported as open, whatever happened so far |
| Excluded: missing candle | A candle of the window does not exist | No. Reported |
| Excluded: between periods | Published before 2026, and its window ends after 2026-01-01 00:00 UTC. The same at the end of 2026 | No, in neither period. Reported |
| **Eligible for a verdict** | Complete, and in the primary group of E-1 | Yes, in the four comparisons |
| Described only | Complete, and in another group | Only in tables without verdict |

8,434 cases = 7,111 complete of development + 36 with a missing candle + 22 between 2025 and 2026 + 1,246 complete of 2026 + 17 still open in 2026 + 2 between 2026 and 2027.

**73 or 74 ordinary bullish cases of 4h in 2026.** ChatGPT's 73 is right. The 74 of the previous version included one case of SOLUSDT, of the candle of 2026-12-26 20:00, whose window was
still open. The bearish 67 had the same defect, with SOLUSDT of 2026-12-22 16:00: it is 66. The development figures do not change.

### High / ordinary volume

| Complete cases | 4h bullish | 4h bearish | 1D bullish | 1D bearish |
| --- | --- | --- | --- | --- |
| **Development, for the verdicts** | 258 / 809 | 244 / 742 | 54 / 215 | 46 / 149 |
| Difference that could be detected | 12.92 points | 13.38 points | 28.95 points | 33.17 points |
| **2026 so far, for its reading** | 32 / 73 | 26 / 66 | 2 / 20 | 3 / 15 |
| Difference that could be detected | 41.57 points | 40.56 points | one band: none | one band: none |

The other groups are in [V2_4_COUNTS.md](V2_4_COUNTS.md).

### Where the detectable difference comes from

`MDD = 100 x (z1 + z2) x sqrt( sum over bands of w² x p(1 - p) x (1/high + 1/ordinary) )`

`w` is the share of the high-volume cases in the band, with the bands merged by the rule; `p` = 0.5; `z1` = 2.4977, for an interval of 98.75%; `z2` = 0.8416, for a power of 80%.

| Assumption | Consequence |
| --- | --- |
| The difference is the one that the rule estimates, `T` of E-6 | With merged bands, on 1D, it includes a part that is distance and not volume |
| Cases are independent | They are not: between 12% and 25% share their candle with another asset |
| Half of the cases are hits | It gives the largest variance. Another share gives a smaller figure |
| It only asks for an interval above 0 | "Favorable" also asks for 10 points, so its power is another one, simulated in [V2_4_METHOD.md](V2_4_METHOD.md) |

It is an approximation about the sample. **It says nothing about how the signals did.**

## Approved decisions, E-1 to E-7

They change the answer, so they are taken before any outcome is seen.

### E-1. Which cases have a verdict

A case is in the primary group if it meets the three conditions, tested in this order. Otherwise its group is the first one that it fails.

| Condition | Exact definition | At the limit |
| --- | --- | --- |
| Spot market | Its pair is of Binance spot. **XMR is a perpetual contract: described apart, always, whatever its volume** | — |
| Volume | Mean of the amount traded in USDT on the seven UTC days before the day on which the candle opens. At least 50,000,000 | Exactly 50,000,000 enters. The day of the candle never counts |
| Volume evidence | The seven daily candles exist. If one is missing: "volume unverified", and no verdict. Nothing is estimated | There is none today |
| History | Publication at least 12 calendar months after the opening of the first daily candle of that pair in the snapshot | The same date and hour, 12 months later, enters |

- The 29 assets stay in the descriptive tables. Spacing first and groups after, so that no group changes which reaction came first.
- One USDT is read as one dollar. At 0.95 or 1.05 dollars, 141 cases of development and 24 of 2026 would change side. It is a limit, not another calculation.
- **What it does not represent:** neither the historical universe of Binance nor D1's mandate of 22 pairs chosen month by month. They are assets chosen in 2026, that survived.
- The other checks of the Memo (spread, delisting, notices, supply) have no historical evidence and are not applied.

### E-2. The reserved year

**Cases of 2026:** published from 2026-01-01 00:00 UTC, with their window ended by 2027-01-01 00:00 UTC, 31 December at 18:00 Costa Rica.

| Step of the opening | What is left written |
| --- | --- |
| 1. The development result is audited | ChatGPT's verdict in the audit record |
| 2. Second snapshot, when every candle that closes by 2027-01-01 00:00 UTC has its second read | `V2_4_SECOND_SNAPSHOT.json`, with its day. Fingerprints, list and counts of the cases of 2026, **without outcomes**. Differences with the first snapshot, one by one |
| 3. The owner opens it, in his own words | `V2_4_OPENING.json`: date, his words, and the fingerprints of code, second snapshot, list of cases, development result and its audit, `V2_4_DEVELOPMENT_AUDIT.json`. He commits it |
| 4. One run | A line in the register of runs with the fingerprint of the result. It is written as it comes out |
| 5. Audit | ChatGPT's verdict |

If Binance corrected a candle, the second snapshot has the corrected value and says so. Development is not run again for it.

| Allowed after the first run | Not allowed |
| --- | --- |
| **Reproducing:** same code, same candles, same bytes. As many times as wanted, by anybody | Another group, band, window, threshold, seed or period "to see" |
| **Correcting an error:** with a test that failed before, both results published, and the reason. After the opening, 2026 is marked as corrected after being seen | Choosing which run is shown |
| **A new idea:** rule 1.1, with its own number, and data that nobody has used | Using 2026 again as if it were unseen |

Each run on real outcomes, reproductions included, adds a line to `V2_4_RUNS.csv`: moment, purpose, commit, fingerprints and result.

### E-3. How each result is read

| Development | 2026 | What is said |
| --- | --- | --- |
| Favorable | Estimate above 0 | "Favorable, and 2026 points the same way". Never "confirmed" |
| Favorable | Estimate 0 or below | "Favorable, and **not consistent** in 2026" |
| Favorable | No estimate | "Favorable; 2026 has too few cases to compare" |
| Unfavorable or inconclusive | Any | The development verdict stays. 2026 is described and cannot rescue it |

- **Consistent is not confirmed.** If the true figure of 2026 were 0, its estimate would be above 0 half of the times. If it were 15 points, about nine times out of ten ([simulation](V2_4_METHOD.md)).
- 2026 gives an estimate, an interval and that reading. It has no verdict of its own.
- **Bands and weights:** each period uses its own cases, merged with section 4 of the rule, and its own high-volume weights. With other weights the two estimates are not the same average, and the
  report gives both sets. Today 4h of 2026 is left with two bands and 1D with one, so 1D has no estimate.
- **What the verdict is about:** the difference that the rule estimates, at similar distance. Distance is limited and not removed. Two parts are left, both counted without outcomes in [V2_4_METHOD.md](V2_4_METHOD.md) §1:
  - *Between merged bands.* Only on 1D, and on 4h of 2026. The report writes its size beside the result, with the formula of that section and the shares of the ordinary cases in each original band. It corrects nothing: the verdict is the one of the rule.
  - *Inside the far band.* High-volume cases are farther than ordinary ones: 1.73 against 1.29 ATR on 4h bullish, 1.72 against 1.22 on 4h bearish, 1.67 against 1.28 and 2.08 against 1.32 on 1D. They need a larger move to be decided. The check of E-7 looks at it.
- So "favorable" is not proof that volume is the cause, and "unfavorable" is not proof that it does nothing.
- Few cases: what the rule says, "inconclusive", with its reason: one band left, lost draws, or an interval too wide. Never "almost", "tends to" or "promising".
- One comparison never helps another: four answers, and no general one.

### E-4. What a person is told about a signal

**Similar signal:** issued on screen by rule 1.0, with the same timeframe, side, band of distance (0.70 and 1.00 ATR, never merged) and group of E-1. Nothing else: neither asset, date, condition nor daily context.

| Matter | Fixed value |
| --- | --- |
| Which ones count | Development, complete. After the opening, 2026 is shown apart, with its own number, and never added |
| Denominator | All of them, unresolved included. The three shares add up to 100% |
| Left out | Missing candle, and between periods. The number is said |
| Interval | 95% for each share: the wider side, at each end, of Wilson's interval and of 10,000 draws of whole months with the seed of the rule. Wilson alone supposes independent signals; the months alone fail near 0% and 100% |
| Minimum | 30 signals in at least 12 different months. Otherwise: "not enough similar signals". **It is never widened to another group to reach 30** |

The words: *"Of N similar signals issued between A and B, x% reached the target, y% were invalidated first and z% neither. It is what happened to them, not the probability of this one. The assets were chosen in 2026."*

By [today's count](V2_4_COUNTS.md), with enough volume there are 30 in the three bands of 4h, and on 1D only in the far one.

### E-5. New signals, from 2027-01-01

Live signals **published** from 2027-01-01 00:00 UTC on. One published in 2026 belongs to 2026, even if it is issued later. Those of the last days of 2026 whose window ends in 2027 belong to neither.

Four moments, never mixed. **The outcome depends only on the first; whether the person could use it, on the second.**

| Moment | Definition | Can it change? |
| --- | --- | --- |
| **P**, publication | Close of the candle of the signal, as the rule says | Never. Neither a delay nor a correction moves it |
| **I**, issuance | The first time that the engine wrote it as issued: `issued_at` | Never |
| **Window** | The closes after P and up to P + 120 hours, that one included | Never. It is not counted from I, nor extended |
| **D**, decision | Close of the first candle of the window that reaches the target or goes beyond the invalidation. If none does, the end of the window | Only if Binance corrects a candle of the window, with a new version |

**1. The state of its evaluation.** At any moment, each issued signal is in one and only one:

| State | Condition | Does it enter the shares? |
| --- | --- | --- |
| Open | The window has not ended. Or it has, and one of its candles has not had its second read yet; the two are counted apart | No, **also if the target or the invalidation has already been reached**. It is said, and it waits: section 3 of the rule |
| Excluded | The window has ended, one of its candles does not exist, and none of the others waits for its second read | No. Counted, with the candle |
| Complete | The window has ended, and all its candles exist and are definitive | Yes. It has an outcome and a class |

**2. The class of the complete ones.** Each one is in one and only one:

| Class | Condition | What it means |
| --- | --- | --- |
| On time | I up to 30 minutes after P | It could be followed |
| Delayed | More than 30 minutes, and I before D | It could be followed, with part of the window gone. Same outcome, from P |
| Decided before it was issued | I at D or later | Nobody could follow it. Its outcome is written, and it is never offered as something that could be done |

An invented example. P is Monday 2027-01-04 12:00 UTC, so the window always ends on Saturday 9 at 12:00:

| What happened | I | D | Class |
| --- | --- | --- | --- |
| Normal | 4 Jan 12:10 | 6 Jan 08:00 | On time |
| The Mac was off | 5 Jan 15:00 | 6 Jan 08:00 | Delayed |
| It appears after a correction of its candle | 7 Jan 15:10 | 6 Jan 08:00 | Decided before it was issued |
| It appears when the window has ended, and nothing was reached | 10 Jan 15:00 | 9 Jan 12:00 | Decided before it was issued |
| Issued, withdrawn on 5 Jan and reinstated on 6 Jan | 4 Jan 12:10 | 6 Jan 08:00 | On time, one signal, with its two events |

| Event | Treatment |
| --- | --- |
| Issued only after a correction, or a silenced one that is issued later | P stays at the close of its candle. I is that later moment. The class comes from the table above, with the levels of that first issuance |
| Levels revised | The outcome is that of the levels **first issued**. That of the revised ones is written beside it, from the same P |
| Withdrawn | It keeps its outcome and stays in the total, with the moment, and whether it was before or after D. The table is also given without the withdrawn ones |
| Reinstated | The same signal, with its first I and its first levels. It is not counted twice |
| Silenced and never issued | Not followed |
| A candle of the window is missing | Excluded, and counted |
| Binance corrects a candle of the window after the outcome | A new version of outcome, D and class. The former one stays |

**The sums that must close,** in every table, for each asset, timeframe, side and month too:

| Sum | Invented example |
| --- | --- |
| Issued = open + excluded + complete | 40 = 6 + 1 + 33 |
| Open = window running + waiting for a second read | 6 = 5 + 1 |
| Complete = on time + delayed + decided before it was issued | 33 = 20 + 9 + 4 |
| Complete = hit + miss + unresolved | 33 = 14 + 11 + 8 |

- The headline is always all the issued signals, with its date. **The shares are of the 33 complete ones**, and the 6 and the 1 are written beside them.
- "Withdrawn", "revised" and "reinstated" are marks and not states: a withdrawn signal is also open, excluded or complete, and is not added again.
- A correction of Binance can move a signal from complete to open, until the new candle has its second read. The former version stays.
- The record only grows: each version keeps its moment, its run, its rule and the reason. It changes no verdict of V2.4.
- An asset that Binance removes stays in the record with its signals.
- **What it is good for:** nobody can choose the signals after seeing how they ended. **What it does not solve:** it still speaks only of these 29 assets, chosen by the owner, and of the days in which it was used.

### E-6. When the method is considered checked

**The true figure is the estimand `T`:** the expected value of the estimate of the rule, with its merged bands and its weights. It is not the same as the effect `d` that high volume adds at equal original band:

`T = d + C`, and `C = 100 x sum over merged bands g of w_g x sum over original bands b in g of (a_gb - o_gb) x q_b`

`w_g`: part of the high-volume cases that is in `g`. `a_gb`, `o_gb`: parts of the high and of the ordinary cases of `g` that come from `b`. `q_b`: expected share of hits of ordinary volume in `b`.

- `C` is 0 when no band is merged, as on 4h of development. With the invented shares it is -0.530118 and -0.304008 on 1D, and -0.137392 and -0.240385 on 4h of 2026: ChatGPT's figures, by the formula.
- **Two questions, two answers.** Whether the interval works: it is measured against `T`. How far `T` is from the effect of volume: it is `C`, written apart, and more cases do not reduce it.

Five things are measured, all with invented outcomes on the real structure of cases: **10,000 histories for each cell, seed 20270202**, with the shares and the three degrees of linked luck of [V2_4_METHOD.md](V2_4_METHOD.md). Each cell fixes `T`, and the effect given is `d = T - C`.

| What | Definition | Accepted if |
| --- | --- | --- |
| Correct implementation | Same estimate, bands, weights, interval and verdict as `compare()` of the reference | Equal in all, to 1e-9 |
| Correct reference | `T` calculated by the formula and as the expected value case by case | Equal to 1e-9; and the four values of `C` above, to six decimals |
| Coverage | How often the interval contains `T`, at 0, 5, 10, 15, 20 and 30 points | At least 97.5% in every cell: an error of no more than twice the declared 1.25% |
| False verdicts | "Favorable" with `T` = 0. "Unfavorable" with `T` of 10 or more | At most 1.25% each: twice the 0.625% of one tail |
| Power | "Favorable" with `T` of 15 and of 30 | 4h: at least 80% with 15. **1D: no minimum;** it is reported, because there are few cases |

- **If the implementation or the reference differ:** rejected, and corrected before going on.
- **If they are equal and one rate is out of its limit:** the rule is not touched. That comparison is published with the words "its interval fails more than declared" and its verdict is not used for any conclusion. The owner is told before step 4.
- **Not tested:** an effect that changes between years, assets or bands. `T` would exist, as an average, and `d` would not be one figure.
- **Said openly:** these limits were set after seeing a simulation with invented data. Repeated against `T`, coverage was between 97.7% and 99.1%, and the false verdicts up to 0.9%. The limits have not been changed since. No real outcome took part. The test uses another seed and the code of the product.

### E-7. One more check, for distance

**Approved:** a fourth sensitivity check, fixed now: the four comparisons with only the cases of less than 1.50 ATR. There the distances of both volumes are alike, 0.07 ATR apart at most in the far band, against 0.75 now.

- It gives estimate and interval, no verdict, and replaces nothing. If it says something else than the result, the report says so in the first page.
- On 4h it keeps 191 / 775 bullish and 176 / 726 bearish cases. On 1D, 39 / 206 and 26 / 145: it will say little.
- It does not touch rule 1.0. The other way would be a rule 1.1 with more bands, before any outcome is seen. It is not proposed: it would delay the block, and leave fewer cases in each band.

## What to expect, said before looking

| `T`, the true figure of E-6 | "Favorable" on 4h | "Favorable" on 1D |
| --- | --- | --- |
| 0 points | Fewer than 1 in 100 times | Fewer than 1 in 100 |
| 10 points | Almost half of the times | 7 to 10 in 100 |
| 15 points | 87 to 91 in 100 | 16 to 25 in 100 |
| 30 points | Always | 72 to 85 in 100 |

**1D will most likely be inconclusive.** It would be a lack of evidence, and not evidence against it.

## The limits of the reserve

- The code refuses to measure a window that ends after 2026-01-01 until the opening is written and committed. The web hides the signals of 2026 ([scope](V2_7_WEB.md)).
- **No lock stops whoever has the prices.** The owner has the database and any public chart, and Claude and ChatGPT have the files. The register proves which runs were recorded, not that nobody looked.
- **It is not intact:** the owner follows these assets every day, and he was shown conditions, zones, counts and charts with recent candles of 2026. No hit or miss has been calculated in this project.

## Method

| Step | How |
| --- | --- |
| Verdicts | Four, with the primary group. No other table uses the words favorable or unfavorable |
| Descriptions | Share of hits, misses and unresolved, with the interval of E-4, for each group, year and band |
| Second calculation | The four comparisons are repeated with `compare()` of the frozen reference |
| Sensitivity, only these three and that of E-7 | Without BTC and ETH. Leaving out one asset of the primary group at a time. Only one case for each candle and side among all assets, the one with the most volume in the seven days of E-1. They give estimate and interval, no verdict, and never replace the result |

## Implementation sequence

| Step | Result | Gate before the next one |
| --- | --- | --- |
| 1. Examples. **Written on 2026-12-29:** [V2_4_EXAMPLES.md](V2_4_EXAMPLES.md) | Cases worked by hand: hit, miss, exact on each level, unresolved, last candle, missing candle, between periods | Written before the code |
| 2. Code, blind | `outcomes.py` and `evaluation.py`, tested **only with invented prices**. The lock of 2026 and the register of runs. The test of E-6 | All the tests, and the limits of E-6 |
| 3. Registration | A copy of the snapshot, and the fingerprints of code, candles and cases. ChatGPT audits it and Oscar commits | **No real outcome before that commit** |
| 4. Development | One run on 2017 to 2025 | ChatGPT's audit |
| 5. Opening of 2026 | The five steps of E-2 | ChatGPT's audit |
| 6. Database | Results for the web, and the follow-up of E-5 as a last, isolated step of the daily job | 48 hours without affecting the collection |
| 7. Report and acceptance | One page for a person without statistics, and the technical one behind it | The owner |

## Gates

Dated entries only. `By` names who gave the gate, not who typed it.

| Gate | Date | By | Statement |
| --- | --- | --- | --- |
| Scoped | 2026-12-29 | Claude (Build) | Drafted at the owner's request. Corrected the same day after round 12; reviewed in rounds 12 to 14 |
| Authorized | 2026-12-29 | Owner | "Authorize Block 4 blind implementation in an isolated workspace while the existing operational validations continue in parallel." Steps 1 to 3. Real outcomes need another authorization, after the audit of the registration. Given on 2026-12-30 for 2017 to 2025, once, and its reproduction: `V2_4_AUTHORIZATIONS.json` |
| Delivered | — | — | Not given |
| Accepted | — | — | Not given |

## Acceptance criteria

`Delivery` is Open or Done; Done needs a link to an existing evidence file. `Audit` is Pending, Verified
or Rejected and must match the audit record. All are mandatory. How each one is judged is in the next section.

| # | Criterion | Evidence | Delivery | Audit |
| --- | --- | --- | --- | --- |
| 1 | The cases are those of the frozen reference and of the registered snapshot | [registration](V2_4_REGISTRATION_EVIDENCE.md), [made again](V2_4_REPLAY.md) | Done | Verified |
| 2 | Each case has the outcome that section 3 of the rule gives | [evidence](V2_4_RESULT_EVIDENCE.md), [examples](V2_4_EXAMPLES.md), [tests](V2_4_TEST_RUN.txt) | Done | Verified |
| 3 | Only complete cases are counted, each in one state, and nothing outside the window is read | [registration](V2_4_REGISTRATION_EVIDENCE.md), [tests](V2_4_TEST_RUN.txt) | Done | Verified |
| 4 | The group of each case uses only what was known at its moment | [registration](V2_4_REGISTRATION_EVIDENCE.md), [tests](V2_4_TEST_RUN.txt) | Done | Verified |
| 5 | The four comparisons are calculated as the frozen reference does | [evidence](V2_4_RESULT_EVIDENCE.md), [simulation](V2_4_SIMULATION.md), [report](V2_4_REPORT.md) | Done | Verified |
| 6 | Implementation, reference, coverage, false verdicts and power are measured apart, against `T`, within the limits of E-6 | [simulation](V2_4_SIMULATION.md), [made again](V2_4_REPLAY.md), [tests](V2_4_TEST_RUN.txt) | Done | Verified |
| 7 | Everything was registered, audited and committed before the first real outcome | [evidence](V2_4_RESULT_EVIDENCE.md), [audit](V2_4_REGISTRATION_AUDIT.json), [runs](V2_4_RUNS.csv) | Done | Verified |
| 8 | 2026 stays closed until its opening, which happens once and is recorded | — | Open | Pending |
| 9 | Four verdicts and no more, read as E-3 says | — | Open | Pending |
| 10 | The sensitivity checks fixed here, all published | [evidence](V2_4_RESULT_EVIDENCE.md), [first page](V2_4_FIRST_PAGE.md), [report](V2_4_REPORT.md) | Done | Verified |
| 11 | The report says next to each result what limits it | — | Open | Pending |
| 12 | What is said of similar signals follows E-4 | [evidence](V2_4_RESULT_EVIDENCE.md), [report](V2_4_REPORT.md), [tests](V2_4_TEST_RUN.txt) | Done | Verified |
| 13 | New signals are followed as E-5 says | — | Open | Pending |
| 14 | It can be repeated, and changes nothing of what exists | — | Open | Pending |

## How each criterion is judged

"Not verified" is for missing evidence: it is neither a pass nor a rejection, and the block cannot be accepted with one.

| # | Expected result | How it is verified | Evidence | Rejected if; otherwise |
| --- | --- | --- | --- | --- |
| 1 | Same asset, candle, side, volume, band, period, state and group in the 8,434 cases; same counts and fingerprints | Case by case against the registered list, from the 58 series | Comparison with number of cases and differences | One difference. Not verified if a fingerprint of the candles does not match |
| 2 | The outcome written by hand in each example, on both sides and timeframes. A second calculation, written apart, equal on all the complete cases | Tests; comparison of both calculations | Examples dated before the code; differences by case | One difference without a proved cause |
| 3 | The states of this document, which add up to the total. The outcome does not change if everything after the window is altered | Tests with a missing candle, an open window and both ends of 2026; altering later candles | Table of states; tests | A case in two states or none, or an outcome that changes |
| 4 | The same group if every candle from the day of the case on is altered. 50,000,000 enters and 49,999,999.99 does not; the exact 12 months enter; six days are "unverified"; XMR always apart | Tests at each limit, and with altered later data | Tests | A group that uses later data, or a limit on the wrong side |
| 5 | The estimate, bands, weights, interval and verdict of `compare()`, to 1e-9. The example of the rule gives 11.5 points | On 1,000 invented histories and on the four real comparisons | Both results, side by side | One difference |
| 6 | The limits of E-6, with `T` as the reference and `C` written apart | The simulation fixed there, with the code of the product. `T` calculated in two ways | Rates of each cell with their simulation error; `T`, `d` and `C` of each comparison | The implementation differs, a rate is measured against `d`, or one is hidden. **A rate out of its limit does not reject it:** it applies the label of E-6 |
| 7 | The commit with code, fingerprints and E-1 to E-7 is earlier than the first line of the register of runs, and the code of that run is the committed one | Git history against the register | Commit, dates, fingerprints | A run before the commit or with other code. Not verified if a date cannot be proved: a date of Git can be altered, so ChatGPT's audit of that commit is the second proof |
| 8 | Without the opening, every function refuses a window that ends after 2026-01-01, also by a direct call. With an opening whose fingerprints do not match, too. The register has one development run, one opening, and reproductions with the same bytes | Tests of each entry point; reading of the register | Tests; `V2_4_OPENING.md`; `V2_4_RUNS.csv` | An outcome of 2026 before the opening, or a run without its line. It cannot prove that nobody looked by other means, and says so |
| 9 | Four verdicts of development, a reading of 2026, and the words of E-3 | A test of each row of the table of E-3 with invented results; reading of the report | Tests; report | A fifth verdict, "confirmed", or a text that recommends an asset, a side or a parameter |
| 10 | Those fixed in Method, whole, whatever they say | Recalculation from the list of cases | Table with number of cases, estimate and interval | One is missing, or there is one that was not fixed |
| 11 | Beside each result: cases, interval, what is left of distance (`C`, and the mean distances of each band), chosen universe, USDT as a dollar, what was seen of 2026 and "it is not profitability" | Reading against this list | Report | One is missing. "Inconclusive" is a valid result and not a defect |
| 12 | Group, denominator, interval, minimum and words of E-4 | Recalculation of every cell; tests with 29 and 30 signals, and with 11 and 12 months | Table of cells; tests | A share below the minimum, a widened group, or words that turn it into a probability of that signal |
| 13 | Each class and event of E-5 gives its treatment. **P and the window are the same in every version of a signal.** Each issued signal is open, excluded or complete, the four sums of E-5 close at any moment, and nothing recorded can be edited. A failure of this step does not touch candles nor signals | The five examples of E-5, each event, and I one second before, at and after D and the 30 minutes. The state one second before, at and after the end of the window; a target reached with the window open; a candle without its second read and one that does not exist. **Regression test asked for in round 14: both in the same window. It is open while the second read is missing, and excluded afterwards; never both.** On a disposable database; 48 hours on the owner's Mac | Tests; record of the runs | A window counted from the issuance, a signal in two states or classes, or in none, a sum that does not close, an open signal inside a share, or an event treated otherwise. Not verified for the situations that have not happened with real data, and it is said which |
| 14 | One command gives the same bytes twice, and on another computer with the same files and versions. Rule, signals, V1 and governance flags unchanged | Two runs compared; `git diff` of those files | Fingerprints; versions of Python, NumPy and pandas | A different byte, or a change outside the block |

## Audit of the scope

| Round | Date | Commit | Result |
| --- | --- | --- | --- |
| 12 | 2026-12-29 | `910f3d6` | ChatGPT reproduced the development counts and the four detectable differences. Corrections asked for in the snapshot, E-1 to E-5 and the criteria, number 6 above all. All answered here; the matrix is in [V2_CHATGPT_AUDIT.md](V2_CHATGPT_AUDIT.md) |
| 13 | 2026-12-29 | Files not committed yet, over `910f3d6` | ChatGPT reproduced the 8,434 cases, the 58 fingerprints of both parts, the hashes and the primary counts. Two findings here: the reference of the simulation in E-6, and publication against issuance in E-5. Both corrected; Claude added what is left of distance (E-3, E-7) |
| 14 | 2026-12-29 | Not told to Claude; the last commit is `910f3d6` | One minor adjustment here: signals with their window still open, in E-5 and criterion 13. Done, and its design verified in the follow-up of the same day. No other round is needed for the scope. What was verified by whom is in [V2_CHATGPT_AUDIT.md](V2_CHATGPT_AUDIT.md) |

## Audit record

One row per verdict. `Criteria` is a number, a list (1, 3) or All. `Verdict` is Verified or Rejected. The
latest row for a criterion applies.

| Date | Auditor | Criteria | Verdict | Notes |
| --- | --- | --- | --- | --- |
| 2026-12-29 | ChatGPT | 4 | Verified | Codex, gpt-6.2-sol, in the place of ChatGPT. Round 17, on the files not committed yet. The group of the 9,577 rows calculated apart, all equal |
| 2026-12-29 | ChatGPT | 3, 6 | Rejected | Codex, gpt-6.2-sol, in the place of ChatGPT. Round 17, on the files not committed yet. 3: a window that had not ended could be taken for one with a missing candle, and every close was read. 6: two of the four values of C were not checked in the product, nor its error given |
| 2026-12-29 | ChatGPT | 3 | Verified | Codex, gpt-6.2-sol, in the place of ChatGPT. Round 18, on the files not committed yet. Criteria 1 and 6, Not verified: it could not make the cases nor the simulation again in its environment |
| 2026-12-29 | ChatGPT | 6 | Verified | Codex, gpt-6.2-sol, in the place of ChatGPT. Round 20. It made the 72 cells, the 1,599 comparisons and the 100 of the lost draws again by itself: all the same |
| 2026-12-30 | ChatGPT | 1 | Verified | ChatGPT itself, on the local files. H1: independent blind replay on the owner's Mac, 8,434 cases of 58 series, zero differences, `RESULT: OK`. Fingerprints: 10 of 10 registered files, 58 of 58 of the snapshot. Relayed by the owner |
| 2026-12-30 | ChatGPT | 2, 5, 7, 10, 12 | Verified | ChatGPT itself, session 04, D-1 and D-2, one verdict for each. 23 of 23 integrity checks reproduced, 25 of 25 fingerprints of the test evidence, 10 of 10 registered files unchanged. The 150 tests: record reviewed, not run again. The first page of E-7, accepted. Relayed by the owner. [session 04, audit](2026-12-30_BLOCK_04_SESSION_04_AUDIT.md) |

Not in the table, because it has only two verdicts: criterion 1, round 17, Not verified. It compared the 8,434 cases and the 58 fingerprints, all equal, and did not have the candles.

Round 19, Codex, gpt-6.2-sol: criteria 1 and 6, Not verified again. It matched every delivered figure, and its Python did not start, so it could not make them again. Round 20: criterion 1, Not verified: it matched every case and every fingerprint that was delivered, and did not see them made from the candles.

**2026-12-30, ChatGPT, final focused review: the registration is approved.** P5, P9, P10 and H1 Verified, commit `8215973`, registration `f6d8e59199935144`. It changes no criterion of the table by itself; P7 stays pending. [Record](V2_4_REGISTRATION_AUDIT.json).

## Owner acceptance

Not given.
