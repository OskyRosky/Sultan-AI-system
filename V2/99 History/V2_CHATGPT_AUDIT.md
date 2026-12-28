# V2 — Audit instructions for ChatGPT, round 7: corrections of the signal engine

- Kept by Claude (Build). Round 7, 2026-12-27. This is the only file you need to open first.
- Round 6 was on commit `7b1bc9f`; its 15 verdicts are recorded in `V2_3_SIGNALS.md`.
- You are the independent auditor. Oscar is the owner: he alone accepts, authorizes, commits and pushes.

## Rules for you

1. Audit only. Do not edit files, commit or push. Never open a `.env` file nor ask for a key.
2. Run only the commands below. Never point a test at `sultan_ai`. Do not run `signals.py`, `signals_evidence.py` or `update_market.py`.
3. Do not look at what price did after a signal. That belongs to V2.4.
4. If you cannot check something, answer "Not verified" and say what is missing.
5. Do not repeat what is Verified: 1, 2, 4, 5, 12 and 13. The functions of the rule, from `silence` to `calculate` in `signals.py`, have no change.

## What changed

Documents are in `V2/99 History/`; code in `V2/02 Data Platform/market/`.

| Your finding | Criteria | Correction | Where |
| --- | --- | --- | --- |
| A signal of before looked valid after a correction | 8, 15 | What is shown is checked against the candles at the moment of reading. A candle without second read, or with one later than the calculation, puts in doubt what rests on it | `signals.sql`: `signal_inputs`, `signal_validity_now`, `signals_shown`, `signals_today`, `signals_now` |
| Context and volume kept labels that had lost their confirmation | 7, 14, 15 | Recorded, shown now and shown then are three things. The label reads unavailable or unverified at once, and comes back when it can be verified | The same; `signals.py`: `note_inputs`, `note_validity`; `signal_validity`, `signals_at` |
| The 48 hours could pass by time | 9 | It asks for every scheduled run, the tie between download and signals, each candle and each series. No activity fails | `validation.py`, `test_validation.py`; `for_run` and `signal_work` |
| Breakdown by volume | 11 | Asset, timeframe, side, year and volume, for the three states | `V2_3_EVIDENCE.md`, last section; `V2_3_EVIDENCE_COUNTS.csv` |

The meaning is in `V2_3_SIGNALS.md`, "Recorded, verified and in doubt", and the cases worked by hand in `V2_3_EXAMPLES.md`, section 6.

## Questions worth your time

1. Is there still a sequence in which `signals_today` or `signals_now` shows as valid something that rests on a candle corrected or not confirmed?
   Try it between any two steps of the job: saved, second read, structure, signals.
2. The marks compare the second read of a candle with the latest one that the calculation saw. Can a correction slip under them?
3. Can `validation.judge` pass without a proof that criterion 9 asks for?
4. Is it right that a daily candle in doubt leaves the 4h signal valid and only takes away its context or volume?
5. Was anything recorded lost or changed?

## Commands, all offline

```
git log --oneline -1
git status --short
python3 -B "V2/99 History/build_status_board.py" --check
poetry run python -B "V2/02 Data Platform/market/test_validation.py"
poetry run python -B "V2/02 Data Platform/market/test_signals.py"
poetry run python -B "V2/02 Data Platform/market/check_signals.py"
```

Expected: 12 OK; 26 OK, 19 of them skipped without a disposable PostgreSQL; `RESULT: OK` in about five minutes, with
`V2_3_EVIDENCE.md` and its counts unchanged. The corrections are tested in the skipped ones: to run them, set `SULTAN_TEST_DSN` to a
disposable database whose name contains `test`. The tests drop its schema `market`.

## Format of your answer

| Point | Verdict | What you checked yourself | Correction needed |
| --- | --- | --- | --- |

One row for each of 3, 6, 7, 8, 9, 10, 11, 14 and 15. Use Verified, Rejected or Not verified. For 9, judge the evaluator apart from the 48 hours
themselves. Then new findings, most serious first, with file, line and how to reproduce it.

## Still open, by who has to act

| What | Who |
| --- | --- |
| 48 hours of operation with version 2, and then `signals_evidence.py`: criteria 3, 6, 8, 9 and 10 | Calendar and Oscar |
| B6, B7 and the end of B13 | Calendar: 2027-01-03, 18:00 Costa Rica |
| Acceptance of V2.3; authorization of V2.4 | Oscar |
| Finding P-02, a repeated identifier | Oscar |
