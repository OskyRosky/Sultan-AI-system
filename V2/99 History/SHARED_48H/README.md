# One installation and one window of 48 hours, for Blocks 3 and 4

**Nothing of this is installed.** ChatGPT approved it on 2026-12-30. It waits for the two tests in progress and Oscar's words.

## What is installed, all at once

| Part | What changes |
| --- | --- |
| S7 | `signals.py`, version 3, `signals.sql`, `schema.sql`, `load_market.py`, `update_market.py` |
| Follow-up of new signals | The schema `evaluation`, empty, and the last step of `update_market.py` |
| H-1 | 7:10 becomes 9:05, in `install_job.py` and in launchd |
| Approved evaluator | `validation.py`, `signals_evidence.py` and its tests. Needed: the one in use only accepts the schedule with 7:10, and criterion 6 needs its report |

`test_update.py` and `test_validation.py` say which hours they are of. The historical results are not loaded nor published: that is another decision.

## How

On Oscar's Mac, from the root of the repository, with the Python of the daily job.

| Step | Command | What it does |
| --- | --- | --- |
| 1 | `poetry run python -B "V2/99 History/SHARED_48H/install.py" check` | Looks at the date, the hour, both former tests and the files; and only if they are right, at the database, the disk and the job. Changes nothing |
| 2 | `... install.py apply "OSCAR'S WORDS"` | Repeats step 1. Stops the job, saves, changes, installs the job, waits for its first run and verifies. About five minutes |
| 3 | `... install.py verify` | Looks again |
| If needed | `... install.py rollback "OSCAR'S WORDS"` | Files, database and schedule as in the backup |

## Backup, verification and way back

| | |
| --- | --- |
| Backup | In `_local/installation/`, outside Git, only for his user: the files, the schedule, and `market` whole with `pg_dump`, that is read back before going on. A sum of every row of each table |
| It fails before the first run, launchd included | It goes back by itself, and the job of before is installed again |
| Verification | Files by fingerprint; version 3; the 8 tables protected; **every signal and event of before the same**; no candle lost; a run that ended well with its follow-up; the five hours in launchd |
| First run bad, for instance without network | It says NOT VERIFIED and changes nothing else: the next run may repair it, and `verify` says so |
| launchd does not let the job go | It stops, in `apply` and in `rollback`, before touching files, database or plist |
| Going back | The database first, with what there is set aside until the copy is the same, table by table; then the files. If one of the two fails, both stay as they were |
| **THE JOB IS LEFT STOPPED** | Files and database are not of the same version, or that cannot be known. Nothing starts it by itself. It is not to be installed by hand: `rollback` again, once the cause is gone |
| **What going back costs** | The live signals decided after the installation. They are kept in another copy, `before_going_back_*.dump`. The candles are downloaded again |

PostgreSQL's `pg_dump` has to be of the same version as the server. `check` says if it is not there.

## The window

| | |
| --- | --- |
| Begins | With the run of 10:10 of 2027-01-04, fixed in `judge_window_4.py`. If the installation is later, that day is changed **before** the window begins |
| Judged | From 2027-01-06, 10:42: `poetry run python -B "V2/99 History/SHARED_48H/judge_window_4.py"` |
| Pages | `V2_3_OPERATION_WINDOW_4.md`, of the approved evaluator, and `V2_4_FOLLOWUP_WINDOW_4.md` |
| The Mac | On **between 9:00 and 9:25** on 5 and 6 January, and until the run of 18:10 ends. At night switched off, or on; not asleep |

**Why 9:25:** with 9:05 in the schedule, both 9:05 and 9:30 need their own run. Tried with the approved evaluator: switched on at 9:26 it passes; from 9:27 or 9:28 on, it depends on how long the first run takes, it fails.

## After it

`block_tests.py` tries S7 and the follow-up on copies of the engine of now. Once installed, those groups are changed: the patches are in.
