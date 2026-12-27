# V2.1 — Data and Features

- Chat: Build
- Type: Implementation
- Status: DRAFT for owner and ChatGPT review. Not authorized. Nothing here has been
  built.
- Phase: see `MASTER_STATUS.md` §9 (the only place where the phase is recorded)

## Purpose

Deliver the data that [rule 1.0](V2_D2_RULE_1_0.md) needs, for every asset eligible under
D1, on 4-hour and daily candles, in a state the owner can inspect. It produces no
signals and measures no outcomes.

## Starting point, checked 2026-12-26

| Fact | Consequence |
| --- | --- |
| Only BTCUSDT and ETHUSDT exist, from 2017-08-17. Curated candles were current | The other assets, retired ones included, have to be obtained |
| Ingestion runs twice a day, 10:05 and 18:05 Costa Rica. Since June its longest pauses were about 1 day 16 hours | Too slow for 4-hour signals. The computer must be on for runs to happen |
| Each 4-hour series has 8 known gaps (2018 to 2020) and one candle with zero volume. Daily has none | They must be visible, never filled |
| On 3,409 complete days, daily candles equal the six 4-hour candles except on one or two days per asset | A cheap consistency check exists and its differences need an explanation |
| D1's 12 months of history cut the BTC and ETH research cases from 533 to 484 on 4h and from 110 to 107 on daily. A USD 50M floor on Binance pair volume cuts them to 465 and 104 | D2's reference counts are an upper bound for these two assets |
| V1's PostgreSQL connection test was never run | It is part of this block |

## Scope

**Stage A, feasibility. No payment.**
Check that prices of retired assets can be obtained, that CoinMarketCap's free plan
answers as expected, and that its terms allow keeping the data. Then stop: the owner
decides on any subscription.

**Stage B, delivery.** Starts only after that decision.
Monthly membership, daily exclusions, candles for every asset ever eligible, the
inspection report, the inputs of rule 1.0, and scheduled ingestion.

New code lives in `V2/02 Data Platform/` and `V2/03 Feature Engineering/`. V1 stays as it
is and its two scheduled jobs keep running until the owner accepts the replacement.

**Out of scope:** signals, zones, market condition, screen alerts, hits, misses, returns,
the web, Motor C, paper trading, orders, trading credentials, other exchanges, and
regenerating V1's 27 technical features, which rule 1.0 does not use.

## Decisions needed from the owner before authorization

D1 is decided. These operating details are not (findings A-04 to A-07, A-09).

| ID | Question | Proposal |
| --- | --- | --- |
| O-1 | When may an excluded asset return? | At the next monthly review, if it passes everything. Its place stays empty until then |
| O-2 | From when does each fact count? All in UTC | Monthly list: data to the close of the Sunday before, in force from Tuesday 00:00. Volume: last complete day, in force from 04:00. Notices: from the next 4-hour candle after publication, or the next day if only the date is known |
| O-3 | Which volume must average USD 50M over 7 days? The Memo does not say | The asset's Binance USDT pair. It can be verified from the candles and is the market being read. It is stricter than a global figure, so fewer assets may qualify |
| O-4 | Do the exclusions also apply to BTC and ETH? Memo §3.1 says always included, §3.2 lists automatic exclusions | Yes. They need no ranking, but they do need 12 months of history and the volume floor |
| O-5 | Are tokenised gold, stocks or funds altcoins? | No. Exclude them |
| O-6 | What are results called? | Evaluations of the V2 universe approved by the owner, which differs from the Memo text in filter and source |
| O-7 | May the computer stay on, awake and connected? | Needed for 4-hour freshness. Otherwise the freshness criterion cannot be met on this machine |

## Gates

Dated entries only. `By` names who gave the gate, not who typed it.

| Gate | Date | By | Statement |
| --- | --- | --- | --- |
| Scoped | 2026-12-26 | Claude (General) | Scope and criteria drafted; pending owner and ChatGPT review. |
| Authorized | — | — | Not given |
| Delivered | — | — | Not given |
| Accepted | — | — | Not given |

## Acceptance criteria

`Delivery` is Open or Done; Done needs a link to an existing evidence file.
`Audit` is Pending, Verified or Rejected and must match the audit record.

| # | Criterion | Evidence | Delivery | Audit |
| --- | --- | --- | --- | --- |
| 1 | Stage A: 4h and daily prices obtained for five retired assets, old LUNA and FTT among them, each identified by asset and dates and not by ticker alone. If any fails, the report says how the historical period must shrink | — | Open | Pending |
| 2 | Stage A: CoinMarketCap free plan tested, and price, coverage and terms for keeping data confirmed in writing. The owner's decision on payment is recorded before Stage B starts | — | Open | Pending |
| 3 | Monthly membership for every review date in the period, at most 22 assets, with each candidate's rank, result and reason. Old LUNA is in the list of 2022-05-02 if it passes the filters, and blocked after its delisting. A month without evidence reads unverified | — | Open | Pending |
| 4 | Every daily exclusion of Memo §3.2 shows its value, date, source and state: passes, fails or unverified. None is assumed to pass | — | Open | Pending |
| 5 | Membership and exclusions for a past date are identical when recomputed with all later information removed, on at least 20 dates | — | Open | Pending |
| 6 | Closed 4h and daily candles, UTC boundaries, for every asset ever eligible, from 12 months before its first eligible date where they exist. No open candle is stored as closed. Differences between daily and the six 4h candles are listed | — | Open | Pending |
| 7 | One report shows, per asset and timeframe: first and last candle, expected and present candles, every missing interval, zero-volume candles and age of the last closed candle. Its totals match an independent count. No gap is filled | — | Open | Pending |
| 8 | For seven consecutive days, at least 95% of the closed candles of the current list are available within 30 minutes. Every late one is explained and recovered | — | Open | Pending |
| 9 | ATR, 20-candle volume mean and pivots of rule 1.0 match the reference diagnostic exactly for BTC and ETH, and exist for every asset and timeframe with their first usable date | — | Open | Pending |
| 10 | BTC and ETH keep their V1 history: the reference diagnostic, run on the new candles to 2025-12-31, still gives 71/192 and 82/188 research cases on 4h, 11/57 and 10/32 on daily, before applying D1 eligibility. Any difference is traced to a candle | — | Open | Pending |
| 11 | A documented command rebuilds the dataset from stored raw data with the same fingerprint. Versions, sources and run dates are recorded. PostgreSQL is tested, and all tests pass or are listed as not run | — | Open | Pending |
| 12 | Only public market data and the ranking key are used. No key or password is in Git or in logs. No signal outcome is computed, 2026 included, and governance flags are unchanged | — | Open | Pending |

## Risks

- Retired prices or old rankings may be incomplete. The honest result is a shorter
  period, not a filled gap.
- Spread, supply concentration and regulatory notices may not be recoverable for past
  dates. They will read unverified, and those months support no claim about the mandate.
- The strict volume floor may leave well under 22 assets. The count is reported, not
  adjusted.
- About USD 95 for one month of CoinMarketCap is an estimate and is not approved.

## Audit record

One row per verdict. `Criteria` is a number, a list (1, 3) or All. `Verdict` is
Verified or Rejected. The latest row for a criterion applies.

| Date | Auditor | Criteria | Verdict | Notes |
| --- | --- | --- | --- | --- |

## Owner acceptance

Not given.
