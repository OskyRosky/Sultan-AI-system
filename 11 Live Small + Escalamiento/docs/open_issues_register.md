# 11 Live Small + Escalamiento — Open Issues Register

- Component: 11.0
- Created: 2026-12-05 (America/Costa_Rica), execution Block 1
- Rule: an open issue is never resolved by assumption. Contracts that depend on
  an open issue state the question and cite this register. An unresolved item
  is a blocking state, never a pass.

Columns: "Source finding" is what the sources say. "Proposal" is the executor's
recommendation and has no authority until the orchestrators decide.
"Needed by" is the latest point at which a decision or formal disposition is
required.

## 1. Register

| ID | Issue | Source finding | Proposal | Needed by |
|---|---|---|---|---|
| OI-01 | Live-small capital discrepancy | Blueprint §5 Fase 5: live with minimum capital, at most 5–10% of total capital. Memo §2 and §7.1: $1,500 real (37.5% of the ~$4,000 total stated in Memo §1–§2). | Record both. Blueprint §3.2 (Capa 0) and §4 make the mandate the governing source for limits and capital scaling, so Stage 11 cites the Memo values as the documented limit and records the Blueprint figure as a conflicting statement. Neither document is modified. | Owner decision or formal disposition before Stage 11 acceptance (end of Block 4); must be visible in the 11.3 capital section. |
| OI-02 | Paper PnL window | Memo §7.2: minimum 4 weeks of paper with documented positive PnL. Blueprint §7: minimum 4 weeks of paper with documented daily PnL. `09/docs/05`: "4 weeks with positive PnL"; flag `positive_pnl_4_weeks`. No source says "consecutive", or whether positivity is cumulative or per week. | Record as undefined; V2 must define the measurement before evaluation. | Carried forward; stated as open in 11.2. |
| OI-03 | Backtest/paper gap metric | Memo §7.2 and Blueprint §7: gap/difference < 20%. Metric, reference periods and method are not defined; `09/docs/05` lists the comparison methodology as required V2 evidence and a V2 schema gap. | Record as undefined. | Carried forward; open in 11.2. |
| OI-04 | Paper MDD basis | Memo §7.2: paper MDD < 15%. Basis (notional $1,500 per Memo §2) and window are not stated. `10/docs/02` §3.2 separates it from the 20% system drawdown. | Record as undefined; keep the separation. | Carried forward; open in 11.2. |
| OI-05 | Kill-switch test definition | Memo §7.2: kill-switch tested and working. Blueprint §7: kill-switch tested; blocking on kill-switch failure. No test protocol exists; `09/docs/05` lists kill-switch test evidence as a V2 schema gap. | Record as undefined. | Carried forward; open in 11.2 and 11.4. |
| OI-06 | Scaling gate definition | Memo §2: live-small positive for 8 consecutive weeks. Memo §7.2: minimum 8 weeks with positive metrics; no circuit-breaker activation without diagnosis. Blueprint §7: 8 weeks of profitable live-small, live metrics match or exceed paper, no risk-control breaches, no documented execution anomalies. "Positive metrics" and "profitable" are not defined. | Record all conditions; treat them as cumulative only if the orchestrators confirm. | Carried forward; open in 11.2. |
| OI-07 | Scaling increments | Memo: up to $3,000. Blueprint §4: gradual scaling with observation periods. No step size or observation period is stated. | Record as undefined; no increments are proposed. | Carried forward; open in 11.3. |
| OI-08 | Per-trade limit revisions | Memo §5.1: 1% → 1.5% after 8 documented positive weeks (live-small); 1.5% → 2% if the previous 3 months justify it (live-scaled). Criteria undefined. Memo §10 requires a new mandate version for daily, weekly or drawdown limit changes; per-trade limits are not listed. Risk policy prohibits automatic limit changes. | Record; any revision is manual, governed and outside V1. | Carried forward; open in 11.3. |
| OI-09 | Absolute vs percentage limits | Memo §5.1–§5.2 state absolute amounts computed on $1,500 ($15, $300, $900). Under live-scaled (up to $3,000) the percentage and the absolute amount diverge. | Record; cite percentages as the rule and absolute amounts as live-small illustrations only if the orchestrators agree. | Owner decision before 11.3 is written. |
| OI-10 | Downgrade, rollback and reactivation | Memo §7.2 and Blueprint §7 define automatic deactivation; Memo §10 requires formal review after a drawdown or kill-switch activation. No source defines live-scaled → live-small downgrade or re-promotion after reactivation. | Record as undefined; 11.4 documents only what sources state plus the "missing means blocked" rule. | Carried forward; open in 11.4. |
| OI-11 | Governance-state terminology | `live_trading_status = not_allowed` in `09/docs/99_paper_trading_closure.md` L18, `99 History/MASTER_STATUS.md` §7 and the Stage 10 closure; `live_trading_status = blocked` throughout Stage 08 (e.g. `08/docs/12_risk_decision_engine.md` L54). `08/docs/02_risk_handoff_package_validator.md` L112 defines the field as source-declared status. No identifier exists for the live-small → live-scaled gate. `09/docs/05` declares `handoff_to_10 = blocked`, superseded by `handoff_to_10 = documentary_only` in the 09 closure. | Keep both values attributed to their owners (both are blocking). Decide whether a scaling-gate identifier (e.g. `live_small_to_live_scaled_ready = false`) is needed. | Owner decision before 11.1 is written. |
| OI-12 | D8, Stage 11 record | `99 History/11 Live Small + Escalamiento.md` §12 "Activation condition" (L139 in rev 1.2, L157 in rev 1.3): human authorization necessary but NOT sufficient. §14 (L154 in rev 1.2, L172 in rev 1.3): explicit human authorization declared as the only unlock path. V1/V2 boundary §13 states the first. Handed to Stage 11 by `10/docs/99_dashboard_monitoring_closure.md`. | Correct §14 of the record to match boundary §13, preserving the original wording in its revision history. Not applied in Block 1. The charter (§5.2) already follows boundary §13. | Owner authorization; before Stage 11 acceptance. |
| OI-13 | Missing tracking document | `99 History/V1_STAGE_STATUS_AND_CLOSURE_PLAN.md` does not exist anywhere in the repository; the Stage 11 master prompt lists it "if available". | Either create it during the global V1 Closure Package or drop it from the requirements. | Owner decision; does not block Stage 11. |
| OI-14 | Memo file identity | The repository holds `01 Blueprint + Memo/Investment_Memo_Trading.docx`; its text states "Versión 1.1". Equivalence with `Investment_Memo_Trading_v1.1.docx` in the claude.ai Project was not verified. | Verify by checksum or text comparison when convenient. | Before Stage 11 acceptance. |
| OI-15 | Leverage wording | Memo §5.2: leverage 1x, no leverage until Fase 5 and completed validation. Memo §10: adding leverage requires a new mandate version. `01_investment_memo.md`: no leverage until an explicit policy exists. | Stage 11 states leverage 1x and records that any change needs a new mandate version. | Carried forward; open in 11.3. |
| OI-16 | Blueprint §7 vs Memo §7.2 gate sets | Paper → live-small: the Memo adds positive PnL, 20 trades and paper MDD < 15%; the Blueprint adds Risk Engine validated and audit log working. Deactivation: the Memo states drawdown > 20% and slippage > 2x estimate; the Blueprint states drawdown > mandate limit and slippage consistently above estimate. | Treat the gate as the union of both sources (every condition from either source must hold), pending confirmation. | Owner confirmation before 11.2 is written. |
| OI-17 | Tracking updates outside Stage 11 | The Block 1 assignment has no decision log entry; `99 History/MASTER_STATUS.md` still shows Stage 11 as "next; not started". Neither file was authorized for change in Block 1. | Add a decision log entry and a MASTER_STATUS revision when authorized. | Before Stage 11 closure. |

## 2. Status summary

- No issue prevents the next execution block, provided each contract states its
  dependent issues as open.
- Decisions recommended before the components that use them: OI-11 (11.1),
  OI-16 (11.2), OI-09 (11.3).
- Required before Stage 11 acceptance: OI-01, OI-12, OI-14, OI-17.

## 3. Revision history

| Rev | Date | Change |
|---|---|---|
| 0.1 | 2026-12-05 | Created in execution Block 1 with OI-01 to OI-17. |
