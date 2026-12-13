# 11 Live Small + Escalamiento — 01 Input Contracts and Governance State

- Component: 11.1
- Status: accepted by the owner on 2026-12-05 as part of the Stage 11 V1 documentary closure (`99_live_small_scaling_closure.md` §8); confers no operational authorization
- Date: 2026-12-05 (America/Costa_Rica), execution Block 2
- Repository baseline: HEAD `2d6f8fd`, worktree `?? .claude/` (pre-existing, not part of Stage 11)
- Related: `00_stage_charter_blueprint_alignment.md`, `02_environment_transition_gates_authorization.md`, `03_live_environments_capital_risk_limits.md`, `open_issues_register.md`

## 1. Purpose

This contract maps what Stages 08, 09 and 10 provide to Stage 11 today, the
source and owner of each input, its current V1 state, and the evidence that a
future activation would require. It also registers the governance states that
Stage 11 inherits.

Every input listed here is documentary. None is runtime data, approval or
evidence of readiness.

## 2. Source authority

| Source | Authority for Stage 11 |
|---|---|
| `01 Blueprint + Memo/Investment_Memo_Trading.docx` (v1.1) | Capital (§2), limits (§5), environments and promotion (§7), mandate review (§10) |
| `01 Blueprint + Memo/Blueprint_Maestro_Trading.docx` (v1.1) | Principles (§2), Capa 0 governance (§3.2), Fase 5 (§5), promotion between environments (§7) |
| `01 Blueprint + Memo/04_risk_policy.md` | Absolute veto; prohibited initial states |
| `00 Inicio/06_v1_completion_strategy_and_v2_operational_roadmap.md` | V1/V2 boundary; human authorization necessary but not sufficient (§13) |
| `08 Risk Engine/docs/17_stage_closure_and_handoff_to_09_paper_trading.md` | Risk Engine baseline and veto posture |
| `09 Paper Trading/docs/99_paper_trading_closure.md` | Stage 09 final state |
| `10 Dashboard + Monitoreo/docs/99_dashboard_monitoring_closure.md` | Stage 10 final state and handoff to Stage 11 |

## 3. Inputs from Stage 08 — Risk Engine

Owner: `08 Risk Engine`. Stage 08 holds absolute veto authority; Stage 11
consumes its documents and cannot replace, relax or bypass them.

| Input | Source | V1 state | Evidence required for future activation |
|---|---|---|---|
| Veto mandate and authority | `08/docs/00_stage_charter_authority_and_veto_mandate.md` | Documentary | None can remove the veto; it stays binding on every transition |
| Hard veto rules, kill-switch authority, trigger and outcome taxonomies | `08/docs/05_hard_veto_rules_and_kill_switch_triggers.md` | Documentary; no runtime | Implemented and tested kill-switch with recorded result (`09/docs/04` "Kill-Switch Rules") |
| Risk policy categories and status taxonomy | `08/docs/04_risk_policy_registry.md` "Allowed Risk Policy Categories", "Policy Status Taxonomy" | Every category `documentary_only`, `future_candidate` or `blocked_under_framework_only`; `activation_allowed_now = false` | Applicability conditions in "Policy Applicability Rules" (empirical evidence, real backtests, OOS, walk-forward, robustness, audit trace, Risk Engine review, human review if required) |
| Exposure, position, capital, loss and concentration templates | `08/docs/09_exposure_position_and_capital_constraint_framework.md` | Templates only; capital allocation and productive sizing prohibited | Same as above plus "Constraint Applicability Rules" |
| Strategy promotion and downgrade rules | `08/docs/10_strategy_promotion_and_downgrade_rules.md` | Promotion prohibited; only risk-reducing transitions permitted | "Future Promotion Prerequisites" |
| Human review, override and escalation | `08/docs/13_human_review_override_and_escalation_policy.md` | Human review is not approval under `framework_only` | — (authority rule, not evidence) |
| Audit trace and risk decision replay | `08/docs/14_audit_traceability_and_risk_decision_replay.md` | Documentary | Persisted, replayable risk decisions |
| Dry-run `Stage08RiskDecision` | `08/docs/17` "Minimal Executable V1 Dry-Run"; `08 Risk Engine/src/` | Synthetic fixtures; `risk_decision_status = blocked` | Operational Risk Engine decision on real inputs |

Stage 08 contains no registered policy entry carrying Investment Memo values,
and no category or template for leverage, per-trade loss or slippage
(OI-22). Stage 11 maps Memo limits to the nearest Stage 08 categories in
`03_live_environments_capital_risk_limits.md` §5 without creating policy
entries.

## 4. Inputs from Stage 09 — Paper Trading

Owner: `09 Paper Trading`. Stage 09 is a closed, non-operational framework.

| Input | Source | V1 state | Evidence required for future activation |
|---|---|---|---|
| Paper → live-small promotion criteria and evaluation rules | `09/docs/05_promotion_criteria_v2_roadmap.md` | Documented, unevaluated | "Required Future V2 Evidence" (trade, order and fill ledgers, daily PnL, drawdown series, gap methodology, kill-switch test record, Risk Engine approval record, paper/live separation record, audit trail) |
| Paper environment, isolation, credential and kill-switch rules | `09/docs/04_paper_environment_safety_controls.md` | V2 requirements only | Isolation runtime, credential safety validation, kill-switch test |
| Motor D and Motor E contracts | `09/docs/02_motor_d_portfolio_construction_contract.md`, `09/docs/03_motor_e_execution_contract.md` | Contracts only | Operational Motor D and Motor E; Stage 11 does not redefine them |
| Final Stage 09 state | `09/docs/99_paper_trading_closure.md` L17–L18, L102–L137 | All blocked | See §6 |

## 5. Inputs from Stage 10 — Dashboard + Monitoreo

Owner: `10 Dashboard + Monitoreo`. Handoff: `handoff_to_11 = documentary_only`
(`10/docs/99_dashboard_monitoring_closure.md` L94). This means documentation-only
continuity into Stage 11 planning and implies no operational, live, capital,
risk or promotion readiness (same document, "Documentary-Only Handoff To
Stage 11").

Stage 11 may receive only (same section):

- Stage 10 V1 documentation (`00`–`05`, `99`, `10A`, `10B`, `10D`);
- the Q10 readiness contract: paper and live both blocked (`10/docs/02` §3, §3.1);
- the paper promotion criterion as an unevaluated rule set, distinct from the system drawdown rule (`10/docs/02` §3.2);
- the alert and command catalogs relevant to live-small, all `not_implemented` (`10/docs/03` §3, §4);
- audit and replay requirements and V2 replay evidence (`10/docs/04` §7);
- V2 gaps and carried-forward decisions;
- inconsistency D8 (OI-12).

Stage 11 must not receive: monitoring, alerting or telemetry runtime; live or
paper readiness; trades, fills, PnL, MDD or gap results; capital allocation
permission; risk approval; strategy or live-small promotion; the historical
OHLCV export as evidence beyond historical prices (same section).

Dashboard visualizations are never approval evidence.

## 6. Governance state registry

Values are copied from their owning documents. Stage 11 adds no identifier
and changes no value.

| Field | Value | Owner | Reference | Effect in Stage 11 |
|---|---|---|---|---|
| `evidence_completeness_level` | `framework_only` | 06 | `08/docs/17` L44 | No evidence for any criterion |
| `confidence_status` / `confidence_score` | `confidence_not_available` / `null` | 07/09 | `09/docs/99` L136–L137 | No confidence; `null` never read as 0 |
| `risk_approval` | `false` | 08 | `08/docs/17` L136; `09/docs/99` L119 | No transition can proceed |
| `live_trading_status` | `blocked` | 08 | `08/docs/17` L54, L250 | Blocking (see §7) |
| `live_trading_status` | `not_allowed` | 09 | `09/docs/99` L18 | Blocking (see §7) |
| `capital_allocation_eligibility` | `blocked` | 08 | `08/docs/17` L58 | No capital |
| `capital_allocation_ready` | `false` | 08 / 09 | `08/docs/17` L141; `09/docs/99` L120 | No capital |
| `exchange_connection_eligibility` | `blocked` | 08 | `08/docs/17` L57 | No exchange connection |
| `promotion_status` | `not_promoted` | 08 | `08/docs/17` L61 | No promotion |
| `strategy_promotion_status` | `not_promoted` | 09 | `09/docs/99` L135 | No promotion |
| `handoff_to_09` | `blocked` | 08 | `08/docs/17` L64 | Paper cannot start |
| `paper_trading_ready` / `paper_trading_status` | `false` / `not_started` | 09 | `09/docs/99` L113, L102 | No paper evidence can exist |
| `kill_switch_ready` / `kill_switch_tested` | `false` / `false` | 09 | `09/docs/99` L108–L109 | Kill-switch criterion unmet |
| `paper_live_separation_ready` | `false` | 09 | `09/docs/99` L112 | Isolation unmet |
| `live_trading_ready` | `false` | 09 (inherited) | `09/docs/99` L121; `08/docs/17` L142 | Blocking |
| `live_access_allowed` / `live_credentials_allowed` | `false` / `false` | 09 | `09/docs/99` L122–L123 | No live access or credentials |
| `promotion_evaluation_ready` | `false` | 09 | `09/docs/99` L124 | No evaluation |
| `paper_to_live_small_ready` / `live_small_candidate` | `false` / `false` | 09 | `09/docs/99` L125–L126 | Transition T1 blocked |
| `paper_trade_count` | `0` | 09 | `09/docs/99` L127 | Criterion unmet |
| `positive_pnl_4_weeks` | `false` | 09 | `09/docs/99` L130 | Criterion unmet |
| `mdd_threshold_passed` | `false` | 09 | `09/docs/99` L132 | Criterion unmet |
| `backtest_paper_gap_threshold_passed` | `false` | 09 | `09/docs/99` L134 | Criterion unmet |
| `handoff_to_10` | `documentary_only` | 09 | `09/docs/99` L116 | Context only |
| `handoff_to_11` | `documentary_only` | 10 | `10/docs/99` L94 | Documentation only |
| `stage_11_operational_start_allowed` | `false` | 10 | `10/docs/99` L95, L154 | Stage 11 is not operational |

## 7. Terminology (OI-11)

Vocabulary is preserved, not normalized, following the precedent of
`10/docs/01_input_handoff_state_registry.md` §3.

- Stage 08 declares `live_trading_status = blocked` and `promotion_status`.
- Stage 09 declares `live_trading_status = not_allowed` and
  `strategy_promotion_status`.
- `08/docs/02_risk_handoff_package_validator.md` L112 defines
  `live_trading_status` as an upstream or source-declared status, which is why
  each stage keeps its own value.

Blocking effect. `blocked` and `not_allowed` both prohibit live trading, live
access, capital allocation and promotion. Neither is a partial state. Any
other value, a missing value, or a value without an owning source is treated
by Stage 11 as blocking.

Scaling gate. No identifier exists for the live-small → live-scaled
transition. Stage 11 does not introduce one; `02_environment_transition_gates_authorization.md`
§4 records that transition as "not evaluated, blocked" in prose. Whether an
identifier is needed for V2 remains in OI-11.

## 8. Preserved boundaries

- The Risk Engine veto applies to every transition and every environment;
  no Stage 11 document can be read as a risk decision.
- `handoff_to_11 = documentary_only` is preserved; Stage 11 produces
  documents only.
- Missing, unknown, unavailable or unevaluated inputs are blocking states.

## 9. Revision history

| Rev | Date | Change |
|---|---|---|
| 0.1 | 2026-12-05 | Created in execution Block 2. |
| 0.2 | 2026-12-05 | Status line updated: owner acceptance of the Stage 11 V1 documentary closure. Content unchanged. |
