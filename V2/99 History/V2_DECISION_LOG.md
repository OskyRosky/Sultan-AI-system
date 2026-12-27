# V2 Decision Log

Architectural, risk, data and operational decisions taken during V2.
One row per decision. Record the date it was taken, not the date it was
written down; if a row is retrospective, say so in the row.

| Date | Decision | Rationale | Impact |
| --- | --- | --- | --- |
| 2026-12-26 | V1 closed as Proof of Concept; V2 opens as Minimum Viable Product with everything functional and verified but no capital committed; V3 reserved for live trading with real money. | V1 proved architectural feasibility. The owner wants the system working for real, and fully corroborated, before any money is at risk. | V2 inherits every V1 governance flag unchanged. V2 closure does not authorize live trading. |
| 2026-12-26 | The `Investment_Memo_Trading.docx` §7.2 promotion gate is adopted unchanged as the V2 acceptance criterion, with technical completion separated from campaign outcome across five milestones. | The gate defines what "ready for live" means, but conflates whether the software works with whether a strategy earns. Separating them lets the team report accurately when the MVP is sound and the strategy is not. | V2 ends when all five conditions hold. Four of them (OI-02 to OI-05) are not yet measurable and must be defined first. Criteria 1 and 2 run in calendar time. |
| 2026-12-26 | Working model reduced from fourteen chats to three: General, V2 Build, V2 Web. | Fourteen chats in V1 made the project hard to follow and let state drift out of the repository. | Each chat must write its state into `V2/99 History/` while working, not at the end. |
| 2026-12-26 | D1, D2 and D3 are prepared by V2 General — question, options, consequences, recommendation — and decided by the owner, not by the executing chat. | The three decisions change the scope and the credibility of everything downstream. A chat that both frames and resolves them has no check on it. | V2 General produces an options paper per decision. No Build block starts on dependent work until the owner's decision is recorded in this file. |
| 2026-12-26 | `V2/99 History/MASTER_STATUS.md` is authoritative on V2 state; chat prompts are starting material and go stale. | The first version of the General prompt declared V2 `IN PROGRESS` while the tracker said `NOT STARTED`. Two sources of truth is how the V1 December drift started. | Every chat reads MASTER_STATUS before reporting state, and corrects the prompt where they disagree rather than repeating it. |
| 2026-12-26 | The six-phase block cycle documented in `MASTER_STATUS.md` rev 0.6 §8 is approved: Scoped, Authorized, In progress, Delivered, Audited, Accepted, with Returned for rejected criteria. | Work advances in blocks that the owner and ChatGPT can audit, with evidence, verdicts and acceptance recorded separately and visible on the board. | Applies to every V2 block. Approving the cycle authorizes no block and gives no audit verdict or acceptance. |
| 2026-12-26 | Web implementation with fixtures waits until D1, D2 and D3 are recorded and the owner explicitly authorizes the Web block. | MASTER_STATUS §1 and §3 disagreed. One authorization rule for all implementation avoids exceptions, at the cost of V2.7 not advancing in the meantime. | V2.7 stays `Not started`. The Web brief is aligned. Permitted diagnostic work (MASTER_STATUS §3) is unchanged. |
| 2026-12-26 | D1: historical universe reconstructed point in time (option A). (1) The list is reviewed on the first Monday of each month and governs new entries only. (2) Memo §3.2 exclusions are checked daily and block an asset at once. (3) The top 20 altcoins are counted after removing stablecoins, wrapped tokens and assets without a Binance USDT pair; with BTC and ETH the ceiling is 22, and empty places are not filled with assets that fail the filters. (4) CoinMarketCap is the source for historical rankings. (5) Months or exclusions without sufficient evidence are marked unverified and support no mandate-level claim. | Using today's list over history keeps only assets known to have survived. LUNA ranked 8 on 2022-05-02 and was delisted on 2022-05-13; today's list would hide that loss. Monthly admission is stable, auditable and already in the Memo; weekly review would not have removed LUNA, still ranked 14 on 2022-05-09. Fast protection comes from exclusions and risk rules. | Points 2 to 4 are owner clarifications of Memo §§3.1 and 3.2; the frozen document is not edited. Meets V2.1's technical dependency and does not authorize V2.1. Any data subscription needs separate owner approval. Options: [V2_D1_HISTORICAL_UNIVERSE_OPTIONS.md](V2_D1_HISTORICAL_UNIVERSE_OPTIONS.md). |
| 2026-12-26 | First V2 delivery: real market data, visual market analysis, and explained, timestamped bullish and bearish signals. The system identifies rising, falling or ranging conditions, marks support and resistance zones, shows the price action and volume evidence behind each signal, and can say "no confirmed signal". | The owner wants to see and understand signals, and check later what happened, before considering execution. | The delivery can have its own closure. No later delivery is committed. When V2 as a whole closes stays open (finding P-01). D1's universe and daily exclusions decide which assets may signal; treatment of open positions moves to execution planning. |
| 2026-12-26 | D3, for the first delivery: the system issues and records signals only. The choice between spot and derivatives for execution is deferred and tracked as D3-E. | A bearish signal is informative without a short position, so the instrument need not be chosen to deliver signals. | Paper trading, agent execution and capital allocation are outside this delivery. The real-capital boundary is unchanged: V2 commits no capital. No Memo change. No block authorized. Options: [V2_D3_INSTRUMENT_MANDATE_OPTIONS.md](V2_D3_INSTRUMENT_MANDATE_OPTIONS.md). |
| 2026-12-26 | Provisional: the owner accepts `V2_D2_SIGNAL_VISUAL.html` as a working illustration for this planning round. | It shows the signal clearly enough to finish the rule. The final Web experience will need more detail. | Not an approval of D2, of the Web design or of any block. |
| 2026-12-26 | Motor C stays outside the first delivery, by explicit owner preference. | The first delivery concentrates on price, zones and volume. | Confirms the scope already marked in `MASTER_STATUS.md` §9. V2.5 stays not committed. |
| 2026-12-26 | Two timeframes for every asset eligible under D1: 4 hours and 1 day. Each has its own bullish, bearish and "no confirmed signal" states. A daily signal need not confirm a 4-hour one; the web shows whether they agree. | These are the timeframes the owner will use to read the market. They match Memo §4.1. | Data, signals and web cover both. The signal rule and its five-day evaluation are part of D2, still open. |
| 2026-12-26 | Order execution belongs to V3, the stage that operates with real money, and needs separate owner authorization. V2 does define what confirms and invalidates a buy or sell signal; a sell signal is a bearish or exit condition, never a short or an order. | V2 concentrates on reading the market and issuing explained signals. | D3-E is decided before V3 execution work. Paper trading and the closure of V2 as a whole stay undecided (P-01). First recorded the same day as placing the buy and sell rules in V3; corrected after the owner's clarification. |

## Open decisions

These block the build. See `MASTER_STATUS.md` §3 for the full statement of each.

| ID | Decision | State |
| --- | --- | --- |
| D1 | Historical universe: reconstruct the top-20 ranking month by month, or accept and document survivorship bias | DECIDED 2026-12-26 |
| D2 | Signal evidence: the price, zone and volume rule, how high and ordinary volume are compared, and what counts as favorable | OPEN |
| D3 | First-delivery scope: signals only, no execution | DECIDED 2026-12-26 |
| D3-E | Execution instrument, spot or derivatives. Deferred to V3; needed only before execution work | OPEN |

Choosing derivatives under D3-E would require amending the Investment Memo, which
is a frozen authoritative document. That amendment needs separate owner authorization.

## Open questions that do not block the build

| ID | Question | Must be answered before |
| --- | --- | --- |
| OI-02 | Paper PnL window definition | The paper campaign starts |
| OI-03 | Backtest/paper gap metric | The paper campaign starts |
| OI-04 | Paper MDD basis | The paper campaign starts |
| OI-05 | Kill-switch test definition | The paper campaign starts |
| OI-06 | What status is recorded if the MVP works and the paper campaign ends below the thresholds | Stage 09 runs |

OI-06 was opened 2026-12-26 on the reasoning that a rule written after the
result gets written to fit it. The expected answer is that milestones 1 to 3
can be met while milestone 4 is refused, `strategy_promotion_status` stays
`not_promoted`, and the campaign is documented as completed and failed.
