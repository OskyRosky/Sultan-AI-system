# V2 — Audit instructions for ChatGPT, round 8: the evaluator of the 48 hours

- Kept by Claude (Build). Round 8, 2026-12-27. This is the only file you need to open first.
- Round 7 was on commit `3caaecd`; its verdicts are recorded in `V2_3_SIGNALS.md`. This round has one correction.
- You are the independent auditor. Oscar is the owner: he alone accepts, authorizes, commits and pushes.

## Rules for you

1. Audit only. Do not edit files, commit or push. Never open a `.env` file nor ask for a key.
2. Run only the commands below. Never point a test at `sultan_ai`. Do not run `signals.py`, `signals_evidence.py` or `update_market.py`.
3. Do not look at what price did after a signal. That belongs to V2.4.
4. If you cannot check something, answer "Not verified" and say what is missing.
5. Do not repeat what is Verified: 1, 2, 4, 5, 11, 12 and 13. The engine is the one of `3caaecd`:
   `git diff 3caaecd -- "V2/02 Data Platform/market/signals.py" "V2/02 Data Platform/market/signals.sql" "V2/02 Data Platform/market/structure.py" "V2/02 Data Platform/market/update_market.py"` gives nothing.

## What to decide now

**Criterion 9, the evaluator.** `market/validation.py`, functions `unsound` and `judge`; tests in `market/test_validation.py`.

| Your case | Now | Test |
| --- | --- | --- |
| Signals 22 hours after the window | FAILED | `test_signals_long_after_the_window` |
| Signals without a time of ending | FAILED | `test_signals_without_an_end` |
| Signals before their download | FAILED | `test_signals_before_their_download` |

It also rejects ends before starts, times in the future, a second run of signals for one download, more than ten minutes between both, and a
first run that is not sound. One earlier test had an impossible time in its own data and was corrected; it is explained in
`V2_3_TESTS_AND_LIMITS.md`, "Correction after round 7".

Is there still a history of runs without the proof that criterion 9 asks for that gives PASSED?

```
git log --oneline -1
git status --short
python3 -B "V2/99 History/build_status_board.py" --check
poetry run python -B "V2/02 Data Platform/market/test_validation.py"
```

Expected: 17 OK.

## What to decide with the evidence, after 2026-12-29 at 20:54 Costa Rica

`V2_3_OPERATION.md`, written by `signals_evidence.py` on the owner's Mac. **If it is not there, or says NOT COMPLETE, answer Not verified.**

| Criteria | What to look at |
| --- | --- |
| 9 | Verdict, the ten scheduled runs, and the first run |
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
| The 48 hours end on 2026-12-29 at 20:24 Costa Rica; then `signals_evidence.py` | Calendar and Oscar |
| B6, B7 and the end of B13 | Calendar: 2027-01-03, 18:00 Costa Rica |
| Acceptance of V2.3; authorization of V2.4 | Oscar |
| Finding P-02, a repeated identifier | Oscar |
