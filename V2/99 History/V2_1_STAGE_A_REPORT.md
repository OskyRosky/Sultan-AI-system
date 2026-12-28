# V2.1 Stage A — Report

- Date: 2026-12-27. Author: Claude (Build). Revision 1.4: text proposed to close A3. No result changed
- Scope: criteria A1 to A5 of the [V2.1 record](V2_1_DATA_AND_FEATURES.md), at zero cost
- A1, A2, A4 and A5 verified by ChatGPT. **A3 open**: partial evidence, not a reconstruction of D1
- **Later context:** the same day the owner fixed his own list of 29 assets. The recommendation below on the
  ranking stands, but the ranking no longer holds back the collection

## Answer

**Prices and volume: yes, free, including withdrawn pairs. Rankings: one date was obtained for free, without
the class of each asset at that date. Nothing authorizes keeping them.**

| Need | Demonstrated | Published by the provider, not tested | Not confirmed |
| --- | --- | --- | --- |
| Candles of withdrawn pairs | Five pilots, 4h and 1D, from Binance's public archive | — | Binance's terms for keeping them |
| Traded USDT volume | Seven of seven days, equal in two live reads and the archive | — | Which Binance source is right where they differ (S-01) |
| Ranking of 2026-01-04 | Yes, on Oscar's Basic key: 100 assets, one credit | — | Permission to keep it |
| Other rankings of the last year | No, none was requested | Basic reaches back one year | Whether every date answers |
| Rankings before that | No | Outside the free window | Same |

If the published window holds, it has 12 monthly reviews, all in 2026, the year D2 reserves. It covers no
development month.

## Recommendation

**Option 3: pause the altcoin ranking history and do not pay yet.** Prices are no longer the
obstacle; the ranking and the right to keep it are.

- Send the seven questions of A2 to CoinMarketCap. If it allows permanent storage in writing,
  option 2 becomes reasonable: one month of Startup, published at USD 95, as a separate decision.
- When this was written, coverage without a ranking meant BTC and ETH only. The owner's list of 29 assets
  replaced that on the same day; it was chosen in 2026, so past results carry survivorship bias.

**Deadline: by the published limit, the ranking of 2026-01-04 leaves the free window about 2027-01-04.**

## A1: withdrawn pairs

| Interval | 4h, obtained of expected | 1D, obtained of expected |
| --- | --- | --- |
| LUNA, original Terra | 3,779 of 3,779 | 631 of 631 |
| FTT, first listing | 6,367 of 6,368 | 1,062 of 1,062 |
| XMR | 10,814 of 10,818 | 1,804 of 1,804 |
| BCHSV | 942 of 943 | 158 of 158 |
| MATIC | 11,778 of 11,782 | 1,965 of 1,965 |

- Expected counts come from the listing and withdrawal notices, not from the download.
- The 10 missing 4h candles are missing in BTCUSDT too, at the same times. Only these pairs were looked at,
  so nothing is said about the rest of Binance. No daily candle is missing.
- Original LUNA and Terra 2.0 are separate: 108 whole 4h candles between them, none with trades.
- The FTT hole is visible: 310 whole days between its two listings, none with trades.
- The candle in which trading stopped is present and marked partial in the five cases.

Full tables, sources and missing stretches: [A1 evidence](../02%20Data%20Platform/stage_a/evidence/A1.md).

### Finding S-01: Binance's two sources disagree on volume

On six dates, 2019-12-04, 2020-10-27, 2021-01-11, 2021-01-21, 2021-12-24 and 2021-12-27, the
archive shows fewer trades and less volume than the live endpoint. The four dates of 2021 affect the
four pilot pairs then listed; the other two affect only XMR and MATIC. The largest difference is 11.1% of quote volume (MATIC, 4h, 2021-01-21 08:00); on daily
candles, 2.0%. In all, **40 candles differ in volume and trades**, 4h and daily together. **Two more differ in
price**, not in volume: the first MATIC candle, 4h and daily, in open and low.

**Why it matters:** rule 1.0 compares volume with 1.5 times a mean, and V1 stores the live figures.
The scope calls a candle final if either source confirms it, and lets the archive settle a dispute,
which here would choose the lower figure. Which source is right was not established. ChatGPT confirmed the
finding and advises keeping both, with the archive as provisional reproducible reference. That is what is
done: no source was declared right, and these candles read disputed.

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
| A1 | Done | Verified | [A1](../02%20Data%20Platform/stage_a/evidence/A1.md) |
| A2 | Done | Verified | [A2](../02%20Data%20Platform/stage_a/evidence/A2.md) |
| A3 | **Open** | Not verified | [A3](../02%20Data%20Platform/stage_a/evidence/A3.md), counts only. Ranking obtained; no altcoin place settled, neither strictly nor with the corrected proposals |
| A4 | Done | Verified | [A4](../02%20Data%20Platform/stage_a/evidence/A4.md) |
| A5 | Done | Verified | This report. Revision 1.3 was written after the verdict, with what it asked for |

## Who established what

| Fact | Verified by ChatGPT | Reported by Claude | Unknown |
| --- | --- | --- | --- |
| CoinMarketCap terms restrict storage; Basic announces one year | Yes | | |
| Archive integrity and the single ranking request, in code and offline tests | Yes | | |
| V1 base volume of the seven days | Yes | | |
| Coverage in A1, quote volume in A4, findings S-01 and S-02 | Yes | | Which Binance source is right in S-01 |
| Period of A3 sources, relistings, A4 confirmation, date of the tags | | 40 synthetic tests | |
| Basic gave the ranking of 2026-01-04 | Stored answer and its fingerprint | 70 of 70 prices agree with Binance's close of that day | Any other date |
| Inactive assets in old rankings; written permission to keep them | | | Yes |

## A3: the monthly review

The ranking of 2026-01-04 arrived with 100 consecutive ranks. For question 2 of A2 it shows that Basic
gave this date, contrary to the FAQ. No other date was tried. Oscar's screenshots of 2026-12-27 show the
Basic plan.

**Result: none of the 20 altcoin places can be settled under the strict rules.** Six of the ten
filters have no dated evidence for any asset, BTC and ETH included.

### Finding S-02: the ranking is historical, its tags are not

Ranks and prices belong to 2026-01-04. The tags belong to the day of the request: they are stamped
2026-12-27 and name an [SEC-CFTC taxonomy published on 2026-03-17](https://www.sec.gov/newsroom/press-releases/2026-30-sec-clarifies-application-federal-securities-laws-crypto-assets).
Using them to remove stablecoins or wrapped tokens would bring later information into January. The
code did so until today; tags of another day now decide nothing. As a hint, they would remove 13 of
the 100 assets.

### The proposed rules, after the audit

| Rule | Verdict | What was done |
| --- | --- | --- |
| P-A, pair | Correct it | It ignored a dated withdrawal. Now every known interval counts: withdrawal, period without pair, change of pair, relisting |
| P-B, class | Correct it | It applied a later class to an earlier date. Now the source must say since when, on or before the ranking day |
| P-C, absence | Rejected | Removed. A ticker without candles says nothing about the project |

**Result: 0 of 20 places settled, strictly and with the corrected proposals.** The class sources found so far do
not say since when they hold. Revision 1.2 reported 20 places settled and 7 altcoins above USD 50M; that
rested on the uncorrected rules and is **withdrawn**. The rules are apart from the owner's 29 assets.

### What closes A3

Dated evidence of the class and the pair of each asset on 2026-01-04, or the owner's decision to close it as
partial evidence while D1's universe is paused.

### Proposed closure, not approved

The criterion has two ways out: a review from ranking to final list, **or "the exact limitation of the free source is
documented"**. The first was not reached. The proposal is to close A3 by the second, with this text:

> A3 is closed as partial feasibility evidence. The free plan gave the ranking of 2026-01-04, with 100 assets. It does
> not give the class of each asset at that date, because its tags are of the day of the request, nor permission in
> writing to keep the data. Six of the ten filters have no dated evidence for any asset. Therefore 0 of the 20 altcoin
> places are settled and no monthly list was reconstructed **with the evidence obtained. It was not shown that the
> reconstruction is impossible.** D1 stays decided and its monthly universe stays paused.
> P-A, P-B, F-08 and F-09 are deferred until it is resumed. Nothing here supports a claim on past
> results of the 29 assets, which the owner chose in 2026.

It needs three steps, in this order: Oscar's explicit approval; ChatGPT's independent verdict on A3; and then the formal
row of Stage B, which the board accepts only with all of Stage A Verified.

## For O-3, O-4 and O-5, without deciding them

| ID | What is known now |
| --- | --- |
| O-3 | The field exists and is free. Its effect on the January review is not settled. S-01 affects it slightly: up to 2% on a daily candle in the pilots |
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
| After the audit: `test_stage_a.py`; `analyze.py` | 63 OK; A4 identical, A1 with corrected wording and totals, A3 with the corrected proposals |
| `build_status_board.py --check` | Board matches its source documents exactly |
| `test_status_board_rules.py`, unchanged | 15 PASS, then it stops; 23 of 38 cases not executed. It expects the phase Authorized. Left to General |

## Limits respected

Nothing paid, no paid plan, no support message sent. One CoinMarketCap request on the free plan and
public Binance data. Oscar stored the key himself in the ignored `.env`; Claude did not read that file. V1, its jobs, PostgreSQL, D2's files, the Memo, the Blueprint and the governance flags were
not changed. No signal, hit, miss, return or profitability was computed. No commit or push by Claude.

Stopped here. Stage B is not prepared.
