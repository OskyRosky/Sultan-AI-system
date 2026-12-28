# V2 — Audit instructions for ChatGPT, round 11: final audit of the signal engine

- Kept by Claude (Build). Round 11. This is the only file you need to open first. **For 2026-12-30**, when `V2_3_OPERATION.md` has the
  48 hours. The owner generates it that morning, as you recommended.
- Round 10 was on commit `1c5c6af`; its verdicts are recorded in `V2_3_SIGNALS.md`. After it, one correction in the evaluator.
- You are the independent auditor. Oscar is the owner: he alone accepts, authorizes, commits and pushes.

## Rules for you

1. Audit only. Do not edit files, commit or push. Never open a `.env` file nor ask for a key.
2. Run only the commands below. Never point a test at `sultan_ai`. Do not run `signals.py`, `signals_evidence.py` or `update_market.py`.
3. Do not look at what price did after a signal. That belongs to V2.4.
4. If you cannot check something, answer "Not verified" and say what is missing.
5. Do not repeat what is Verified: 1, 2, 4, 5, 11, 12 and 13. The engine is the one of `3caaecd`:
   `git diff 3caaecd -- "V2/02 Data Platform/market/signals.py" "V2/02 Data Platform/market/signals.sql" "V2/02 Data Platform/market/structure.py" "V2/02 Data Platform/market/update_market.py"` gives nothing.

## 1. The evaluator of criterion 9

`market/validation.py`, functions `unsound` and `judge`; tests in `market/test_validation.py`.

| Case | Now | Test |
| --- | --- | --- |
| Yours of round 10: a run at the very end that ended well, without proof of its series, at the first moment allowed | FAILED, also with 57 of 58. With 58, PASSED | `test_a_recent_run_proves_its_series_like_any_other` |
| 56 faults, one by one and every two of them, at four moments | FAILED at the four | `test_the_verdict_does_not_depend_on_the_hour` |
| What is wrong and has just happened; what has not ended | Said at once; waits, and blocks PASSED | `test_what_is_known_to_be_wrong_is_said_at_once` |

The branches that still leave something out, and why none can give a false PASSED, are in `V2_3_TESTS_AND_LIMITS.md`, "Correction after round 10".

Is there still a history of runs without the proof that criterion 9 asks for that gives PASSED?

```
git log --oneline -1
git status --short
python3 -B "V2/99 History/build_status_board.py" --check
poetry run python -B "V2/02 Data Platform/market/test_validation.py"
```

Expected: 31 OK, in about ten seconds.

## 2. The other criteria, with the evidence

`V2_3_OPERATION.md`, written by `signals_evidence.py` on the owner's Mac. **If it is not there, or says NOT COMPLETE, answer Not verified.**

| Criteria | What to look at |
| --- | --- |
| 9 | Verdict, the ten scheduled runs, the first run, and 406 of 406 candles |
| 3, 6 | The record against a calculation from zero, and the protection of its tables |
| 7, 8, 14 | What can be verified now, and the state of the 58 series |
| 10 | Every download ended well with the signals behind it |
| 15 | Only tests: Binance has not corrected any candle yet. They need a disposable PostgreSQL: `SULTAN_TEST_DSN`, with a database whose name contains `test`, and `test_signals.py`, 26 OK. The tests drop its schema `market` |

## Format of your answer

| Point | Verdict | What you checked yourself | Correction needed |
| --- | --- | --- | --- |

Use Verified, Rejected or Not verified. Then new findings, most serious first, with file, line and how to reproduce it.

## Still open, by who has to act

| What | Who |
| --- | --- |
| The 48 hours end on 2026-12-29 at 20:24 Costa Rica; `signals_evidence.py` on the 30th in the morning | Calendar and Oscar |
| B6, B7 and the end of B13 | Calendar: 2027-01-03, 18:00 Costa Rica |
| Acceptance of V2.3; authorization of V2.4 | Oscar |
| Finding P-02, a repeated identifier | Oscar |
