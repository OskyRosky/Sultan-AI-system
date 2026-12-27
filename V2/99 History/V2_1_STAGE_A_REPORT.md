# V2.1 Stage A — Report

- Date: 2026-12-27. Author: Claude (Build). Revision 1.0, delivered for audit
- Scope: criteria A1 to A5 of the [V2.1 record](V2_1_DATA_AND_FEATURES.md), at zero cost
- A2 verified by ChatGPT. A1, A4 and A5 delivered, audit pending. **A3 open**

## Answer

**Prices and volume: yes, free, including withdrawn pairs. Ranking history: not for free, and
nothing authorizes keeping it.**

| Need | Obtain for free | Keep |
| --- | --- | --- |
| Candles of withdrawn pairs | **Yes.** All five pilots, 4h and 1D, from Binance's public archive | Binance's terms were not reviewed |
| Traded USDT volume | **Yes.** Seven of seven days, equal in two live reads and the archive | Same |
| Rankings of 2026 | **Unknown.** Published as available on Basic; the FAQ disagrees; never requested | No permission confirmed |
| Rankings before 2026 | Outside the published free window of one year | Same |

The free window holds 12 monthly reviews, all in 2026, the year D2 reserves. It covers no
development month.

## Recommendation

**Option 3: pause the altcoin ranking history and do not pay yet.** Prices are no longer the
obstacle; the ranking and the right to keep it are.

- Send the seven questions of A2 to CoinMarketCap. If it allows permanent storage in writing,
  option 2 becomes reasonable: one month of Startup, published at USD 95, as a separate decision.
- Meanwhile coverage means BTC and ETH, to which the ranking does not apply. The decision log
  warns that an inconclusive result is likely with only those two.

**Deadline: the ranking of 2026-01-04 leaves the free window about 2027-01-04.**

## A1: withdrawn pairs

| Interval | 4h, obtained of expected | 1D, obtained of expected |
| --- | --- | --- |
| LUNA, original Terra | 3,779 of 3,779 | 631 of 631 |
| FTT, first listing | 6,367 of 6,368 | 1,062 of 1,062 |
| XMR | 10,814 of 10,818 | 1,804 of 1,804 |
| BCHSV | 942 of 943 | 158 of 158 |
| MATIC | 11,778 of 11,782 | 1,965 of 1,965 |

- Expected counts come from the listing and withdrawal notices, not from the download.
- The 10 missing 4h candles are missing in BTCUSDT too, at the same times. No daily candle is missing.
- Original LUNA and Terra 2.0 are separate: 108 whole 4h candles between them, none with trades.
- The FTT hole is visible: 310 whole days between its two listings, none with trades.
- The candle in which trading stopped is present and marked partial in the five cases.

Full tables, sources and missing stretches: [A1 evidence](../02%20Data%20Platform/stage_a/evidence/A1.md).

### Finding S-01: Binance's two sources disagree on volume

On six dates, 2019-12-04, 2020-10-27, 2021-01-11, 2021-01-21, 2021-12-24 and 2021-12-27, the
archive shows fewer trades and less volume than the live endpoint. The four dates of 2021 affect the
four pilot pairs then listed; the other two affect only XMR and MATIC. The largest difference is 11.1% of quote volume (MATIC, 4h, 2021-01-21 08:00); on daily
candles, 2.0%. Prices are equal. Separately, the first MATIC candle differs in open and low.

**Why it matters:** rule 1.0 compares volume with 1.5 times a mean, and V1 stores the live figures.
The scope calls a candle final if either source confirms it, and lets the archive settle a dispute,
which here would choose the lower figure. Which source is right was not established. **Oscar needs to
decide this before Stage B.** Until then these candles should read disputed.

## A4: traded volume of BTCUSDT

| Seven days, 2025-05-26 to 2025-06-01 | Value |
| --- | --- |
| Mean of `Quote asset volume` | 1,776,317,962.47 USDT |
| Mean of close x base volume, approximation | 1,767,429,948.57 USDT, 0.5% lower |
| Daily error of the approximation | -1.6% to +0.9% |
| Mean with USDT at 0.95 and 1.05 USD | 1,687,502,064.35 and 1,865,133,860.59 USD |
| Base volume and prices against V1 | Equal on the seven days |
| Confirmation | Seven of seven by both ways; the two requests started 61.4 seconds apart |

The USD 50M floor passes under every convention. The example cannot show the convention mattering
for a small asset. Daily table: [A4 evidence](../02%20Data%20Platform/stage_a/evidence/A4.md).

## Criteria

| # | Delivery | Audit | Evidence |
| --- | --- | --- | --- |
| A1 | Done | Pending | [A1](../02%20Data%20Platform/stage_a/evidence/A1.md) |
| A2 | Done | Verified | [A2](../02%20Data%20Platform/stage_a/evidence/A2.md) |
| A3 | **Open** | Pending | No key was present, so nothing was requested. That shows no limit of the free plan |
| A4 | Done | Pending | [A4](../02%20Data%20Platform/stage_a/evidence/A4.md) |
| A5 | Done | Pending | This report. If A3 changes the answer, it is delivered again |

## Who established what

| Fact | Verified by ChatGPT | Reported by Claude, audit pending | Unknown |
| --- | --- | --- | --- |
| CoinMarketCap terms restrict storage; Basic announces one year | Yes | | |
| Archive integrity and the single ranking request, in code and offline tests | Yes | | |
| V1 base volume of the seven days | Yes | | |
| Coverage in A1, quote volume in A4, finding S-01 | | Yes. A1 counts were repeated with a separate script | Which Binance source is right in S-01 |
| Period of A3 sources, relistings, A4 confirmation | | 39 synthetic tests | |
| Access to the ranking of 2026-01-04; inactive assets in it; written permission to keep it | | | Yes |

## What is left for A3

1. ChatGPT audits the last A3 corrections.
2. Oscar writes the free key in `V2/02 Data Platform/.env` and runs `collect.py` again. It makes one
   ranking request, documented at one credit, and downloads nothing that is already stored.
3. Dated sources are needed for each project's pair and class. One common source may serve many.
   What it leaves out stays uncertain.

## For O-3, O-4 and O-5, without deciding them

| ID | What is known now |
| --- | --- |
| O-3 | The field exists and is free. Its effect on smaller assets needs A3. S-01 affects it slightly: up to 2% on a daily candle in the pilots |
| O-4 | Binance's public spot archive is described as [candles, trades and aggregate trades](https://gitee.com/maxsys_admin/binance-public-data), with no order book. No free dated source for past spread or supply concentration was found, and the search was limited. BTC and ETH would then stay unverified on those checks |
| O-5 | The ranking returns [tags and platform](https://coinmarketcap.com/api/documentation/pro-api-reference/cryptocurrency/) per asset. Whether the tags separate gold or stock tokens reliably needs A3 |

P-13, how many checks have evidence, cannot be counted until A3 runs.

## Not verified

- Every CoinMarketCap response. The meaning of its error codes and tag names is also unconfirmed.
- Whether old rankings keep assets that are inactive today, and whether tags are those of the day.
- Binance's terms of use for keeping its public data.
- Whether S-01 also affects BTCUSDT and ETHUSDT, whose archive files for those dates were not downloaded.
- LUNA, BCHSV and MATIC listing times come from the project or press; the first candles agree with them.

## Commands and results

| Command | Result |
| --- | --- |
| `test_stage_a.py`, Oscar's Mac, commit `863aa5e` | 38 tests, OK, none skipped |
| `collect.py`, Oscar's Mac, Python 3.14.4, 15:22 to 15:25 UTC | `finished: 1587 files, 0 not obtained. Nothing pending.` 21 MB in `data/raw/v2_stage_a/` |
| `analyze.py`, Python 3.11.18 | A4 and A1 written; A3 written as an attempt without credentials |
| Separate script that does not use `analyze.py` or `common.py` | Same expected, obtained and missing candles in all 14 rows; no bad checksum or duplicate; daily quote volume equals its 4h candles |
| `test_stage_a.py` after adding the S-01 table, Python 3.10.12 | 39 tests, OK |
| `build_status_board.py --check` | Board matches its source documents exactly |
| `test_status_board_rules.py`, unchanged | 15 PASS, then it stops; 23 of 38 cases not executed. It expects the phase Authorized. Left to General |

## Limits respected

Nothing paid, no subscription, no key present, no support message sent. Only public Binance data was
requested. V1, its jobs, PostgreSQL, D2's files, the Memo, the Blueprint and the governance flags were
not changed. No signal, hit, miss, return or profitability was computed. No commit or push by Claude.

Stopped here. Stage B is not prepared.
