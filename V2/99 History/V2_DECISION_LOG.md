# V2 Decision Log

Architectural, risk, data and operational decisions taken during V2.
One row per decision. Record the date it was taken, not the date it was
written down; if a row is retrospective, say so in the row.

| Date | Decision | Rationale | Impact |
| --- | --- | --- | --- |
| 2026-12-26 | V1 closed as Proof of Concept; V2 opens as Minimum Viable Product with everything functional and verified but no capital committed; V3 reserved for live trading with real money. | V1 proved architectural feasibility. The owner wants the system working for real, and fully corroborated, before any money is at risk. | V2 inherits every V1 governance flag unchanged. V2 closure does not authorize live trading. |
| 2026-12-26 | The `Investment_Memo_Trading.docx` §7.2 promotion gate is adopted unchanged as the V2 acceptance criterion, with technical completion separated from campaign outcome across five milestones. | The gate defines what "ready for live" means, but conflates whether the software works with whether a strategy earns. Separating them lets the team report accurately when the MVP is sound and the strategy is not. | V2 ends when all five conditions hold. Four of them (OI-02 to OI-05) are not yet measurable and must be defined first. Criteria 1 and 2 run in calendar time. |
| 2026-12-26 | Working model reduced from fourteen chats to three: General, V2 Build, V2 Web. | Fourteen chats in V1 made the project hard to follow and let state drift out of the repository. | Each chat must write its state into `V2/99 History/` while working, not at the end. |

## Open decisions

These block the build. See `MASTER_STATUS.md` §3 for the full statement of each.

| ID | Decision | State |
| --- | --- | --- |
| D1 | Historical universe: reconstruct the top-20 ranking month by month, or accept and document survivorship bias | OPEN |
| D2 | Multiple testing correction: implement before or after the empirical research | OPEN |
| D3 | Spot only, or futures/perpetuals to allow short positions | OPEN |

D3 would require amending the Investment Memo, which is a frozen authoritative
document. That amendment needs separate owner authorization.
