# V2.1 Stage A — Report

- Date: 2026-12-27. Author: Claude (Build). Revision 0.3, **preliminary**
- Scope: criteria A1 to A5 of the [V2.1 record](V2_1_DATA_AND_FEATURES.md), at zero cost
- A2 delivered, and verified by ChatGPT Build on 2026-12-27. A1, A3, A4 and A5 open
- Revisions 0.2 and 0.3 follow audit findings on the tools. No market or ranking data exists yet

## Answer

**Can the data D1 needs be obtained and kept for free? Not shown for any part. The published
free window is too short for the ranking history, and nothing authorizes keeping it.**

Three separate questions about rankings:

| Question | State |
| --- | --- |
| Window published for the free Basic plan | One year of daily rankings, by the API reference. The FAQ implies that free options have no historical data. Older rankings are outside the published window |
| Access to the ranking of 2026-01-04 | **Unknown.** Never requested. The 403 seen by Claude came from its own session proxy; neither it nor the missing key shows a limit of Basic |
| Permission to keep rankings | **None confirmed.** Published terms restrict storage while a plan is active and require destruction at the end. No written answer from CoinMarketCap |

| Prices | State |
| --- | --- |
| Candles of withdrawn pairs | **Unknown.** Coverage has not been measured |
| Traded USDT volume | **Unknown.** Position 7 was never read |

The published window holds 12 monthly reviews, all in 2026, the year D2 reserves. It covers no
development month, so even with access it could not support altcoin research under D1.

## Who established what

| Fact | Verified by ChatGPT | Reported by Claude only | Unknown |
| --- | --- | --- | --- |
| Both agreements restrict storage | Yes | | |
| The API reference announces one year for Basic | Yes | | |
| FTT/USDT was withdrawn and later relisted | Yes, on Binance's site | Exact times | |
| V1 base volume mean 16,585.68843 BTC and close x base 1,767,429,948.57 USDT | Yes, from the Parquet files | | |
| Board matches its documents, at commit `7c6f149` | Yes | After these corrections | |
| USD 95 for one month; the FAQ's wording; the other listing dates | | Yes | |
| Archive integrity and the single ranking request, revision 0.2 | Yes, in code and offline tests | | Behavior with real hosts |
| Period of A3 sources, relistings, and A4 confirmation, revision 0.3 | Pending re-audit | 38 synthetic tests | Behavior with real hosts |
| Assets inactive today inside old rankings | | | Unanswered |
| Retention permission in writing | | | Not received |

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
| A2 | Done, Verified | Seven questions documented; four remain wholly or partly unanswered by CoinMarketCap. No written confirmation | [A2 evidence](../02%20Data%20Platform/stage_a/evidence/A2.md) |
| A3 | Open | The ranking was never requested. No plan or terms restriction on that date has been shown | — |
| A4 | Open | V1's half is ready. Position 7 was not downloaded | Table below |
| A5 | Open | This report. It closes when A1 and A4 have results | — |

Why three are open: `api.binance.com`, `data.binance.vision` and `pro-api.coinmarketcap.com`
answered 403 at Claude's session proxy in the first pass. That says nothing about the providers.
As the handoff orders, no way around was tried. Revisions 0.2 and 0.3 requested nothing.

## Before any download

**On hold until the corrections are audited.** Nobody should run `collect.py` yet, with or
without a key. After the audit, A1 and A4 need no CoinMarketCap key.

What the corrected tools do:

- **Archive files.** A Binance ZIP counts only if it was downloaded from the archive and matches
  the checksum file Binance publishes. Collection and analysis both check it. A bad file is moved
  to `_rejected`, logged, and requested again on the next run.
- **Ranking.** One request per run: 100 assets on 2026-01-04, documented at one credit, with no
  automatic retry, and none once it is stored. The calls to `/v1/key/info` and
  `/v1/cryptocurrency/map` were removed. Without them, whether the ranking keeps assets that are
  inactive today stays unanswered. Asking for the inactive list would be Oscar's decision.
- **Failures.** Missing key, invalid key, payment state, network or proxy, blocked access, rate
  limit, transient error, malformed answer, empty answer and explicit plan restriction are told
  apart. All leave A3 open. Only the last can support the limitation route, and it also needs
  dated evidence that the key is on the Basic plan, which the tool cannot provide.
- **Monthly list.** Counting the 20 places and passing the filters are separate. A failed or
  empty download, missing tags, a matching ticker or a similar price prove nothing. The project
  behind each pair needs a dated source.
- **Period of a source.** Each source keeps its publication date and the period it speaks about.
  It counts only if that period reaches the cut-off. Without an end date it proves the fact up to
  its publication. A listing that ended leaves the later status unverified; absence needs a source
  that states it at the cut-off.
- **Confirmation of a candle in A4.** The table says what confirms each one: two equal reads
  requested at least 60 seconds apart by the download record, a verified archive file, both, or
  unverified. A disagreement with the archive is unverified.

**Consequence for A3:** those dated sources do not exist yet. One common source may serve many
assets if it names each project, its pair and the period. What it leaves out stays uncertain.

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
- Whether old rankings keep assets that are inactive today, and whether their tags are those of
  the ranking day or today's.
- The meaning of CoinMarketCap's error codes and tag names, written from Claude's prior
  knowledge. An unknown one leaves the result open.
- That Binance's archive answers `NoSuchKey` for a file it never published. If it does not, those
  months read as failed, never as absent.

## Commands and results, revision 0.3

| Command | Result |
| --- | --- |
| `python3 -B test_stage_a.py`, Python 3.10.12 and 3.11.18 | 38 tests, OK. Synthetic data only |
| Same, with local servers forbidden | 37 OK, 1 skipped: `test_download_with_curl` |
| 9 deliberate breaks of the revision 0.3 rules, in temporary copies | All 9 caught by at least one test |
| Code of commit `b89a968` on the two A3 cases | Reproduces them: `crypto asset` and `absent` |
| `python -B analyze.py` | A4, A1 and A3: `raw data missing or incomplete, nothing written` |
| `python3 -B build_status_board.py --check` | Board matches its source documents exactly |
| `python3 -B test_status_board_rules.py`, unchanged | **15 PASS, then it stops with `AssertionError`** in "V2.2 authorized with only D1 decided"; 23 of 38 cases not executed. Same cause as before: it looks for the phase Authorized. Left to General |

Versions: pandas 3.0.2, pyarrow 24.0.0, curl 7.81.0. Earlier results are in commits
`7c6f149` (revision 0.1) and `b89a968` (revision 0.2).

## Limits respected

Nothing paid, no subscription, no support message sent, no key read or requested. V1, its
jobs, PostgreSQL, D2's files, the Memo, the Blueprint and the governance flags were not
changed. No signal, hit, miss, return or profitability was computed. No commit or push.
No provider was contacted in revisions 0.2 and 0.3. The baseline of 0.3 is commit
`b89a968`, with only `.claude/` untracked.

## Next

Stopped here. Stage B is not prepared.
