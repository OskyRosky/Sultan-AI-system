# V2.1 Stage A — Report

- Date: 2026-12-27. Author: Claude (Build). Revision 0.1, **preliminary**
- Scope: criteria A1 to A5 of the [V2.1 record](V2_1_DATA_AND_FEATURES.md), at zero cost
- Delivered: A2. Open: A1, A3, A4, A5. Audit verdicts belong to Oscar and ChatGPT

## Answer

**Can the data D1 needs be obtained and kept for free? Not the ranking history. Prices: not
verified yet.**

| Need | Obtain for free | Keep |
| --- | --- | --- |
| Rankings before 2026, needed for D2's development cases | **No.** By the documentation, the free plan reaches back one year | Not applicable |
| Rankings of 2026: 12 monthly reviews, January to December | Documented as yes; the FAQ disagrees. Not tested | Restricted, even while the plan is active |
| Candles of withdrawn pairs | Expected from Binance's public archive. **Not verified** | No restriction was researched |
| Traded USDT volume | Documented in the same candles. **Not verified** | Same |

The free year holds no development month: D2 reserves 2026 for the first evaluation of
outcomes. Free rankings alone therefore cannot support altcoin research under D1.

## Recommendation, preliminary

**Option 3: pause the altcoin ranking history, and do not pay yet.** Send the seven
questions to CoinMarketCap first.

- One month of Startup is published at USD 95, but the terms require destroying the data at
  the end and restrict storing it before. Paying today would not buy a reproducible archive.
- If CoinMarketCap allows permanent storage in writing, option 2 becomes reasonable: one
  month of Startup, as a separate owner decision.
- Reduced coverage in the meantime means BTC and ETH, to which the ranking does not apply.
  The decision log already warns that an inconclusive result is likely with only those two.
- This can change if A1 shows that prices of withdrawn pairs are not available.

**Deadline: the ranking of 2026-01-04 leaves the free one-year window about 2027-01-04.**

## Criteria

| # | Delivery | Result | Evidence |
| --- | --- | --- | --- |
| A1 | Open | Identity, dates and expected counts are ready. No candle was downloaded | Table below |
| A2 | Done | Seven questions documented; four remain wholly or partly unanswered by CoinMarketCap. No written confirmation | [A2 evidence](../02%20Data%20Platform/stage_a/evidence/A2.md) |
| A3 | Open | No free key was available to the tool, and the provider is blocked from the session | — |
| A4 | Open | V1's half is ready. Position 7 was not downloaded | Table below |
| A5 | Open | This report. It closes when A1 and A4 have results | — |

Why three are open: `api.binance.com`, `data.binance.vision` and `pro-api.coinmarketcap.com`
answer 403 at the session proxy. As the handoff orders, no way around was tried.

## What Oscar runs

In Terminal, on the Mac:

```bash
cd /Users/sultan/Trading/Sultan-AI-system && python3 "V2/02 Data Platform/stage_a/collect.py"
```

It downloads public daily and 4-hour candles for BTCUSDT (seven days) and the pilot pairs,
from two Binance sources, with checksums, into `data/raw/v2_stage_a/`. It needs only Python 3
and curl, waits one minute once, and can be repeated. No account, order or payment.

For A3, before running it: copy `V2/02 Data Platform/.env.example` to `.env` in the same
folder and write the free key after `CMC_PRO_API_KEY=`. The tool then requests one ranking
of 100 assets, documented at one credit. Without the key it does everything else.

Claude then runs `analyze.py`, which writes the A1, A3 and A4 tables.

## A4 so far

Local V1 candles only. The bounds must contain the traded amount, so they already show the
floor passes for this window; they do not replace the raw `Quote asset volume`.

| UTC day | Base volume, BTC (V1) | low x base, USDT | high x base, USDT | close x base, approximation |
| --- | --- | --- | --- | --- |
| 2025-05-26 | 14,649.11593 | 1,591,927,924.60 | 1,617,587,902.03 | 1,603,122,925.49 |
| 2025-05-27 | 21,276.65635 | 2,287,593,111.82 | 2,355,708,837.76 | 2,317,840,006.49 |
| 2025-05-28 | 15,633.78829 | 1,669,210,664.46 | 1,708,533,863.14 | 1,685,037,530.04 |
| 2025-05-29 | 19,834.70116 | 2,089,047,453.42 | 2,159,838,493.59 | 2,094,341,136.81 |
| 2025-05-30 | 23,706.49799 | 2,456,491,028.22 | 2,520,311,765.59 | 2,465,131,572.61 |
| 2025-05-31 | 11,289.35922 | 1,163,577,885.23 | 1,184,253,782.18 | 1,180,775,304.82 |
| 2025-06-01 | 9,709.70006 | 1,007,405,558.38 | 1,027,935,942.38 | 1,025,761,163.76 |
| Mean | 16,585.68843 | 1,752,179,089.45 | 1,796,310,083.81 | 1,767,429,948.57 |

With USDT between 0.95 and 1.05 USD the mean lies between USD 1,665 and 1,886 million, far
above 50 million. This example cannot show the convention mattering; smaller assets can.

## A1 so far

Expected candles are counted from the notices alone, before any download.

| Interval | Listed, UTC | Trading ended, UTC | Expected 4h | Expected 1D |
| --- | --- | --- | --- | --- |
| LUNA, original Terra (now LUNC) | [2020-08-21 10:00](https://medium.com/terra-money/luna-listed-on-binance-3a1717aa9d1e) | [2022-05-13 00:40](https://it.finance.yahoo.com/news/binance-comes-good-threat-delists-032637962.html) | 3,779 | 631 |
| LUNA, Terra 2.0, a different asset | [2022-05-31 06:00](https://tokeninsight.com/zh/news/binance-will-list-terra-2.0-luna-in-the-innovation-zone-on-may-31) | Outside the pilot | — | — |
| FTT, first listing | [2019-12-20 03:00](https://www.binance.com/en/support/articles/360038147271) | [2022-11-15 04:30](https://fxnewsgroup.com/forex-news/cryptocurrency/binance-to-remove-several-ftt-pairs-from-list-of-trading-instruments/) | 6,368 | 1,062 |
| FTT, second listing | [2023-09-22 08:00](https://www.binance.com/en/support/announcement/fe93095a80944d31b42fa7eb2afdb12c) | Open; measured to the last full month | — | — |
| XMR | [2019-03-15 04:00](https://www.binance.com/en-NG/support/announcement/360025316371) | [2024-02-20 03:00](https://www.binance.com/en/support/articles/f73b083ba6834771b07dbe5319917ae5) | 10,818 | 1,804 |
| BCHSV | [2018-11-16 08:00](https://www.coinspeaker.com/binance-bitcoin-cash-abc-bitcoin-cash-sv/amp) | [2019-04-22 10:00](https://www.binance.com/en/support/articles/360026666152) | 943 | 158 |
| MATIC | [2019-04-26 15:00](https://www.coinspeaker.com/binance-results-matic-network-ieo/amp) | [2024-09-10 03:00](https://www.binance.com/en/support/articles/6a6de383727f4659a3050f7982e1620f) | 11,782 | 1,965 |

- The scope left LUNA's end at 00:40 or 00:50. The notice as quoted by Yahoo Finance gives
  00:40 for LUNA/USDT; 00:50 belongs to the UST pairs.
- Trading of old LUNA resumed the same day [against BUSD only](https://decrypt.co/100290/binance-halts-trading-terra-delists-luna-ust), not USDT.
- LUNA, BCHSV and MATIC listing times come from the project or press, not from Binance's own page.

## For O-3, O-4 and O-5, without deciding them

| ID | What is known now |
| --- | --- |
| O-3 | Needs A4 for the field and A3 for its effect on smaller assets |
| O-4 | Binance's public spot archive is described as [candles, trades and aggregate trades](https://gitee.com/maxsys_admin/binance-public-data), with no order book. No free dated source for past spread or supply concentration was found, and the search was limited. BTC and ETH would then stay unverified on those checks |
| O-5 | The ranking returns [tags and platform](https://coinmarketcap.com/api/documentation/pro-api-reference/cryptocurrency/) per asset. Whether the tags separate gold or stock tokens reliably needs A3 |

P-13, how many checks have evidence, cannot be counted until A3 runs.

## Not verified

- Every live Binance and CoinMarketCap response. No market data was downloaded.
- That withdrawn pairs are still in the archive, and that the free key reaches the endpoint.
- Whether old rankings keep assets that are inactive today.
- The collector against the real hosts. It was tested only against a synthetic local server.

## Commands and results

| Command | Result |
| --- | --- |
| `curl https://api.binance.com/api/v3/time` and the other two hosts, from the session | `Received HTTP code 403 from proxy after CONNECT` |
| `python3 -B test_stage_a.py` | 10 tests, OK, on Python 3.10.12 and 3.11.18. Synthetic data only |
| `python -B analyze.py` | A4, A1 and A3: `raw data not present, nothing written` |
| `python3 -B build_status_board.py --check` | Board matches its source documents exactly |
| `python3 -B test_status_board_rules.py`, before any change | 38 PASS, 0 FAIL |
| Same, after V2.1 moved to In progress | **15 PASS, then it stops with `AssertionError`** in "V2.2 authorized with only D1 decided" |
| Same, temporary copy with the phase text adapted | 35 PASS, 3 FAIL: those cases withdraw the authorization while A2 is Done, and the board correctly refuses |
| Same, temporary copy that also reopens A2 in those cases | 38 PASS, 0 FAIL |

The board test looks for the literal text `| D1 | Authorized |`, which the ordered phase
change removed. Every failure comes from the state moving on, not from a broken rule. The test file belongs to General and was not edited.

Versions: Python 3.10.12 and 3.11.18, pandas 3.0.2, pyarrow 24.0.0, curl 7.81.0.

## Limits respected

Nothing paid, no subscription, no support message sent, no key read or requested. V1, its
jobs, PostgreSQL, D2's files, the Memo, the Blueprint and the governance flags were not
changed. No signal, hit, miss, return or profitability was computed. No commit or push.
Baseline: commit `fa63da8`, with only `.claude/` untracked.

## Next

Stopped here. Stage B is not prepared.
