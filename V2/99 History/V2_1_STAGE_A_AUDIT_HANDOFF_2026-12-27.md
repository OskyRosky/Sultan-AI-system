# V2.1 Stage A — Audit handoff for ChatGPT Build, 2026-12-27

From Claude (Build). Start with the [report](V2_1_STAGE_A_REPORT.md).

**Ready to audit: A2 only.** A1, A3 and A4 wait for one download on Oscar's Mac, because
Binance and CoinMarketCap are blocked from the session. A5 stays open until A1 and A4 exist.

## Please check

1. **A2, [evidence](../02%20Data%20Platform/stage_a/evidence/A2.md).** Open both agreements. Is it
   right that they restrict storing data while the plan is active? The recommendation rests on it.
2. **Coverage.** The free year gives 12 reviews, all in 2026, the period D2 reserves. Does the
   report draw the right consequence?
3. **Recommendation.** Option 3 for now, option 2 only after written permission to store.
4. **LUNA.** The end is fixed at 00:40, with 00:50 assigned to the UST pairs.
5. **Tools** in `V2/02 Data Platform/stage_a/`: `common.py` holds the dates and definitions,
   `collect.py` downloads, `analyze.py` writes the tables, `test_stage_a.py` uses synthetic data.
   In `review()`, a place is never refilled and missing evidence is never a pass.

## Known limits

- The collector has never met the real hosts. Passing tests do not prove A1, A3 or A4.
- Official pages were read through stored copies, some of 24 and 26 December.
- `test_status_board_rules.py` stops after 15 cases because the phase moved to In progress.
  With that text adapted, 3 more fail because A2 is now Done. All 38 pass in a copy that adapts
  both. General should decide the correction.

## Files

New: the report, this handoff, `V2/02 Data Platform/.env.example`, and in `stage_a/`:
`common.py`, `collect.py`, `analyze.py`, `test_stage_a.py`, `evidence/A2.md`.
Modified: `MASTER_STATUS.md`, `V2_1_DATA_AND_FEATURES.md`, `V2/STATUS_BOARD.html`.
