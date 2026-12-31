# V2 — Blocks 3 and 4: corrections of the shared 48 hours (2026-12-30)

**Author: Claude, implementer. CLOSED: E-A and E-B APPROVED by ChatGPT, 2026-12-30. [Final verdicts](#final-verdicts).** Only the two findings of ChatGPT on [the preparation](2026-12-30_BLOCKS_03_04_SHARED_VALIDATION.md). Official state, without change: Block 3, **10 of 15**; Block 4, **9 of 14**; Build, **43 of 56.** Nothing was installed.

## E-A. A later run hid what an earlier one had left out

**Confirmed.** Only what there was at the end was looked at.

| | |
| --- | --- |
| Now | After **each** run of the window, with what had been written until that run and nothing of later: signals followed, first levels, window, state, class, withdrawals, revisions, reinstatements and corrected candles. The first run that shows a fault is named |
| ChatGPT's sequence | A signal issued in the opening run, its follow-up says 0 changes, a later one records it: **FAILED**, "after the run of 01-04 10:10 Costa Rica, signal N was issued and is not followed" |
| Test | `test_a_later_run_does_not_hide_what_one_left_out`: that one, and the same with a withdrawal, a revision, the end of a window and a corrected candle |
| The other way | `test_what_the_job_does_each_time_is_enough`: with the real follow-up in every run, PASSED |

The sums of the views are compared only at the end, because a view tells only what there is now. In each run they are counted from the rows.

## E-B. A return that failed left files and database of different versions

**Confirmed.** The files went back first, and stayed so when the database could not.

| Asked for | Now | Test |
| --- | --- | --- |
| Files, database and schedule together | The database goes back first, with what there is set aside; then the files; what was aside goes away only with both in place. If anything fails, both stay as they were | `test_a_return_that_fails_leaves_files_database_and_schedule_together`: the database fails, the files fail halfway, and what is put back is not what was saved |
| Never start what is not compatible | Before starting the job, `version()` looks at the files by fingerprint, the tables, and which `signals.sql` the database has. If they are not of one version, **the job is left stopped.** Its file is taken away too: if not, the next session would start it | `test_what_is_not_together_is_never_started`, `test_an_installation_that_fails_and_cannot_go_back_does_not_start_the_job` |
| — | `rollback` can be repeated once the cause is gone, also if it was cut in the middle | The same two |
| launchd fails before the first run | All goes back, and the job of before is installed. If launchd does not take that one either, it is said: files and database are right, and there is no job until the next session or `install_job.py` | `test_launchd_does_not_take_the_new_job` |
| An early `check` | NOT READY without the `.env` of V1, without the database and without the lock. On its day it opens the lock only to read | `test_a_check_before_its_day_touches_nothing` |

**Found on the way, in the same code:** the job was stopped before its lock was taken, so one that began at that very second would have been cut. Now the lock comes first.

## Evidence

| | |
| --- | --- |
| Whole suite of Block 4 | **320 of 320**, none skipped: `V2_4_TEST_RUN.txt`. Evaluator, 12. Installation, 8 |
| The new protections, taken away one by one | 8 of 8 noticed |
| `check` on this repository today | NOT READY. With the function that reads the key and the one that connects changed for others that stop: neither was called. The lock, the same |

`poetry run python -B "V2/99 History/block_tests.py" --block 4`: about two minutes, with `pg_dump`.

## Limits

- Invented launchd and Binance, PostgreSQL 16 on Linux. The real launchd is only tried on the day.
- With the Mac switched off by force in the middle, there is no job until `rollback` is run: that is on purpose.
- The approved functions stay: evaluator of window 3, S7, follow-up and its patch were not touched.

## Files

Changed: `SHARED_48H/judge_window_4.py`, `install.py`, `test_window_4.py`, `test_install.py` and `README.md`; `V2_4_TEST_RUN.txt`, `MASTER_STATUS.md`, `V2_CHATGPT_AUDIT.md` and the board. New: this page.

## Second review: the job that cannot be unloaded

**Finding of ChatGPT, confirmed:** `stop_job()` did not look at whether `launchctl bootout` had worked, and took the plist away with the job still loaded.

| | |
| --- | --- |
| Now | After `bootout`, launchd is asked until it answers that it does not have the job, 20 seconds at most. Only that answer counts |
| If it still has it, or does not say | It stops there: files, database and plist are not touched, and no backup is begun. The same in `apply` and in `rollback` |
| Test | `test_a_job_that_cannot_be_unloaded_stops_everything`: both answers, installing and going back. The same files, rows, functions and plist, and the job still loaded. Once it can be unloaded, it goes on |
| Without the correction | The test fails. Also if any error of launchd is taken as "unloaded" |
| Whole suite of Block 4 | 321 of 321, none skipped. The 320 above are of before this correction |

Limit: 113 is what `launchctl print` answers on macOS for a job that it does not have. It has only been tried with the invented one; with any other number the installation stops, and changes nothing.

Changed: `install.py` and `test_install.py`. Nothing installed, no commit, no push, no cost.

## For the review

| Id | Decision |
| --- | --- |
| E-A | **APPROVED by ChatGPT, 2026-12-30.** `judge_window_4.py` judges the follow-up in the shared window |
| E-B | **APPROVED by ChatGPT, 2026-12-30.** `install.py` can be used when Oscar authorizes it |

Time: about 8 minutes of 15. Additional cost: 0 USD. No other agent, no commit, no push.

## Final verdicts

**ChatGPT, independent auditor, 2026-12-30, relayed by Oscar at 19:52 and written by Claude.**

| Decision | Verdict | File approved, SHA-256 |
| --- | --- | --- |
| E-A, evaluator of the follow-up | **APPROVED** | `judge_window_4.py`, `728c67b04d3981708436c656c7b009751c70da6456706d553c4c47e73905242a` |
| E-B, installation and way back | **APPROVED** | `install.py`, `82861a034e340c6ab50a29187d6d8ad8533467e9de55e0d3a45f2a707e1736e7` |

**The technical preparation of the shared validation is closed.** It is not a verdict on any criterion: Block 3, 10 of 15; Block 4, 9 of 14; Build, 43 of 56. Nothing is installed, and the installation waits for its day and for Oscar's words.

| When, Costa Rica | What |
| --- | --- |
| 2027-01-01, from 10:42 | Window 3 is judged. Second snapshot, once the last candles have their second read; then 2026, with Oscar's words |
| 2027-01-03, from 18:40 to 20:15 | The seven days end. Then the installation, with Oscar's words |
| 2027-01-04, 10:10, to 2027-01-06, 10:12 | Shared window of 48 hours |
| 2027-01-06, from 10:42 | It is judged |
