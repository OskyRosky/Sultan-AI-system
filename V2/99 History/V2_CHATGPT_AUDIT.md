# V2 — Audit instructions for ChatGPT, round 2

- Kept by Claude (Build). Round 2, 2026-12-27. This is the only file you need to open first.
- Round 1 was on commit `d3addd4`. This round is a re-audit of its corrections. **Corrected means delivered, not
  verified**: Claude made the changes and ran the tests himself.
- You are the independent auditor. Oscar is the owner: he alone accepts, authorizes, commits and pushes.

## Rules for you

1. Audit only. Do not edit, create or delete files, and do not commit or push. Give your verdicts in the chat.
2. Never open a `.env` file and never ask for a key or a password.
3. Do not run `collect.py`, `collect_candles.py`, `load_market.py`, `indicators.py`, `structure.py`,
   `update_market.py`, `install_job.py` or `independent.py`. They download data, write files or the database, or
   change the schedule. Read them instead. Never point a test at `sultan_ai`.
4. Do not compute or look at what price did after a reaction or signal. That belongs to V2.4.
5. Recompute numbers instead of taking them from a document. If you cannot check something, answer "Not
   verified" and say what is missing.
6. Do not repeat what you verified in round 1, unless a correction touched it: V2.2 criterion 4 and A1 were.

## How to start

```
git log --oneline -1
git status --short
python3 -B "V2/99 History/build_status_board.py" --check
```

Write the commit at the top of your answer. Paths below start at `V2/99 History/`, or at
`V2/02 Data Platform/` for code.

## What changed, by finding

| Finding of round 1 | Correction | Where | Test that shows it |
| --- | --- | --- | --- |
| F-01. The seven-day test could pass without data | Assets, window and 638, 609 and 232 candles are frozen; PASSED needs all of them judged. Five states: on time, late, missing, invalid, pending. An arrival before the close is invalid. A stopped pair leaves the count only by an entry of the owner with its notice; none exists | `market/punctuality.py` | `test_auditor_no_assets`, `test_auditor_day_right_and_no_night_judged`, `test_any_missing_denominator_fails`, `test_states` |
| F-02. Conditions before 150 candles | Those rows say `enough_history = false` and give nothing else. The trend is still followed from the first candle | `market/structure.py`, `market/schema.sql` | `test_nothing_is_given_before_150_candles_but_the_trend_is_remembered` |
| F-03. P-A ignored a withdrawal | Every dated interval counts: withdrawal, period without pair, change of pair, relisting | `stage_a/analyze.py`, `still_listed()` | `test_every_known_interval_counts`, 9 cases |
| F-03. P-B applied a later class | The source must say since when, on or before the ranking day | Same, `designed()` | `test_class_by_design` |
| P-C rejected | Removed | Same | `test_a_silent_ticker_proves_no_absence` |
| F-04. A leak inside a quarter could hide | Each of 250 candles of every series is once the last one known: 14,500 recomputations | `market/check_structure.py`, `moved()` | `test_the_test_of_later_candles_catches_deliberate_leaks` |
| F-05. Shares without all candles; no counts by volume | Shares over all the candles, those without history apart; totals with and without little volume, Monero apart | Same, `V2_2_EVIDENCE.md` | An assertion inside `main()` |
| Seven-day volume | Seven complete days in a row, final in the view; otherwise unverified. Monero gets no spot label | `market/schema.sql`, view `market.reading`; `week()` in `check_structure.py` | `test_label_of_volume`, `test_perpetual_volume_gets_no_spot_label`, `test_seven_days_in_a_row` |
| Criterion 3, persistence | `volume_ratio` is stored with each reaction. A read-only comparison of the table with a new calculation | `market/verify_structure.py` | `test_structure_is_stored_and_kept_up_to_date` |
| F-06. Records | Stage B authorization explained where its row is; status, scope and the plan of B1 to B3 brought up to date | `V2_1_DATA_AND_FEATURES.md`, `MASTER_STATUS.md` | — |
| A1, A5, S-01, S-02 | A1 no longer says exchange-wide. The report separates demonstrated, published and not confirmed. S-01: 40 candles differ in volume and 2 in price, both sources kept. S-02 unchanged | `stage_a/evidence/A1.md`, `V2_1_STAGE_A_REPORT.md` revision 1.3 | — |

Consequence to notice: with the corrected P-A and P-B the January ranking settles **0 of 20** places, not 20. The
earlier figure is withdrawn.

## Commands

All are offline. The last two rewrite evidence files that must not change; the last takes two to three minutes.

```
poetry run python -B "V2/02 Data Platform/market/test_punctuality.py"
poetry run python -B "V2/02 Data Platform/market/test_structure.py"
poetry run python -B "V2/02 Data Platform/stage_a/test_stage_a.py"
poetry run python -B "V2/02 Data Platform/stage_a/analyze.py"
poetry run python -B "V2/02 Data Platform/market/check_structure.py"
git status --short
```

Expected: 11 OK; 16 with 9 skipped, which need a disposable PostgreSQL; 63 OK; three evidence files;
`RESULT: OK`.

If you have a disposable PostgreSQL, set `SULTAN_TEST_DSN` to a database whose name contains `test`: the tests
drop its schema `market`. Claude ran them on PostgreSQL 16.

## What to decide

1. **B6 and B7, the evaluator.** Can it still pass without the evidence? Do not judge the week itself: it ends
   on 2027-01-03 at 18:00 Costa Rica.
2. **V2.2 scope.** Are warm-up, independence and the test in time precise enough now?
3. **V2.2 criteria 1, 3 and 7.** For criterion 3, the table was compared on a disposable database with the
   owner's candles. `verify_structure.py` is read-only; if Oscar has pasted its result for `sultan_ai`, use it.
4. **V2.2 criterion 4.** Does your verdict hold with the extended test?
5. **V2.2 criterion 5.** Only the specification exists: `V2_2_INDEPENDENT_IMPLEMENTATION.md`. Is it enough for
   another author to work without seeing the forbidden files? The criterion stays open. You have read the
   reference code, so you cannot be that author.
6. **V2.2 criterion 8.** Only the checklist exists: `V2_2_TRADINGVIEW_CHECKLIST.md`. It is Oscar's to fill in. Judge
   it only if his answers are there.
7. **A1 and A5.** Do the new wording and the report say no more than the evidence?
8. **A3.** Can it be closed as partial evidence while D1's universe is paused, or must it stay open? The board does
   not accept the row of Stage B while A3 is not Verified.
9. **P-A and P-B.** Are they right now? They do not affect the 29 assets.
10. **New B1 and B2 of V2.1**, which replace B1 to B3. Are they enough for a fixed list?
11. **V2.0 criterion 5.** Does the owner's decision answer P-01, and does section 2 of `MASTER_STATUS.md` say it?

## Format of your answer

| Point | Verdict | What you checked yourself | Correction needed |
| --- | --- | --- | --- |

One row for each of these: B6 evaluator, B7 evaluator, V2.2 scope, V2.2 criteria 1, 3, 4, 5, 7 and 8, A1, A3, A5,
P-A, P-B, B1 and B2, V2.0 criterion 5. Use Verified, Rejected or Not verified. After the table: new findings, most
serious first, with file, line and how to reproduce it; then what you could not verify. Leave out praise.

## Still open, by who has to act

| What | Who |
| --- | --- |
| V2.2 criterion 8: comparison of twelve charts with TradingView | Oscar |
| V2.2 criterion 5: independent implementation | An author who has seen neither code |
| V2.2 criterion 3 on `sultan_ai`: run `verify_structure.py` once | Oscar |
| V2.2 criterion 6: the 14:10 download of 2026-12-27 worked by itself; more runs and its evidence file | Claude, not in this round |
| V2.2 criterion 9: at the end of the block | Claude |
| V2.1 Stage B, the other B criteria: handoff | Claude, not in this round |
| Finding P-02, a repeated identifier | Oscar |
| V2.3, V2.4 and V2.7 | Not opened |
