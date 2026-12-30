# V2 — Audit instructions for ChatGPT, round 16: three audits that do not wait for the calendar

- Kept by Claude (Build). This is the only file you need to open first.
- Three packages, each with its own instructions. They are in `_local/`, which Git ignores:

| Package | Begin with | What your verdict opens |
| --- | --- | --- |
| Evaluator of the 48 hours for the owner's hours | `_local/archive/sultan-validation/AUDIT_HANDOFF.md` | The third window of V2.3 |
| V2.4, version 2, with the answers to your findings | `_local/archive/sultan-evaluation-v2/workspace/V2/99 History/V2_4_REGISTRATION_HANDOFF.md` | The registration. The run of 2017 to 2025 needs also the owner's commit and authorization |
| Orchestrator | `tools/orchestrator/docs/SECURITY_AUDIT.md` (in Git) | Nothing by itself: the pilot is the owner's |

- Part 3, the final audit of V2.3, waits for a window that passes. The second one ends on 2026-12-30 and will fail for its run of 7:10.
- You are the independent auditor. Oscar is the owner: he alone accepts, authorizes, commits and pushes.

## Rules for you

1. Audit only. Do not edit files, commit or push. Never open a `.env` file nor ask for a key.
2. Run only the commands below and those of the three packages. Never point a test at `sultan_ai`. Do not run `signals.py`, `signals_evidence.py` or `update_market.py`.
3. **Do not look at what price did after a real signal**, in any period. Not even V2.4 has calculated it: its run is not authorized.
4. If you cannot check something, answer "Not verified" and say what is missing.
5. `git diff 910f3d6 -- "V2/02 Data Platform" "V2/99 History/V2_D2_RULE_1_0.md" "V2/99 History/diagnostic_d2_signal_rules.py"` gives nothing: engine, rule and reference are the same.

## 1. Round 14

### The two adjustments

| Finding | Correction | Evidence | Result | Remaining limitation |
| --- | --- | --- | --- | --- |
| R14-01. E-5: signals whose window is still open were in no category, so the parts did not add up to the total | Three states, open, excluded and complete; the three classes only for the complete ones; four sums that must close. [V2_4_EVALUATION.md](V2_4_EVALUATION.md), E-5 and criterion 13 | A definition, with an invented example | Issued = open + excluded + complete | To be tested when the block is built |
| R14-02. W-1: the permissions did not cover sequences | `SELECT`, `USAGE` and `UPDATE` on every sequence, and `nextval` and `setval` tried. V1 as before. The exceptions of `PUBLIC` written. [V2_7_WEB.md](V2_7_WEB.md), Access to the data and criterion 9 | [diagnostic_v2_7_permissions.py](diagnostic_v2_7_permissions.py), run by Claude | 45 checks, RESULT: OK | An invented database, not the owner's |

### Who verified what

Verdicts of the follow-up audit of round 14, passed on by the owner on 2026-12-29, together with those of rounds 12 and 13.

| Evidence | Verdict of ChatGPT | Source |
| --- | --- | --- |
| Classification of E-5, as a design | **Verified** | Follow-up |
| Permissions on sequences of W-1, design and code of the diagnostic | **Verified** | Follow-up |
| The 45 checks on PostgreSQL | **Not verified. Reported by Claude only:** its environment restricts the shared memory that PostgreSQL needs | Follow-up |
| The estimand `T` | **Verified apart:** 36 checks of the target, and four sampled comparisons with the reference | Follow-up |
| All the rates of the simulation: coverage, false verdicts and power | **Not verified. Reported by Claude only** | Follow-up |
| Rule 1.0 and signal engine | **Unchanged** | Follow-up |
| Status Board against its documents, and `git diff` | **Verified** | Follow-up |
| The 8,434 cases, the fingerprints of the 58 series in both parts, the hashes and the primary counts | **Verified, by running it** | Round 13 |
| The detectable differences 12.92, 13.38, 28.95 and 33.17 | **Verified apart** | Round 12 |
| `C`: -0.530118, -0.304008, -0.137392 and -0.240385 | **Verified apart** | Round 13 |
| Mean distances in the far band, and the counts of E-7 | No verdict received. Reported by Claude only | — |

"Not verified" is neither a pass nor a rejection. These are verdicts on a design. **No acceptance criterion of V2.4 or V2.7 is Verified:** none is built, and their audit records are empty. The rates and the 45 checks are judged again with the code of the product, in criterion 6 of V2.4 and criterion 9 of V2.7.

**Asked for when V2.4 is built:** a regression test with a missing candle and an unconfirmed one in the same window. It is in criterion 13 of [V2_4_EVALUATION.md](V2_4_EVALUATION.md).

### Assumptions and limits that remain

| | |
| --- | --- |
| Data | The candles are outside Git: whoever repeats the counts needs the owner's files. One USDT is read as one dollar |
| Statistics | The simulation supposes the same improvement in all years and assets, and three invented degrees of linked luck. Reality may be worse |
| Order of things | The limits of E-6 were set after a simulation with invented data. No real outcome took part |
| Distance | Limited by the rule, not removed: between merged bands on 1D, and inside the far band in all four |
| Little data | 1D will most likely be inconclusive. 2026 cannot confirm anything by itself |
| Assets | Chosen in 2026: no result can speak of the past universe |
| Reserve | Technical barriers against accidents, not against somebody with the prices |

### The preparation of V2.4, reviewed at commit `3e73b73`

The owner approved E-1 to E-7, W-1 to W-5, H-1 and the automatic evidence on 2026-12-29, and authorized the preparation of V2.4. Your review, passed on by him the same day:

| What | Your verdict |
| --- | --- |
| The 30 invented examples | **Verified:** reproduced apart, 30 of 30 |
| The weighted estimate of the examples, 13.9058472392 points | **Verified:** reproduced apart |
| Status Board; rule 1.0 and engine unchanged | **Verified** |
| Plan, protection of the results, contract for the web, automation | Correct as a design, with four controls for the implementation. Nothing is built, so no criterion is Verified |

The four controls are written where they will be built, and no other round of documents is needed: C-1 and C-2 in `V2_4_PLAN.md`, part 3; the versions in `V2_4_WEB_CONTRACT.md`, Tables; the job that starts later in `V2_OPERATIONS_PLAN.md`, part 3. **They are audited with the code.**

## 2. If you want to repeat the diagnostics of the scopes

Not needed for part 3.

```
python3 -B "V2/99 History/diagnostic_v2_4_method.py"        one to three minutes; only invented outcomes
SULTAN_TEST_DSN="..." python3 -B "V2/99 History/diagnostic_v2_7_permissions.py"      seconds; a DISPOSABLE server and its superuser
```

**Never point the second at the owner's server:** it creates and drops roles. If your environment has no PostgreSQL, answer "Not verified"; it can be read line by line instead.

## 3. Final audit of V2.3

Do not repeat what is Verified: 1, 2, 4, 5, 11, 12 and 13. Round 11 closed the evaluator of criterion 9, at commit `0c0e99d`.

`V2_3_OPERATION.md`, written by `signals_evidence.py` on the owner's Mac. **If it says NOT COMPLETE, answer Not verified.**

| Criteria | What to look at |
| --- | --- |
| 9 | The window: the first one failed, and the owner approved another from run 10; see the execution log of `V2_3_SIGNALS.md` and the decision log. Verdict, the ten scheduled runs, the first run, and 406 of 406 candles |
| 3, 6 | The record against a calculation from zero, and the protection of its tables |
| 7, 8, 14 | What can be verified now, and the state of the 58 series |
| 10 | Every download ended well with the signals behind it |
| 15 | Only tests: Binance has not corrected any candle yet. They need a disposable PostgreSQL: `SULTAN_TEST_DSN`, with a database whose name contains `test`, and `test_signals.py`, 26 OK. The tests drop its schema `market` |

## Format of your answer

| Point | Verdict | What you checked yourself | Correction needed |
| --- | --- | --- | --- |

Use Verified, Rejected or Not verified. Then new findings, most serious first, with file, section and how to reproduce it. **Please give them all in one round.**

## Decisions of the owner

E-1 to E-7, W-1 to W-5, H-1 and the automatic evidence are approved: `V2_DECISION_LOG.md`, 2026-12-29. The run of 7:10 moves to 9:05 when both tests have ended ([V2_OPERATIONS_PLAN.md](V2_OPERATIONS_PLAN.md), part 2).

## Still open, by who has to act

| What | Who |
| --- | --- |
| The three audits of the beginning | ChatGPT |
| The second window ends on 2026-12-30 at 9:09 Costa Rica. `signals_evidence.py --from 10`, after 9:40 and with the present evaluator, saves its failure | Calendar and Oscar |
| Pilot of the orchestrator, after looking at the extra usage of both accounts | Oscar |
| B6, B7 and the end of B13 | Calendar: 2027-01-03, 18:00 Costa Rica |
| Acceptance of V2.3; commit of the registration of V2.4 and authorization of its run; authorization of V2.7 | Oscar |
| Finding P-02, a repeated identifier | Oscar |

## Matrix of round 13, for the record

What round 14 changed is in part 1. `4` is [V2_4_EVALUATION.md](V2_4_EVALUATION.md) and `7` is [V2_7_WEB.md](V2_7_WEB.md).

| Finding | Correction | Independent evidence | Result | Remaining limitation |
| --- | --- | --- | --- | --- |
| R13-01. E-6: the simulation compared with the effect given to the cases, and not with what the estimate aims at when bands are merged | Estimand `T = d + C`, with its formula. Everything is measured against `T`; `C`, the confounding, apart. All the synthetic results calculated again. 4, E-6, E-3 and criterion 6; [V2_4_METHOD.md](V2_4_METHOD.md) | Your four figures: -0.530118, -0.304008, -0.137392 and -0.240385. The formula gives them, and the expected value case by case agrees | Coverage 97.7% to 99.1%, false favorable up to 0.9%, false unfavorable up to 0.8%. The limits of E-6 have not been changed | With real data `C` is not known before the evaluation. An effect that changes between years or assets is not tested |
| R13-02. E-5: publication and issuance could be mixed, above all after a correction | Four moments, P, I, window and D. P and the window never move. Three classes that exclude each other, five examples, and each event. 4, E-5 and criterion 13 | None yet: it is a definition. The examples can be checked by hand | "Counted from that issuance" no longer exists | Situations that have not happened can only be tested with invented signals |
| R13-03. Web, criterion 9: it asked PostgreSQL to refuse a change of setting that it always allows | Effective privileges, looked up in the catalogue and tried with the setting off. `SECURITY DEFINER`, `PUBLIC`, `search_path`, temporary objects and roles, one by one. V1 keeps its permissions. 7, Access to the data and criterion 9 | [diagnostic_v2_7_permissions.py](diagnostic_v2_7_permissions.py), with two wrong designs on purpose, which it catches | RESULT: OK, on PostgreSQL 16 | Large objects, advisory locks and temporary tables belong to every user of PostgreSQL. The owner's database has not been looked at |
| R13-04. Web: reserved signals could be guessed from counts, dates, old states, last signal, addresses, chart or unknown states | One rule: the answers are the same as if they did not exist. Five questions in order, that hide when in doubt, and each way in. 7, The reserve of 2026 and criterion 8 | None yet: nothing is built. The leaks were looked for in the columns of `signals_now` and `signals_today`, in `signals.sql` | Closed too: the reason "silenced", `signals_in_doubt`, the internal number and the log of the runs | Prices are public, and with them anybody can calculate those signals |

Found by Claude in the same review:

| Finding | Correction | Independent evidence | Result | Remaining limitation |
| --- | --- | --- | --- | --- |
| C13-05. In the far band, high-volume cases are farther than ordinary ones, up to 0.75 ATR more. The rule does not compare them at the same distance | Said in E-3. One more check, fixed now, with the cases below 1.50 ATR: E-7 | [V2_4_METHOD.md](V2_4_METHOD.md) §1, without outcomes | Below 1.50 ATR the difference is 0.07 at most | It is a check and not the verdict. Rule 1.0 stays as it is |
| C13-06. The web would show how the signals of up to 2025 ended before V2.4 is registered | Hidden until that commit. 7, The reserve of 2026 | — | — | The same: prices are public |

## Matrix of round 12, for the record

What round 13 changed is in the matrix above.

Status: **Corrected** is Claude's word and waits for your verdict. "Checked" says what was run; the rest is text of a proposal.

`4` is [V2_4_EVALUATION.md](V2_4_EVALUATION.md) and `7` is [V2_7_WEB.md](V2_7_WEB.md); after it, the section.

| Finding | Original issue | Correction, and why | Evidence path | Acceptance test | Status |
| --- | --- | --- | --- | --- | --- |
| R12-01 | No exact data nor cut, so nobody could repeat the counts | Cut at 2026-12-27 16:00 UTC, with a fingerprint for each of the 58 series, for the list of cases and for the reference | 4, Data, Snapshot; [V2_4_SNAPSHOT.csv](V2_4_SNAPSHOT.csv); [V2_4_COUNTS.md](V2_4_COUNTS.md) | V2.4-1, 14 | Corrected. Checked: program run twice, same bytes |
| R12-02 | 74 against 73 ordinary bullish cases of 4h in 2026 | 73 is right. A case of SOLUSDT with its window open had been counted. The bearish 67 had the same defect: 66 | 4, Data, Which state a case is in | V2.4-3 | Corrected. Checked: both cases identified |
| R12-03 | Complete, incomplete, excluded and eligible were mixed | Five states, each case in one, which add up to 8,434 | 4, the same section; [V2_4_COUNTS.md](V2_4_COUNTS.md) | V2.4-3 | Corrected. Checked: the sum |
| R12-04 | The detectable differences came without formula | Formula, constants and three assumptions. They give your 12.92, 13.38, 28.95 and 33.17 | 4, Data, Where the detectable difference comes from | V2.4-6 | Corrected. Checked: same four figures |
| R12-05 | E-1 without limits, missing volume nor XMR | Order of the conditions and what happens at each limit. What the group does not represent | 4, E-1 | V2.4-4 | Corrected. **Owner decides** |
| R12-06 | E-2 without a procedure, nor a difference between repeating and trying again | Five written steps, a register of runs, and a table of what is allowed after the first run | 4, E-2 | V2.4-7, 8 | Corrected. **Owner decides** |
| R12-07 | "Consistent" could be read as a confirmation; bands and weights of 2026 open | Table of readings. Without any improvement, 2026 passes half of the times. Own bands and weights, both sets published | 4, E-3; [V2_4_METHOD.md](V2_4_METHOD.md) §4 | V2.4-9 | Corrected. Checked with invented data. **Owner decides** |
| R12-08 | "Similar signal" was not defined | Four features and no more, denominator, interval, minimum of 30 in 12 months, never widened | 4, E-4; [V2_4_COUNTS.md](V2_4_COUNTS.md), Signals issued | V2.4-12 | Corrected. Checked: size of each cell. **Owner decides** |
| R12-09, see R13-02 | Delayed, corrected, withdrawn and reinstated signals without treatment. It said "without survivorship bias", which is false | A treatment for each situation. Publication and issuance apart. The limit of the 29 assets | 4, E-5 | V2.4-13 | Corrected. **Owner decides** |
| R12-10, see R13-01 | Criterion 6 took the coverage of the interval for the accuracy of the verdict | Implementation, coverage, false verdicts and power, each with its definition and limit, and what happens if one fails | 4, E-6 and criterion 6; [V2_4_METHOD.md](V2_4_METHOD.md) | V2.4-6 | Corrected. Checked: the limits can be met. **Owner decides** |
| R12-11 | The 14 criteria did not say how they are judged | Expected result, method, evidence and rejection for each one | 4, How each criterion is judged | All | Corrected |
| R12-12, see R13-03 | "A user that can only read those views" | It would not work: PostgreSQL refuses it. Schema `web`, functions with the rights of their owner, nothing of `market`, only the server asks | 7, Access to the data | V2.7-9 | Corrected. Checked in a disposable database. **Owner decides** W-1 |
| R12-13 | "Valid only if issued" hid that it may be verified in part | Two labels, always both. `signals_now` alone is not enough for the Market page | 7, State and verification | V2.7-4 | Corrected. Checked: definition of the view in `signals.sql` |
| R12-14 | Without states for old, missing or not available data | Seven states with their condition and what is shown | 7, Is the data of now? | V2.7-5 | Corrected |
| R12-15 | Which zones a past chart draws was not said | Those of the first issuance; the revised ones beside them; the historical ones labelled | 7, Levels and zones of the past | V2.7-2 | Corrected |
| R12-16, see R13-04 | The reserve of 2026 rested on not marking the chart | Filter in the database, and a rule for each way in | 7, The reserve of 2026 | V2.7-8 | Corrected. **Owner decides** W-5 |
| R12-17 | The limits of that protection were not said | Written in both scopes: it is not secrecy, and the reserve is not intact | 4, The limits of the reserve; 7, The reserve of 2026 | V2.4-8, V2.7-8 | Corrected |
| R12-18 | Local first, and V1 without changes | What is copied and what is not. The `public` folder of the prototype would deliver prices without any filter | 7, What is reused from V1 | V2.7-12 | Corrected |
| R12-19 | The 12 criteria did not say how they are judged | The same four columns | 7, How each criterion is judged | All | Corrected |
| R12-20 | The owner's hours have changed | Nothing changed in the job nor in the tests. Proposal H-1, above | Decision log | — | **Owner decides** |
