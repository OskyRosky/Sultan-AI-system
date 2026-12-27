# V2 — Audit instructions for ChatGPT, round 3

- Kept by Claude (Build). Round 3, 2026-12-27. This is the only file you need to open first.
- Round 2 was on commit `44dee50`. **Corrected means delivered, not verified.**
- You are the independent auditor. Oscar is the owner: he alone accepts, authorizes, commits and pushes.

## Rules for you

1. Audit only. Do not edit, create or delete files, and do not commit or push. Give your verdicts in the chat.
2. Never open a `.env` file and never ask for a key or a password.
3. Do not run `collect.py`, `collect_candles.py`, `load_market.py`, `indicators.py`, `structure.py`,
   `update_market.py`, `install_job.py`, `independent.py` or `database_evidence.py`. Read them. Never point a test at
   `sultan_ai`.
4. Do not compute or look at what price did after a reaction or signal. That belongs to V2.4.
5. If you cannot check something, answer "Not verified" and say what is missing.
6. Do not repeat what you already verified, unless a correction below touched it.

## First, one thing missing from round 2

Only your summary reached the record. **Please give the verdict per criterion of round 2 again, in the table at the end.** Without
it the records still show V2.2 criteria 1 and 7 as Rejected, and its phase as Returned.

## What changed

Paths start at `V2/02 Data Platform/market/` for code and at `V2/99 History/` for documents.

| Finding | Correction | Where | Test |
| --- | --- | --- | --- |
| F-07. Candles without second read fed readings | The job confirms first. A result stops at the last candle whose whole past is confirmed. Views `structure_final` and `indicators_final` are the only source allowed for signals; `reading` and `latest` say how many candles wait | `derived.py`, `update_market.py`, `schema.sql`, `verify_structure.py` | `test_nothing_is_calculated_before_the_second_read`, `test_a_new_candle_waits_for_its_second_read`, `test_a_correction_hides_the_series_until_it_is_confirmed_and_calculated_again`, `test_second_read_fails_and_the_next_run_repairs_it` |
| F-10. Closure of A3 | Text proposed. **Not approved unless the decision log says so** | `V2_1_STAGE_A_REPORT.md`, "Proposed closure" | — |
| F-11. Volume | No traded amount is shown unless the seven days are complete and final | `schema.sql`, view `reading` | `test_label_of_volume` |
| F-11. Inputs | The twelve fingerprints are fixed in the code; nothing is compared with other inputs | `independent.py` | `test_independent.py` |
| F-08, F-09 | Deferred by the owner with D1's universe | Decision log | — |

New for V2.2: criteria 6 and 9, `V2_2_OPERATION_AND_SCOPE.md`. New for V2.1 Stage B: the table "Stage B: where each piece
of evidence is" in `V2_1_DATA_AND_FEATURES.md`.

## Commands, all offline

```
git log --oneline -1
git status --short
python3 -B "V2/99 History/build_status_board.py" --check
poetry run python -B "V2/02 Data Platform/market/test_structure.py"
poetry run python -B "V2/02 Data Platform/market/test_indicators.py"
poetry run python -B "V2/02 Data Platform/market/test_update.py"
poetry run python -B "V2/02 Data Platform/market/test_market.py"
poetry run python -B "V2/02 Data Platform/market/test_independent.py"
poetry run python -B "V2/02 Data Platform/market/stage_b_evidence.py"
```

The tests end in OK: 20, 15, 13, 9 and 3. Without a disposable PostgreSQL, 13, 9, 13 and 12 of the first four are skipped.
Set `SULTAN_TEST_DSN` to a database whose name contains `test`; the tests drop its schema `market`. The last command rewrites
`V2_1_STAGE_B_EVIDENCE.md`: its counts and set fingerprint grow with each download, its conclusions must not change.

## What to decide

1. **F-07.** Can a candle without second read, or one that rests on it, still reach a definitive reading? Does the
   correction change a result that you verified (criteria 1 to 4)?
2. **F-11.** Both parts.
3. **V2.2 criteria 6 and 9.** For 6, use the 18:10 run and `V2_1_STAGE_B_DATABASE.md` if they are there; if not, Not verified.
4. **V2.2 criterion 3**, if Oscar gives you the output of `verify_structure.py`.
5. **V2.2 criterion 5.** Is the brief `V2_2_CLEAN_ROOM_BRIEF.md` enough, and free of hints? The criterion itself stays
   open until there is another implementation. You have read the reference, so you cannot write it.
6. **V2.2 criterion 8.** The owner withdrew the comparison with TradingView. Judge the new text and his recorded approval.
7. **A3**, only if the owner's approval is in the decision log: does the text say no more than the evidence?
8. **B1, B2, B4, B5 and B8 to B14.** B6, B7 and part of B13 wait for 2027-01-03.

## Format of your answer

| Point | Verdict | What you checked yourself | Correction needed |
| --- | --- | --- | --- |

One row per criterion: V2.2 scope and 1 to 9; A3; B1, B2, B4, B5, B8 to B14; F-07 and F-11. Use Verified, Rejected or Not
verified. Then new findings, most serious first, with file, line and how to reproduce it. Leave out praise.

## Still open, by who has to act

| What | Who |
| --- | --- |
| Approve or refuse the closure of A3 | Oscar |
| Run the database evidence and `verify_structure.py` on `sultan_ai` | Oscar |
| V2.2 criterion 5: independent implementation from the package | An author who has seen neither code |
| B6, B7 and the end of B13 | Calendar: 2027-01-03, 18:00 Costa Rica |
| Finding P-02, a repeated identifier | Oscar |
| F-08, F-09 | Deferred with D1's universe |
| V2.3, V2.4 and V2.7 | Not opened |
