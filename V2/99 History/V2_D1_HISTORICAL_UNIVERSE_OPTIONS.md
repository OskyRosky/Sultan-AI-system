# D1 — Which assets could actually have traded?

Prepared 2026-12-26 for owner decision. OPEN. V2.0 planning.

The choice governs Stage 02 membership, Stage 03 coverage and the population to which every later result applies. The target is roughly 22 USDT pairs. Investment_Memo_Trading.docx §§3.1–3.2 specifies BTC and ETH as core, a first-Monday CoinGecko market-cap review, a USD 50M seven-day average volume floor, at least 12 months of history and additional exclusions. “Top 20” by global rank and “20 additional altcoins” can yield different lists. The proposed reading below preserves the written global rank limit.

| Option | Cost and schedule | Evidence supported | Claim or action ruled out |
| --- | --- | --- | --- |
| A. Reconstruct monthly eligibility using information available at each review | Highest archival and reconciliation effort. Coverage of inactive assets, listings and exclusions determines the start date. Archive fees and lead time are unverified. | Historical evaluation of the mandate in periods with verifiable inputs, including former constituents. | A guaranteed 22-pair panel, pre-listing trades and mandate-level claims for unverifiable months. |
| B. Freeze a dated present-day basket and look back | Lower initial data cost and earliest first backtest. Forward monthly membership collection can begin separately. | Descriptive results conditional on today's survivors, with the selection date, membership and bias disclosed on every result. | A representative historical test of the monthly mandate. Splitting these survivors into training and test periods leaves membership selected with hindsight. |

**Recommend A.** At each first-Monday cutoff, retain BTC and ETH as core identifiers, take other distinct eligible assets within the published global top 20, and map them to spot/USDT listings then available. Fix the cutoff, timezone, source for the trailing seven completed days of USD volume and effective execution time before examining returns. Apply the Memo exclusions. Keep an audit row per candidate, including exclusions, source date, listings and delistings. A rank exit prevents new entries. Existing positions follow ordinary exits while executable. Document forced exits or unobservable fills separately.

Keep fewer assets when warranted. Do not fill empty slots from lower ranks. Require 12 months of prior data plus sufficient feature warm-up at the decision date. Core designation cannot produce a valid trade before usable history exists. Report membership, tradable counts, unavailable inputs, dates and observations for each pair. Compare strategies on common calendar windows as well as reporting each pair's available history.

An unknown rank list makes the month unverifiable. A known rank list with missing eligibility evidence leaves the affected assets unverified. Disclose incomplete periods separately and reserve full-mandate claims for complete coverage. If archives are insufficient, shorten the historical claim and collect dated evidence prospectively. Owner approval of A would include this fallback and the global-rank interpretation. No archive acquisition or delivery estimate has been verified.

Project references: V2 MASTER_STATUS §§3–4; Investment_Memo_Trading.docx §§3.1–3.2. Provider reference: [CoinGecko endpoint overview](https://docs.coingecko.com/reference/endpoint-overview).

---

## Verification addendum — 2026-12-26 (V2 General)

Added after checking the paper against the repository and public provider pages.
Text above is unchanged. Decision state: OPEN.

1. **The literal Memo universe is about 10 pairs, not 22.** In the CoinGecko
   ranking of 2026-12-26, ranks 1-20 include five stablecoins (USDT, USDC, USDS,
   USDe, DAI), two exchange tokens with no Binance USDT pair confirmed (LEO, WBT),
   XMR (delisted by Binance 2024-02-20) and HYPE (Binance spot since 2026-09-24,
   under 12 months of history). Candidates left: BTC, ETH, BNB, XRP, SOL, TRX, ZEC,
   DOGE, LINK, ADA. Rank 8 was missing from the page read and is unverified. The
   Memo's 7-day volume, spread and supply-concentration filters were not applied.
2. **The owner must therefore choose the reading (sub-decision D1b).**
   Literal: global top 20, no Memo change, about 10 pairs today.
   Filtered: top 20 altcoins ranked after removing stablecoins, wrapped and
   tokenised assets and assets without a Binance USDT pair. Ceiling 22, usually
   fewer after the USD 50M floor. This clarifies Memo §3.1 and needs owner
   authorization. This addendum recommends filtered, replacing the literal reading
   recommended above, because the literal one cannot meet the 22-pair requirement.
3. **Archive cost is now bounded.** CoinMarketCap publishes daily ranked historical
   listings; full lookback starts at its Startup plan (reported USD 95/month, or 79
   billed yearly). CoinGecko full history starts at Analyst (USD 129/month), but no
   ranked historical endpoint was found, so ranks would be rebuilt coin by coin,
   inactive coins included. One paid month may suffice. The Memo names CoinGecko;
   using CoinMarketCap for history is a source deviation to authorize.
4. **Delisted price history appears to be free.** Third-party projects report that
   data.binance.vision keeps delisted spot pairs (LUNA, FTT and others). Not verified
   first-hand: the host is blocked from this session. They also report that LUNAUSDT
   holds two different coins, so instruments need identity rules, not symbols alone.
5. **Option B conflicts with V1 contracts.** Stage 06 D-037 requires universes
   available at the time. D-039 says declared survivorship does not automatically
   qualify for clean temporal certification, and `gap_aware_simulation_core.py`
   rejects packages whose temporal status is not certified. B may need a contract
   change, not only a disclosure.
6. Historical spread, supply concentration and regulatory notices may not be
   recoverable. Record them as unverified for past months.

---

## Outcome — 2026-12-26

DECIDED by the owner: option A, with the filtered reading, monthly review and
daily exclusions. `V2_DECISION_LOG.md` holds the authoritative text. The OPEN
labels above record the state when this paper was written.
