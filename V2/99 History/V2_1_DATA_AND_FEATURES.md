# V2.1 — Data and Features

- Chat: Build
- Type: Implementation
- Status: Stage A closed on 2026-12-27; A3 as partial feasibility evidence, by decision of the owner. Stage B in progress: 10 of 13
  criteria Verified. B6, B7 and B13 wait for the end of the seven-day test. No spending
- Phase: see `MASTER_STATUS.md` §9 (the only place where the phase is recorded)
- Stage A result: [report](V2_1_STAGE_A_REPORT.md)
- Work order for Build: [Stage A handoff](V2_1_STAGE_A_BUILD_HANDOFF.md)
- Evidence behind the figures: [local evidence](V2_1_LOCAL_EVIDENCE.md)

## Purpose

Deliver the data that [rule 1.0](V2_D2_RULE_1_0.md) needs, for every asset eligible under
D1, on 4-hour and daily candles, in a state the owner can inspect. It produces no
signals and measures no outcomes.

## Two stages, authorized separately

| Stage | What it does | How it ends |
| --- | --- | --- |
| A. Feasibility | Checks, without paying, whether the data can be obtained and kept | A report and a full stop |
| B. Delivery | Builds the list, candles, indicators, the inspection report and scheduled ingestion | Criteria B1 to B14, without B3 |

**Stop after A.** The report must support one of three owner decisions:

1. Continue with a free source that satisfies D1.
2. Approve a named paid option, with its price, term and scope, as a separate decision.
3. Pause, or reduce the historical coverage.

A ranking provider other than CoinMarketCap changes D1 and needs its own owner decision.
Finishing Stage A never starts Stage B.

New code lives in `V2/02 Data Platform/` and `V2/03 Feature Engineering/`. V1 is not
modified.

**Out of scope:** signals, zones, market condition, hits, misses, returns, the web,
Motor C, paper trading, orders, trading credentials and other exchanges.

**Changed by the owner on 2026-12-27.** His list of 29 assets takes the place of D1's monthly universe, which
is paused and not deleted. V1's 27 indicators, left out of the first scope, are calculated for the 29 assets
at his request; rule 1.0 still does not use them. Where the text below speaks of membership, exclusions or 22
assets, it describes the first scope.

## Authorization by stage

Only the owner fills these rows. The `Authorized` gate below repeats the Stage A row and
means nothing more. The board refuses a Stage B criterion marked Done, or a Stage B
authorization, while the rows before it do not allow it.

| Part | Date | By | Statement |
| --- | --- | --- | --- |
| Stage A | 2026-12-26 | Owner | "I authorize only Stage A of V2.1, criteria A1 through A5, at zero cost." |
| Spending | — | — | Not given |
| Stage B | 2026-12-27 | Owner | "Yo sí te doy permiso para el stage B de bloque 1 con esos 29 activos y sin gastar dinero". Row filled the same day, when A3 was closed |

**How Stage A alone is recorded:** the owner's date goes in the Stage A row and in the
`Authorized` gate, and the phase becomes Authorized. Spending and Stage B stay "Not
given". A1 to A5 are then delivered and audited one by one while the block stays In
progress; the block itself is Delivered only when the B criteria are done too.

## Gates

Dated entries only. `By` names who gave the gate, not who typed it.

| Gate | Date | By | Statement |
| --- | --- | --- | --- |
| Scoped | 2026-12-26 | Claude (General) | Corrected scope, verified by ChatGPT the same day. |
| Authorized | 2026-12-26 | Owner | Stage A only, criteria A1 to A5, at zero cost. Spending and Stage B not given. |
| Delivered | — | — | Not given |
| Accepted | — | — | Not given |

## Definitions

### Pass, fail, unverified

| Level | Pass | Fail | Unverified |
| --- | --- | --- | --- |
| One check, one asset, one date | Evidence shows it is met | Evidence shows it is not met | Evidence is missing |
| Asset on a date | Every check passes: fully eligible | Any check fails: excluded | None fails, at least one is unverified: can be inspected, never counted as fully eligible |
| Month | The ranking and the class of each candidate are known | — | The ranking is missing, so nobody's membership can be stated |

One asset with an unknown exclusion does not make the month unverified. If the class of
one candidate is unknown and that moves the 20th place, only the assets around that
place are unverified.

### Volume for the USD 50M floor

This is an eligibility filter. It is not D2's rule of 1.5 times the mean of 20 candles,
which compares base volume with itself.

| Quantity | Where it is | State |
| --- | --- | --- |
| Base volume, in BTC or ETH | Position 5 of a Binance spot candle; V1's `volume` | Stored |
| Traded quote amount, in USDT | Position 7, `Quote asset volume` | Not stored by V1 |
| Value in USD | Quote amount times a USDT/USD rate | Not available; needs a convention |

- **Field and unit:** `Quote asset volume` of the daily candle, in USDT. Stage A verifies it.
- **Window:** the mean of seven complete UTC days, D-7 to D-1, for candles that open on day D.
- **Missing day:** fewer than seven final daily candles makes the check unverified. No day
  is filled, skipped or replaced by an older one.
- **Conversion, proposed:** 1 USDT counts as 1 USD, always stated as a convention. Any
  result that changes with USDT at 0.95 or 1.05 is listed.
- Close price times base volume is an approximation, never the traded amount.

### Final candles

| State | Meaning |
| --- | --- |
| Early | The request started before the candle closed, by the exchange clock. Kept, never used |
| Read after close | The request started after the close. Not confirmed yet |
| Final | A second request, at least 60 seconds later, or Binance's published archive file, gives the same open, high, low, close, base and quote volume |
| Disputed | Two reads after the close disagree. Unverified until the archive file settles it |

- Every version is kept, with its request time, receipt time, source and fingerprint.
- The canonical version is the final one. If a later correction is confirmed, it replaces
  the previous one from that moment, and the affected cases are listed.
- Order of files or of insertion never decides.
- Two equal reads prove the value is stable, not that the source is right. The daily
  candle is also compared with its six 4-hour candles.
- **No finality:** the candle stays visible as unverified. Rule inputs that use it are
  unverified and cannot publish a signal. It is not filled.

## Stage A

### Pilot: five withdrawals from Binance spot

End dates come from Binance notices or press reports of them. Listing dates are filled in
by Stage A from the data and a source.

| Asset, identified by project | Pair | Trading ended, UTC | What it tests |
| --- | --- | --- | --- |
| Terra, original chain (now LUNC) | LUNA/USDT | 2022-05-13, [00:40](https://amp.fxempire.com/en/binance-comes-good-on-threat-and-delists-terra-luna/999908) or [00:50](https://it.finance.yahoo.com/news/binance-comes-good-threat-delists-032637962.html); sources differ | Same ticker later used by another asset, Terra 2.0, from 2022-05-31 |
| FTX Token, first interval | FTT/USDT | [2022-11-15 04:30](https://fxnewsgroup.com/forex-news/cryptocurrency/binance-to-remove-several-ftt-pairs-from-list-of-trading-instruments/) | Relisted [2023-09-22 08:00](https://www.binance.com/en/support/announcement/fe93095a80944d31b42fa7eb2afdb12c): two intervals and a visible hole between them |
| Monero | XMR/USDT | [2024-02-20 03:00](https://www.binance.com/en/support/articles/f73b083ba6834771b07dbe5319917ae5) | Plain withdrawal |
| Bitcoin SV | BCHSV/USDT | [2019-04-22 10:00](https://www.binance.com/en/support/articles/360026666152) | Old data and a ticker that is not the project's usual one |
| Polygon | MATIC/USDT | [2024-09-10 03:00](https://www.binance.com/en/support/articles/6a6de383727f4659a3050f7982e1620f) | Replaced by POL/USDT on 2024-09-13 |

For each interval, on 4h and 1D, the window goes from the first to the last candle
traded. The report gives expected candles, obtained candles, and the start and end of
every missing stretch, including those in the middle. The candle during which trading
stopped is marked. Two intervals are never joined into one series.

### One historical monthly review

Proposed month: review of Monday 2026-01-05, with the ranking of Sunday 2026-01-04. It is
the oldest first Monday inside the one year that CoinMarketCap publishes for its free
plan. It reads ranks, listings and volumes, and no signal outcome, so the 2026
reserve is respected. That date leaves the one-year window about 2027-01-04; if Stage A
runs later, it uses the oldest first Monday still available and says so.

The report lists the cut-off, each candidate with rank and class, each filter with its
value and source, the exclusions and what is unknown. If the free plan cannot supply the
ranking, or its terms do not allow the use, that is written as the finding and the
criterion is met. Any invented example is labelled as such.

### CoinMarketCap: what is published and what is not

Official pages, read through copies stored between 24 and 26 December 2026. Claude is not a lawyer; this is a reading, not advice.

| Question | Published | To verify in Stage A |
| --- | --- | --- |
| Does a daily historical ranking exist? | [Yes](https://coinmarketcap.com/api/documentation/pro-api-reference/cryptocurrency/): one snapshot at the end of each UTC day, from 2013-04-28, ready 30 minutes later | That it includes assets that no longer trade |
| How far back? | Free plan 1 year, Builder 3 years, Startup and above to 2013. The [FAQ](https://coinmarketcap.com/api/faq/) says the free plan has no historical data | Which page is right |
| Price? | [Pricing](https://coinmarketcap.com/api/pricing/): Startup USD 948 a year, against a list price of USD 1,140. That is 79 or 95 a month | The price for one month without a yearly term |
| Commitment? | Monthly or yearly. [Fees are not refundable](https://coinmarketcap.com/legal/pro-api-terms-commercial/) | How to cancel, and the date it takes effect |
| May raw data be kept after cancelling? | **No.** The [commercial](https://coinmarketcap.com/legal/pro-api-terms-commercial/) and [personal](https://coinmarketcap.com/legal/pro-api-terms-personal/) terms both require destroying all content when the plan ends | Whether they grant a written exception |
| May our own monthly lists be kept? | Not addressed. Derivative works are restricted | A written answer |
| Which terms apply to the free plan? | Pricing says commercial use; there are two agreements | A written answer |

Paying for one month, downloading and cancelling is therefore not a valid plan today. No
purchase and no trial that asks for a card belongs to Stage A.

### What Stage A needs

| Need | From whom |
| --- | --- |
| Access to `data.binance.vision` and `api.binance.com` from where it runs. The first was blocked in an earlier Claude session. If it still is, the owner runs the command on his Mac | Owner, at the start |
| A free CoinMarketCap account and key, kept in the ignored `.env`. The owner accepts the terms himself. Without it, the ranking part is reported as unverified | Owner, optional |
| The questions above sent to CoinMarketCap support | Owner; Claude drafts them |
| The Mac on permanently | Not needed |

## Owner decisions O-1 to O-7

None is decided. Each rule below is a proposal.

| ID | Proposed rule | Effect | Decide no later than |
| --- | --- | --- | --- |
| O-1 | An excluded asset returns only at the next monthly review, if every check passes. Its place stays empty. A relisted pair starts its 12 months again | Fewer returns, no mid-month changes | Stage B authorization |
| O-2 | The timetable below | No fact is used before it was available | Stage B authorization |
| O-3 | Seven-day mean of the traded quote amount of the Binance spot USDT pair, with 1 USDT as 1 USD | Stricter than a global volume figure, so fewer assets may qualify | Stage B authorization, after the Stage A example |
| O-4 | BTC and ETH are always collected and shown. To issue a signal they must pass every check of Memo §3.2: volume, both spread limits, delisting, regulatory notice, frozen withdrawals or trading, 12 months of history and supply concentration. Ranking does not apply to them | Missing evidence leaves them unverified, like any other asset | Stage B authorization, after Stage A shows which evidence exists |
| O-5 | Tokens that represent gold, stocks or funds are not altcoins and are removed before counting 20. The class, its source and the date of the source are stored | Frees places for crypto assets | Stage B authorization, after Stage A tests the source |
| O-6 | Reports say "evaluation of the owner-approved V2 universe", and state: CoinMarketCap ranking of the cut-off Sunday, first 20 altcoins after D1's removals, plus BTC and ETH | Nobody reads the results as the Memo's literal universe | First report of results |
| O-7 | The Mac stays on, awake and connected at the six daily closes, 00:00, 04:00, 08:00, 12:00, 16:00 and 20:00 UTC (18:00, 22:00, 02:00, 06:00, 10:00 and 14:00 in Costa Rica), and 30 minutes after each, for the seven test days and afterwards while signals are expected on time | Without it B6 and B7 cannot pass on this Mac. Another machine would be a separate decision | Before the seven-day test |

**Consequence to know about.** Past spread, supply concentration and regulatory notices
may not be recoverable. If so, no past date would be fully eligible, BTC and ETH
included. D1 already says that unverified months support no mandate-level claim. Stage A
reports how much evidence exists. Research would then show fully eligible and unverified
cases separately, never added together.

### O-2: worked example, June 2025 (illustrative dates)

A candle is governed by the list in force when it **opens**.

| UTC | What happens |
| --- | --- |
| Sunday 1 June, 24:00 | Cut-off. Ranking of 1 June; volume of 26 May to 1 June |
| Monday 2 June | The review is done. The **May list** still governs every candle that opens this day, including the one that closes on Tuesday at 00:00 |
| Tuesday 3 June, 00:00 | The June list takes effect |
| Tuesday 3 June, 04:00 | First 4-hour close under the June list. Its volume window is 27 May to 2 June |
| Wednesday 4 June, 00:00 | First daily close under the June list, same volume window |

Volume is rechecked daily. A day that ends at 00:00 is first used by the 4-hour candle
that closes at 04:00, never at the instant it ends.

| Exclusion notice (invented cases) | First 4h close blocked | First daily close blocked |
| --- | --- | --- |
| Published 10 June 09:17, while the 08:00 candle is open | 10 June 12:00 | 11 June 00:00 |
| Published 10 June 12:00 exactly | 10 June 12:00 | 11 June 00:00 |
| Only the date is known: 10 June | 11 June 00:00. Closes from 04:00 to 20:00 on 10 June are unverified | 11 June 00:00 |
| No publication date | From the first dated evidence that it was public, treated as date only. Closes back to the last dated check without the notice are unverified; with no such check, back to the start of that list | Same rule |

In live use the system also stores when it detected the notice. A signal issued between
publication and detection is kept and marked, not erased.

## Acceptance criteria

`Delivery` is Open or Done; Done needs a link to an existing evidence file.
`Audit` is Pending, Verified or Rejected and must match the audit record. All are
mandatory. A test that was not run leaves its criterion Open.

| # | Criterion | Evidence | Delivery | Audit |
| --- | --- | --- | --- | --- |
| A1 | The five pilot withdrawals are reported per listing interval on 4h and 1D: identity, pair, dates and sources, candles expected and obtained, and every missing stretch. Old LUNA is kept apart from new LUNA, and the FTT hole is visible | [A1 evidence](../02%20Data%20Platform/stage_a/evidence/A1.md); wording corrected after the verdict | Done | Verified |
| A2 | The seven CoinMarketCap questions each have a dated answer with its source, or are marked unanswered. Permissions confirmed in writing are kept apart from our reading of the terms | [A2 evidence](../02%20Data%20Platform/stage_a/evidence/A2.md) | Done | Verified |
| A3 | One monthly review is shown from ranking to final list, with pass, fail or unverified for every filter; or the exact limitation of the free source is documented | [Partial evidence](V2_1_STAGE_A_REPORT.md): the limitation of the free source, not a monthly review | Done | Verified |
| A4 | One seven-day volume example for BTCUSDT: the raw `Quote asset volume` of each day, its sum and mean, base volume matched to V1, and the approximation next to it. The effect of USDT at 0.95 and 1.05 is shown | [A4 evidence](../02%20Data%20Platform/stage_a/evidence/A4.md) | Done | Verified |
| A5 | The Stage A report recommends one of the three owner decisions, states what stays unverified, and stops. Nothing was paid, no service was changed and no outcome was computed | [Stage A report](V2_1_STAGE_A_REPORT.md), revised after the verdict | Done | Verified |
| B1 | The list of assets is fixed and recorded: 29 assets, with the date, who chose them, why, the market of each one, and what happens when Binance stops a pair | [Asset list](V2_1_ASSET_LIST.md) | Done | Verified |
| B2 | Every summary or result on past data says that the list was chosen in 2026, that it keeps only assets known to have survived, and that no mandate-level claim is made | [V2.2 evidence](V2_2_EVIDENCE.md), [Stage B evidence](V2_1_STAGE_B_EVIDENCE.md) | Done | Verified |
| B4 | Every stored candle has a state: early, read after close, final or disputed. For BTC and ETH on both timeframes, all V1 versions are listed, the canonical one is chosen by the definition above, and the ten candles known to be read wrongly are resolved or marked unverified | [Stage B evidence](V2_1_STAGE_B_EVIDENCE.md), [Database](V2_1_STAGE_B_DATABASE.md) | Done | Verified |
| B5 | One report shows, per asset, listing interval and timeframe: first and last candle, expected and present, every missing stretch, zero-volume and unverified candles, and age of the last final candle. Totals match an independent count | [Stage B evidence](V2_1_STAGE_B_EVIDENCE.md), [Database](V2_1_STAGE_B_DATABASE.md) | Done | Verified |
| B6 | 4-hour candles on time: at least 95% of the daytime closes over the seven-day window and every night close recovered, measured as defined below | — | Open | Pending |
| B7 | Daily candles on time: at least 95% over the same window, measured separately | — | Open | Pending |
| B8 | ATR, 20-candle volume mean and pivots of rule 1.0 match the reference diagnostic exactly for BTC and ETH, and exist for every asset and timeframe with their first usable date | [Stage B evidence](V2_1_STAGE_B_EVIDENCE.md) | Done | Verified |
| B9 | On the original V1 inputs, whose four fingerprints are in the local evidence, the unchanged D2 diagnostic gives 71/192 and 82/188 research cases on 4h and 11/57 and 10/32 on daily | [Stage B evidence](V2_1_STAGE_B_EVIDENCE.md) | Done | Verified |
| B10 | On the reconciled inputs, the same D2 and eligibility diagnostics are run. Every difference from B9 and from the provisional counts is traced to its candles and cases. A confirmed correction may change a count; an unexplained change fails | [Stage B evidence](V2_1_STAGE_B_EVIDENCE.md) | Done | Verified |
| B11 | A documented command rebuilds the dataset from the stored raw data with the same fingerprint. V1's original files are unchanged and their origin is recorded | [Stage B evidence](V2_1_STAGE_B_EVIDENCE.md) | Done | Verified |
| B12 | PostgreSQL on the owner's Mac: connect, load, read back and compare with the files, with no difference and no duplicate | [Database](V2_1_STAGE_B_DATABASE.md) | Done | Verified |
| B13 | V1's two jobs ran throughout the evaluation, and V2 wrote nothing to V1's folders or tables. Running a V2 job twice, and two at once, leaves one canonical version of each candle | — | Open | Pending |
| B14 | Only public market data and the ranking key are used. No key or password is in Git or logs. No signal outcome is computed, 2026 included, and governance flags are unchanged | [Database](V2_1_STAGE_B_DATABASE.md), [limits](V2_2_OPERATION_AND_SCOPE.md) | Done | Verified |

**B1, B2 and B3, changed by the owner on 2026-12-27.** They asked for monthly membership by ranking, daily
exclusions and their test in time. With a fixed list they cannot be met. New B1 and B2 take their place and B3
is withdrawn. ChatGPT has not reviewed the new text.

### Stage B: where each piece of evidence is

The verdicts are those of round 3, commit `18302c0`, and round 4, commit `27bc92d`.

| # | Evidence | State | ChatGPT |
| --- | --- | --- | --- |
| B1 | [Asset list](V2_1_ASSET_LIST.md) | Ready | Verified |
| B2 | The notice is in the [coverage](../02%20Data%20Platform/candles/COVERAGE.md), [Stage B](V2_1_STAGE_B_EVIDENCE.md) and [V2.2](V2_2_EVIDENCE.md) evidence, and in the scripts that write them | Ready | Verified, round 4 |
| B4 | [Stage B evidence](V2_1_STAGE_B_EVIDENCE.md): the ten candles, and the inventory of V1's 171,732 versions one by one. States of every candle: [database](V2_1_STAGE_B_DATABASE.md) | Ready | Verified, round 4 |
| B5 | [Stage B evidence](V2_1_STAGE_B_EVIDENCE.md), counted twice; age and state: [database](V2_1_STAGE_B_DATABASE.md) | Ready | Verified |
| B6, B7 | `punctuality.py`, on 2027-01-03 after 18:40 Costa Rica | Calendar | Waits for the week |
| B8 to B11 | [Stage B evidence](V2_1_STAGE_B_EVIDENCE.md) | Ready | Verified, the four |
| B12 | [Database](V2_1_STAGE_B_DATABASE.md) | Ready | Verified |
| B13 | V1's logs, runs and SQL: [database](V2_1_STAGE_B_DATABASE.md). Twice and two at once: `test_market.py`, `test_update.py`. "Throughout the evaluation" ends with the seven days | Ready up to today; the rest is calendar | Not verified: complete the week |
| B14 | Search for keys: [database](V2_1_STAGE_B_DATABASE.md). Limits: [operation and scope](V2_2_OPERATION_AND_SCOPE.md) | Ready | Verified; confirm again at closure |

Commands: `market/stage_b_evidence.py`, offline and repeatable by the auditor. Database part: `market/database_evidence.py`,
read-only, run by the owner; it writes `V2_1_STAGE_B_DATABASE.md`.

### How B6 and B7 are measured

- **Changed by the owner on 2026-12-27, after the scope was verified; pending ChatGPT's review.**
  His Mac is off from 21:00 to 7:00 Costa Rica time. The earlier version asked for 95% of all six
  daily closes, which that schedule cannot reach.
- **Day, closes at 10:00, 14:00 and 18:00:** 95% within 30 minutes, for 4h (B6) and for 1D (B7).
- **Night, closes at 22:00, 2:00 and 6:00:** all of them within 30 minutes of switching the Mac on,
  or of the first run if it was only asleep. Part of B6.
- **Frozen:** 29 assets, 638 daytime and 609 night 4-hour candles and 232 daily ones, 1,479 in all. The
  test passes only if all of them are judged. A pair that Binance stops leaves the count only with its notice
  and the owner's entry in `UNAVAILABLE`. An arrival before the candle closed is invalid.
- **Window:** closes from 2026-12-27 18:00 to 2027-01-03 18:00 Costa Rica, both included. Each day is
  also reported, without its own threshold.
- **Expected closes:** every scheduled UTC close of every asset on the list in force whose
  pair was trading. A daily exclusion does not remove an asset from the count.
- **On time:** from the scheduled close to the moment the first **final** candle is saved
  and validated. A candle that never arrives counts as late.
- **Recovered candles** restore coverage and keep their original delay.
- **Evidence:** a log that is only added to, with close, both request times, save time and
  version; a table of delays per asset; and an independent recount from that log.

With the owner's 29 assets there are 638 daytime and 609 night 4-hour closes, and 232 daily ones.
Missing one whole daytime 4-hour close gives 95.5% and still passes; two do not. Missing one whole
daily close gives 87.5%, so B7 would fail. Tool: `market/punctuality.py`, rule in its header.

### What each test needs

| Need | Criteria |
| --- | --- |
| Internet access | A1, A3, A4, B4, B6, B7, B10 |
| CoinMarketCap key | A3 |
| Owner available | A2 (account and questions), B6, B7 and B12 (his Mac) |
| Local files only | B5, B8, B9, B11, B13, B14 |

**Optional, never blocking:** comparing a sample with a second price source; repeating the
seven-day test for a second week; measuring the time to rebuild everything.

### Living with V1's jobs

V1 keeps running at 10:05 and 18:05 Costa Rica until the owner accepts the replacement.
V2 reads V1's files and never writes to them. It has its own folder and its own database
schema. One lock allows a single V2 writer. The key of a candle is asset, listing
interval, timeframe, opening time and version.

## Execution log, Stage A

Kept by Claude (Build). Facts only; it records no verdict.

| Date | Criterion | Entry |
| --- | --- | --- |
| 2026-12-27 | All | Started at commit `fa63da8`, branch `main`. `git status --short` showed only `?? .claude/`. Board check and the 38 board test cases passed before any change |
| 2026-12-27 | A4, A1, A3 | `api.binance.com`, `data.binance.vision` and `pro-api.coinmarketcap.com` answer 403 at the session proxy, from both Claude environments. No way around was tried. The download runs on the owner's Mac |
| 2026-12-27 | A4, A1, A3 | `collect.py`, `analyze.py` and their synthetic tests written in `V2/02 Data Platform/stage_a/`; 10 tests pass. Never run against the real hosts. The three criteria stay Open |
| 2026-12-27 | A2 | Delivered. No written confirmation exists. New: the terms restrict storage while a plan is active, not only after it ends |
| 2026-12-27 | A5 | [Preliminary report](V2_1_STAGE_A_REPORT.md) written. Open until A1 and A4 have results |
| 2026-12-27 | Board | `test_status_board_rules.py` stops after 15 of 38 cases because it expects the phase Authorized. File not edited; reported |
| 2026-12-27 | A2 | Oscar relayed ChatGPT Build's audit: A2 Verified; A1, A3, A4 and A5 stay Open. Three findings on the tools were returned |
| 2026-12-27 | A1, A3, A4 | Corrections started at commit `7c6f149`, with only `.claude/` untracked. The three findings were reproduced on that code with synthetic data, then corrected in `common.py`, `collect.py` and `analyze.py`. 30 synthetic tests pass. No provider was contacted. Waiting for re-audit |
| 2026-12-27 | A1, A3, A4 | Oscar relayed the re-audit: archive integrity and the single ranking request verified; two cases in A3 and one in A4 returned. Corrected in `analyze.py` from commit `b89a968`: period of a source, relistings, basis of each A4 confirmation. 38 synthetic tests pass. No provider was contacted. Waiting for re-audit |
| 2026-12-27 | A1, A4 | Oscar ran the tests (38 OK) and `collect.py` on his Mac: 1,587 files, none pending. Both delivered. Counts repeated with a separate script |
| 2026-12-27 | A1 | Finding S-01: on six dates Binance's archive shows less volume than its live endpoint, up to 11.1% on a 4h candle. Owner decision needed before Stage B |
| 2026-12-27 | A3 | Not requested: no key present. Open |
| 2026-12-27 | A3 | Oscar stored a free Basic key and ran `collect.py`: ranking of 2026-01-04 obtained, 100 assets, one credit. Finding S-02: its tags are of the request day, so they no longer decide a class. No altcoin place settled. Two rules proposed; A3 stays Open |
| 2026-12-27 | A5 | Report revision 1.0 delivered; 1.1 after the ranking arrived |
| 2026-12-27 | A3 | Three rules (P-A, P-B, P-C) written as proposals, in a second result apart from the strict one. Evidence collected for the 32 assets that decide the 20 places, outside Git. `collect.py` now asks for the daily series since listing; its download is pending on Oscar's Mac. Open |
| 2026-12-27 | A3 | Oscar ran `collect.py`: 20 of 20 daily series unbroken. Strict result: 0 places settled. Under the proposed rules: 20 settled, 7 altcoins above the floor. Open until the rules are ruled on. Report revision 1.2 |
| 2026-12-27 | Owner instruction | `candles/collect_candles.py` written for the owner's 29 assets, 4h and 1D; 7 synthetic tests OK. Not run yet against Binance. No Stage B criterion is claimed |
| 2026-12-27 | Owner instruction | Oscar ran `collect_candles.py`: 29 of 29 assets, 524,618 closed candles ([coverage](../02%20Data%20Platform/candles/COVERAGE.md)). No daily candle missing. 127 4h candles missing, all at 16 times also missing in BTCUSDT. A separate script found the CSV files equal to the raw answers. Two XMR perpetual days differ in volume from their 4h candles. One read each, so not yet Final by this record's definition |
| 2026-12-27 | Stage B, step 1 | `market/schema.sql` and `market/load_market.py` written. 9 tests OK on a disposable PostgreSQL 16; rehearsal there with the 524,618 real candles: all equal to the files, and a second load adds nothing. Oscar then ran it on `sultan_ai`: 29 assets, 524,618 candles, 100 MB, all equal to the files. No criterion is claimed |
| 2026-12-27 | Stage B, step 2 | `market/update_market.py` and `market/install_job.py` written: one launchd job at 9:30 and 18:10, which recovers missed candles and fails if an asset is not up to date. 8 tests OK with a simulated Binance and a disposable PostgreSQL: missed runs, no network, one asset down, frozen source, database down. Oscar installed it at 10:23: first run OK, 29 assets up to date, 0 new candles. The first scheduled run is still to be seen |
| 2026-12-27 | Stage B, step 3 | `market/indicators.py`: V1's 27 indicators plus four inputs of rule 1.0, for the 29 assets on both timeframes. A pivot is stored on the candle where it becomes known, never earlier. On the real candles: 12 formulas repeated without pandas agree within 1e-11; ATR, volume mean and pivots equal the reference diagnostic for BTC and ETH; V1's values of June agree on 44,666 of 45,012 rows, and the other 346 follow two 4h candles that V1 lacks (2026-05-10 20:00 and 2026-05-11 00:00). 6 tests OK. Oscar then ran it on `sultan_ai`: 524,618 of 524,618 candles calculated. No criterion is claimed |
| 2026-12-27 | Stage B, step 4 | `market/confirm.py`: a candle is final after a second equal read at least 60 seconds later; one that differs is downloaded again and its old values kept. `market/punctuality.py`: result of the seven-day test. Runs at 7:10, 9:30, 10:10, 14:10, 18:10 and at login. 19 tests OK; rehearsal from the present state of the owner's database with his 524,618 candles and a simulated Binance: all final. Oscar installed it at 13:08: 524,618 candles confirmed, 29 assets up to date. The test starts with the 18:00 close. No criterion is claimed |
| 2026-12-27 | Stage B, step 2 | First scheduled download, 14:10: 29 new candles, 29 confirmed, 29 assets up to date in 62 seconds. Seen in the log of the owner's Mac |
| 2026-12-27 | Audit, round 1 | Corrections authorized by Oscar on commit `d3addd4`. `punctuality.py`: frozen list and counts, five states, and the two false approvals of the auditor as tests; 11 tests OK. `analyze.py`: P-A reads every known interval, P-B needs a stated start on or before the ranking day, P-C removed; 63 tests OK. With them the January ranking settles 0 of 20 places, as the strict result does |
| 2026-12-27 | S-01 | Both Binance sources are kept: 40 candles differ in volume, on six dates, and two in price. The archive is the provisional reproducible reference; which one is historically right is not established. The candles of the 29 assets come from the live endpoint and have not been compared with the archive |
| 2026-12-27 | Stage B, F-07 | Nothing is calculated with a candle that lacks its second read, its own or an earlier one: `derived.py`, `update_market.py` and the views `market.structure_final` and `market.indicators_final`. Installed in the working copy at 16:49, between two runs. First run with it: 18:10 |
| 2026-12-27 | B4, B5, B8 to B11 | `stage_b_evidence.py`, offline: the ten wrong candles of V1 resolved; 127 missing candles, none daily, counted twice; ATR, volume mean and pivots equal to the reference without tolerance; the four fingerprints and the counts 71/192, 82/188, 11/57 and 10/32 on V1's and on V2's candles; 465 and 103 eligible cases, now with the real traded amount; 58 files rebuilt from the raw answers without a difference |
| 2026-12-27 | B1, B4, B5, B12 to B14 | `database_evidence.py` written and rehearsed on a disposable PostgreSQL. Waits for the owner to run it |
| 2026-12-27 | B1, B4, B5, B12 to B14 | Oscar ran `database_evidence.py` on `sultan_ai`: 524,647 candles, all equal to the files, `RESULT: OK`. [Database evidence](V2_1_STAGE_B_DATABASE.md) |
| 2026-12-27 | B2, B4 | After round 3. B2: the V2.2 report says that its results support no claim about D1's universe or the mandate. B4: `stage_b_evidence.py` writes the inventory of V1's 171,732 versions, raw and curated, one row each; every version read after the close equals V2's candle. No download |
| 2026-12-27 | B6, B7 | First close of the seven-day test, 18:00: the 58 candles, 4h and daily, were final before 18:12, inside the 30 minutes |
| 2026-12-29 | B6, B7 | Third day of the seven-day test, `punctuality.py` run by Oscar: 116 of 116 daytime candles, 174 of 174 at night and 58 of 58 daily on time; none late, missing or invalid. The runs of 7:10 of the 28th came at 9:07 and count, because nights are measured from when the Mac is on |

## Risks

- Keeping CoinMarketCap data may require a continuous subscription or a written
  exception. This can change the cost of D1.
- Retired prices may be incomplete. The honest result is a shorter period.
- The volume floor may leave well under 22 assets. The count is reported, not adjusted.

## Audit record

One row per verdict. `Criteria` is an identifier, a list (A1, A3) or All. `Verdict` is
Verified or Rejected. The latest row for a criterion applies. Verdicts on this scope as a
document belong to criterion 7 of V2.0.

| Date | Auditor | Criteria | Verdict | Notes |
| --- | --- | --- | --- | --- |
| 2026-12-27 | ChatGPT | A2 | Verified | Relayed by Oscar. Documentary criterion only: the seven questions are documented. Written permission for permanent retention remains unconfirmed. |
| 2026-12-27 | ChatGPT | A1, A4, A5 | Verified | Round 1, commit `d3addd4`, relayed by Oscar. A1: 33,690 4h candles expected, 10 missing, none daily; the holes must not be called exchange-wide. A4: seven days, two reads 61.4 seconds apart, mean 1,776,317,962.47 USDT. A5: the results support the partial conclusion; asks to separate published from demonstrated access |
| 2026-12-27 | ChatGPT | B1, B5, B8, B9, B10, B11, B12, B14 | Verified | Round 3, commit `18302c0`, relayed by Oscar. B12: his own run on PostgreSQL. B14: to be confirmed again at closure |
| 2026-12-27 | ChatGPT | B2, B4 | Verified | Round 4, commit `27bc92d`, relayed by Oscar. B2 had been rejected in round 3 for one missing sentence. B4: 171,732 versions intact and 32 more |
| 2026-12-27 | Owner | A3 | Verified | Closed as partial feasibility evidence. ChatGPT had left it Not verified only for lack of this approval, and found its text adequate. It is not a reconstruction of D1 |

Round 3, commit `18302c0`: A3 Not verified, "Evidencia parcial válida", waits for the owner's formal approval. The Stage B verdicts
are in "Stage B: where each piece of evidence is". Round 4, commit `27bc92d`: B2 Verified; B4 Verified, with the 171,732 versions intact and
32 more, added by V1's own run of 18:05; A3 Not verified, its corrected text is adequate and waits for the owner.

Not in the table, because it has only two verdicts. **A3: Not verified.** It is accepted as partial evidence, not
as a validated reconstruction of D1. **B6 and B7: Objection** to the evaluator, not to the schedule or to the
collection: it could pass without data. It is corrected and waits for the second audit. S-01 and S-02 were
confirmed. P-A and P-B must be corrected; P-C was rejected.

## Owner acceptance

Not given.
