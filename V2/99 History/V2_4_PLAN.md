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
| 5 | Development, 2017 to 2025: one run. **Made and audited on 2026-12-30** | ChatGPT's audit: **Verified** |
| 6 | 2026: the five steps of E-2. The second snapshot, on 2027-01-01, in the owner's normal hours | ChatGPT's audit |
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
| `second_snapshot.py` | Steps 2 and 3 of E-2: the second snapshot, its list and counts, and the two files of the opening, with the words of the owner. Not registered: `gate.py` and `snapshot.py` check what it writes. The assets and their markets are those of the manifest of the audited commit | Work before the end of 2026, say how a case ended, or open |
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
| Authorization | The owner's entry in `V2_4_AUTHORIZATIONS.json`, committed, for that period, that registration and that audited commit. An audit does not replace it, nor the other way round. Until 2026-12-30 it was a row of the decision log |

### The authorization, `V2_4_AUTHORIZATIONS.json`

The only source of an authorization, since 2026-12-30: [decision log](V2_DECISION_LOG.md). **Only the owner orders an entry to be written.** The one of `development` is there since that day. The whole of it has this form, or nothing in it counts:

| Field | Exactly |
| --- | --- |
| `contract` | `V2.4 authorizations, 1` |
| `authorizations` | A list, with one entry at most for each period and registration |
| — `period` | `development` or `2026` |
| — `registration_sha` | Fingerprint of `V2_4_REGISTRATION.json`, 64 characters |
| — `audited_commit` | The one of the audit, 40 characters |
| — `snapshot_sha`, `cases_sha` | Fingerprints of the candles and of the list |
| — `owner`, `date`, `words` | `Oscar`; a day that exists, has come and is not before the audit; his words |
| — `status` | `authorized` or `revoked` |
| — `revoked_date`, `revoked_words` | Only in a revoked one, and both |

- **To revoke, one way:** in its entry, `status` is changed to `revoked`, the two fields are added, and it is committed. From the moment it is saved nothing opens, because the file is no longer the committed one.
- **A revocation does not go back.** The same period needs another registration, with its audit and its own entry. The revoked one stays written.
- **It is looked for in every former commit of the file,** not only in the present one: `gate.never_revoked`. To put the first entry back, or to take the entry or the file away, changes nothing. If Git cannot read that history, or a former version that names this registration cannot be read, it closes.
- A field missing, one too many, of another kind or said twice, or a second entry of the same period and registration, closes everything.
- For 2026, the words and the date of `V2_4_OPENING.json` have to be those of its entry.

**The decision log is for people.** Each entry has there a row with the same date, words and beginning of the registration, written in the same commit. The program does not read it. The auditor compares both before a run; if they differ, the record governs and the error is corrected.

**Limit:** the program cannot know who wrote a file. The owner's commit is what makes an entry his, and whoever can commit could write one, and whoever rewrites the history of Git could take a revocation out of it.

**C-2. The register of runs:**

| Risk | Protection |
| --- | --- |
| Two runs at once | A lock on a file from before the first line until after the last one. The second one leaves without calculating |
| The same run twice | One `development` and one `opening` for each registration. Another one is refused: only `reproduce` is left, which has to give the same bytes |
| A line changed or removed in the middle | `previous_sha` |
| **The last lines removed.** The chain does not notice it: what is left is still a good chain | `V2_4_RUNS.head`, with the number of lines and the last fingerprint. And what is committed has to be the beginning of what is on disk |
| Git fails, or answers something that is not expected | It closes. Only a good answer of Git, that the file is not in the commit nor in its history, is an empty register: `gate.git`, `gate.committed`, `gate.history` |
| A register taken away or shortened by a later commit; a result without register; a cut history | It closes: every version that was ever committed has to be the beginning of the present one |
| A run interrupted | "Started" without "ended". The next one is refused until it is closed as failed, with its reason |

The files of the product that are registered are the ten of `gate.PRODUCT`. `followup.py`, `store.py` and `results.sql`, `gate.LATER`, are not: no historical file uses them, and `test_the_historical_run_does_not_need_the_follow_up` looks at it.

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
| 1 | Done | `V2_4_REGISTRATION_EVIDENCE.md`, `V2_4_REPLAY.md` | The product makes the 8,434 cases again, and the audited program too: the same bytes | Yes | **Verified**, 2026-12-30, by ChatGPT on the owner's Mac | — |
| 2 | Done | `V2_4_RESULT_EVIDENCE.md`, criterion 2; `V2_4_TEST_RUN.txt`: `Outcomes` | 7,111 complete cases, by two calculations: 0 differences, or there would be no result. 364 cells counted again: 0 wrong. The 30 examples | Yes | **Verified**, 2026-12-30, session 04 | — |
| 3 | Done | `test_evaluation.py` | A candle outside the window is refused; the states of the 30 examples and of the 8,434 cases. What has not ended is open, and a close is only read inside its window | Yes | **Verified**, round 18 | — |
| 4 | Done | `test_evaluation.py` | Each limit of E-1; later data changes nothing | Yes | **Verified**, round 17 | — |
| 5 | Done | `V2_4_RESULT_EVIDENCE.md`, criterion 5; `V2_4_SIMULATION.md` | The four are those of `compare()` to 1e-9, or there would be no result. Cases, bands, weights, distances and verdicts, made again apart | Yes | **Verified**, 2026-12-30, session 04 | — |
| 6 | Done | `V2_4_SIMULATION.md` | Accepted. Coverage 98.05% to 98.65%, false verdicts up to 0.90%, no label. The four values of `C`, and the error of each rate. Made again: the 72 cells and each history, the same | Yes | **Verified**, round 20 | — |
| 7 | Done | `V2_4_RESULT_EVIDENCE.md`, criterion 7; `V2_4_RUNS.csv` | Audited commit 19:59:20, authorization 20:20:35, run 20:21:27 UTC. 10 of 10 files | Yes | **Verified**, 2026-12-30, session 04 | — |
| 8 | Open | `V2_4_TEST_RUN.txt`: `Lock`, `Opening`, `test_second_snapshot` | One run of development, one reproduction, nothing of 2026. The opening, tried with invented prices | Yes | The lock, **Verified**. `second_snapshot.py`, **approved**: [session 05](2026-12-30_BLOCK_04_SESSION_05.md) | Second reads of the last candles of 2026; the words and the commit of the owner; the opening |
| 9 | Open | `V2_4_REPORT.md`; `V2_4_TEST_RUN.txt`: `Corrections`, `Opening` | Development: four verdicts, three inconclusive and one unfavorable | Yes | Development, within D-6. The criterion, not judged | The run of 2026 and its reading |
| 10 | Done | `V2_4_RESULT_EVIDENCE.md`, criterion 10; `V2_4_FIRST_PAGE.md` | 29 checks, 116 comparisons, no other. The check of distance says something else on 4h bullish: told in the first page | Yes | **Verified**, 2026-12-30, session 04 | — |
| 11 | Open | `V2_4_REPORT.md`, `V2_4_FIRST_PAGE.md` | Development: the six limits, the intervals, `C` and the distances | Yes | Development, within D-6. The criterion, not judged | The part of 2026 |
| 12 | Done | `V2_4_RESULT_EVIDENCE.md`, criterion 12 | 44 cells, 2,632 signals: 16 told and 28 silent. The sentence of E-4 for the 16 | Yes | **Verified**, 2026-12-30, session 04 | — |
| 13 | Open | `V2_4_TEST_RUN.txt`: `test_database`, `test_integration`; [integration](V2_4_INTEGRATION/followup.patch) | States, classes, events and sums; as the last step of the daily job, on a copy | Yes, invented | P7, P8 and the integration, **approved**, not installed. The criterion, not judged | The change of the engine of V2.3; the authorization to install; the 48 hours shared with Block 3, [window 4](2026-12-30_BLOCKS_03_04_SHARED_VALIDATION.md), whose evaluator is built and not audited; signals of 2027 |
| 14 | Open | `V2_4_RUNS.csv`, `V2_4_RESULT_EVIDENCE.md` | The same bytes twice on the owner's Mac | Yes | The two runs, within D-6. The criterion, not judged | Another computer with the same files and versions |

**Nothing is accepted: 0 of 14.** Stages 1 to 4 are done and stage 7 is built. Stage 5 waits for the owner's commit. The code is in `V2/06 Evaluation`; the daily job does not know it. The whole delivery and its audit: [session 03](2026-12-30_BLOCK_04_SESSION_03.md).

| Why ten criteria are still open | Criteria |
| --- | --- |
| They need the run of 2017 to 2025, after the owner's commit | 2, 5, 9, 10, 11, 12, 14 |
| They need the owner's commit before the first run | 7 |
| They need the opening of 2026, from 2027-01-01 | 8, and the second half of 9 and 11 |
| It needs the daily job and 48 hours | 13 |
