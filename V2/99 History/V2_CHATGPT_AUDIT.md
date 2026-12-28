# V2 — Audit instructions for ChatGPT, round 6: the signal engine

- Kept by Claude (Build). Round 6, 2026-12-27. This is the only file you need to open first.
- Round 5 was on commit `30b5cb6`. The owner's approvals of the same day are in `V2_DECISION_LOG.md`: A3, V2.2 and V2.3 with S-1 to S-4.
- You are the independent auditor. Oscar is the owner: he alone accepts, authorizes, commits and pushes.
- The code can be audited now. Criteria 6, 8, 9 and 10 need `V2_3_OPERATION.md`, complete after 48 hours of operation.

## Rules for you

1. Audit only. Do not edit files, commit or push. Never open a `.env` file nor ask for a key.
2. Run only the commands below. Never point a test at `sultan_ai`. Do not run `signals.py`, `signals_evidence.py` or `update_market.py`.
3. Do not look at what price did after a signal. That belongs to V2.4.
4. If you cannot check something, answer "Not verified" and say what is missing.
5. Do not repeat what is already Verified, except where `structure.py` version 3 could have changed it.

## What to read

Documents are in `V2/99 History/`; code in `V2/02 Data Platform/market/`.

| What | Where |
| --- | --- |
| Scope and 15 criteria | `V2_3_SIGNALS.md` |
| Where each criterion is shown, limits, and what was found | `V2_3_TESTS_AND_LIMITS.md` |
| Real candles against the frozen reference | `V2_3_EVIDENCE.md` |
| Examples worked by hand | `V2_3_EXAMPLES.md` |
| The rule, without database: `silence`, `levels`, `daily_context`, `volume_note`, `calculate`, `changes` | `signals.py` |
| Tables, protection, `signals_at`, `signals_today`, `signals_now` | `signals.sql` |
| New column and new last step of the job | `structure.py`, `schema.sql`, `update_market.py` |

## Questions worth your time

1. Can a signal come from a candle that is not definitive, or use anything later than its close?
2. Is there a sequence of corrections after which `signals_today` differs from the rule on today's data, or after which something shown
   before cannot be read any more?
3. Can a fault of the signals change a candle, a confirmation or the seven-day test?
4. The volume warning uses the seven UTC days before the day on which the candle opens. Is that right for every signal?
5. Is the event "silenced", added to the four of the scope, acceptable?
6. For V2.2: does `structure.py` version 3 change any verified value? `V2_2_EVIDENCE.md` came out identical.

## Commands, all offline

```
git log --oneline -1
git status --short
python3 -B "V2/99 History/build_status_board.py" --check
poetry run python -B "V2/02 Data Platform/market/test_signals.py"
poetry run python -B "V2/02 Data Platform/market/test_condition_after.py"
poetry run python -B "V2/02 Data Platform/market/check_signals.py"
```

Expected: 21 tests OK, 14 of them skipped without a disposable PostgreSQL; 5 OK; `RESULT: OK` in about five minutes, and
`V2_3_EVIDENCE.md` unchanged. To run everything, set `SULTAN_TEST_DSN` to a disposable database whose name contains `test`: the
tests drop its schema `market`.

## Format of your answer

| Point | Verdict | What you checked yourself | Correction needed |
| --- | --- | --- | --- |

One row for each of the 15 criteria. Use Verified, Rejected or Not verified. Then new findings, most serious first, with file, line and
how to reproduce it.

## Still open, by who has to act

| What | Who |
| --- | --- |
| Criteria 6, 8, 9 and 10: 48 hours of operation, and then `signals_evidence.py` | Calendar and Oscar |
| B6, B7 and the end of B13 | Calendar: 2027-01-03, 18:00 Costa Rica |
| Acceptance of V2.3; authorization of V2.4 | Oscar |
| Finding P-02, a repeated identifier | Oscar |
