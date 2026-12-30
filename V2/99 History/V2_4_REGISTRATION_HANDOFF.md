# V2.4 — Audit of the registration

> **Since 2026-12-30, 11:20:** begin with [the implementation report](2026-12-30_BLOCK_04_IMPLEMENTATION_02.md). It answers P5 and P10 of round 26 with another design, and takes P7 out of this registration. What follows is the history of rounds 17 to 26; what it says about the row of the decision log is no longer so.

- Built by Claude on 2026-12-29; since that evening in `V2/06 Evaluation`. **No real outcome has been calculated.** Version 1 stays as it was in `_local/archive/sultan-evaluation-v1`, outside this material.
- The audit begins in [V2_CHATGPT_AUDIT.md](V2_CHATGPT_AUDIT.md): this page is its detail for Block 4.
- You audit; the owner commits and authorizes. Do not change files. Do not calculate what price did after a real case.
- What decides is `V2_4_EVALUATION.md`, in the repository.

## Answers to your audit of version 1

| # | Your finding | What was done | Where to look | Test |
| --- | --- | --- | --- | --- |
| 1 | A valid permit could open another snapshot or a case that is not registered | The permit carries the fingerprint of its snapshot and of its list, and cannot be changed. The snapshot measures its own files and rows, and the door compares both, also in a direct call to `Snapshot.window` | `gate.Permit.allows`, `snapshot.py` | `test_a_valid_permit_does_not_open_other_candles_nor_another_list` |
| 1b | — | The owner's authorization has to name both fingerprints, for each period | `gate.permit` | Each condition missing alone |
| 2 | Fingerprints of each period, and originals preserved | The register writes those of the snapshot really used, the second one for 2026. Each result has its own read-only file, named by its fingerprint. A correction needs a new registration that names the result it corrects and why, and another audit and authorization | `gate.run`, `gate.results`, `evaluate.py correct` | `test_the_original_is_never_written_over` |
| 3 | A comparison with a label of E-6 looked like a conclusion | `verdict` stays written and `conclusion` is "none". The report says "No conclusion". The words tell what was estimated from what is supported | `volume.conclusion`, `report.answer` | `test_a_label_reaches_the_result_and_2026_never_concludes` and the one before it |
| 4 | The minimum of E-4 was applied to every table | Only to the similar signals. Every other table gives total, open, excluded, complete, first and last date, and shares with their interval | `analysis.cells`, `analysis.similar` | `test_descriptions_give_their_counts_and_only_e4_keeps_silent` |

**The simulation was not repeated.** It is tied now to the code of the calculation only: `synthetic.method`. Versions 1 and 2 give the same fingerprint, `1f1354a893c7b9ff`. In `V2_4_SIMULATION.json`, `calculated_with` has the three files of version 1.

## New in this version: step 6 of the scope

| File | |
| --- | --- |
| `results.sql`, `store.py` | Schema `evaluation`, closed to everybody else. It keeps each result with its version, and nothing is shown until the owner publishes it. States only in order; rows are never changed nor deleted. A reading disappears if either of its two versions is withdrawn |
| `followup.py` | E-5: the new signals from 2027-01-01. A last step of the daily job that writes only in its own table. **Not connected to the job** |
| `test_database.py` | On a disposable PostgreSQL, with the real `schema.sql` and `signals.sql` |

**Found by those tests and corrected:** the reason of a waiting signal was not refreshed when only the reason changed.

**Corrected when it was brought into the repository,** both found by Claude while writing [the contract of the database](V2_4_DATABASE_CONTRACT.md):

| Defect | Now | Test |
| --- | --- | --- |
| With development withdrawn, the numbers of 2026 could still be seen, without their reading | `in_force` gives 2026 only while the development version that it was read with is in force | `test_nothing_is_seen_until_it_is_published_and_a_reading_needs_both` |
| `followup` did not keep the run nor the rule, which E-5 asks for | It does, and the rule cannot change | `test_revised_levels_keep_the_first_ones`, `test_the_database_refuses_what_contradicts_itself` |

## Answers to round 17

| Id | Your finding | What was done | Test |
| --- | --- | --- | --- |
| H1 | No candles, so neither the cases nor their states could be made again | `V2_4_PRESENCE.csv` has the openings of the 58 series, and `v2_4_states.csv` the state of each row: the states can be calculated apart. The candles are still not handed over: they are the outcomes. That the reference makes the 8,434 cases was run by ChatGPT in round 13 | — |
| H3 | A window without its end taken for a missing candle; every close parsed | `Snapshot.cutoff`, taken from the candles themselves; a close stays as text until its window is asked for | `test_a_snapshot_cut_in_the_middle_leaves_windows_open`, `test_only_the_closes_of_the_window_are_looked_at` |
| H6 | Two values of `C` not checked; no error nor `d` for each cell; the draws that are lost | `evaluate.py checks`, tied to its own code: the four values by two ways, and 100 invented histories with lost draws against the reference. The page gives `T`, `C`, `d` and the standard error of the 72 cells | `V2_4_SIMULATION_CHECKS.json` |
| P1 | A row could be changed in place; a file read twice | `rows` gives new copies, the registered ones cannot be written, and each file is read once | `test_the_door_asks_for_each_case`, `test_what_is_calculated_is_what_was_registered` |
| P2 | Files read again after being checked; 2026 joined with the latest development result | The permit carries the bytes and the fingerprints of what was checked, and the development result of the opening | `test_what_was_checked_is_what_is_used` |
| P3 | A reading with a label; 2026 beside another development result | "described" if either has a label; 2026 is only shown beside the result that it was read with; the words of the interval, qualified | `test_the_report_says_that_an_interval_with_a_label_is_not_reliable`, `test_2026_is_only_told_beside_the_result_that_it_was_read_with` |
| P4 | The band lost in the database; exclusions between periods lost | Its own column, and `left_out_shown`. One precision: the key did not collide, because `value` had the band already; there is a test of it | `test_database.py` |
| P5 | Any phrase of the log; the opening without date nor code; the comparison with the market, optional | One row with the date, the words between quotes, the period and the registration. The opening needs date and code. No window without having compared every candle with `market.candles`, in a reproduction too. The register is checked in every permit | `test_each_condition_missing_alone_closes`, `test_an_altered_register_closes_the_permit_too`, `test_no_window_before_the_comparison_with_market`, `test_each_condition_alone_closes` |
| P6 | `second.py` accepted invalid positions | It checks positions, order, prices and levels by itself | `test_nothing_outside_the_window_is_accepted`, `test_invalid_data_is_an_error_and_never_an_outcome` |
| P7 | A missing candle waiting for ever; events without moment; no table without the withdrawn ones; revisions without reason | E-5 as it is written: excluded when the window ends. Each mark with its moment and side of the decision. `followup_sums_without_withdrawn`. `change` in every row | `test_database.py` |
| P8 | "published" could be the first state | The transition has to be true, and unknown is not | `test_database.py` |
| P10 | Interruptions between two writes | Register and head can be recovered from either half, and a result file whose end was not written is adopted only if its bytes are the same. A register that was altered is still refused | `test_killed_while_writing_it_can_always_go_on`, `test_what_recovers_does_not_forgive_an_alteration`, `test_another_file_with_the_name_of_the_result_stops_it` |

## Answers to round 18

| Id | Your finding | What was done | Test |
| --- | --- | --- | --- |
| H1 | The cases could not be made again without the candles | `evaluation_replay.py` runs now the program that you audited and ran in round 13, without any code of the product, on the 58 files: [the same list, byte by byte](V2_4_REPLAY.md), with the fingerprint, the cases and the differences of each series. The candles are still not handed over | — |
| H6 | The histories with lost draws were chosen with the answer of the product; Python did not run there | The reference alone chooses them. The 72 cells and the 1,599 comparisons made again, in the same page: all the same | `test_the_draws_that_are_lost_have_their_bands_and_weights_checked` |
| P1 | The fingerprints of a snapshot could be written over | Nothing of it can be assigned nor deleted | `test_a_valid_permit_does_not_open_other_candles_nor_another_list` |
| P2 | The code that runs could be another one; a result read twice | The modules of the process have to come from one folder, and their fingerprints be the registered ones. The bytes that are checked are the ones given | `test_the_code_that_runs_is_the_registered_one`, `test_a_result_is_read_once` |
| P3 | A direction saved beside a label could be shown | The view and the report look at both labels themselves | `test_a_direction_is_not_read_with_a_label_on_either_side`, `test_2026_is_only_told_beside_the_result_that_it_was_read_with` |
| P4 | The sum of issued cases between periods stops with a `TypeError` | It does not: `issued` is a boolean in the rows that `cases.read` gives, and every complete run of the tests goes through that line. Written more plainly, and its value checked in the result, the report and the database | `test_with_everything_it_runs_once_and_is_reproduced_with_the_same_bytes`, `test_what_is_stored_is_what_was_recorded` |
| P5 | A second snapshot with fewer series, or that ends before; fields and second reads not compared; the reference looked at after the outcomes | The registered series, all of them, and until the end of 2026. The seven values, by market, and the second read of each candle in `market.candles`. A comparison that fails takes away the former one. The reference, before anything | `test_the_second_snapshot_is_whole`, `test_no_window_before_the_comparison_with_market`, `test_the_real_database_is_asked_by_market`, `test_the_frozen_reference_is_looked_at_before_any_outcome` |
| P6 | `second.py` accepted an hour that is not a number | Refused | `test_without_a_moment_nothing_is_classified` |
| P7 | A correction that changes nothing was not told; levels of a withdrawal taken as issued | Each correction of a candle of the window is a mark, with its moment. Only levels that were issued count | `test_a_correction_that_changes_nothing_is_told_too`, `test_the_levels_of_a_withdrawal_were_never_issued` |
| P8 | A trigger with the same name in another table | Each one is looked for in its table | `fresh()` creates them in another table before every test of `test_database.py` |
| P9 | `schema.sql` and `signals.sql` without fingerprint in the raw output | They are there | `V2_4_TEST_RUN.txt` |
| P10 | An unfinished run closed without a reason; a reproduction of 2026 with another opening | The reason is asked for. Before any window, the fingerprints of registration, opening, code, snapshot and list, and the versions, have to be those of the first run | `test_killed_in_the_middle_it_has_to_be_closed_first`, `test_a_reproduction_goes_in_with_the_same` |

## Answers to round 19

P1, P3, P4 and P6 were Verified. The files that they rest on changed for the others: if something broke them, say it in P10.

| Id | Your finding | What was done | Test |
| --- | --- | --- | --- |
| H1 | An observable run with the 58 fingerprints and the comparison of each case | [Its page](V2_4_REPLAY.md) has the 58 fingerprints, and `V2_4_REPLAY_CASES.csv` a line for each of the 8,434 cases: the fingerprint of the case made now, and whether it is in the audited list and in the registered one. `evaluation_replay.py` is what writes them. The candles stay private | — |
| H6 | Python did not start there; the comparisons one by one | You have one that does, `python_for_the_auditor/python`, with NumPy and pandas of the registered versions. `evaluation_replay.py --simulation data --cells N` makes everything again from your two lists of cases, without candles and without writing. `V2_4_REPLAY_HISTORIES.csv` has the 1,699 histories, with what the product and the reference said of each one | — |
| P2 | The fingerprint could be of other bytes than the executed ones; the reference read twice | `gate.py` loads the other files of the product itself: each one is read once, and those bytes are the ones executed and the ones with the fingerprint. One that was loaded before, or by another way, closes. For `gate.py` and `evaluate.py`, that Python loads, the code being executed is compared with the file. It is looked at in the permit and again before the result is kept. The reference is executed from the bytes that were checked | `test_what_is_executed_is_what_has_the_fingerprint`, `test_what_is_loaded_after_the_permit_counts_too`, `test_the_reference_that_is_executed_is_the_one_that_was_looked_at` |
| P5 | Amounts rounded to a float; a short second snapshot without windows; the audit of development, only a word; any text as a date | Compared digit by digit. The end of 2026 is asked for before the list. The audit of development is its own record, of that result and that registration, and its fingerprint goes in the opening. A date is a day that exists and that has come, in the audits and in the authorizations | `test_no_window_before_the_comparison_with_market`, `test_a_short_snapshot_stops_it_without_any_case_of_2026`, `test_the_audit_of_development_is_a_record_of_that_result`, `test_each_version_and_each_date_alone` |
| P7 | Two corrections between two follow-ups: the outcome in between was lost | Before the present one, a version is written for what was in force just before each correction, with `known_at`. A value that never had its second read was never a result: it is told as waiting. Its second read is the one that `candle_changes` keeps | `test_two_corrections_between_two_follow_ups`, `test_a_value_without_its_second_read_was_never_a_result`, `test_the_candles_as_they_were` |
| P8 | A published correction told which unpublished version it replaces | `replaces` and `correction` are shown only if the former one was published some day. Both stay in `versions`, that is closed | `test_a_correction_never_tells_of_one_that_was_not_published` |
| P9 | The 30 examples without fingerprint in the raw output | `V2_4_EXAMPLES.csv` is in the list | `V2_4_TEST_RUN.txt` |
| P10 | The library versions were not tried alone, nor a text as a date | Each one of the three alone, with its audit and its authorization right; and five wrong dates | `test_each_version_and_each_date_alone` |

## Answers to round 20

H6 and P9 were Verified, and P1, P3, P4 and P6 in round 19. If something that changed broke them, say it in P10.

| Id | Your finding | What was done | Test |
| --- | --- | --- | --- |
| H1 | You did not see the cases made from the 58 files | Nothing else can be delivered without the candles, and the candles are the outcomes. It is left for the owner: he can run it in front of you, or accept it without your verdict. Not to be judged now | — |
| P2, P5, P10 | A list with another fingerprint, and without rows of the period, ended a run | `Snapshot.belongs`: the candles and the list have to be those of the permit before any row is chosen, in both periods and in the reproductions | `test_another_list_stops_it_also_without_any_row`, that fails without it |
| P7 | The second read of a replaced candle was taken from the work of the signals, without its moment | The engine did not keep it. The correction proposed for the engine keeps it now, in `candle_changes.confirmed_at`, and the follow-up reads it. **So the follow-up needs that correction before being connected,** and its tests run on the engine with the patch | `test_two_corrections_between_two_follow_ups`, `test_a_value_without_its_second_read_was_never_a_result`, with a second read later than the next correction, and `test_the_candles_as_they_were` |
| P8 | `in_force` told the unpublished predecessor | It is hidden there, and everything else reads from it. The test looks at every view of the schema | `test_a_correction_never_tells_of_one_that_was_not_published` |

## Answers to round 21

| Id | Your finding | What was done | Test |
| --- | --- | --- | --- |
| P2 | The list was read as text, so another end of line gave the same fingerprint | It is read as bytes, and those same bytes are the ones used | `test_another_list_stops_it_also_without_any_row`, with other ends of line |
| P2 | `gate.py` and `evaluate.py` had the fingerprint of a second read | Python's own copy of `gate.py` only puts in its place another one, executed from the bytes that have the fingerprint; and `evaluate.py` works from the copy that `gate.py` loads. There is no comparison of code any more | `test_what_is_executed_is_what_has_the_fingerprint`, where only a comment changes |
| P5 | A refusal with the same words opened | The cell of the decision is compared whole, letter by letter, and it ends in AUTHORIZED; date, decision and owner are asked for in their own cells | `test_only_a_row_that_authorizes_authorizes`, six rows that do not |
| P5, P10 | The audit could name a branch | Forty characters of a commit, and nothing else. And two real commits, one with another registration and one with other code | `test_the_audit_names_one_commit_and_it_has_what_was_audited` |
| P5 | Any list of series was good | The 58 of the scope are fixed in `gate.py`. The invented repository says its own four, in the test only | `test_the_58_series_and_no_others` |
| P7 | The outcome of a revision was lost when another one came before the follow-up | `followup.revisions` has each revision that was issued with other levels, its moment and its own outcome | `test_each_revision_has_its_outcome` |
| P7 | Something of after `now` could be read | One picture of the database for the whole follow-up, and nothing in it from after `now`: candles, second reads, corrections and decisions | `test_nothing_of_after_now` |
| P8 | A withdrawn predecessor was still told | It is told only while its state of now is published | `test_a_correction_never_tells_of_one_that_was_not_published`, with the withdrawal |

## Answers to round 22

P8 was Verified. If something that changed broke it, say it in P10.

| Id | Your finding | What was done | Test |
| --- | --- | --- | --- |
| P2 | HEAD could be another one when the line was written | The commit is asked for once, before the first condition. Everything is looked at in that one, and that one is written. Without forty characters there is no run | `test_the_commit_of_a_run_is_the_one_that_was_looked_at` |
| P5, P10 | Seconds were cut | A moment that is not written to the minute is refused, in the list, in the snapshot and in the comparison | `test_a_moment_is_never_cut` |
| P5 | The 58 series were read in 58 transactions | One, of repeatable read: one picture for all | `test_the_real_database_is_asked_by_market` |
| P5, P10 | A row inside a block of code or a comment opened | Only the rows of the table count, from its header to the first line that is not of it, and nothing before it can hide it | `test_only_a_row_that_is_seen_in_the_table_authorizes`, ten ways of hiding it, and the real log |
| P7 | A correction counted from the beginning of its load | From when the load can be seen, that `candle_loads` keeps. Limit: the second read and the decisions have the moment when they were written, some thousandths of a second before anybody can see them; the job does one thing after the other, and the follow-up is the last | `test_a_correction_counts_from_when_it_can_be_seen` |
| P10 | Another end of line in the register was not seen | It is read as bytes, and only the end of line that this code writes is one | `test_another_end_of_line_is_another_register` |

## Answers to round 23

P2 was Verified. The registration was made again on 2026-12-30, after the last change of the product.

| Id | Your finding | What was done | Test |
| --- | --- | --- | --- |
| P5, P10 | A decision table hidden by HTML before it opened | Any tag of HTML or block of code before the table, or in a row before the one looked for, and nothing opens. Three spellings and one row were not in your finding and are refused too | `test_only_a_row_that_is_seen_in_the_table_authorizes` |
| P5 | The opening of 2026 could be from before the audit of development and before the second snapshot | `gate.permit`: day of the result, audit of development, opening and authorization, in this order, and neither of the last two before 2027-01-01. And no authorization from before the audit of the registration | `test_the_steps_have_their_order`, `test_an_authorization_from_before_the_audit` |
| P7 | Two states for the same instant, at the end of the window | Each state that is told again is judged one millionth of a second before the correction: clock, candles and decisions, all of that instant | `test_a_correction_at_the_very_end_of_the_window` |
| P7 | A cutoff from before was written over what was known later | Nothing is written for a signal with something later | `test_an_older_moment_is_not_written_over_a_later_one` |
| P7 | A load could end between the cutoff and the picture of the database | `follow_all` waits until no load is halfway, takes the moment, and then the picture. The job never gives a moment. **Limits:** a moment given by hand, that only the tests do, has not this; and a correction of the past is told with the moment that its load kept, some thousandths of a second before the others saw it | `test_now_is_between_two_loads` |
| P10 | The lower end of development without its own test | At 2017-01-01 00:00:00 it is accepted, and one second before it is refused, with everything else right | `test_the_door_asks_for_each_case` |

## Answers to round 24

First audit of the session of 2026-12-30. P9 was Verified. The product changed after it, and the registration was made again.

| Id | Your finding | What was done | Test |
| --- | --- | --- | --- |
| P5, P10 | An escaped bar moved the cells; another table right above; two authorizations of the same period and registration | A row with an escaped bar has no cells. The header needs an empty line above. Only one row may name that period and registration, whatever it says: two are a doubt, and a withdrawal closes | `test_only_a_row_that_is_seen_in_the_table_authorizes` |
| P5, P10 | Nothing said when the second snapshot was made | Step 2 of E-2 has its record, `V2_4_SECOND_SNAPSHOT.json`: day, registration, snapshot and list. The opening names its fingerprint. Order: result, audit of development, second snapshot, opening; and the snapshot not before 2027-01-01 | `test_the_second_snapshot_has_its_day`, `test_the_steps_have_their_order` |
| P5, P10 | A permit asked for directly, with a run unfinished or already made, opened windows | `gate.permit` looks at both. And **a permit opens a window only while its own run is in progress**, that is, after its line is in the register: asked for by itself it opens none | `test_a_permit_by_itself_looks_at_the_runs_too`, `test_the_door_asks_for_each_case` |
| P5, P10 | A head with a figure twice | The head, and the one prepared beside it, are compared byte by byte with what `gate.py` writes | `test_the_head_is_written_in_one_way` |
| P7 | The waiting between a correction and its second read was lost | A state is told just before each correction, with it, and with its second read | `test_the_waiting_between_a_correction_and_its_second_read`, `test_two_corrections_between_two_follow_ups` |
| H1 | An independent witness of the blind replay | It is of the owner: see [what is asked of him](V2_4_REPLAY.md). Not to be judged again now | — |

## Answers to round 25

Second and last audit of the session of 2026-12-30. P9 was Verified; P5, P7 and P10, Rejected. What follows was audited in round 26.

| Id | Your finding | What was done | Test |
| --- | --- | --- | --- |
| P5, P10 | A withdrawal written in another way, or after a row with HTML, was not seen | A line of the table that is not written as the others, or that has HTML, leaves no row. The period and the registration can be named only once in the whole log | `test_only_a_row_that_is_seen_in_the_table_authorizes` |
| P5 | A window after `finish` | With its end written, the permit opens nothing | `test_a_run_that_ended_opens_and_writes_nothing` |
| P10 | `finish`, kept and called after the run | Refused before writing anything | The same |
| P10 | The committed code was not tried alone | Only the commit changes, and it closes | `test_only_the_committed_code_is_another` |
| P7 | The waiting that begins when the window ends was lost | The end of the window is told too, if something was corrected before it | `test_the_waiting_that_begins_when_the_window_ends` |

## Findings of round 26. P5 and P10 answered on 2026-12-30; P7 answered in [session 03](2026-12-30_BLOCK_04_SESSION_03.md)

One audit and no corrections, authorized by the owner on 2026-12-30. The defects of round 25 that Codex tried again on the withdrawals, on `finish`, on the end of the window and on the committed code are closed. **P5, P7 and P10 are still Rejected,** for these others:

| Id | Severity | Finding | Correction asked for |
| --- | --- | --- | --- |
| P5, P10 | High | `git` returns nothing both when a file is not in the commit and when it could not read it. If it fails while the register is read, and there is no register on the disk, it is taken for an empty one | Tell one thing from the other, and close if it fails |
| P5, P10 | High | A withdrawal whose period is written `**development**` or `devel&#111;pment` is read as the same word by a person, and not by the count | A strict way of writing the rows, or none counts |
| P7 | Medium | The last candle waits for its second read when the window ends, and another one is corrected after the end: that waiting is not told | The end of the window, and the second reads, among the instants |
| P7 | Medium | One load confirms a candle and corrects another. The second read keeps a moment some thousandths before the load is seen, and a complete state that nobody saw is written in between | The changes of one load, at one instant |

## Results, all reported by Claude

| What | Result |
| --- | --- |
| Tests without database | 82 of 82 |
| Tests with PostgreSQL 16 | 32 of 32 |
| List of cases against the audited one | 8,434 of 8,434 |
| `evaluate.py development` and `opening`, asked for real | Refused |
| Snapshot against `market.candles` of the owner, read-only | 0 candles different in 58 series, their second read included |
| Cases and simulation, made again | The same |

Raw: [tests](V2_4_TEST_RUN.txt), [registration](V2_4_REGISTRATION_EVIDENCE.md), [cases and simulation made again](V2_4_REPLAY.md).

## What the owner's authorization needs

A row in the table of `V2_DECISION_LOG.md`, right under the others, with its date, the owner in its last cell, and in the cell of the decision exactly `V2.4 development, registration `, the first 16 figures of the fingerprint of the registration, `: AUTHORIZED. ` and his words between double quotes. For 2026, the same with `V2.4 2026`. The opening of 2026 has `date`, `code_sha` and `second_snapshot_sha` too. Only one row may name each period and registration.

## How to repeat it

```bash
python -B "V2/99 History/block_tests.py"          # all the tests of Blocks 3 and 4, on a PostgreSQL that it makes and removes. About a minute
cd "V2/06 Evaluation"
python -B -m unittest test_evaluation             # it needs git, NumPy and pandas
python -B registration_evidence.py                # it needs the candles, which are not in Git
```

## What is not done

| | |
| --- | --- |
| The commit of the registration | [V2_4_REGISTRATION.json](V2_4_REGISTRATION.json) is made in the repository, on the computer that will run it, with the Python of the project. **Any change of a file of the product makes it again** |
| Audit and authorization files | They do not exist. The first one names the commit that has this registration and this code |
| `followup.step` in the daily job, the schema in the owner's database, and the functions of the schema `web` | After the gates of V2.3, and with V2.7 |

## Limits

- `Snapshot._closes` is private by custom and not by force. The lock stops this program and leaves a trace; it does not stop somebody with the candles.
- Git dates and the audit file are written by people: the audited commit is what ties them.

## Form of your answer

| Point | Verdict | What you checked yourself | Correction needed |
| --- | --- | --- | --- |

Verified, Rejected or Not verified. All the findings in one round, please.
