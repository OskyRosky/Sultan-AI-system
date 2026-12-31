# V2 — Blocks 3 and 4: preparation of the shared 48 hours (2026-12-30)

**Author: Claude, implementer. Audited the same day by ChatGPT, with one finding in E-A and one in E-B. [Corrected](2026-12-30_BLOCKS_03_04_SHARED_VALIDATION_CORRECTIONS.md), and that page is the one in force where they differ. E-A and E-B APPROVED the same day: closed.** Block 3: **10 of 15**. Block 4: **9 of 14**. Build: **43 of 56.** Nothing changes. Nothing was installed, and no outcome was calculated.

## 1. Summary

| | State |
| --- | --- |
| Evaluator of the follow-up, criterion 13 | Built and tested: `SHARED_48H/judge_window_4.py` |
| One installation, with backup, verification and way back | Built and tried from the beginning to the end on a copy: `SHARED_48H/install.py`, [README](SHARED_48H/README.md) |
| Tests | 314 of 314 of Block 4, none skipped: `V2_4_TEST_RUN.txt`. 14 are new, and 146 repeat those of the engine on what would be installed |

## 2. The evaluator

It does not judge the 48 hours again. The approved evaluator does, unchanged and by its fingerprints; without its PASSED there is no PASSED here. The window is the same one, from the same run.

| Asked for | How it is seen |
| --- | --- |
| Each run has its follow-up | The log, start by start, tied to its download and its signals in the database |
| Missing, failed or incomplete | Each one with its hour and its name. A scheduled run that never took place fails in the approved evaluator |
| What it said is what it wrote | As many versions in the database, of that run, as the log says |
| Sums of E-5 | Counted from the rows and not from the views, in each asset, timeframe, side and month, with and without the withdrawn ones |
| Levels and windows | Publication, issuance, window and first levels of **every version**, against the record of the signals |
| Delayed, corrected, withdrawn, reinstated | Each event of the record has to be told, with its moment. Class and state, those of its moments |
| No new signals | It is not a failure, and the page says so: it is no evidence of more than that |
| Seen and not seen | A table with each situation of E-5: how many real ones, or "Not seen yet", and the test that tries it |

No price, hit nor miss is told in its page.

## 3. Tests

| What | Result |
| --- | --- |
| `test_window_4`, 10: every run right, missing, failed, incomplete, still working, by hand, said twice, nothing new, and 23 ways of spoiling the record | 10 of 10 |
| Conditions of the evaluator taken away one by one | 16 of 16 noticed. One had no test at first, and has it now |
| `test_install`, 4: there and back; four failures in the middle; a copy that cannot be put back; eight things missing before | 4 of 4 |
| The engine as it would be installed, all together, with 9:05 | 63 of 63, and its evaluator 83 of 83 |

The installation was tried with an invented Binance and an invented `launchctl`, on PostgreSQL 16, with files, views, functions, triggers and rows compared before and after. **On the Mac only `check` can be tried before the day.**

To repeat all: `poetry run python -B "V2/99 History/block_tests.py" --block 4`, about two minutes. It needs `pg_dump`.

## 4. What was found on the way

- **The evaluator in use would refuse 9:05.** So the approved one goes in the same installation.
- **Switching on at 9:27 to 9:30 can fail, in window 3 too.** The first run then is still working at 9:30. Session 01 said 9:28: **it is 9:25.** In window 3, later than 9:30 and before 10:00 passes; in window 4 it does not.

## 5. Limits

- The evaluator does not say whether an outcome is right: it would have to calculate it. That is of the tests of `followup.py`.
- A run by hand leaves no word in the log. It is told apart, and proves nothing.
- The approved evaluator asks for the end of the job and of its signals within 10 seconds. A follow-up that takes longer makes the window fail.
- In two days most situations of E-5 may not be seen with real signals. Criterion 13 asks to say which: the page does.
- **Said for the record:** `install.py check`, tried by Claude in his isolated machine, called the function of the project that connects, and that one loads the `.env` of V1. No key was shown nor kept, and no database answered. It is not repeated.

## 6. Files

| | |
| --- | --- |
| New | `SHARED_48H/`: `judge_window_4.py`, `install.py`, `test_window_4.py`, `test_install.py`, `README.md`. This page |
| Changed | `block_tests.py`: four groups more. `V2_4_TEST_RUN.txt`, `V2_4_PLAN.md`, `V2_OPERATIONS_PLAN.md`, `MASTER_STATUS.md`, `V2_CHATGPT_AUDIT.md`, the audit of session 01 of Block 3 and the board |
| Not changed | `V2/02 Data Platform`, `V2/06 Evaluation`, the approved evaluator, both patches, rule 1.0 and the historical results |

## 7. Decisions for ChatGPT, in one pass

| Id | Decision |
| --- | --- |
| E-A | Can `judge_window_4.py` judge the follow-up in the shared window? |
| E-B | Can `install.py` be used when Oscar authorizes it, with its backup and its way back? Its `check` can be run on the Mac today: it changes nothing, and has to say NOT READY |

## 8. What is missing, and when

| When | What | Who |
| --- | --- | --- |
| Before 2027-01-03 | E-A and E-B; the commit | ChatGPT, Oscar |
| 2027-01-01, from 10:42 | Window 3: `judge_window_3.py`. Second snapshot, and 2026 with Oscar's words | ChatGPT, Oscar |
| 2027-01-03, from 18:40 to 20:15 | The seven days: `V2_1_PUNCTUALITY.md`. Then the installation | ChatGPT, with Oscar's words |
| 2027-01-04, 10:10, to 2027-01-06, 10:12 | Window 4 | — |
| 2027-01-06, from 10:42 | `judge_window_4.py`, and the verdicts on 6, 7 and 15 of Block 3 and 13 of Block 4 | ChatGPT |

If the installation is not made on the 3rd, the window moves with it, one day for each day.

Time: about 21 minutes of 30. Additional cost: 0 USD. No other agent, no commit, no push.
