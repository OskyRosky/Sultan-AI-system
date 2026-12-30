# V2.4 — Construction plan, before the code

- Prepared on 2026-12-29 with the owner's authorization to prepare. The implementation was authorized the same day, in an isolated workspace, without waiting for the acceptance of V2.3.
- What has to be built is in [V2_4_EVALUATION.md](V2_4_EVALUATION.md), and that document decides. This one says how, in which order and with which proof.

## 1. Stages

| Stage | Deliverable | Stop at the end |
| --- | --- | --- |
| 1 | Methodology and examples: scope, [examples](V2_4_EXAMPLES.md), this plan, [contract for the web](V2_4_WEB_CONTRACT.md) | — |
| 2 | Engine of outcomes, with invented prices only | — |
| 3 | Statistical engine and the simulation of E-6 | — |
| 4 | Registration and package for the audit | **ChatGPT's audit, the owner's commit and his authorization** |
| 5 | Development, 2017 to 2025: one run | ChatGPT's audit |
| 6 | 2026: the five steps of E-2, not before 2027-01-01 | ChatGPT's audit |
| 7 | Results in the database, and follow-up of new signals | 48 hours without affecting the collection |
| 8 | Report, final audit and acceptance | The owner |

Stages 2 to 4 can be done without the seven-day test. Stage 7 waits for it, because it touches the daily job.

## 2. Pieces

In a new folder, `V2/06 Evaluation`, apart from `V2/02 Data Platform`: the daily job runs whatever is there, and it is not touched.

| File | What it does | What it cannot do |
| --- | --- | --- |
| `outcomes.py` | State, outcome and moment of the decision of one case, from its levels and the closes that it is given. Pure: no files, clock or database | Ask for more candles than those of the window |
| `snapshot.py` | Reads the 58 series and checks the fingerprints and the values against `market.candles`. Delivers the closes of a window | Deliver one without the permission of `gate.py` |
| `cases.py` | The registered 8,434 cases, with their group and state | Choose cases: it reproduces the list or stops |
| `volume.py`, `analysis.py` | Bands, weights, estimate, interval, verdict, `T` and `C`, shares with their interval | Read prices |
| `gate.py` | The lock and the register of runs | Open anything: it only reads what is committed |
| `second.py` | A second calculation of the outcomes, written from the rule by another way: the first index of each level instead of walking the candles. It imports nothing of `outcomes.py` | — |
| `synthetic.py` | The test of E-6, with the code of the product | Read real prices |
| `evaluate.py` | The only command: `synthetic`, `register`, `development`, `opening`, `reproduce` | Run a step whose gate is not given |
| `report.py` | Tables and page for the owner, from the saved results | Calculate |
| `followup.py`, `results.sql`, `store.py` | Stage 7: E-5, and the tables for the web | Run before stage 7 |

Nothing is imported from the engine of signals to calculate an outcome. The levels come from the registered list.

## 3. The lock

Every real close goes through one door, `snapshot.window(case, permit)`. A permit is given only by `gate.py`, and only if everything in its row is true:

| Permit | What it needs |
| --- | --- |
| Invented prices | Nothing. That data does not come from `snapshot.py` |
| Development | `V2_4_REGISTRATION.json` committed, with the owner's authorization; the code on disk equal to the committed and registered one; the 58 fingerprints; the window ends by 2026-01-01 00:00 UTC |
| 2026 | All of that, and `V2_4_OPENING.json` committed with the fingerprints of code, second snapshot, list, development result and the record of its audit, `V2_4_DEVELOPMENT_AUDIT.json`; every series reaches the end of 2026; the window ends by 2027-01-01 00:00 UTC |

- **Until stage 4 is authorized, development is closed too,** and not only 2026.
- Whatever is missing, repeated or cannot be read closes. There is no option, variable nor argument that skips it.
- Asking for a window that is not allowed is an error with its reason, not an empty answer.
- Neither the log nor an error message says a price, a hit nor a miss.
- **What it cannot do:** stop somebody who reads the CSV files by himself. The scope says it.

### Register of runs, `V2_4_RUNS.csv`

A line is added **before** calculating and another when it ends, so an interrupted run leaves its trace.

`run, event (started / ended / failed), at_utc, purpose (development / opening / reproduction / correction), commit, code_sha, snapshot_sha, cases_sha, registration_sha, opening_sha, python, numpy, pandas, result_sha, note, previous_sha`

`previous_sha` is the fingerprint of the line before: to delete or change an old line breaks the chain, and `gate.py` stops. The invented runs go to another file.

### Controls asked for by ChatGPT, to be built with the code

From its review of commit `3e73b73`. They add to the plan and change no criterion.

**C-1. What a permit verifies,** each time and all of it:

| Check | Exactly |
| --- | --- |
| Period | Publication and end of the window of each case, against both limits of its period. One second outside is a refusal |
| Case | It is one of the registered list, by asset, timeframe, side and candle, with the same levels. Another one is refused although its dates are right |
| Fingerprints | Code, snapshot, list, versions of the libraries |
| Audit | `V2_4_REGISTRATION_AUDIT.json` committed: ChatGPT's verdict, its date and **the commit that it audited, which has to be the registered one** |
| Authorization | The owner's words and date in the decision log, committed, for that period and that registration. An audit does not replace it, nor the other way round |

**C-2. The register of runs:**

| Risk | Protection |
| --- | --- |
| Two runs at once | A lock on a file from before the first line until after the last one. The second one leaves without calculating |
| The same run twice | One `development` and one `opening` for each registration. Another one is refused: only `reproduce` is left, which has to give the same bytes |
| A line changed or removed in the middle | `previous_sha` |
| **The last lines removed.** The chain does not notice it: what is left is still a good chain | `V2_4_RUNS.head`, with the number of lines and the last fingerprint. And what is committed has to be the beginning of what is on disk |
| A run interrupted | "Started" without "ended". The next one is refused until it is closed as failed, with its reason |

Limit: whoever deletes the lines and the head before any commit leaves no trace. That is why the owner commits after each run.

**Tests:** each check of C-1 failing alone, with all the others right; two processes at once; a repeated run; a line removed at the beginning, in the middle and at the end; a wrong head; a process killed in the middle.

## 4. Package of the registration

| Piece | State |
| --- | --- |
| Snapshot, list of cases and counts | Ready, and verified by ChatGPT in round 13 |
| Decisions E-1 to E-7, approved by the owner | Ready: decision log, 2026-12-29 |
| Examples dated before the code | Ready. The 30 of the CSV and the estimate of 13.9058472392 points reproduced by ChatGPT |
| Code and tests | After the acceptance of V2.3 |
| Result of E-6 with seed 20270202 | After the code |
| Second calculation equal to the first, on invented data | After the code |
| Tests of the lock | After the code |
| `V2_4_REGISTRATION.json`: fingerprints of each file, versions, command, empty register | After the tests |
| `V2_4_REPORT.md` with every table empty | Before the first run, so that the form of the report is not chosen after seeing the results |
| Instructions for ChatGPT, with commands that do not touch real prices | At the end of stage 3 |

## 5. Tests

Invented data, but for the reproduction of the registered list.

| Group | What it covers | Criteria |
| --- | --- | --- |
| Examples | The 30 of the CSV, and parts 3 to 8 of the document | 2, 3, 4, 5, 9, 13 |
| Mirror and scale | Each case and its mirror image give the same; also with prices of 0.00001 and of 100,000 | 2 |
| Beyond the window | Everything after candle 30 or 5 is changed at random, and nothing changes. Highs and lows too | 3 |
| Later data | Everything from the day of the case on is changed, and its group does not | 4 |
| Two calculations | 100,000 invented windows, `outcomes.py` against `second.py` | 2 |
| Reference | 1,000 invented histories against `compare()`: three bands, two, one, and lost draws | 5 |
| E-6 | As it is fixed in the scope | 6 |
| Lock | Each function that asks for a real window, called directly: without registration, not committed, with a changed file, another fingerprint, a repeated opening, an altered register, and a window one hour later than allowed. Those of C-1 and C-2 | 7, 8 |
| Invalid data | Repeated or disordered candles, close of zero, negative or empty, invalidation on the wrong side, unknown side or timeframe: an error, never an outcome | 2, 3 |
| Combined | Missing and unconfirmed; withdrawn and delayed; revised levels and a corrected candle; two of them in one window | 3, 13 |
| Repetition | Twice, the same bytes | 14 |

The tests of the signals are not repeated: that code does not change.

## 6. The 14 criteria, one by one

Expected result and test are in [the scope](V2_4_EVALUATION.md), "How each criterion is judged". Here, where each one is.

| # | Delivery | Evidence, when it exists | Actual result | Tested by Claude | ChatGPT | What is missing |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Done | `V2_4_REGISTRATION_EVIDENCE.md`, `V2_4_REPLAY.md` | The product makes the 8,434 cases again, and the audited program too: the same bytes | Yes | The audited list, round 13; equal to the registered one, round 17. Round 19: not verified | Its audit |
| 2 | Open | `test_evaluation.py` | The 30 examples and 100,000 invented windows, by two calculations | Yes, invented | The 30 examples, apart. Not the code | Its audit; real cases |
| 3 | Done | `test_evaluation.py` | A candle outside the window is refused; the states of the 30 examples and of the 8,434 cases. What has not ended is open, and a close is only read inside its window | Yes | **Verified**, round 18 | — |
| 4 | Done | `test_evaluation.py` | Each limit of E-1; later data changes nothing | Yes | **Verified**, round 17 | — |
| 5 | Open | `V2_4_SIMULATION.md` | 0 differences from `compare()` in 1,599 invented histories; 11.5 points | Yes, invented | Not verified | Its audit; real comparisons |
| 6 | Done | `V2_4_SIMULATION.md` | Accepted. Coverage 98.05% to 98.65%, false verdicts up to 0.90%, no label. The four values of `C`, and the error of each rate. Made again: the 72 cells and each history, the same | Yes | Round 19: not verified, its Python did not start. Now it has one that does | Its audit |
| 7 | Open | `V2_4_REGISTRATION.json`, Git | Made in the repository, not committed | — | — | Audit, commit and authorization |
| 8 | Open | `test_evaluation.py`, `V2_4_RUNS.csv` | Each condition missing alone closes it, the comparison with `market.candles` among them. A valid permit does not open another snapshot nor another list. Asked for real: refused | Yes, in an invented repository | Version 1: correction asked for, done. Version 2 not verified | Its audit; opening, 2027 |
| 9 | Open | `V2_4_REPORT.md` | The table of E-3 tested; a comparison with a label gives no conclusion; the report, empty | Yes, invented | Version 1: correction asked for, done. Version 2 not verified | Steps 4 and 5 |
| 10 | Open | `V2_4_REPORT.md` | The checks are made, and only them | Yes, invented | Not verified | Step 4 |
| 11 | Open | `V2_4_REPORT.md` | The limits are in its fixed form | Yes, invented | Not verified | Step 4 |
| 12 | Open | `test_evaluation.py` | 29 and 30 signals, 11 and 12 months. The minimum, only for similar signals | Yes, invented | Version 1: correction asked for, done. Version 2 not verified | Step 4 |
| 13 | Open | `test_database.py` | The examples of E-5, states, classes, sums and corrections, on PostgreSQL with the real tables of the engine | Yes, invented | The design, round 14. Not the code | Its audit; to be connected to the daily job |
| 14 | Open | `V2_4_RUNS.csv` | The same bytes from another process. A correction keeps the original | Yes, invented | Version 1: correction asked for, done. Version 2 not verified | The real run |

**Nothing is accepted: 0 of 14.** Steps 1, 2 and 6 of the scope are built, and step 3 is being audited. The code is in `V2/06 Evaluation`; nothing runs it, and the daily job does not know it. The former versions stay in `_local/archive`, which Git ignores. The audit begins in [V2_CHATGPT_AUDIT.md](V2_CHATGPT_AUDIT.md).

| Why ten criteria are still open | Criteria |
| --- | --- |
| They need the run of 2017 to 2025: audit of the registration, the owner's commit and his authorization | 2, 5, 9, 10, 11, 12, 14 |
| They need the owner's commit before the first run | 7 |
| They need the opening of 2026, from 2027-01-01 | 8, and the second half of 9 and 11 |
| It needs the daily job and 48 hours | 13 |
