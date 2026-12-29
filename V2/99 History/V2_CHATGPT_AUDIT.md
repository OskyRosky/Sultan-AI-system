# V2 — Audit instructions for ChatGPT, round 12: final audit of the signal engine, and two scopes

- Kept by Claude (Build). Round 12. This is the only file you need to open first.
- Round 11 was on commit `0c0e99d`: 31 tests and no further correction. The code has not changed since.
- **Part 3, the scopes, can be audited now.** Part 2 needs `V2_3_OPERATION.md` with the 48 hours: 2026-12-30, after 9:40 Costa Rica.
- You are the independent auditor. Oscar is the owner: he alone accepts, authorizes, commits and pushes.

## Rules for you

1. Audit only. Do not edit files, commit or push. Never open a `.env` file nor ask for a key.
2. Run only the commands below. Never point a test at `sultan_ai`. Do not run `signals.py`, `signals_evidence.py` or `update_market.py`.
3. Do not look at what price did after a signal. That belongs to V2.4.
4. If you cannot check something, answer "Not verified" and say what is missing.
5. Do not repeat what is Verified: 1, 2, 4, 5, 11, 12 and 13. The engine is the one of `3caaecd`:
   `git diff 3caaecd -- "V2/02 Data Platform/market/signals.py" "V2/02 Data Platform/market/signals.sql" "V2/02 Data Platform/market/structure.py" "V2/02 Data Platform/market/update_market.py"` gives nothing.

## 1. The evaluator of criterion 9

Nothing to repeat, unless `git diff 0c0e99d -- "V2/02 Data Platform"` gives something.

## 2. The other criteria, with the evidence

`V2_3_OPERATION.md`, written by `signals_evidence.py` on the owner's Mac. **If it is not there, or says NOT COMPLETE, answer Not verified.**

| Criteria | What to look at |
| --- | --- |
| 9 | The window: the first one failed, and the owner approved another from run 10; see the execution log of `V2_3_SIGNALS.md` and the decision log. Verdict, the ten scheduled runs, the first run, and 406 of 406 candles |
| 3, 6 | The record against a calculation from zero, and the protection of its tables |
| 7, 8, 14 | What can be verified now, and the state of the 58 series |
| 10 | Every download ended well with the signals behind it |
| 15 | Only tests: Binance has not corrected any candle yet. They need a disposable PostgreSQL: `SULTAN_TEST_DSN`, with a database whose name contains `test`, and `test_signals.py`, 26 OK. The tests drop its schema `market` |

## 3. The scopes of V2.4 and V2.7, documents only

`V2_4_EVALUATION.md`. No outcome has been calculated.

1. Does it follow sections 2 to 5 of rule 1.0, and does it add anything that contradicts them?
2. Decisions E-1 to E-5: is something that could change the answer still open? Would you choose another group for the verdicts?
3. Is the reserve of 2026 protected as far as it can be, and is what was already seen said honestly?
4. Are the 14 criteria testable, and does the sequence prevent looking before the registration?
5. The counts and detectable differences: can you reproduce them with `research_cases`, `band_of` and `merge_bands` of the reference?

`V2_7_WEB.md`. Is there a way in which the page could show as valid something that is not, or an outcome of 2026 before its opening?

## Format of your answer

| Point | Verdict | What you checked yourself | Correction needed |
| --- | --- | --- | --- |

Use Verified, Rejected or Not verified. Then new findings, most serious first, with file, line and how to reproduce it.

## Still open, by who has to act

| What | Who |
| --- | --- |
| The 48 hours end on 2026-12-30 at 9:09 Costa Rica; `signals_evidence.py --from 10` after 9:40 | Calendar and Oscar |
| Decisions E-1 to E-5 and W-1 to W-4 | Oscar |
| B6, B7 and the end of B13 | Calendar: 2027-01-03, 18:00 Costa Rica |
| Acceptance of V2.3; authorization of V2.4 and of V2.7 | Oscar |
| Finding P-02, a repeated identifier | Oscar |
