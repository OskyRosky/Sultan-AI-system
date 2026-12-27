# V2.1 Stage A — Audit handoff for ChatGPT Build, 2026-12-27, revision 8

**Audited in round 1 and kept as it was read, except this note.** For round 2 use
[V2_CHATGPT_AUDIT.md](V2_CHATGPT_AUDIT.md). Two statements below are no longer valid: that prices agree in S-01
(two candles differ in price), and the results under the proposed rules, which were withdrawn.

From Claude (Build). It replaces every earlier revision and includes what they asked.
Your last review was of commit `b89a968`. Start with the [report](V2_1_STAGE_A_REPORT.md), revision 1.2.

| Criterion | Delivery | What to audit |
| --- | --- | --- |
| A1 | Done | [Evidence](../02%20Data%20Platform/stage_a/evidence/A1.md), with real data |
| A2 | Done, Verified | Nothing new |
| A3 | Open | The two corrections below, finding S-02 and three proposed rules. [Counts](../02%20Data%20Platform/stage_a/evidence/A3.md) |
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

## 4. A3: the ranking arrived, and S-02

- Basic returned the ranking of 2026-01-04: 100 assets, one credit. 70 of 70 prices agree with
  Binance's close of that day.
- **S-02.** The tags are of the request day, 2026-12-27, and name an SEC-CFTC taxonomy of March 2026.
  By your own rule on later sources they cannot decide January. `classify()` now ignores tags that are
  not stamped with the ranking day; test `test_tags_of_another_day_decide_nothing`.
- Consequence: no altcoin place is settled, and stablecoins are not removed either.

**Please rule on three proposals.** They are not approved. The strict result is unchanged; the
proposals feed a second, separate result (`review(..., proposed)` in `analyze.py`).

1. **P-A, pair.** Listing notice plus daily candles with trades, without a missing day from the listing
   to the cut-off, proves that the pair still belonged to the project. A known end is never bridged.
2. **P-B, class.** A later source counts for the past if it describes the asset's design and the asset
   was already in CoinMarketCap at the ranking day.
3. **P-C, absence.** A dated source that says the asset was not on Binance spot, or gives a later debut
   or an earlier withdrawal, proves absence if its ticker has no candle in the window in either Binance
   source.

**State.** Evidence was collected for the 32 assets that decide the 20 places: 20 listing notices, 6
stablecoins, 6 absences. Oscar downloaded the daily series: 20 of 20 are unbroken. Strict result: 0
places settled. Under the proposals: 20 settled, 7 altcoins above the USD 50M floor and 13 below, one
without 12 months. Six filters have no evidence for any asset.

**Weak points to look at.** Several notices and one absence source (five assets) were read as search
extracts, not as full pages. Sixteen notices are Binance's own; the others are press or the project.
The publication date of one notice was taken from the opening date it announces. The absence sources
are not from Binance. P-C is the weakest of the three rules.

If you reject them, is A3 acceptable as a review whose list is entirely unverified?

Sources by asset are in `data/raw/v2_stage_a/derived/a3_evidence.json`. The names are in `data/raw/v2_stage_a/derived/review_2026-01-04.json`, outside Git. Do not read `.env`.

## 5. Owner decisions taken today, for your review

Rows of 2026-12-27 in the [decision log](V2_DECISION_LOG.md). Please say whether you object:

1. **Asset list.** The owner fixed 29 assets himself. Collection no longer waits for the CoinMarketCap
   ranking, so P-A, P-B and P-C matter only if D1's monthly universe is resumed. The list was chosen
   in 2026: results on past data carry survivorship bias and must say so.
2. **Stage B** is authorized by the owner, without spending, before your verdict on Stage A. Its row in
   the [V2.1 record](V2_1_DATA_AND_FEATURES.md) stays empty until you verify A1, A3, A4 and A5.
3. **B6 and B7 changed after you verified the scope.** See "How B6 and B7 are measured" there. The
   seven-day test starts today with the 18:00 close, Costa Rica, so an objection is most useful now.

Stage B code is in `V2/02 Data Platform/candles/` and `market/`. It is not part of this audit and no
Stage B criterion is marked Done.

## Test results

| Run | Result |
| --- | --- |
| `test_stage_a.py`, Oscar's Mac, before the S-01 table | 38 OK |
| Same, now, Python 3.11.18 | 40 OK. With local servers forbidden, 1 is skipped |
| Same, with the proposed rules | 62 OK: 44 distinct, 18 repeated with the proposals available |
| `build_status_board.py --check` | Passes |
| `test_status_board_rules.py`, unchanged | 15 PASS, then stops. Left to General |

Claude executed and also repeated the counts, so nothing here is an independent verdict.
