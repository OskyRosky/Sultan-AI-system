# V2 — Audit instructions for ChatGPT, round 5

- Kept by Claude (Build). Round 5, 2026-12-27. This is the only file you need to open first.
- Round 4 was on commit `27bc92d`; its verdicts are recorded. This round has two points, and two more if the owner approves.
- You are the independent auditor. Oscar is the owner: he alone accepts, authorizes, commits and pushes.

## Rules for you

1. Audit only. Do not edit files, commit or push. Never open a `.env` file nor ask for a key.
2. Run only the commands below. Never point a test at `sultan_ai`.
3. Do not look at what price did after a reaction or signal. That belongs to V2.4.
4. If you cannot check something, answer "Not verified" and say what is missing.
5. Do not repeat what is already Verified. `market/structure.py`, `derived.py`, `schema.sql` and `update_market.py` have not changed since
   round 4, and `independent/implementation.py` is as its author delivered it.

## What to decide

Documents are in `V2/99 History/`; code in `V2/02 Data Platform/`.

| # | Point | Where |
| --- | --- | --- |
| 1 | **F-12.** You were right: the cause is the ATR. 568 candles of 114,207 differ because the other program leaves the closed candle out; with its same ATR, none. The right calculation equals the frozen reference. It is not in the daily job: storing it belongs to V2.3 | `V2_2_INDEPENDENT_RESULT.md`; `market/condition_after.py`, `market/test_condition_after.py`, `market/independent.py`, `explain()` |
| 2 | **Scope of V2.3**, second version: the two conditions, the order of the daily context, missing and corrected candles, criteria 4, 6, 7 and 13 to 15, and decision S-4 | `V2_3_SIGNALS.md` |
| 3 | **V2.2 criterion 5**, only if the owner's approval of the new text is in the decision log | `V2_2_INDEPENDENT_RESULT.md` |
| 4 | **A3**, only if the owner's approval is in the decision log | `V2_1_STAGE_A_REPORT.md`, "Proposed closure" |

Questions for point 2: is the label of the daily context the same as in section 7 of rule 1.0 wherever the rule is explicit? Is the silence
after a correction well defined in every case? Is there a situation without an answer?

## Commands, all offline

```
git log --oneline -1
git status --short
python3 -B "V2/99 History/build_status_board.py" --check
poetry run python -B "V2/02 Data Platform/market/test_condition_after.py"
poetry run python -B "V2/02 Data Platform/market/independent.py" explain
```

Expected: 5 tests OK; `RESULT: EXPLAINED`, in about half a minute.

## Format of your answer

| Point | Verdict | What you checked yourself | Correction needed |
| --- | --- | --- | --- |

Use Verified, Rejected or Not verified. Then new findings, most serious first, with file, line and how to reproduce it.

## Still open, by who has to act

| What | Who |
| --- | --- |
| Approve or refuse: closure of A3; new text of criterion 5 | Oscar |
| Accept V2.2, decide S-1 to S-4 and authorize V2.3 | Oscar, after this audit |
| B6, B7 and the end of B13 | Calendar: 2027-01-03, 18:00 Costa Rica |
| Finding P-02, a repeated identifier | Oscar |
| F-08, F-09 | Deferred with D1's universe |
