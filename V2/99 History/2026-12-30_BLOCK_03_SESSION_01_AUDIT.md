# V2 — Block 3, Stage 05. Session 01: the audit (2026-12-30)

Verdicts of **ChatGPT, independent auditor**, relayed by Oscar at 14:58 and written by Claude. Delivery judged: [session 01](2026-12-30_BLOCK_03_SESSION_01.md). No criterion changes: **10 of 15 Verified, and Build 43 of 56.**

## Verdicts

| Decision | Verdict |
| --- | --- |
| D-1 | **Verified.** The evaluator is approved to judge window 3 |
| D-2 | **Approved.** S7 can be put in once the operational tests in progress end and Oscar authorizes it |
| D-3 | **Rejected.** One day is not enough to validate S7: it changes the load of the candles, the schema of PostgreSQL and the engine of the signals. **48 hours are asked for after it** |

Evidence of ChatGPT: 83 of 83 tests of the evaluator, run by itself; 62 of 62 fingerprints; the patch of S7 applied, and its files compiled, on a copy. The 273 of Claude: record reviewed, and those of PostgreSQL not run again.

## Window 3

It goes on as it is, with the same conditions. It is judged with the approved evaluator **without replacing any file of production**: `judge_window_3.py` takes from the approved ones only `validation.py` and `signals_evidence.py`, by their fingerprints, and everything else from production. Data, log, launchd and History are the real ones. Its opening run is fixed there now, before the end: the one of 10:10 of 2026-12-30.

| | |
| --- | --- |
| Which files it uses, without database | `poetry run python -B "V2/99 History/judge_window_3.py" --where` |
| From 2027-01-01, 10:42 Costa Rica | `poetry run python -B "V2/99 History/judge_window_3.py"` |

Tried by Claude without the database: the paths, that it stops before its time, and that it stops if that run is not there or is not only one. On the Mac it has not been run.

## One shared window after S7

**Window 4, of 48 hours, for both blocks at once.** There will not be one for S7 and then another for the follow-up.

| Order | Step | When, at the earliest | Who |
| --- | --- | --- | --- |
| 1 | The seven-day test of Block 1 and window 3 have their verdict | 2027-01-03, 18:40 | ChatGPT |
| 2 | Authorization to put in S7 and the follow-up of Block 4 | The same | Oscar |
| 3 | A copy of the database, S7, the tables of Block 4 and the follow-up, all in one go; one run is looked at. If something fails, back to what there was | 2027-01-03, before 20:30 | Claude prepares it, with Oscar present |
| 4 | Window 4 begins with the run of 10:10, that is the first one that holds two whole nights | 2027-01-04, 10:10 | — |
| 5 | Window 4 is judged | 2027-01-06, 10:42 | ChatGPT |

| What it shows | For |
| --- | --- |
| Runs, order, candles of the night, 58 series, and nothing out of date, with the same evaluator | S7: criteria 6, 7 and 15 of Block 3 |
| Each daily run has its follow-up, that ended well; the sums of E-5 close; candles, structure and signals are the same with it as without it | Criterion 13 of Block 4 |

- **In between nothing of the job changes.** The run of 9:05 in the place of 7:10, H-1, is already approved: it goes in step 3 with the rest, or after window 4. Never in the middle.
- The evaluator only looks at the download and the signals. The part of the follow-up is in `SHARED_48H/judge_window_4.py`, prepared the same day: [its handoff](2026-12-30_BLOCKS_03_04_SHARED_VALIDATION.md).
- Oscar's normal hours, 9:00 to 20:30. Nothing at night.

## The five that are missing

| # | What is missing | Not before |
| --- | --- | --- |
| 9 and 10 | Window 3 PASSED, and the verdict of ChatGPT on each | 2027-01-01, 10:42 |
| 6, 7 and 15 | S7 in the engine, window 4 PASSED, and the verdict of ChatGPT on each | 2027-01-06, 10:42 |
