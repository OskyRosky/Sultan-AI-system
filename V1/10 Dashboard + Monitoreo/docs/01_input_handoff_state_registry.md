# 10 Dashboard + Monitoreo — 01 Input Handoff, State Registry and Availability Semantics

- Block: 10.1
- Status: final; reviewed in 10.D (2026-12-05, `10D_closeout_review.md`); Stage 10 closed by `99_dashboard_monitoring_closure.md`
- Prototype implementation: `prototype/src/lib/evidence.ts`, `prototype/src/fixtures/`

## 1. Documentary intake from Stage 09

Source: `09 Paper Trading/docs/99_paper_trading_closure.md` §Documentary-Only Handoff To Stage 10 (L144–168).

Stage 10 receives only: Stage 09 V1 documentation; the blocked/non-operational
state summary; V2 gaps; future dashboard/monitoring requirements; future paper
trading metrics requirements; future audit trail requirements (L146–153).

Stage 10 must not receive: operational paper trading state; trades; fills;
PnL; MDD; backtest/paper gap results; live readiness; capital allocation
permission; risk approval; live-small promotion (L155–166).

Intermediate declarations `handoff_to_10 = blocked` in 09.4 (L288), 09.5 (L166)
and 09.6 Gate 8 (L225) are superseded by the closure (L116). Gate 11
(`06_quality_gates.md` L334) allowed either final value.

## 2. Authoritative sources

| Source | Authority for |
|---|---|
| `01 Blueprint + Memo/Blueprint_Maestro_Trading.docx` | Capa 9, T3, the ten questions (§8) |
| `01 Blueprint + Memo/Investment_Memo_Trading.docx` | Loss and exposure limits (§5.1, §5.2); promotion rules (§7.2) |
| `00 Inicio/06_v1_completion_strategy_and_v2_operational_roadmap.md` | V1/V2 boundary |
| `00 Inicio/03_decision_log.md` | Decisions |
| `09 Paper Trading/docs/99_paper_trading_closure.md` | Stage 09 final state and Stage 10 handoff |
| `08 Risk Engine/docs/17_stage_closure_and_handoff_to_09_paper_trading.md` | Risk Engine baseline and veto |
| `06 Backtesting Engine/docs/18_motor_b_output_contract.md` | `evidence_completeness_level` |
| `02 Data Platform/sql/002_operational_views.sql` | Q8 producers |

## 3. Invariant registry

| Field | Raw value | Owner | Reference | Display treatment |
|---|---|---|---|---|
| `handoff_to_10` | `documentary_only` | 09 | closure L116 | declared |
| `stage_10_operational_start_allowed` | `false` | 09 closure; boundary doc | closure L117 | blocked |
| `stage_09_operational_start_allowed` | `false` | 09 | closure L114 | blocked |
| `paper_trading_status` | `not_started` | 09 | closure L102 | blocked |
| `paper_trading_ready` | `false` | 09 | closure L113 | blocked |
| `live_trading_ready` | `false` | 09 (inherited) | closure L121 | blocked |
| `live_access_allowed` | `false` | 09 | closure L122 | blocked |
| `capital_allocation_ready` | `false` | 08 / Investment Memo | 09 closure L120 | blocked |
| `risk_approval` | `false` | 08 | 09 closure L119; 08 doc 17 L136 | blocked |
| `paper_to_live_small_ready` | `false` | 09 | closure L125 | blocked |
| `strategy_promotion_status` | `not_promoted` | 09 (Stage 08 canonical: `promotion_status`) | closure L135; 08 doc 03 L246 | declared; both names shown raw |
| `evidence_completeness_level` | `framework_only` | 06 | doc 18 L56; 07 closure L125; 08 doc 17 L44 | declared |
| `confidence_status` | `confidence_not_available` | 07/09 | 09 closure L136 | declared |
| `confidence_score` | `null` | 07/09 | 09 closure L137 | unavailable (never 0) |
| `paper_trade_count` | `0` | 09 | closure L127 | declared zero |
| `paper_trading_duration_weeks` | `0` | 09 | closure L128 | declared zero |
| `daily_pnl_available` | `false` | 09 | closure L129 | PnL unavailable |
| `positive_pnl_4_weeks` | `false` | 09 | closure L130 | criterion not evaluated |
| `mdd_available` | `false` | 09 | closure L131 | MDD unavailable |
| `mdd_threshold_passed` | `false` | 09 | closure L132 | criterion not evaluated |
| `backtest_paper_gap_available` | `false` | 09 | closure L133 | gap unavailable |
| `backtest_paper_gap_threshold_passed` | `false` | 09 | closure L134 | criterion not evaluated |
| `kill_switch_ready` / `kill_switch_tested` | `false` / `false` | 09 | closure L108–109 | criterion not evaluated |
| `paper_account_initialized` | `false` | 09 | closure L105 | exposure unavailable |

Vocabulary differences are preserved, not normalized: Stage 08 uses
`promotion_status` and `live_trading_status = blocked`; Stage 09 uses
`strategy_promotion_status` and `live_trading_status = not_allowed`.

## 4. Field envelope

```text
Field<T>
  id, label (Spanish)
  value        : T | null
  unit         : optional
  origin       : measured | declared | derived | none
  availability : available | unavailable | unverified | not_applicable
  evaluation   : passed | failed | not_evaluated | not_applicable
  blocking     : none | blocked
  authority    : owning authority (required when blocked)
  reasons      : [{ code, text }]   upstream codes first, verbatim
  sources      : [{ stage, path, locator, field?, rawValue? }]
  asOf         : UTC timestamp | null
  synthetic    : optional flag, independent of all other fields
  rule         : true for documented rules and thresholds
  context      : optional short context line
```

## 5. The five evidence cases

| Case | Envelope signature | Badge (Spanish UI) | Example |
|---|---|---|---|
| Declared zero | `value = 0`, `origin = declared`, `availability = available`, `evaluation = not_evaluated` | "Cero declarado" + context "runtime de paper no iniciado" | `paper_trade_count` |
| Unknown or unverified | `value = null`, `availability = unverified` | "No verificado" | Feed last success, delay, health |
| Unavailable | `value = null`, `availability = unavailable` | "No disponible" | PnL, MDD, exposure, VaR, `confidence_score` |
| Blocked capability | `blocking = blocked`, `authority` set, source field cited | "Bloqueado" + authority | `paper_trading_ready = false` |
| Unevaluated criterion | `value = null`, `evaluation = not_evaluated`, upstream `false` kept as raw value | "No evaluado" (never "fallido") | Paper MDD `< 15%` |

Two further treatments exist: "Regla documentada" for thresholds and limits
(`rule = true`), and "Declarado" for non-zero declared values.

Display precedence (`displayKind`): blocked, not evaluated, unverified,
unavailable, rule, declared (zero or not), measured.

## 6. Validity rules

| Rule | Statement |
|---|---|
| R1 | `availability` unavailable or unverified ⇒ `value = null` |
| R2 | `evaluation = failed` requires `origin = measured` |
| R3 | `blocking = blocked` requires an authority and a cited source field |
| R4 | A derived non-rule value cannot depend on unavailable inputs (no Q9 delta, no share of Q5 limit) |
| R5 | Every field cites at least one source |
| R6 | An upstream `false` threshold flag maps to `not_evaluated`, never `failed` |
| R7 | A measured value requires `asOf` |
| R8 | A non-available field carries no measurement timestamp |

Implementation: `validateField` and `assertFields` in
`prototype/src/lib/evidence.ts`; every fixture module calls `assertFields`, so
a violation fails `npm run build`. A negative test (setting `confidence_score`
to 0) was run in 10.C and failed the build with an R1 violation (see 05).

## 7. Raw values in display mappings

When a display label maps a raw value, the detail view ("Detalle y fuente")
shows each source `field = rawValue` exactly as the owner wrote it. Display
labels and badge colours never replace the raw value.
