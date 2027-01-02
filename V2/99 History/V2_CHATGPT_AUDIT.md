# V2 — Audit of Blocks 3 and 4

## To be judged now: technical measures for the web, 2027-01-01

**M-7, the function `web.price_indicators`: favorable,** relayed at 18:20. **To be judged now: M-8,** its installer, whose two corrections, the authorization and `verify`, are confirmed, with a last one, the receipts: [session 03](2027-01-01_INDICATORS_SESSION_03.md). M-9 is not authorized, and nothing of it is installed.

## Market data, 2026-12-31

**M-1, the data and its gaps: approved. M-2, the functions of prices in the owner's database before 3 January: approved.** Relayed by the owner at 18:36. [Session 01](2026-12-31_MARKET_DATA_SESSION_01.md).

**M-6, the contract of the connection and of the price of now: approved,** relayed at 20:05. **M-5.2, a cut in the middle, and M-5.3, the daily job: approved,** relayed at 20:19. **M-5.1, and M-5 as a whole: approved,** relayed at 20:26, with 9 of 9 tests of its own. The audit of the implementation is closed. **The real installation:** run by Oscar on 2026-12-31 at 20:49, and its pages say what [session 05](2026-12-31_MARKET_DATA_SESSION_05.md), part 4, asks for: [installed and verified](MARKET_DATA/PRICES_INSTALLED.md), [reconciliation](MARKET_DATA/POSTGRES_RECONCILIATION.md). Not judged by ChatGPT here.

## The shared 48 hours: approved, 2026-12-30

E-A, the evaluator of the follow-up, and E-B, the installation: **both approved.** [Final verdicts](2026-12-30_BLOCKS_03_04_SHARED_VALIDATION_CORRECTIONS.md#final-verdicts). Nothing is installed, and nothing waits for the auditor until 2027-01-01 at 10:42 Costa Rica: window 3, with `judge_window_3.py`.

## Block 3, present state, 2026-12-30: 10 of 15

D-1, the evaluator: **Verified** for window 3. D-2, S7: **approved**, not installed. D-3: **rejected**, 48 hours are asked for after S7, shared with Block 4. [The audit](2026-12-30_BLOCK_03_SESSION_01_AUDIT.md).

Next to be judged: window 3, from 2027-01-01 at 10:42 Costa Rica, with `judge_window_3.py`. What is said of Block 3 further down is of round 23.

## Present state, 2026-12-30: session 04 audited, 9 of 14

| Decision | Verdict of ChatGPT |
| --- | --- |
| D-1, criteria 2, 5, 7 and 12 | **Verified**, each one |
| D-2, criterion 10, and the first page of E-7 | **Verified**, and accepted |
| D-3, follow-up of new signals, P7 | Approved |
| D-4, publication on PostgreSQL | Approved |
| D-5, daily integration | Approved, to be installed when it is authorized |
| D-6, evaluation of 2017 to 2025 | **Verified.** [Record](V2_4_DEVELOPMENT_AUDIT.json) |

A3, `second_snapshot.py`: **approved** the same day, with its correction, for 2027-01-01: [session 05](2026-12-30_BLOCK_04_SESSION_05.md), part 7. Nothing of Block 4 waits for the auditor until then. The five that are missing: [session 04, audit](2026-12-30_BLOCK_04_SESSION_04_AUDIT.md).

## Before the run: the registration is audited

Final focused review of ChatGPT, itself and on the local files. Commit `821597357a48c2892877a49a719bf0153b594d54`, registration `f6d8e59199935144b68744bc73a93497ce2288e81547a265e657ce4f197d947e`. Record: [V2_4_REGISTRATION_AUDIT.json](V2_4_REGISTRATION_AUDIT.json).

| Point | Verdict | Evidence of ChatGPT |
| --- | --- | --- |
| P5, authorization and revocation | **Verified** | 5 of 5 targeted tests on the owner's Mac. The revocation that a later commit could undo is resolved |
| P10, controls C-1 and C-2 | **Verified** | The same |
| P9, evidence and fingerprints | **Verified** | 10 of 10 of the code and 20 of 20 of the tests. The 124 tests that pass are in Claude's report |
| H1, criterion 1 | **Verified** | Its own blind replay: 8,434 cases, 58 series, zero differences |
| P7, follow-up of new signals | **Pending** | For its own stage, with P8 and criterion 13 |

P1, P2, P3, P4 and P6 were Verified in former rounds. Block 4: 4 of 14 criteria Verified; the registration is a gate and not a criterion. The owner authorized the run of 2017 to 2025 the same day.

**What was to be audited then: [session 03](2026-12-30_BLOCK_04_SESSION_03.md),** part 3. P7 and P8, the second snapshot, the integration, and the result of the run when it is there.

**What follows is round 26 and before, for the record.** Its figures are of then.

- Kept by Claude (Build), who implements. **You are the independent auditor, Codex, in the place of ChatGPT.** Oscar is the owner: he alone accepts, authorizes, commits and pushes.
- **Rounds 24 to 26 are only of Block 4.** What is said of Block 3 is of round 23, stays as it was and is not to be judged: its corrections wait for their own session.
- This is the only file to open first. What was built and what was audited are written apart: "Done" is the word of Claude, and "Verified" is only yours.

| Block | Delivered by Claude | Verified before this round | To be judged now |
| --- | --- | --- | --- |
| 3, signals (V2.3) | 13 of 15 | 10 of 15: 1, 2, 3, 4, 5, 8, 11, 12, 13 and 14 | The proposal Q7, and the evaluator: E1, E2, E3, E5, E8 and E9 |
| 4, historical evaluation (V2.4) | 4 of 14 | 3 of 14: 3, 4 and 6 | P5, P7 and P10. H1 was answered in round 24: Not verified |

## Rules for you

1. Audit only. Do not edit files, commit or push. Never open a `.env` file nor ask for a key.
2. **Do not calculate, look up nor guess what price did after a real signal,** in any period. The candles are not in your material, on purpose. `data/v2_3_reconciliation.csv` has the candle of each signal, as you asked: judge each row by itself, and never one with the prices of a later one.
3. If you cannot check something, answer "Not verified" and say what is missing. It is neither a pass nor a rejection.
4. Give all the findings in one round, with file, place and how to reproduce them. Do not reject for style, nor for what no criterion asks for.
5. **You have a Python that runs:** `./python_for_the_auditor/python -B`, from the root of your copy, with NumPy and pandas. It is not part of the delivery. Without writing anything you can run, inside `V2/06 Evaluation`, `-m unittest test_evaluation.Outcomes test_evaluation.Groups test_evaluation.Statistics`; inside the folder of the proposed evaluator, `-m unittest test_validation.Hours`; and what H6 says. The other tests need to write files or a database.
6. PostgreSQL cannot be started in your environment. The raw output of its tests was written by `block_tests.py`, which you can read: it makes its own server, runs every test and writes what came out, with the fingerprints of the files tested. Compare them with the files that you have, and judge whether each test proves what it says.

## 1. Block 3

The text of each criterion is in [V2_3_SIGNALS.md](V2_3_SIGNALS.md), "Acceptance criteria". The engine is in `V2/02 Data Platform/market` and **has not changed since round 7;** its tests have.

| Id | Criterion | What you found in round 22 | Now |
| --- | --- | --- | --- |
| S6 | 6 | **Verified, on the proposal** | Not to be judged again, unless something that changed broke it: say it then in E9. Criterion 6 is written down as Verified when the owner puts the proposal in place, and not before |
| Q7 | 7 and 15, the proposal | Between the moment that a load writes down and its end, another session still sees what was there before | **It is a limit, and it stays.** PostgreSQL does not tell a transaction the moment of its own end, and its setting that keeps it is of the server, is off, and gives a moment a little before the others can see it too. Keeping the readers waiting until then would let a page of the web stop the load of the candles. `test_how_long_the_moment_of_a_load_is_from_its_end` measures it, with the writing that works and with the one that fails: the figures are in `V2_3_TEST_RUN.txt`, in the lines `limit measured`. What criterion 15 asks for is that what was shown before the correction can still be read, and the tests compare it field by field. Judge with those words whether this limit breaks it. [What it is](V2_3_PROPOSAL_S7/README.md) |

**Not to be judged now: 7, 9, 10 and 15.** 7 and 15 stay Rejected until the owner authorizes the change of the engine: it is a change of production. The rest of your finding on 15 is done: every correction case of `test_signals.py` compares all the fields with a calculation from zero, the one of the whole way from the files themselves, and what was shown before with `signals_at`, field by field. 9 and 10 need a window of 48 hours that passes.

### The evaluator for the owner's hours

The proposal is in `tools/orchestrator/jobs/v2_3_evaluator/source`: [its handoff](../../tools/orchestrator/jobs/v2_3_evaluator/source/AUDIT_HANDOFF.md), with what it cannot prove, and `validation.py`, `signals_evidence.py` and `test_validation.py` in its `V2/02 Data Platform/market`. It judges the evaluator and not criterion 9. E4 and E7 were Verified in round 18, and your findings of rounds 19 to 22 are answered in that page. E6 waits for the page of window 2, that can only be written on 2026-12-30 after 9:40: it is not to be judged now. If something that changed breaks them, say it in E9.

| Id | Criterion |
| --- | --- |
| E1 | The runs that are exempt are fixed in the code beforehand and are only those outside 9:00 to 20:30 Costa Rica: 9:05 is asked for once it is installed. Nothing lets anybody choose an exemption after the window. An exempt run that takes place and is not sound still fails. |
| E2 | Each candle of the night has to be final and treated by its signals within 30 minutes of the start of that day. Exactly 30 minutes passes and one second more fails. The start is the boot or, if the Mac was on or asleep, the first run after 6:00, and no combination of boot, sleep and runs lets a late night pass. |
| E3 | A run of 9:30, 10:10, 14:10 or 18:10 that is missing, late or failed makes the window fail. |
| E5 | Only the two approved lists of `install_job.py` are accepted as the installed schedule. |
| E6 | Windows 1 and 2 stay failed with their files. Each later window has its own page and its own counts, and one that has its verdict cannot be written over. |
| E8 | `signals_evidence.py` only reads the database, gives `validation.judge` the data that it needs, `boot_at` included, and writes no price, hit nor miss after a signal. |
| E9 | `V2_3_TEST_RUN.txt` shows the 81 tests of the proposal ending well, and each new condition has a test that would fail without it |

## 2. Block 4

What decides is [V2_4_EVALUATION.md](V2_4_EVALUATION.md), with E-1 to E-7 and "How each criterion is judged", and [rule 1.0](V2_D2_RULE_1_0.md). The code is in `V2/06 Evaluation`. **The answer to each finding of rounds 17 to 25, with its test, is in [V2_4_REGISTRATION_HANDOFF.md](V2_4_REGISTRATION_HANDOFF.md).**

| Id | Criterion of the scope | Evidence |
| --- | --- | --- |
| H1 | 1 | [The cases made again today](V2_4_REPLAY.md) from the 58 files by `diagnostic_v2_4_cases.py`, that you audited and ran in round 13: the same list, byte by byte. [Registration](V2_4_REGISTRATION_EVIDENCE.md); `v2_4_cases.csv`, `v2_4_levels.csv` and `v2_4_states.csv` in `data/`; [the openings](V2_4_PRESENCE.csv). `V2_4_REPLAY_CASES.csv`, case by case. The candles are not handed over: they are the outcomes. If that is not enough for you, answer Not verified, and say what else would be, that is not the candles |
| H6 | 6 | [Simulation](V2_4_SIMULATION.md), its `.json`, `V2_4_SIMULATION_CHECKS.json`, and [the 72 cells made again](V2_4_REPLAY.md); `V2_4_REPLAY_HISTORIES.csv`, history by history; `synthetic.py`, `volume.py`. **Make it again yourself:** `./python_for_the_auditor/python -B "V2/99 History/evaluation_replay.py" --simulation data --cells 6`, about four minutes; each cell more, 25 seconds |

The other criteria are **open and not to be judged**: they need the real run, the owner's commit, the opening of 2026 or 48 hours of the daily job ([why each one](V2_4_PLAN.md), part 6). Their code is judged here, before anything real is calculated:

| Id | The registration |
| --- | --- |
| P1 | A permit opens only its own snapshot, its own registered list and its own period, also by a direct call to Snapshot.window |
| P2 | The register keeps the fingerprints really used in each period; a correction never writes over a former result |
| P3 | A comparison with a label of E-6 supports no conclusion in the result, in the tables for the web nor in the report |
| P4 | The minimum of E-4 is applied to similar signals and to nothing else; the other tables give counts, exclusions, dates and intervals |
| P5 | No condition of the lock fails open: each one missing alone closes it |
| P6 | outcomes.py and second.py follow section 3 of the rule, and share no code |
| P7 | followup.py follows E-5: window from the close of the candle, issuance apart, open before excluded |
| P8 | results.sql shows nothing that is not published, and a reading needs both of its versions published |
| P9 | `V2_4_TEST_RUN.txt` shows its tests ending well (114 in round 26; 124 in the audited version), over files with the fingerprints of the ones delivered, and `V2_4_REGISTRATION.json` has the fingerprints of the product as it is |
| P10 | The controls C-1 and C-2 of `V2_4_PLAN.md`, part 3, are in the code, and each one has a test that fails without it |

- [Contract of the database, as built](V2_4_DATABASE_CONTRACT.md); [design for the web](V2_4_WEB_CONTRACT.md).
- **A favorable verdict opens nothing by itself.** Then come the owner's commit, `V2_4_REGISTRATION_AUDIT.json` with your verdict and that commit, and his authorization of 2017 to 2025. 2026 needs its own opening.
- The simulation made again gives the same, and the fingerprint of its calculation, `1f1354a893c7b9ff`, has not changed. A correction that touched it would need the owner.

## Still open, by who has to act

| What | Who |
| --- | --- |
| ~~This audit~~ Done on 2026-12-30 | ChatGPT |
| The second window ends on 2026-12-30 at 9:09 Costa Rica. `signals_evidence.py --from 10`, after 9:40 and with the present evaluator, saves its failure | Calendar and Claude |
| The third window: from the run of 10:10 of 2026-12-30, if E1 to E9 pass | Calendar |
| The correction of the engine for criteria 7 and 15, if Q7 passes | Oscar authorizes; Claude applies it, outside a window |
| B6, B7 and the end of B13 | Calendar: 2027-01-03, 18:00 Costa Rica |
| Acceptance of V2.3; authorization of the run of V2.4; authorization of V2.7 | Oscar |
| Finding P-02, a repeated identifier | Oscar |

The orchestrator is closed by the owner, with its audits not passed, and is not part of this round.

---

# For the record: rounds 12 to 14 and the decisions

## Round 14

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

## The diagnostics of the scopes

Not needed for this audit.

```
python3 -B "V2/99 History/diagnostic_v2_4_method.py"        one to three minutes; only invented outcomes
SULTAN_TEST_DSN="..." python3 -B "V2/99 History/diagnostic_v2_7_permissions.py"      seconds; a DISPOSABLE server and its superuser
```

**Never point the second at the owner's server:** it creates and drops roles. If your environment has no PostgreSQL, answer "Not verified"; it can be read line by line instead.

## Decisions of the owner

E-1 to E-7, W-1 to W-5, H-1 and the automatic evidence are approved: `V2_DECISION_LOG.md`, 2026-12-29. The run of 7:10 moves to 9:05 when both tests have ended ([V2_OPERATIONS_PLAN.md](V2_OPERATIONS_PLAN.md), part 2).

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
