# V2.1 Stage A — Handoff to Claude Build

Prepared 2026-12-26 by Claude (General). The scope and the criteria are in the
[V2.1 record](V2_1_DATA_AND_FEATURES.md); if this page differs, the record is right.

## Authorization

Oscar, 2026-12-26: "I authorize only Stage A of V2.1, criteria A1 through A5, at zero
cost." Spending and Stage B are not given.

**Question to answer:** can the data D1 needs be obtained and kept without paying?
**Finish:** a report, then stop. "No" and "partly" are valid answers.

## Read first

1. [V2.1 record](V2_1_DATA_AND_FEATURES.md): definitions, Stage A, O-2, criteria A1 to A5
2. [Local evidence](V2_1_LOCAL_EVIDENCE.md): what V1 stores
3. `MASTER_STATUS.md` §§3, 8 and 9, and D1 in `V2_DECISION_LOG.md`

## Before starting

- Record Git status and the current commit. Run `python3 -B build_status_board.py --check`.
- Change the phase of V2.1 to In progress in `MASTER_STATUS.md` §9 and rebuild the board.
- Test access to `data.binance.vision` and `api.binance.com`. If either is blocked, do not
  look for a way around it. Give Oscar one command to run in Terminal on his Mac, and say
  what it downloads.

## Work, in this order

| Step | Do | Evidence |
| --- | --- | --- |
| A4 | BTCUSDT daily candles for 26 May to 1 June 2025, seven complete UTC days, from the raw Binance response. Show position 5 and position 7 per day, sum and mean. Match position 5 to V1. Check that position 7 lies between low × base and high × base. Show USDT at 0.95 and 1.05 | Table and raw files |
| A1 | The five withdrawals, 4h and 1D, per listing interval. Take listing dates from the data and a dated source. Count expected candles independently of the download. List every missing stretch | One row per interval and timeframe, plus the missing stretches |
| A2 | Answer the seven CoinMarketCap questions from official pages, with date and link. Ask Oscar to send the message below. No answer by the report date is recorded as unanswered | Table: confirmed in writing, our reading, unanswered |
| A3 | Review of 2026-01-05 with the ranking of 2026-01-04, from ranking to final list, every filter as pass, fail or unverified. O-1 to O-5 are applied as proposals and labelled so | Review table and what is unknown |
| A5 | The report, with a recommendation for one of the three owner decisions | `V2_1_STAGE_A_REPORT.md` in this folder |

A4 and A1 need no account, so they come first.

### Rules for A3

- **The ranking of 2026-01-04 leaves the free one-year window about 2027-01-04.** After that,
  use the oldest first Monday available and say so.
- Oscar creates the free CoinMarketCap account, accepts the terms and puts the key in
  `V2/02 Data Platform/.env`, which Git ignores. Never ask for the key in chat or print it.
- One request for 100 assets costs one credit by the documentation. Do not download more
  dates than the review needs.
- A3 is Done if the review is shown, or if the free source or its terms prevent it and that
  is documented. If only the account is missing, A3 stays Open and is reported so.
- For spread, supply concentration, notices and frozen withdrawals, look for free dated
  sources. Report how many checks have evidence and how many do not (finding P-13).

### Message for CoinMarketCap support, for Oscar to send

> I am evaluating the API for a private, non-commercial research project. Before
> subscribing I need written answers:
> 1. Which agreement applies to the free Basic plan: Personal or Commercial?
> 2. Does Basic include /v1/cryptocurrency/listings/historical for the last 12 months?
> 3. Do those snapshots include cryptocurrencies that are now inactive?
> 4. What is the price of one month of Startup without a yearly term, and when does a
>    cancellation take effect?
> 5. After cancelling, may I keep the raw historical rankings I downloaded, for private
>    use? Your terms ask to destroy all Content on termination.
> 6. After cancelling, may I keep my own monthly lists of selected assets, derived from
>    those rankings?

## Where things go

| What | Where |
| --- | --- |
| Scripts and their tests | `V2/02 Data Platform/stage_a/` |
| Raw downloads | `data/raw/v2_stage_a/`, ignored by Git. Keep request, time received and SHA-256 |
| CoinMarketCap data, including the ranking table of A3 | Only in that ignored folder until question 5 is answered. The report cites the file and its fingerprint, and shows counts and conclusions |
| Report | `V2/99 History/V2_1_STAGE_A_REPORT.md` |

## Limits

- No payment, no trial that asks for a card, no other ranking provider.
- No change to V1, its two scheduled jobs, PostgreSQL, the frozen D2 rule and diagnostic,
  the Memo, the Blueprint or the governance flags.
- Public market data only; no trading credentials.
- No signals, hits, misses, returns or profitability. Prices are read for coverage, volume
  and identity.
- No scheduled ingestion, no 22-asset dataset, no database: that is Stage B.
- No commit or push. Oscar does both.

If something needs one of these, stop and ask.

## Delivery

1. For each of A1 to A5: Done with a link to its evidence, or Open with the reason. Audit
   stays Pending; only Oscar and ChatGPT give verdicts.
2. The report opens with the answer and the recommendation: continue free, approve a named
   paid option, or pause or reduce coverage. Then what was found, **what could not be
   verified**, commands with their real output, versions, and Git status.
3. It also gives Oscar what he needs for O-3, O-4 and O-5, without deciding them.
4. Rebuild the board, run `--check` and `test_status_board_rules.py`. The tests assume the
   state of today; if a case fails only because the state moved on, report it.
5. Write a short handoff for ChatGPT, tell Oscar in Spanish, and **stop**. The phase stays In
   progress. Do not prepare or begin Stage B.
