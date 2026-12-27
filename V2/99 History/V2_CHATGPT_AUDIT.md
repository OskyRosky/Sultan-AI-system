# V2 — Audit instructions for ChatGPT

- Kept by Claude (Build). Round 1, 2026-12-27. This is the only file you need to open first; it points to
  the others.
- You are the independent auditor. Claude built the work and also ran its checks, so none of his results
  counts as a verdict. Oscar is the owner: he alone accepts, authorizes, commits and pushes.

## Rules for you

1. Audit only. Do not edit, create or delete files, and do not commit or push. Give your verdicts in the
   chat; Oscar relays them and Claude records them.
2. Never open a `.env` file and never ask for a key or a password.
3. Do not run these: `collect.py`, `collect_candles.py`, `load_market.py`, `indicators.py`, `structure.py`,
   `update_market.py`, `install_job.py`. They download data, write to Oscar's database or change his
   schedule. Read them instead.
4. Do not compute or look at what price did after a reaction or signal. That belongs to V2.4, and 2026 is
   reserved.
5. Do not take a number from a document as proof. Recompute it, or say that you could not.
6. If you cannot check something, answer "Not verified" and say what is missing. Do not guess.

## How to start

From the repository root, on Oscar's Mac:

```
git log --oneline -1
git status --short
python3 -B "V2/99 History/build_status_board.py" --check
```

Write the commit you audited at the top of your answer. For context, read only section 9 of
`MASTER_STATUS.md` and the rows of 2026-12-27 in `V2_DECISION_LOG.md`.

## Audits of this round

Paths start at `V2/99 History/` unless they say otherwise. Recommended order: 4, 5, 6, 1, 2, 3. The
seven-day test starts today at 18:00 Costa Rica, so an objection to number 4 is most useful before then.

### 1. V2.1 Stage A: criteria A1, A3, A4 and A5

- **Read:** `V2_1_STAGE_A_AUDIT_HANDOFF_2026-12-27.md` (revision 8), sections 1, 2 and 4;
  `V2_1_STAGE_A_REPORT.md`; the criteria in `V2_1_DATA_AND_FEATURES.md`;
  `V2/02 Data Platform/stage_a/evidence/A1.md`, `A3.md` and `A4.md`.
- **Run:** the first is offline; the second reads stored files and rewrites the evidence, which must not change.

```
poetry run python -B "V2/02 Data Platform/stage_a/test_stage_a.py"
poetry run python -B "V2/02 Data Platform/stage_a/analyze.py"
git status --short
```

- **Decide:**
  - A1: are the five withdrawn pairs reported with identity, dates, sources and every missing stretch?
  - A3: delivered as Open. Is it acceptable now, and as what: the strict review, the one with the
    proposed rules, or neither?
  - A4: is the seven-day example of BTCUSDT right, and was your finding on the two reads corrected?
  - A5: do the results support the answer of the report?

### 2. Findings S-01 and S-02

- **Read:** the same handoff, sections 3 and 4.
- **Decide:**
  - S-01: Binance's archive and its live endpoint give different volume on six dates. Is the finding
    right, and which source should rule? Stage B uses the live endpoint today.
  - S-02: CoinMarketCap's tags are of the request day, not of January. Is it right that they decide nothing?

### 3. Proposed rules P-A, P-B and P-C

- **Read:** the same handoff, section 4; the comment above `REMOVED` in
  `V2/02 Data Platform/stage_a/analyze.py`.
- **Decide:** accept, reject or correct each one. They now matter only if D1's monthly universe is resumed.

### 4. Owner decisions of 2026-12-27

- **Read:** the same handoff, section 5; "How B6 and B7 are measured" in `V2_1_DATA_AND_FEATURES.md`; the
  header of `V2/02 Data Platform/market/punctuality.py`.
- **Run:** `poetry run python -B "V2/02 Data Platform/market/test_punctuality.py"`
- **Decide:** these are the owner's to take. Say whether you object, and why, to:
  - the fixed list of 29 assets, with survivorship bias stated in every result on past data;
  - building Stage B and V2.2 before your verdict;
  - measuring B6 and B7 with the hours in which the owner's Mac is on.

### 5. V2.2: scope and its nine criteria

- **Read:** `V2_2_STRUCTURE_ZONES_VOLUME.md`; rule 1.0, sections 1 to 3, in `V2_D2_RULE_1_0.md`.
- **Decide:** do the criteria cover what this block must deliver? Is one missing, impossible to check or
  too weak? Does anything in the scope change the frozen rule?

### 6. V2.2: criteria 1 to 4, 7 and 8, and criterion 5

- **Read:** `V2_2_EVIDENCE.md`; the execution log of `V2_2_STRUCTURE_ZONES_VOLUME.md`;
  `V2/02 Data Platform/market/structure.py` against section 1 of rule 1.0;
  `V2/02 Data Platform/market/check_structure.py`. Open `V2_2_VISUAL_REVIEW.html` in a browser.
- **Run:** the second takes about two minutes and rewrites `V2_2_EVIDENCE.md`, which must not change.

```
poetry run python -B "V2/02 Data Platform/market/test_structure.py"
poetry run python -B "V2/02 Data Platform/market/check_structure.py"
git status --short
```

  Seven tests are skipped: they need a disposable PostgreSQL. Never point them at `sultan_ai`.
- **Decide:**
  - 1, 2 and 3: does the code do what the text of the rule says? Agreeing with the reference is not
    enough if both share a mistake. Work out at least one zone and one broken trend by hand.
  - 4: is the test able to see a use of later candles? Try to find a path that it would miss.
  - 5: the criterion asks for an implementation written from the text of the rule. The author of
    `structure.py` had read the reference code before. Does it count, or is a separate one needed?
  - 7: is the report complete, with first usable date, shares, reactions and labels?
  - 8: the owner approved the 24 charts as a whole, without answering one by one and without saying that
    he compared them with TradingView. Is that enough?

## Format of your answer

One table, one row per point. Do not group several criteria in one verdict.

| Point | Verdict | What you checked yourself | Correction needed |
| --- | --- | --- | --- |
| A1 | Verified, Rejected or Not verified | | |
| A3 | | | |
| A4 | | | |
| A5 | | | |
| S-01 | Confirmed or Not confirmed, and the source that rules | | |
| S-02 | Confirmed or Not confirmed | | |
| P-A, P-B, P-C, one row each | Accept, Reject or Correct | | |
| Decisions: list, building first, B6 and B7, one row each | No objection or Objection | | |
| V2.2 scope | Verified or Rejected | | |
| V2.2 criteria 1, 2, 3, 4, 5, 7 and 8, one row each | Verified, Rejected or Not verified | | |

After the table: new findings, most serious first, each with file, line and how to reproduce it; then the
points that you could not verify. Leave out praise and summaries.

## Not in this round

Do not audit these yet. Claude moves them up when their evidence exists.

| What | Ready when |
| --- | --- |
| V2.2 criteria 6 and 9 | After the automatic downloads of 2026-12-27 |
| V2.1 Stage B, B1 to B14 except B6 and B7: database, download, final candles, indicators | Claude maps the work to the criteria and writes the handoff |
| V2.1 Stage B, B6 and B7: seven-day test | After 2027-01-03 18:00 Costa Rica |
| V2.0 criteria 5 and 6: when V2 closes, and the repeated identifier | The owner decides P-01 and P-02 |
| V2.3, signal rules: scope, then result | The owner approves the plan |
| V2.4, measurement of signals: scope, then result | V2.3 is accepted |
| V2.7, web: scope, then result | The owner sets its scope |
