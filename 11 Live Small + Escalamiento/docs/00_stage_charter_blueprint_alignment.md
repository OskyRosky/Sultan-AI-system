# 11 Live Small + Escalamiento — 00 Stage Charter and Blueprint Alignment

- Component: 11.0
- Status: accepted by the owner on 2026-12-05 as part of the Stage 11 V1 documentary closure (`99_live_small_scaling_closure.md` §8); confers no operational authorization
- Date: 2026-12-05 (America/Costa_Rica)
- Repository baseline: HEAD `db7d3fd96e544033311deb295e515033d92c39c3`, worktree ` M .DS_Store`, `?? .claude/` (pre-existing, not part of Stage 11)
- Companion documents: `11B_architecture_proposal.md`, `open_issues_register.md`

## 1. Purpose

Stage 11 V1 delivers the blocked, non-operational documentary architecture for
the future governed transition paper → live-small → live-scaled, as defined by
the Blueprint Maestro v1.1 (§2, §5 Fase 5, §7) and the Investment Memo v1.1 (§2, §5, §7,
§10).

Stage 11 V1 does not trade, connect to any exchange or broker, load any
credential, allocate any capital, evaluate any promotion gate or test any
kill-switch. Architectural completion of Stage 11 is not operational
eligibility.

## 2. Authorization and scope

Scope decision. On 2026-12-02 the orchestrators selected Option A: Stage 11
belongs to V1 exclusively as a blocked, non-operational documentary
architecture; operational implementation and activation are deferred to V2+.
Sources: `00 Inicio/06_v1_completion_strategy_and_v2_operational_roadmap.md`
§4, §10 (Block 6), §12, §13; `00 Inicio/03_decision_log.md` entry dated
2026-12-02.

Entry condition. Stage 10 closed on 2026-12-05 with
`handoff_to_11 = documentary_only` and
`stage_11_operational_start_allowed = false`
(`10 Dashboard + Monitoreo/docs/99_dashboard_monitoring_closure.md`,
section "Documentary-Only Handoff To Stage 11").

Execution authorization. Execution Block 1 (this charter, the 11.B
architecture record and the open-issues register) was assigned by the
orchestrators in the session of 2026-12-05. No decision log entry records
this assignment yet; see `open_issues_register.md` OI-17.

This charter does not:

- start Stage 11 operations (`stage_11_operational_start_allowed = false` is preserved);
- start paper or live trading, connect brokers or exchanges, or allocate capital;
- grant risk approval or promote any strategy;
- modify the Blueprint Maestro, the Investment Memo or the V1/V2 boundary;
- reopen any upstream stage.

## 3. Blueprint and Investment Memo alignment

The values below are recorded as source text so that later blocks can cite
them. They are documented references, not evaluated rules and not
authorization to deploy funds. Where sources disagree or are incomplete, the
item is carried to `open_issues_register.md` and is not resolved here.

| Topic | Source text (paraphrased, source language Spanish) | Source | Open issue |
|---|---|---|---|
| Live-small capital | $1,500 real capital, only after paper promotion conditions are met | Memo §2, §7.1 | OI-01 |
| Live-small capital (Blueprint) | Live with minimum capital, at most 5–10% of total capital | Blueprint §5 Fase 5 | OI-01 |
| Live-scaled capital | Up to $3,000, only if live-small was positive for 8 consecutive weeks | Memo §2 | OI-06, OI-07 |
| Paper → live-small gate | Minimum 4 weeks of paper with documented positive PnL; minimum 20 trades executed; paper MDD < 15%; backtest/paper gap < 20%; kill-switch tested and working; all five simultaneously | Memo §7.2; `09 Paper Trading/docs/05_promotion_criteria_v2_roadmap.md` | OI-02 to OI-05 |
| Paper → live-small gate (Blueprint) | Minimum 4 weeks of paper with documented daily PnL; backtest/paper difference < 20%; Risk Engine validated; kill-switch tested; audit log working. Blocking: < 4 weeks, gap > 20%, Risk Engine not tested live, kill-switch failure | Blueprint §7 | OI-16 |
| Live-small → live-scaled gate | Minimum 8 weeks of live-small with positive metrics; no circuit-breaker activations without diagnosis | Memo §7.2 | OI-06 |
| Live-small → live-scaled gate (Blueprint) | Minimum 8 weeks of profitable live-small; live metrics match or exceed paper; no risk-control breaches; no documented execution anomalies. Blocking: live-small losses, metrics below paper, any circuit-breaker activation without resolved diagnosis | Blueprint §7 | OI-06, OI-16 |
| Scaling rule (Blueprint) | Scale capital only if live metrics match or exceed paper; scaling decisions gradual, with observation periods, always within Investment Memo limits | Blueprint §5 Fase 5; Blueprint §4 (Supuestos Operativos) | OI-06, OI-07 |
| Automatic deactivation | Drawdown > 20%, regime change invalidating the hypothesis, data failure, or slippage > 2x estimate | Memo §7.2 | OI-10, OI-16 |
| Automatic deactivation (Blueprint) | Drawdown > mandate limit, regime change invalidating the hypothesis, input data failure, or slippage consistently above estimate; deactivation has no blocking condition | Blueprint §7 | OI-16 |
| Loss limits | Per trade 1% live-small ($15), revisable to 1.5% after 8 documented positive weeks; per trade 1.5% live-scaled, revisable to 2%; daily 4%; weekly 8%; monthly 12%; system drawdown 20% ($300) → full kill-switch | Memo §5.1 | OI-08, OI-09 |
| Exposure limits | 20% per asset ($300); 60% total ($900); 5 open positions; leverage 1x; BTC+ETH up to 40% combined | Memo §5.2 | OI-09, OI-15 |
| Operating limits | ±30 min macro blackout; 0.3% maximum tolerated slippage; limit orders first, market orders only for emergency close; Binance primary | Memo §5.3 | — |
| Reserve capital | $2,500 reserve does not enter the system until paper has at least 4 weeks of documented positive results | Memo §2 | OI-02 |
| Mandate review | Any maximum-drawdown or kill-switch activation requires formal review before reactivation; changes to daily, weekly or drawdown limits require a new mandate version | Memo §10 | OI-10 |
| Environment isolation | Research, backtest, paper, live-small and live-scaled are isolated; nothing crosses without a documented promotion process | Memo §7.2 note; Blueprint §2 (Entornos separados y estancos) | — |
| Governing layer | Capa 0 (Mandato y Gobernanza) is the governing document that defines operating limits and permitted environments; capital scaling stays within Investment Memo limits | Blueprint §3.2 (Capa 0); Blueprint §4 (Supuestos Operativos) | OI-01 |
| Staged construction | Signals, then paper, then small live, then scale; skipping stages is prohibited in principle | Blueprint §2 (Construcción por etapas) | — |

## 4. V1 scope and V2-deferred scope

| V1 (Stage 11, documentary) | V2+ (deferred) |
|---|---|
| Charter, input contracts and governance-state registry | Promotion evaluator and evaluation reports |
| Catalog of transition gates with sources and open questions | Real CCXT / exchange integration, credentials |
| Live environment boundaries and source-cited limits | Real capital allocation and real execution |
| Suspension, downgrade and rollback policy | Operational kill-switch and circuit breakers |
| Quality gates and closure | Telemetry, alert delivery, the scaling cycle itself |

Source: V1/V2 boundary §4, §5, §7, §8; `99 History/11 Live Small + Escalamiento.md` §13.

## 5. Authority model

1. Risk Engine veto. The Risk Engine holds absolute veto authority; no
   strategy, model, signal, automatic process or LLM may bypass it
   (`01 Blueprint + Memo/04_risk_policy.md`, "Principio central";
   `08 Risk Engine/docs/00_stage_charter_authority_and_veto_mandate.md`;
   `08 Risk Engine/docs/05_hard_veto_rules_and_kill_switch_triggers.md`).
   Stage 11 cannot replace, relax or bypass it.
2. Human authorization is necessary but not sufficient. Future live activation
   also requires every mandatory empirical, operational, promotion and risk
   requirement to be satisfied (V1/V2 boundary §13). A signed authorization
   over an unsatisfied gate authorizes nothing.
3. Missing means blocked. Missing, unknown, unavailable, unverified or
   unevaluated prerequisites are blocking states, never passes
   (`09 Paper Trading/docs/05_promotion_criteria_v2_roadmap.md`, "Promotion
   Evaluation Rules").
4. No manual override of promotion criteria (same source).
5. Under `framework_only`, human review can only reduce risk or preserve
   blocks; it is not approval
   (`08 Risk Engine/docs/13_human_review_override_and_escalation_policy.md`).
6. Prohibited by the risk policy: real order execution, leverage, automatic
   exposure scaling, automatic changes to risk limits
   (`01 Blueprint + Memo/04_risk_policy.md`, "Estado inicial prohibido").
7. LLMs never acquire order execution authority (Memo restrictions;
   `00 Inicio/03_decision_log.md` entry 2026-05-03).

## 6. Governance state baseline

Preserved unchanged. Identifiers are reused from their owning documents; no
new identifier is introduced by this charter.

```text
evidence_completeness_level        = framework_only
confidence_status                  = confidence_not_available
confidence_score                   = null
paper_trading_eligibility          = blocked
paper_trading_ready                = false
paper_trading_status               = not_started
handoff_to_09                      = blocked
stage_09_operational_start_allowed = false
handoff_to_10                      = documentary_only
stage_10_operational_start_allowed = false
handoff_to_11                      = documentary_only
stage_11_operational_start_allowed = false
live_trading_ready                 = false
live_trading_status                = not_allowed
capital_allocation_ready           = false
risk_approval                      = false
strategy_promotion_status          = not_promoted
paper_to_live_small_ready          = false
live_small_candidate               = false
live_access_allowed                = false
live_credentials_allowed           = false
```

Sources: `99 History/MASTER_STATUS.md` §7;
`09 Paper Trading/docs/99_paper_trading_closure.md` ("Final Stage 09 V1
State"); `10 Dashboard + Monitoreo/docs/99_dashboard_monitoring_closure.md`.
Stage 08 documents declare `live_trading_status = blocked`
(for example `08 Risk Engine/docs/12_risk_decision_engine.md` L54); the
terminology difference is registered as OI-11 and is not resolved here. Both
values are blocking.

## 7. Explicit non-claims

Stage 11 V1 does not claim that any promotion criterion is evaluated or met,
that any paper or live evidence exists, that any kill-switch has been tested,
that any capital is allocatable, that any strategy is promoted, or that the
system has an empirical edge. Historical prices displayed by Stage 10 are not
approval evidence.

## 8. Relationship to other Stage 11 documents

- `11B_architecture_proposal.md`: internal architecture and document inventory.
- `open_issues_register.md`: unresolved source conflicts and undefined measurements.
- `01_input_contracts_governance_state.md` (11.1), `02_environment_transition_gates_authorization.md` (11.2), `03_live_environments_capital_risk_limits.md` (11.3): execution Block 2.
- `04_suspension_downgrade_rollback.md` (11.4): execution Block 3.
- `05_quality_gates.md` (11.5) and `99_live_small_scaling_closure.md` (11.99): execution Block 4.

## 9. Revision history

| Rev | Date | Change |
|---|---|---|
| 0.1 | 2026-12-05 | Created in execution Block 1. |
| 0.2 | 2026-12-05 | Execution Block 2: §8 lists `01`–`03`. |
| 0.3 | 2026-12-05 | Execution Block 3: §8 lists `04`. |
| 0.4 | 2026-12-05 | Execution Block 4: header field "Block: 11.0" renamed "Component: 11.0" for consistency with `01`–`05` and `99` (quality gate QG-01); §8 lists `05` and `99`. |
| 0.5 | 2026-12-05 | Status line updated: owner acceptance of the Stage 11 V1 documentary closure. Content unchanged. |
