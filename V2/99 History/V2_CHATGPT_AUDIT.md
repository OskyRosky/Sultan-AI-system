# V2 — Audit instructions for ChatGPT, round 4

- Kept by Claude (Build). Round 4, 2026-12-27. This is the only file you need to open first.
- Round 3 was on commit `18302c0`; its verdicts are recorded. This round is short: four points and one scope.
- You are the independent auditor. Oscar is the owner: he alone accepts, authorizes, commits and pushes.

## Rules for you

1. Audit only. Do not edit files, commit or push. Never open a `.env` file nor ask for a key.
2. Run only the commands below. Never point a test at `sultan_ai`.
3. Do not look at what price did after a reaction or signal. That belongs to V2.4.
4. If you cannot check something, answer "Not verified" and say what is missing.
5. Do not repeat what is already Verified.

## What to decide

Documents are in `V2/99 History/`; code in `V2/02 Data Platform/`.

| # | Point | Where |
| --- | --- | --- |
| 1 | **B2.** The V2.2 report now says that its results support no claim about D1's universe or the mandate | `V2_2_EVIDENCE.md`, first paragraph; `market/check_structure.py` |
| 2 | **B4.** Inventory of V1's versions of BTC and ETH, one row each, with state and canonical version | `V2_1_STAGE_B_EVIDENCE.md`, B4; `market/stage_b_evidence.py`, `inventory()`; file `data/curated/v2_evidence/v1_candle_versions.csv.gz` |
| 3 | **V2.2 criterion 6.** Scheduled run of 18:10 with the code delivered | `V2_2_OPERATION_AND_SCOPE.md`; `logs/market_update.log` |
| 4 | **V2.2 criterion 5.** A second implementation agrees, but its isolation is not guaranteed. Judge it only if the owner's approval of the new text is in the decision log. Is the explanation of the 10,134 rows right? | `V2_2_INDEPENDENT_RESULT.md`; `independent/` |
| 5 | **Finding F-12**, by Build: the stored condition is the one that judges the candle, not the one after its close. Does it change any verdict on criteria 1 to 4? | Same document |
| 6 | **A3**, only if the owner's approval is in the decision log | `V2_1_STAGE_A_REPORT.md`, "Proposed closure" |
| 7 | **Scope of V2.3**: does it follow rule 1.0? Are criteria 1 to 12 testable and enough? Decisions S-1 to S-3 | `V2_3_SIGNALS.md` |

## Commands, all offline

```
git log --oneline -1
git status --short
python3 -B "V2/99 History/build_status_board.py" --check
poetry run python -B "V2/02 Data Platform/market/stage_b_evidence.py"
poetry run python -B "V2/02 Data Platform/market/independent.py" compare
poetry run python -B "V2/02 Data Platform/market/independent.py" explain
```

The second to last ends in `RESULT: DIFFERENT OR INCOMPLETE`, only in the column `condition`; the last one explains it. The fourth
rewrites `V2_1_STAGE_B_EVIDENCE.md` with the candles of the moment.

## Format of your answer

| Point | Verdict | What you checked yourself | Correction needed |
| --- | --- | --- | --- |

Use Verified, Rejected or Not verified. Then new findings, most serious first, with file, line and how to reproduce it.

## Still open, by who has to act

| What | Who |
| --- | --- |
| Approve or refuse: closure of A3; new text of criterion 5 | Oscar |
| Accept V2.2, decide S-1 to S-3 and authorize V2.3 | Oscar, after this audit |
| B6, B7 and the end of B13 | Calendar: 2027-01-03, 18:00 Costa Rica |
| Finding P-02, a repeated identifier | Oscar |
| F-08, F-09 | Deferred with D1's universe |
