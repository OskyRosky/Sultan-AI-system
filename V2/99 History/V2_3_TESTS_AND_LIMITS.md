# V2.3 — Tests and limits

Prepared by Claude (Build) on 2026-12-27. No verdict is given here.

## Tests, on a disposable PostgreSQL 16

| File, in `market/` | Tests | What for |
| --- | --- | --- |
| `test_signals.py` | 26 OK | The hand-worked [examples](V2_3_EXAMPLES.md), random charts against the frozen reference, the record, the whole way from candles, and since round 6 what is shown while something is in doubt |
| `test_validation.py` | 31 OK | The 48 hours: a perfect case passes, and each missing or impossible proof fails, seen at any hour |
| `test_update.py` | 14 OK | The job, now with the signals in it; one new |
| `test_structure.py`, `test_indicators.py`, `test_market.py`, `test_condition_after.py`, `test_independent.py` | 20, 15, 9, 5 and 3 OK | Regression |
| `check_structure.py` | 0 differences | `structure.py` version 3 adds a column. `V2_2_EVIDENCE.md` came out identical, byte by byte |
| `verify_structure.py`, 524,705 candles | 0 differences | Every stored value after the change |

## Where each criterion is shown

| # | Evidence |
| --- | --- |
| 1, 11, 13, 14 | [Real candles against the reference](V2_3_EVIDENCE.md) |
| 2 | Same file; `test_silence`, `test_a_b_c` |
| 3 | Same file, levels by another formula; `test_the_words_say_what_the_fields_say` |
| 4 | Same file: 561 recomputations, none different, and three deliberate faults noticed |
| 5 | `test_the_only_source`, `test_not_confirmed_adds_nothing`, `test_correction_in_the_past` |
| 6 | `test_the_record_only_grows`, `test_two_at_once`, `test_live_late_and_historical`; and the owner's database |
| 7 | `test_context_and_volume_that_lose_their_confirmation`, `test_only_what_depends_on_the_candle_is_in_doubt`; `test_both_sides_of_a_candle`, `test_volume_note`, `test_live_late_and_historical`, `test_new_after_a_correction`, `test_daily_context` |
| 8 | `test_a_correction_not_calculated_yet_hides_the_signal`, `test_every_state`; and the owner's database |
| 9 | `validation.py`, `test_validation.py`; and the owner's database, 48 hours |
| 10 | `test_a_fault_of_the_signals_stays_theirs`; and the owner's database |
| 12 | Below |
| 14, cases without reference | `test_context_and_volume_that_lose_their_confirmation`, `test_daily_context`, `test_daily_context_arrives_later_and_is_not_lost` |
| 15 | `test_a_correction_not_calculated_yet_hides_the_signal`, `test_a_b_c`, `test_a_daily_correction_revises_the_label`, `test_not_confirmed_adds_nothing`, `test_correction_in_the_past` |

## Criterion 12: limits kept

| Limit | Result |
| --- | --- |
| Outcomes | None. `target` and `invalidation` are levels of the rule; no code compares them with a later price. Every signal says "not yet estimated" |
| Orders, sizes, capital | None: no such field and no signed request |
| Spending, new sources | None. The block asks nothing of the network |
| Rule 1.0 and its reference | Unchanged: `diagnostic_d2_signal_rules.py` is `8c864c69…` |
| V1 and governance flags | Unchanged; the block does not touch V1 |
| Collection | The signals run after the data is saved, checked and marked as such, with their own connection and import |

## What was found on the way

- **Two runs at once collided** when both created the tables. They now wait for each other from the start.
- **`V2_2_EVIDENCE.md` was not repeatable after 18:00.** The daily candle of 27 December, still open at its fixed end, entered when it
  closed. `check_structure.py` and `independent.py` now cut daily candles by their close. No figure of the evidence changes.
- **One event more than in the scope, "silenced"**, for a withdrawn reaction that comes back while another signal silences it.
- **Volume warning.** The scope did not say of which moment. It uses the seven UTC days before the one on which the candle opens, as O-2
  proposes, so that a past signal never uses a later day.

## Corrections after round 6

| Finding | Before | Now | Test |
| --- | --- | --- | --- |
| Freshness, `signals.sql` | Only the last candle was compared, so a correction in the past went unnoticed until the signals were calculated | The candles behind each signal are checked when it is read: second read, moment of that read, version of the structure, and the daily ones for the context | `test_a_correction_not_calculated_yet_hides_the_signal`: four moments, from the correction to the calculation |
| Context and volume, `signals.py` | A label that lost its confirmation was shown as good | Shown as unavailable or unverified, with the reason; the recorded one stays in its column and comes back when it can be verified | `test_context_and_volume_that_lose_their_confirmation` |
| The 48 hours, `signals_evidence.py` | Could pass by time | Ten scheduled runs, 406 candles or so, each one tied to its download and its signals. The start is that of version 2 | `test_no_activity`, `test_a_scheduled_run_is_missing`, `test_candles_not_final_or_not_treated`, and nine more |
| Breakdown, `check_signals.py` | By volume only in total | By asset, timeframe, side, year and volume, for issued, silenced and withdrawn; Monero apart | [845 lines](V2_3_EVIDENCE_COUNTS.csv); their sum is checked |

**The calculation did not change.** `check_signals.py` gives the same 3,129 and 856 with no difference, and no line that `V2_3_EVIDENCE.md`
had is different: the breakdown was added. `structure.py`, `condition_after.py` and `schema.sql` were not touched.

**Found while rehearsing the update** from the version installed on the owner's Mac: the old views could not be replaced, and one query took
20 seconds. Both corrected, with a test for the first.

## Correction after round 7

`validation.py` trusted the status of a run and the tie between download and signals, and did not look at the times. The three cases of the
auditor were written as tests first; they passed as he said, and now they fail:

| Case | Said | Says | Test |
| --- | --- | --- | --- |
| Signals 22 hours after the window | PASSED | FAILED | `test_signals_long_after_the_window` |
| Signals without a time of ending | PASSED | FAILED | `test_signals_without_an_end` |
| Signals before their download, or while it was going | PASSED | FAILED | `test_signals_before_their_download` |

The three are tried on every scheduled run, not on one. Now each pair must have both ends recorded, in order, not in the future, with the
signals started within ten minutes of the end of the download, one run of signals for each download, and everything ended when the window
closes. The run that opens the window is judged as well: `test_the_first_run`, `test_other_impossible_times`.

One of the twelve earlier tests changed: the one of the Mac switched on at 7:08 moved the signals to before the end of their download, one of
the impossible cases. Now it moves only the start of the download. The other eleven are the same.

**Not touched:** `signals.py`, `signals.sql`, `structure.py` and `update_market.py`, the same files as in commit `3caaecd`. The window of 48 hours
and the seven-day test go on.

## Correction after round 8

Again the two cases of the auditor were written as tests first, and passed as he said:

| Case | Why it passed | Now | Test |
| --- | --- | --- | --- |
| The run that opens the window has no proof of its series | Only later runs were asked for it | The 58 series, in the first run as well | `test_the_first_run_read_every_series` |
| The last run starts at 17:55, before the close of 18:00: 348 of 406 candles | What was asked for depended on when the last download started | It depends on the schedule. The 406 are asked for, whatever run took place | `test_the_last_candles_are_asked_for_by_schedule`, on the owner's real window |

Two holes of the same kind, found while correcting them: a run that starts before the candle that it has to bring no longer counts as the
scheduled one, even if a later run repairs the data; and a candle cannot be final before it closes.

To stop finding them one by one, `test_no_single_proof_can_be_missing` takes away each of the 406 candles and each of the 638 readings of a
series, one at a time: none of the 1,044 cases passes.

**Not touched:** the four files of the engine and of the job, the same as in `3caaecd`. The earlier 17 tests pass without a change in what they ask.

## Correction after round 9, and review of the whole evaluator

The case of the auditor passed as he said: the last 58 candles, missing in the window, came in a download that started when it was over. Now
only the downloads that started in the window count, with the run that opens it. What starts later repairs nothing and spoils nothing.

Then every condition was gone through, with its limits. Three more holes of the same kind, all closed:

| Hole | Now |
| --- | --- |
| A failed run that started at the very last second was not judged at the first moment in which the window can pass | It is judged |
| Two downloads at once: nobody can say which one brought a candle | It fails |
| The scheduled hours were read from `install_job.py`. With fewer hours there, less was asked for | The approved schedule is frozen in the evaluator, and it fails if the job has another |

Each limit is tested exactly at its value, where it passes, and one second beyond, where it does not:

| Condition | Limit |
| --- | --- |
| Downloads that count | Started after the window opens and up to its last second, and the one that opens it |
| Scheduled run | Started from the close of the last 4h candle before its time up to 30 minutes after its time, and ended at its time or later |
| Order | Download starts, ends; signals start at that moment or up to 10 minutes later, end |
| Time to finish | Up to 30 minutes after the window |
| Candle | Closed in the window up to the last scheduled time; second read after its close and during the download that its signals follow |
| Series | 58 in every run, the first one included |
| When it can pass | From 30 minutes after the window. Before that, NOT COMPLETE |

What it does not ask for, on purpose: a maximum length for a run, because being on time is measured by the seven-day test; and the state of the
data when the window closed, because it looks at the state at the moment of the report. It trusts the times that the database wrote down.

**Not touched:** the four files of the engine and of the job, the same as in `3caaecd`. The 22 earlier tests are the same and pass.

## Correction after round 10

The case of the auditor passed as he said: the ten runs and the 406 candles right, and one more download at the very end whose signals ended well
without a proof of having read any series. At the first moment allowed it gave PASSED, and three minutes later FAILED.

**The cause was one idea in three places:** a run that started less than 30 minutes ago was not judged. That is right for a run that is still
working, and wrong for one that has ended. Now:

| | Before | Now |
| --- | --- | --- |
| Signals that ended well, and are recent | Their series were not asked for | The 58, at once |
| Download or signals that failed, or with impossible times, and are recent | Said after 30 minutes | Said at once |
| Not ended yet, and nothing wrong so far | Not judged | It waits, up to 30 minutes from the start of the download. **While something waits, the verdict cannot be PASSED** |

**Every branch that could leave out a proof was gone through.** These are the ones left, and why they cannot give a false PASSED:

| What is not judged | Why it is safe |
| --- | --- |
| Something unfinished within its 30 minutes | It blocks PASSED |
| A scheduled run whose 30 minutes are not over | PASSED only exists 30 minutes after the window, when all of them are over |
| Runs before the window, except the one that opens it, and runs after it | They do not count as proof either |
| Signals by hand, not tied to a download | They have to show their 58 series, and fail if they treated a candle |
| Candles that closed after the last scheduled run | None in the owner's window: 18:10 is the last run, the window ends at 20:24, and the next close is at 22:00 |

The general property is tested and not only the case: `test_the_verdict_does_not_depend_on_the_hour` puts 56 faults, one by one and every two of
them, 1,596 cases, and looks at each one 30, 31 and 45 minutes and a day after the window. All fail at the four moments, and the case without
faults passes at all of them. The case of the auditor is in `test_a_recent_run_proves_its_series_like_any_other`, with 0, 1, 57 and 58 series.

**Not touched:** the four files of the engine and of the job, the same as in `3caaecd`. The 28 earlier tests are the same and pass.

## Known limits

- Between a correction and the next run of signals, a few minutes, `signals_today` already says "not verified now", and `signals_at` for those
  minutes does not: the moment of a doubt is written down by the run.
- One failed run inside the 48 hours fails them, even if a later one repairs the data. Another window can then be chosen by hand with
  `--from`, and the document says which one and why it starts there.

- The database refuses to edit or delete a signal, but the owner of the tables could remove that protection.
- No real correction by Binance has been seen. That part rests on tests.
- With the Mac off, the signals of the night are issued in the morning, marked "issued late".
