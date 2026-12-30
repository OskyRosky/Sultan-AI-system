# V2.3 — Bullish and bearish signals

- Chat: Build
- Type: Implementation
- Status: 13 of 15 criteria delivered and ten Verified. Of the other three delivered, 6, 7 and 15 wait for a correction of the engine that is [proposed](V2_3_PROPOSAL_S7/README.md) and that the owner has to authorize; 9 and 10 wait for a window of
  48 hours, judged with the evaluator for the owner's hours once it is audited. Windows 1 and 2 failed for the run of 7:10; window 3 runs from 10:10 of 2026-12-30. The evaluator and the change S7 are approved by ChatGPT, and S7 needs 48 hours of its own, shared with Block 4: [audit of session 01](2026-12-30_BLOCK_03_SESSION_01_AUDIT.md)
- Phase: see `MASTER_STATUS.md` §9 (the only place where the phase is recorded)
- Rule: [rule 1.0](V2_D2_RULE_1_0.md), frozen: section 1, the "Screen" row of section 2 and the labels of section 7

## Purpose

Turn the reactions of V2.2 into signals: issue them at the close of the candle, explain them, keep them for ever, and
say "no confirmed signal" when there is none. For the owner's 29 assets, on 4-hour and daily candles.

**A signal is information.** It opens no position, places no order and promises no probability.

**Out of scope:** what price did after a signal, hits, misses, returns and the comparison of volumes (V2.4); the web
(V2.7); orders, sizes and capital (V3); any new threshold; messages to a phone or by mail.

## What it receives

| Input | Source |
| --- | --- |
| Condition, zones, reactions, volume ratio, distance | `market.structure_final` **only**: definitive candles (F-07). The table underneath is never read |
| Close, volume and time of the candle; labels of little volume | `market.candles` and `market.reading` |
| The owner's list | `market.assets` |

## Method

| Step | Rule |
| --- | --- |
| Confirmed signal | A reaction with high volume. Support gives bullish, resistance bearish |
| No confirmed signal | Everything else, ordinary volume included, with its reason |
| Two conditions | Defined below. The signal uses the one that judges its candle; the screen and the daily context use the one after the close |
| Silence | An issued signal silences the same asset, timeframe and side for 120 hours by the clock. At exactly 120 hours the next one is issued. Ordinary volume silences nothing. A silenced one is stored, naming the signal that silenced it, and does not restart the count |
| Levels | Invalidation: far edge of the zone. Target: the same distance on the other side of the close. They are levels of the rule, not a forecast |
| Daily context of a 4h signal | A label, defined below. It never creates, delays or blocks a signal |
| Times | `published_at` is the close of the candle, as the rule says. `issued_at` is when the system wrote it. The difference is shown |
| Origin | `live` if the candle closed after the activation of this block; `historical` if before. Never mixed in a count |
| Correction by Binance | Defined below. Nothing is edited or deleted |
| Explanation | Text built from the stored fields: condition, zone and touches, volume against its mean, levels, daily context, warnings. In English |
| Probability | Always "not yet estimated" until V2.4 |

Warnings on the signal: little volume, volume unverified, perpetual contract (Monero), issued late, both sides, issued
after a correction.

### The two conditions of a candle `t`

| | The one that judges it | The one after its close |
| --- | --- | --- |
| Pivots | Confirmed before `t` opens | Also the pivot that `t` confirms |
| ATR, for "ranging" | The 14 candles before `t` | The 14 candles that end with `t` |
| Closes, for a broken trend | Up to `t` | Up to `t` |
| Used for | Reactions and signals of `t` | "How the market is now", and the daily context |
| Where | Column `condition`, verified in V2.2, unchanged | New column. Calculation ready and tested: `market/condition_after.py` |

The second is what candle `t + 1` finds when it opens, so it equals the last state that the frozen reference gives when `t` is the
last candle it knows. Leaving `t` out of the ATR is wrong: it changes 568 of 114,207 candles (finding F-12).

### Daily context of a 4h signal

It is decided for the moment of publication, not of issue, in this order. The first line that applies ends the search.

| Order | Situation of the daily candle that closed last, at or before the publication | Label |
| --- | --- | --- |
| 1 | It is missing, not definitive, or has fewer than 150 earlier ones | Daily context unavailable, with the reason |
| 2 | It issued signals on both sides | No daily direction (S-1) |
| 3 | It issued one signal | Agree or disagree with that side |
| 4 | Condition after its close is rising or falling | Rising counts as bullish and falling as bearish: agree or disagree |
| 5 | Condition after its close is ranging or indeterminate | No daily direction |

- **Which candle:** by the clock, never "the newest there is". A 4h signal published at 00:00 UTC uses the day that closes at that
  same moment. An older candle never takes the place of a missing one.
- **Issued** means issued: a daily signal that is silenced or withdrawn does not count, and the search goes on to line 4.
- **Order of the work:** in each run the daily series are treated before the 4h ones, so that line 3 has what it needs.
- **Unavailable is a state of the data, not a fourth label of the rule.** The 4h signal is issued at once. When the daily candle becomes
  definitive, an event adds the label with its own time; the first one stays in the record.
- The reference gives a daily condition also before 150 candles, and with two daily signals takes the first of the two. Lines 1 and 2
  are different on purpose, and only the label changes. Every such case is counted in the report.

### Missing and corrected candles

| Case | What happens |
| --- | --- |
| A candle that Binance does not have | Not filled. Lengths count the candles there are; the 120 hours go by the clock |
| A candle not confirmed | Its series gives no new signal from there on, and its state is "no definitive reading". What was issued stays |
| A candle corrected after signals were issued | When the correction is confirmed, the whole series is calculated again from its first candle, because a break is remembered. The signals of the calculation are compared with the record, and each difference is **added** as an event |

| Difference found | Event | Effect |
| --- | --- | --- |
| The signal no longer exists, or is now silenced | Withdrawn, with date and reason | It silences nothing from then on |
| A signal that was not in the record, or was silenced | Issued, with its real `issued_at` and the warning "issued after a correction" | It silences for 120 hours from its publication |
| Same signal, other values, levels or daily label | Revised, with the new values | The first values stay |
| A withdrawn signal exists again | Reinstated | It silences again |

**The silence always follows the corrected data**, by publication time. Example, bullish on 4h: A on Monday 00:00 is issued; B on Wednesday
12:00, 60 hours later, is silenced by A; C on Saturday 04:00, 124 hours after A, is issued. A correction removes A. Then A is
withdrawn, B is issued, and C, 64 hours after B, is withdrawn as silenced by B. Six rows tell the story: three first decisions
and three events.

### Recorded, verified and in doubt

Added after round 6. Three things that must not be confused:

| | Where | What it says |
| --- | --- | --- |
| Recorded | `market.signals_recorded(moment)`, and the columns `recorded_*` | The decision and its events. It never changes and never says whether it can still be verified |
| Shown now | `market.signals_today`, `market.signals_now`. **The source for the web and for V2.4** | A signal is valid only with `state = 'issued'`. What cannot be verified at this moment says so |
| Shown then | `market.signals_at(moment)` | The same, as it was known at that moment |

A candle puts in doubt what was calculated with it when it has no second read, or when that read is later than the calculation. It is
looked up in the candles themselves each time, so it does not wait for a run:

- **A candle of the signal's own series, up to it:** the signal reads "not verified now" and the series "no definitive reading".
- **A daily candle up to that of the context:** the 4h signal stays, and its context reads "unavailable".
- **One of the seven days of the volume:** the signal stays, and its volume reads "unverified".

It ends when the candle is final and the signals have been calculated with it. If the result is the same, the recorded label is shown
again; if not, an event is added. `market.signal_validity` keeps when each doubt began and ended.

So two questions have an answer at any time: **what is valid today**, equal to the rule on today's data, which V2.4 will measure;
and **what the owner was shown at a given moment**, read from the events up to it. A signal is identified by asset, market,
timeframe, side, opening of its candle and rule version.

## What the data already says

Counted with the frozen reference on the owner's candles up to 2026-12-27 12:00 UTC. No outcome was computed. The list was
chosen in 2026, so these counts carry survivorship bias and support no claim about the mandate.

| Signals after the silence | 4h bullish | 4h bearish | 1D bullish | 1D bearish |
| --- | --- | --- | --- | --- |
| BTC and ETH before 2026, as approved with rule 1.0 | 111 | 115 | 15 | 11 |
| 29 assets, before 2026 | 1,176 | 1,106 | 195 | 161 |
| 29 assets, all | 1,409 | 1,312 | 229 | 179 |

- Since 1 October 2026: 80 on 4h and 11 on 1D, about one a day among the 29 assets.
- 88 candles, 78 on 4h and 10 on 1D, issue a bullish **and** a bearish signal at once, in ranging markets where the candle
  touches both zones. See decision S-1.

## Decisions of the owner

The four approved on 2026-12-27. None changes rule 1.0.

| ID | Question | Decision | Why |
| --- | --- | --- | --- |
| S-1 | A candle that gives both signals at once | Issue both, as the rule says, with the warning "both sides". If it is the daily candle, the context of a 4h signal reads "no daily direction" | The rule silences only the same side. For the daily label its text does not foresee two; the reference takes the first of the two, by order of the code |
| S-2 | Signals of the night, while the Mac is off | Issue them when it wakes, with the delay and the warning "issued late" if it is more than 30 minutes | Same limit as the seven-day test. Nothing is lost and nobody is misled |
| S-3 | First day of the live record | The first run after the installation. Everything before it is historical | A history calculated today must not look as if it had been issued then |
| S-4 | A correction can withdraw a signal that was already shown live, also only because of the silence (C in the example) | Accept it, always visible with its reason | The record would otherwise follow data known to be wrong, and V2.4 would measure something different from the rule. No correction has been seen yet |

Already decided: assets with little volume may signal, with a visible warning and measured apart (2026-12-27).

## Implementation sequence

| Step | Result | Check before going on |
| --- | --- | --- |
| 1. Examples | Worked by hand from the text of the rule: both sides, 116, 120 and 124 hours, silenced, ordinary, both at once, the five lines of the daily context, and the example A, B, C of the correction | Written before the code |
| 2. Calculation | The condition after the close, from `condition_after.py`, as a new column; no stored value changes. `market/signals.py`: signals, silence, levels, context. No database | Examples, equality with the frozen reference, and `check_structure.py` with no difference |
| 3. Record | Tables `market.signals`, with the first decision, and `market.signal_events`; rows are only added. Views: what is valid now, and `market.signals_now`, one row per asset and timeframe | Tests on a disposable PostgreSQL |
| 4. Daily job | New last step of `update_market.py`, after the data is saved and verified | Installed between two runs. A failure here cannot stop or alter the candles |
| 5. Live | 48 hours of normal runs | Evidence from the owner's database |
| 6. Audit | ChatGPT, then the owner's acceptance | — |

The seven-day test goes on in parallel. It measures when candles become final, which happens before step 4, and its code
is not touched.

## Execution log

Kept by Claude (Build). Facts only; it records no verdict.

| Date | Step | Entry |
| --- | --- | --- |
| 2026-12-27 | 1 | [Examples](V2_3_EXAMPLES.md) worked by hand before the code |
| 2026-12-27 | 2 | `structure.py` version 3 with `condition_after`; `signals.py`. On 524,618 real candles: 3,129 signals issued and 856 silenced, none different from the frozen reference; BTC and ETH before 2026: 111, 115, 15 and 11. [Evidence](V2_3_EVIDENCE.md) |
| 2026-12-27 | 3 and 4 | `signals.sql` and last step of `update_market.py`. Rehearsed on a disposable PostgreSQL from the present state of the owner's database: first run 1 second, second run nothing new. Installed in the working copy at 19:04, between two runs. [Tests](V2_3_TESTS_AND_LIMITS.md) |
| 2026-12-27 | — | Round 6: the six rejected criteria corrected. Views that check the candles at the moment of reading; `signal_validity`; inputs and work of each run; `validation.py` for the 48 hours; breakdown by volume. `signals.py` version 2. The calculation did not change: same signals, same figures. Installed at 20:18, between two runs. The 48 hours count from the first run of version 2; the activation of the signals is not moved. [Tests](V2_3_TESTS_AND_LIMITS.md) |
| 2026-12-27 | 4 and 5 | First run on the owner's Mac, `update_market.py` by hand, reported by Oscar with its output: started at 20:23:23 and ended at 20:24:17 Costa Rica; 29 assets, 524,705 candles, none new; 3,129 historical issued and 856 silenced; `RESULT: OK`. It opens the window of 48 hours. In the database: download 7, 2026-12-28 02:23:22 to 2026-12-28 02:24:10 UTC, and signals 8, tied to it, 2026-12-28 02:24:10 to 2026-12-28 02:24:17 UTC. The record equals a calculation from zero: 3,985 decisions, none different. [Operation](V2_3_OPERATION.md) |
| 2026-12-27 | — | Round 7: `validation.py` now checks the order in time of each download and its signals. The signal engine was not touched, so the window goes on. [Tests](V2_3_TESTS_AND_LIMITS.md) |
| 2026-12-27 | — | Round 8: `validation.py` asks for the 58 series of the first run, and for the candles by the schedule and not by the start of the last download. Only the evaluator, its tests and one label of its report changed; the window goes on. [Tests](V2_3_TESTS_AND_LIMITS.md) |
| 2026-12-27 | — | Round 9: in `validation.py` only what started in the window counts, with the run that opens it. All its conditions and limits of time reviewed, and three more holes closed. Only the evaluator and its tests changed; the window goes on. [Review](V2_3_TESTS_AND_LIMITS.md) |
| 2026-12-27 | — | Round 10: in `validation.py` nothing that has ended is excused for being recent, and the verdict cannot be PASSED while something is unfinished. Only the evaluator and its tests changed; the window goes on. [Tests](V2_3_TESTS_AND_LIMITS.md) |
| 2026-12-29 | 5 | **The first window of 48 hours failed.** It opened on 2026-12-27 at 20:24. The run of 7:10 of the 28th did not take place: the first one of that day started at 09:07:54, when the Mac was on, 88 minutes beyond the limit. Its data was recovered whole, 87 candles, and no error was recorded. The owner approved another window from run 10, 2026-12-28 09:09:49, to 2026-12-30 09:09:49. At 8:20 of the 29th: 5 scheduled runs of 5 good, 203 candles of 203 treated, 3,985 decisions and none different from zero |
| 2026-12-29 | 5 | Two runs took 22 and 33 minutes instead of two: 18:11 of the 28th and 7:19 of the 29th, with pauses in the middle. Probably the Mac went to sleep during them; it was not proved. Nothing was lost |
| 2026-12-29 | 5 | The owner approves an evaluator for his hours, 9:00 to 20:30. Proposed in `_local/archive/sultan-validation`, with 43 tests; it waits for ChatGPT's audit, and Git does not have it. Four runs of the day are asked for, 7:10 is exempt, and the night has to be recovered within 30 minutes of the start. The second window keeps its rule: it will be written as failed on the 30th, for its run of 7:10 |
| 2026-12-29 | — | Consolidated for one audit. The tests of the block repeated, 177 with twelve that are run twice, on a disposable PostgreSQL that `block_tests.py` makes and removes, with their [raw output](V2_3_TEST_RUN.txt): it is the evidence that was missing for 3, 6, 7, 8, 14 and 15. Criteria 6 and 8 delivered, with the owner's database as well. The engine was not touched |

## Gates

Dated entries only. `By` names who gave the gate, not who typed it.

| Gate | Date | By | Statement |
| --- | --- | --- | --- |
| Scoped | 2026-12-27 | Claude (Build) | Scope drafted at the owner's request and refined after ChatGPT's round 4; accepted in round 5 |
| Authorized | 2026-12-27 | Owner | "authorize Block 3 implementation at zero cost", with S-1 to S-4 |
| Delivered | — | — | Not given |
| Accepted | — | — | Not given |

## Acceptance criteria

`Delivery` is Open or Done; Done needs a link to an existing evidence file. `Audit` is Pending, Verified
or Rejected and must match the audit record. All are mandatory.

| # | Criterion | Evidence | Delivery | Audit |
| --- | --- | --- | --- | --- |
| 1 | On the candles of the 29 assets and both timeframes, the issued signals equal those of the frozen reference in candle, side, zone, volume ratio and distance. For BTC and ETH before 2026 they are 111 and 115 on 4h, and 15 and 11 on 1D | [Evidence](V2_3_EVIDENCE.md) | Done | Verified |
| 2 | Silence of 120 hours by asset, timeframe and side, exact at the limit. The opposite side, the other timeframe and ordinary volume silence nothing. Every reaction with high volume is either issued or silenced, and a silenced one names the signal that silenced it | [Evidence](V2_3_EVIDENCE.md), [tests](V2_3_TESTS_AND_LIMITS.md) | Done | Verified |
| 3 | Every signal carries side, asset, market, timeframe, publication and issue times, condition, zone, volume and its reference, invalidation, target, rule version and explanation. An independent calculation from the candle and the zone gives the same levels, and the text says nothing that the fields do not | [Evidence](V2_3_EVIDENCE.md), [tests](V2_3_TESTS_AND_LIMITS.md), [raw output on a disposable PostgreSQL](V2_3_TEST_RUN.txt), [owner's database](V2_3_OPERATION.md), [each decision, one by one](V2_3_RECONCILIATION.md) | Done | Verified |
| 4 | No later candle is used. Recomputed at dates fixed in advance without the later candles, the signals up to each date are identical, daily context included; the test catches deliberate leaks, among them a daily candle still open when the 4h signal is published | [Evidence](V2_3_EVIDENCE.md) | Done | Verified |
| 5 | Only definitive candles give signals. With a candle not confirmed, its own or an earlier one, nothing is issued until it is. The code reads no structure except `market.structure_final`, and a test fails if that changes | [Tests](V2_3_TESTS_AND_LIMITS.md) | Done | Verified |
| 6 | The record only grows: editing or deleting a row is refused by the database. Running twice, or two at once, duplicates nothing. Live and historical are never mixed | [raw output on a disposable PostgreSQL](V2_3_TEST_RUN.txt), [owner's database](V2_3_OPERATION.md) | Done | Rejected |
| 7 | Warnings and states are right in every example: both sides at once, little volume, volume unverified, perpetual contract, issued late and issued after a correction | [Tests](V2_3_TESTS_AND_LIMITS.md), [raw output on a disposable PostgreSQL](V2_3_TEST_RUN.txt), [owner's database](V2_3_OPERATION.md) | Done | Rejected |
| 8 | Each of the 58 series always shows one state: bullish, bearish, both, or no confirmed signal with its reason, among them silenced, ordinary volume, condition that does not allow it, no reaction, not enough history and no definitive candle | [raw output on a disposable PostgreSQL](V2_3_TEST_RUN.txt), [owner's database](V2_3_OPERATION.md) | Done | Verified |
| 9 | Live for at least 48 hours, with proof and not only with time passed: every scheduled run took place and ended well, each run of signals is tied to its download and read the 58 series, every candle that closed is final and was treated by the run tied to the download that confirmed it, no run failed and nothing is out of date. No activity fails. If no signal appears, that is said, and the complete path is shown on a disposable database | 48 hours of operation | Open | Rejected |
| 10 | The collection is not affected: 29 assets up to date in every run, and a deliberate failure of the new step leaves candles, confirmations and structure as they were and is noticed | Tests ready; waits for the 48 hours | Open | Pending |
| 11 | One report with the counts per asset, timeframe, side and year: issued, silenced and withdrawn; with and without little volume; Monero apart; and the notice of survivorship bias, without any claim about the mandate | [Evidence](V2_3_EVIDENCE.md) | Done | Verified |
| 12 | No hit, miss, target reached, return or probability is computed, 2026 included. No order, no spending. Rule 1.0, V1 and the governance flags unchanged | [Limits](V2_3_TESTS_AND_LIMITS.md) | Done | Verified |
| 13 | The condition after the close, with the ATR that includes the candle, equals the frozen reference: on 250 consecutive candles of each of the 58 series and on every candle where the older ATR gives another result. A test fails with the older ATR. The values verified in V2.2 do not change | [Evidence](V2_3_EVIDENCE.md) | Done | Verified |
| 14 | Daily context: each of the five lines has a test, and also a publication at 00:00 UTC, a daily signal silenced and one withdrawn, a missing day with an older one available, and a day confirmed after the 4h signal. Where lines 1 and 2 do not apply, the label equals `daily_context` and `agreement` of the frozen reference on every 4h signal of the 29 assets | [Evidence](V2_3_EVIDENCE.md), [tests](V2_3_TESTS_AND_LIMITS.md), [raw output on a disposable PostgreSQL](V2_3_TEST_RUN.txt) | Done | Verified |
| 15 | Corrections, on a disposable database: the example A, B, C gives exactly its three decisions and three events; a changed value gives a revision; a signal withdrawn and back gives a reinstatement; a correction in the past that changes a trend reaches the later signals; a daily correction revises the label of its 4h signals; while the correction is not confirmed nothing is issued; repeating the run adds nothing. After each case, what is valid equals a calculation from zero, and what was shown before the correction can still be read | [Tests](V2_3_TESTS_AND_LIMITS.md), [raw output on a disposable PostgreSQL](V2_3_TEST_RUN.txt) | Done | Rejected |

## Audit record

One row per verdict. `Criteria` is a number, a list (1, 3) or All. `Verdict` is Verified or Rejected. The
latest row for a criterion applies.

| Date | Auditor | Criteria | Verdict | Notes |
| --- | --- | --- | --- | --- |
| 2026-12-27 | ChatGPT | 1, 2, 4, 5, 12, 13 | Verified | Round 6, commit `7b1bc9f`, relayed by Oscar. Reproduced: 524,618 candles, 3,129 issued and 856 silenced, no difference; 561 recomputations; 17,241 conditions after the close; `V2_3_EVIDENCE.md` identical |
| 2026-12-27 | ChatGPT | 7, 8, 9, 11, 14, 15 | Rejected | 7 and 14: a context and a volume that lost their confirmation kept their labels without a warning. 8 and 15: a signal could look valid between a correction and its calculation. 9: the check could pass by time alone. 11: incomplete breakdown by volume |
| 2026-12-27 | ChatGPT | 11 | Verified | Round 7, commit `3caaecd`, relayed by Oscar. The 845 lines of the CSV reproduced, all identical |
| 2026-12-27 | ChatGPT | 9 | Rejected | Round 7. `validation.py` passed with signals 22 hours after the window, without a time of ending, or before their download |
| 2026-12-27 | ChatGPT | 9 | Rejected | Round 8, commit `4c230ff`, relayed by Oscar. The three cases of round 7 are corrected and he ran the 17 tests. Two more passed: a first run without proof of its series, and 348 of 406 candles |
| 2026-12-27 | ChatGPT | 9 | Rejected | Round 9, commit `1ea4695`, relayed by Oscar. The two cases of round 8 are corrected; he ran the 22 tests, and none of the 1,044 cases of missing evidence passes. One more passed: candles brought by a download that started after the 48 hours |
| 2026-12-27 | ChatGPT | 9 | Rejected | Round 10, commit `1c5c6af`, relayed by Oscar. Late downloads, grace of 30 minutes, overlaps and schedule are right; he ran the 28 tests. A run that ended well at the very end, without proof of its series, passed for three minutes for being recent |
| 2026-12-29 | ChatGPT | 8 | Verified | Codex, gpt-6.2-sol, in the place of ChatGPT. Round 17, on the files not committed yet |
| 2026-12-29 | ChatGPT | 6, 7, 14, 15 | Rejected | Codex, gpt-6.2-sol, in the place of ChatGPT. Round 17, on the files not committed yet. 6: the report put live and historical decisions together. 7: a signal that appears after a correction without its second read could lack its warning. 14: no test of a daily reaction really silenced. 15: not every case was compared with a calculation from zero. Criterion 3 Not verified: it asked for the rows, one by one |
| 2026-12-29 | ChatGPT | 3, 14 | Verified | Codex, gpt-6.2-sol, in the place of ChatGPT. Round 18, on the files not committed yet. It also found right the correction proposed for criterion 7, that is not in the engine |
| 2026-12-29 | ChatGPT | 6, 15 | Rejected | Codex, gpt-6.2-sol, in the place of ChatGPT. Round 18. 6: later events and verification still added both origins. 15: corrections not compared in every field, and what was shown between two corrections in a row cannot be read afterwards |
| 2026-12-29 | ChatGPT | 6 | Rejected | Codex, gpt-6.2-sol, in the place of ChatGPT. Round 19. The comparison from zero, the doubts and the screen of the report still added both origins. On the correction proposed for 7 and 15, that is not in the engine: it was not there before the first load, and a failure of it lost what was shown |
| 2026-12-29 | ChatGPT | 6 | Rejected | Codex, gpt-6.2-sol, in the place of ChatGPT. Round 20. The proposed report is right; the one in use, and a column of `signals_now`, still add both origins. They change when the evaluator and the correction of the engine are put in |

**2026-12-30, ChatGPT itself, [session 01](2026-12-30_BLOCK_03_SESSION_01_AUDIT.md):** D-1, the evaluator, Verified for window 3; D-2, S7, approved to be put in when Oscar authorizes it; D-3 rejected, 48 hours are asked for after S7. No criterion changes its verdict.

Not in the table, because it has only two verdicts. Round 6: criteria 3, 6 and 10 Not verified. **Round 7: criteria 3, 6, 7, 8, 10, 14 and 15
Not verified**, until there is evidence from PostgreSQL and from the operation. The corrections of 7, 8, 14 and 15 are recognized as made; the board
has no "Not verified", so those four go on showing the rejection of round 6. Round 8: the engine has no change since it was audited, and the evidence of the
first run is consistent; the 48 hours and criterion 15 Not verified, the second until its tests are run on a disposable PostgreSQL. Rounds 9 and 10: the same. **Round 11, commit `0c0e99d`:** the 31 tests
pass, with 6,384 combined evaluations, and no further correction was identified. Oscar relayed that conclusion and not a table of verdicts; criterion 9
is closed with the evidence of the operation.

## Owner acceptance

Not given.
