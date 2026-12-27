# V2.1 Stage A — Report

- Date: 2026-12-27. Author: Claude (Build). Revision 1.2, delivered for audit
- Scope: criteria A1 to A5 of the [V2.1 record](V2_1_DATA_AND_FEATURES.md), at zero cost
- A2 verified by ChatGPT. A1, A4 and A5 delivered, audit pending. **A3 open**, with the
  ranking obtained on 2026-12-27

## Answer

**Prices and volume: yes, free, including withdrawn pairs. Rankings: free for the last year only,
without the class of each asset at that date, and nothing authorizes keeping them.**

| Need | Obtain for free | Keep |
| --- | --- | --- |
| Candles of withdrawn pairs | **Yes.** All five pilots, 4h and 1D, from Binance's public archive | Binance's terms were not reviewed |
| Traded USDT volume | **Yes.** Seven of seven days, equal in two live reads and the archive | Same |
| Rankings of 2026 | **Yes for 2026-01-04**, on Oscar's Basic key: 100 assets, one credit. The other months were not requested | No permission confirmed |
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
| A3 | **Open** | Pending | [A3](../02%20Data%20Platform/stage_a/evidence/A3.md), counts only. Ranking obtained; no altcoin place settled under the strict rules, all 20 under three proposed rules |
| A4 | Done | Pending | [A4](../02%20Data%20Platform/stage_a/evidence/A4.md) |
| A5 | Done | Pending | This report. If A3 changes the answer, it is delivered again |

## Who established what

| Fact | Verified by ChatGPT | Reported by Claude, audit pending | Unknown |
| --- | --- | --- | --- |
| CoinMarketCap terms restrict storage; Basic announces one year | Yes | | |
| Archive integrity and the single ranking request, in code and offline tests | Yes | | |
| V1 base volume of the seven days | Yes | | |
| Coverage in A1, quote volume in A4, finding S-01 | | Yes. A1 counts were repeated with a separate script | Which Binance source is right in S-01 |
| Period of A3 sources, relistings, A4 confirmation, date of the tags | | 40 synthetic tests | |
| Basic gives the ranking of 2026-01-04 | | Yes: raw answer stored, and 70 of 70 prices agree with Binance's close of that day | |
| Inactive assets in old rankings; written permission to keep them | | | Yes |

## A3: the monthly review

The ranking of 2026-01-04 arrived with 100 consecutive ranks. This settles question 2 of A2: Basic
does give it, and the FAQ is not right about this endpoint. Oscar's screenshots of 2026-12-27 show the
Basic plan.

**Result: none of the 20 altcoin places can be settled under the strict rules.** Six of the ten
filters have no dated evidence for any asset, BTC and ETH included.

### Finding S-02: the ranking is historical, its tags are not

Ranks and prices belong to 2026-01-04. The tags belong to the day of the request: they are stamped
2026-12-27 and name an [SEC-CFTC taxonomy published on 2026-03-17](https://www.sec.gov/newsroom/press-releases/2026-30-sec-clarifies-application-federal-securities-laws-crypto-assets).
Using them to remove stablecoins or wrapped tokens would bring later information into January. The
code did so until today; tags of another day now decide nothing. As a hint, they would remove 13 of
the 100 assets.

### The review with three proposed rules

None is approved. The strict result above does not change; this is a second one, kept apart.

| Rule | Proposal |
| --- | --- |
| P-A, pair | Its listing notice, plus daily candles without a missing day from the listing to the cut-off. A reused ticker leaves a hole, as LUNA did |
| P-B, class | A later source counts for the past if it describes the asset's design and the asset was already in CoinMarketCap at the ranking day |
| P-C, absence | A dated source says the asset was not on Binance spot around the cut-off, and its ticker has no candle in either Binance source. The weakest: those sources are not Binance's |

| Quantity | Strict | Proposed |
| --- | --- | --- |
| Places settled, of 20 | 0 | 20 |
| Assets not counted, with evidence | 0 | 12: 6 stablecoins, 6 not on Binance |
| Altcoins above the USD 50M floor | not known | **7 of 20** |
| Altcoins with 12 months of history | not known | 19 of 20 |

- All 20 daily series are unbroken, and each starts on the day its notice announces.
- **With BTC and ETH, at most 9 of the 22 assets could be eligible at this review.** One more sits just
  under the floor and would pass with USDT at 1.05. Six filters still have no evidence for any asset.
- This is one review. It says nothing about other months.

### What closes A3

A ruling by the auditor and Oscar on the three rules. If they are rejected, A3 can still be delivered
as a review whose list is entirely unverified.

## For O-3, O-4 and O-5, without deciding them

| ID | What is known now |
| --- | --- |
| O-3 | The field exists and is free. In the January review, under the proposed rules, 13 of 20 altcoins fall below USD 50M. S-01 affects it slightly: up to 2% on a daily candle in the pilots |
| O-4 | Binance's public spot archive is described as [candles, trades and aggregate trades](https://gitee.com/maxsys_admin/binance-public-data), with no order book. No free dated source for past spread or supply concentration was found, and the search was limited. A3 confirms the effect: BTC and ETH pass class, pair, volume and 12 months, and stay unverified on the other six |
| O-5 | Today's tags do separate gold tokens in this ranking, but they are not of the ranking day (S-02) |

P-13: of 1,000 checks, 100 assets by 10 filters, **8 have evidence**, four each for BTC and ETH.

## Not verified

- The meaning of CoinMarketCap's error codes, and any ranking other than 2026-01-04.
- Whether old rankings keep assets that are inactive today.
- Binance's terms of use for keeping its public data.
- Whether S-01 also affects BTCUSDT and ETHUSDT, whose archive files for those dates were not downloaded.
- LUNA, BCHSV and MATIC listing times come from the project or press; the first candles agree with them.

## Commands and results

| Command | Result |
| --- | --- |
| `test_stage_a.py`, Oscar's Mac, commit `863aa5e` | 38 tests, OK, none skipped |
| `collect.py`, Oscar's Mac, Python 3.14.4, 15:22 to 15:25 UTC | `finished: 1587 files, 0 not obtained. Nothing pending.` 21 MB in `data/raw/v2_stage_a/` |
| `collect.py` again with the key, 15:41 UTC | `A3: ranking 2026-01-04: ok. HTTP 200, error_code 0`; 98 pairs asked at Binance; 1,599 files, 0 not obtained |
| `analyze.py`, Python 3.11.18 | A1, A3 and A4 written. A1 and A4 identical before and after the A3 change |
| Separate script that does not use `analyze.py` or `common.py` | Same expected, obtained and missing candles in all 14 rows; no bad checksum or duplicate; daily quote volume equals its 4h candles |
| `test_stage_a.py` after S-01 and S-02 | 40 tests, OK |
| `test_stage_a.py` with the proposed rules | 62 OK: 44 distinct, 18 repeated with the proposals available |
| `collect.py`, Oscar's Mac, 15:52 UTC | Daily series asked for 20 listings; 1,593 files, 0 not obtained; no new CoinMarketCap request |
| Separate script on the raw A3 files | 20 of 20 series unbroken; the same 7 altcoins above the floor |
| `build_status_board.py --check` | Board matches its source documents exactly |
| `test_status_board_rules.py`, unchanged | 15 PASS, then it stops; 23 of 38 cases not executed. It expects the phase Authorized. Left to General |

## Limits respected

Nothing paid, no paid plan, no support message sent. One CoinMarketCap request on the free plan and
public Binance data. Oscar stored the key himself in the ignored `.env`; Claude did not read that file. V1, its jobs, PostgreSQL, D2's files, the Memo, the Blueprint and the governance flags were
not changed. No signal, hit, miss, return or profitability was computed. No commit or push by Claude.

Stopped here. Stage B is not prepared.
