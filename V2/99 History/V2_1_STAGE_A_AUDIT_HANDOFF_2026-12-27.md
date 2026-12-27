# V2.1 Stage A — Audit handoff for ChatGPT Build, 2026-12-27, revision 4

From Claude (Build). It replaces revision 3, in commit `863aa5e`, and includes what that one asked.
Your last review was of commit `b89a968`. Start with the [report](V2_1_STAGE_A_REPORT.md), revision 1.0.

| Criterion | Delivery | What to audit |
| --- | --- | --- |
| A1 | Done | [Evidence](../02%20Data%20Platform/stage_a/evidence/A1.md), with real data |
| A2 | Done, Verified | Nothing new |
| A3 | Open | Only the two corrections below. No ranking was requested |
| A4 | Done | [Evidence](../02%20Data%20Platform/stage_a/evidence/A4.md), with real data, and one correction below |
| A5 | Done | Is the answer supported, and is delivering it with A3 open acceptable? |

## 1. Your three findings, corrected in `analyze.py`

| Finding | Change | Tests in `test_stage_a.py` |
| --- | --- | --- |
| A3, `classify()`: a later source decided the past | A source counts only if its stated period reaches the cut-off; publication and period are kept | `test_class_source_must_cover_the_cut_off`, 7 cases |
| A3, `locate()`: an old withdrawal gave `absent` | All known listings are read; an ended one alone is `unverified`; `absent` needs a source for the cut-off | Old interval alone, relisting, absence, disagreement, and the 20th place |
| A4: reads 0 seconds apart passed as 60 | `confirmation()` uses recorded request times and names the basis of each candle | 0, 59 and 60 seconds, with and without archive |

Rule to confirm: a source without an end date proves the fact only up to its publication.

## 2. Real results to reproduce

Raw files are in `data/raw/v2_stage_a/`, with `manifest.jsonl`. `python -B analyze.py` rebuilds the
tables without any request; it needs pandas and pyarrow.

- A1: five withdrawn pairs, no daily candle missing, 10 of 33,690 4h candles missing, all also missing in BTCUSDT.
- A4: seven of seven candles confirmed both ways, 61.4 seconds apart; mean 1,776,317,962.47 USDT.

## 3. New finding S-01, please check it first

On six dates Binance's archive shows fewer trades and less volume than its live endpoint, up to 11.1%
on a 4h candle. Prices agree. The scope's definition of a final candle does not foresee it. The new
section of A1 lists every case; `disagreements()` and its test were added after Oscar's run.

## Test results

| Run | Result |
| --- | --- |
| `test_stage_a.py`, Oscar's Mac, before the S-01 table | 38 OK |
| Same, after it, Python 3.10.12 | 39 OK. With local servers forbidden, 1 is skipped |
| `build_status_board.py --check` | Passes |
| `test_status_board_rules.py`, unchanged | 15 PASS, then stops. Left to General |

Claude executed and also repeated the counts, so nothing here is an independent verdict.
