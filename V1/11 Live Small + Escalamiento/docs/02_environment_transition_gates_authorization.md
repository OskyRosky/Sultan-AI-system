# 11 Live Small + Escalamiento — 02 Environment Transition Gates and Authorization

- Component: 11.2
- Status: accepted by the owner on 2026-12-05 as part of the Stage 11 V1 documentary closure (`99_live_small_scaling_closure.md` §8); confers no operational authorization
- Date: 2026-12-05 (America/Costa_Rica), execution Block 2
- Repository baseline: HEAD `2d6f8fd`
- Related: `01_input_contracts_governance_state.md`, `03_live_environments_capital_risk_limits.md`, `open_issues_register.md`

## 1. Purpose

This contract documents the two future transitions owned by Stage 11:

- T1: Paper → Live-small;
- T2: Live-small → Live-scaled.

For each transition it lists every criterion with its source wording,
required evidence and current evaluation status, and maps the Investment
Memo and the Blueprint separately. It does not evaluate any criterion. Both
transitions are blocked.

Source wording is quoted in Spanish, the language of the sources, from the
`.docx` files in `01 Blueprint + Memo/`.

## 2. Evaluation rules

These rules apply to both transitions.

1. All criteria must hold simultaneously. Memo §7.2: "Sin estos cinco
   criterios cumplidos simultáneamente, no se autoriza el paso a live."
2. Missing, unknown, unavailable, unverified or unevaluated evidence leaves
   the transition blocked (`09/docs/05` "Promotion Evaluation Rules").
3. No single criterion is sufficient, and manual override is prohibited
   (same source).
4. The Risk Engine retains veto authority over every transition; a vetoed or
   non-operational Risk Engine blocks the transition (`04_risk_policy.md`;
   `09/docs/05` "non-operational Risk Engine means blocked").
5. Explicit human approval is necessary but not sufficient (§6).
6. Where the Memo and the Blueprint differ, the policy for combining them is
   open (OI-16). Every criterion from either source is listed; none is dropped.

## 3. T1 — Paper → Live-small

### 3.1 Investment Memo §7.2 — the five simultaneous criteria

| ID | Exact source wording | Required evidence (source) | Existing flag | Current status |
|---|---|---|---|---|
| M1 | "Mínimo 4 semanas de paper con PnL positivo documentado." | Paper session dates, daily and cumulative PnL records (`09/docs/05` "Required Future V2 Evidence") | `positive_pnl_4_weeks = false`; `paper_trading_duration_weeks = 0` | Not evaluated; no paper campaign exists |
| M2 | "Mínimo 20 trades ejecutados (para significancia estadística mínima)." | Trade, order and fill ledgers (same) | `paper_trade_count = 0` | Not evaluated |
| M3 | "MDD en paper < 15%." | Drawdown series and maximum drawdown (same) | `mdd_available = false`; `mdd_threshold_passed = false` | Not evaluated |
| M4 | "Gap backtest/paper < 20%." | Backtest and paper reference periods; comparison methodology (same) | `backtest_paper_gap_available = false`; `backtest_paper_gap_threshold_passed = false` | Not evaluated |
| M5 | "Kill-switch probado y funcionando." | Kill-switch test record (same; `09/docs/04` "Kill-Switch Rules") | `kill_switch_ready = false`; `kill_switch_tested = false` | Not evaluated |

Closing rule, Memo §7.2: "Sin estos cinco criterios cumplidos
simultáneamente, no se autoriza el paso a live."

M1 does not state that the weeks are consecutive, nor whether "PnL positivo"
is cumulative over the period or required for each week (OI-02). The
measurement basis of M3 and the metric of M4 are not defined (OI-04, OI-03).
The test protocol behind M5 is not defined (OI-05).

Related Memo rule, §2.1 note: "El capital de reserva ($2,500) no entra al
sistema hasta que el paper trading haya producido al menos 4 semanas de
resultados documentados y positivos. Esta regla es inapelable."

### 3.2 Blueprint §7 — Paper → Live-Small

| ID | Exact source wording | Type |
|---|---|---|
| B1 | "Mínimo 4 semanas de paper con PnL diario documentado." | Mandatory condition |
| B2 | "Diferencia backtest/paper menor al 20%." | Mandatory condition |
| B3 | "Risk Engine validado." | Mandatory condition |
| B4 | "Kill-switch probado." | Mandatory condition |
| B5 | "Audit log funcionando." | Mandatory condition |
| BX1 | "Menos de 4 semanas de paper." | Blocking condition |
| BX2 | "Gap backtest/paper mayor a 20%." | Blocking condition |
| BX3 | "Risk Engine no probado en vivo." | Blocking condition |
| BX4 | "Fallo en kill-switch." | Blocking condition |

Blueprint §7 introduction: "Las reglas de promoción son lo que evita que
capital real quede expuesto a estrategias no validadas. Son inapelables."

Related Blueprint §5, Fase 4 exit condition: "Risk Engine operativo + 4
semanas mínimas de paper trading documentado con PnL diario trazado".

Current status of B1–B5: not evaluated. `risk_engine_operational = false`
(`09/docs/99` L118); no audit log runtime exists.

### 3.3 Comparison (OI-16)

| Class | Memo §7.2 | Blueprint §7 | Observation |
|---|---|---|---|
| Matching | M1 duration (4 weeks) | B1 duration (4 weeks) | Same minimum duration |
| Matching | M4 gap < 20% | B2 difference < 20%; BX2 | Same threshold; metric undefined in both (OI-03) |
| Matching | M5 kill-switch tested and working | B4 kill-switch tested; BX4 | Memo adds "y funcionando" |
| Memo only | M1 positive PnL | — | Blueprint requires daily PnL documented, not positive PnL |
| Memo only | M2 minimum 20 trades | — | |
| Memo only | M3 paper MDD < 15% | — | |
| Blueprint only | — | B1 daily granularity of PnL documentation | |
| Blueprint only | — | B3 Risk Engine validated; BX3 | |
| Blueprint only | — | B5 audit log working | |
| Conflicting definition | M1 "PnL positivo documentado" | B1 "PnL diario documentado" | Different object: positive result vs daily record |
| Conflicting definition | — | BX3 "no probado en vivo" | "En vivo" before any live environment exists is undefined (live trading, or real-time paper) |

Combination policy: open (OI-16). Until it is decided, T1 is blocked both
because the policy is undefined and because no criterion from either source
is evaluated.

## 4. T2 — Live-small → Live-scaled

### 4.1 Investment Memo

| ID | Exact source wording | Source | Required evidence | Current status |
|---|---|---|---|---|
| S1 | "Mínimo 8 semanas de live-small con métricas positivas." | Memo §7.2 | Live-small performance records; definition of "métricas positivas" (not stated) | Not evaluated; live-small has never existed |
| S2 | "Sin activaciones de circuit breaker sin diagnóstico." | Memo §7.2 | Circuit-breaker activation log with diagnoses | Not evaluated |
| S3 | "solo si métricas de live-small son positivas por 8 semanas consecutivas." | Memo §2.1 | As S1, with consecutive weekly evaluation | Not evaluated |
| S4 | "Solo si live-small fue positivo 8 semanas seguidas." | Memo §2.2 | As S3 | Not evaluated |

Inside the Memo, §7.2 states a minimum of 8 weeks while §2.1 and §2.2 state 8
consecutive weeks (OI-06).

### 4.2 Blueprint

| ID | Exact source wording | Source | Type |
|---|---|---|---|
| SB1 | "Mínimo 8 semanas de live-small rentable." | §7 | Mandatory condition |
| SB2 | "Métricas live igualan o superan paper." | §7 | Mandatory condition |
| SB3 | "Sin brechas de risk control." | §7 | Mandatory condition |
| SB4 | "Sin anomalías de ejecución documentadas." | §7 | Mandatory condition |
| SBX1 | "Pérdidas en live-small." | §7 | Blocking condition |
| SBX2 | "Métricas inferiores al paper (posible overfitting)." | §7 | Blocking condition |
| SBX3 | "Cualquier activación de circuit breaker sin diagnóstico resuelto." | §7 | Blocking condition |
| SB5 | "Escalar capital solo si las métricas de live igualan o superan el paper" | §5 Fase 5 | Condition |
| SB6 | "Las decisiones de escalado de capital deben ser graduales, con períodos de observación, y siempre dentro de los límites del Investment Memo." | §4 Supuestos Operativos | Condition |

Current status of SB1–SB6: not evaluated.

### 4.3 Comparison (OI-16, OI-06)

| Class | Memo | Blueprint | Observation |
|---|---|---|---|
| Matching | S1 minimum 8 weeks | SB1 minimum 8 weeks | Same minimum duration |
| Matching | S2 no circuit-breaker activation without diagnosis | SBX3 | Blueprint adds "resuelto" |
| Blueprint only | — | SB2/SB5/SBX2 live metrics ≥ paper | |
| Blueprint only | — | SB3 no risk-control breaches | |
| Blueprint only | — | SB4 no documented execution anomalies | |
| Blueprint only | — | SB6 gradual scaling with observation periods | Increments undefined (OI-07) |
| Conflicting definition | S1 "métricas positivas"; S3/S4 "positivas" / "positivo" | SB1 "rentable"; SBX1 "Pérdidas en live-small" | Neither term is defined |
| Conflicting definition | S1 minimum vs S3/S4 consecutive | SB1 minimum | Memo internal inconsistency |

Combination policy: open (OI-16). T2 also depends on T1 having passed; T1 has
not been evaluated. T2 is blocked.

No governance identifier exists for T2 (`01_input_contracts_governance_state.md` §7).

## 5. Deactivation

Automatic deactivation (Memo §7.2; Blueprint §7), suspension, downgrade,
rollback and kill-switch responses are documented in
`04_suspension_downgrade_rollback.md` (component 11.4, execution Block 3).
They are not transition gates and are not evaluated here.

## 6. Human authorization

Rule. Future authorization of T1 or T2 requires both:

1. explicit human approval; and
2. satisfaction of every mandatory empirical, operational, promotion and risk
   requirement, including all criteria of the applicable transition, with the
   Risk Engine not vetoing.

Neither element substitutes for the other. A signed authorization over an
unsatisfied criterion authorizes nothing.

Sources:

- V1/V2 boundary §13: "La autorizacion humana explicita es necesaria pero no
  suficiente para activar live."
- `08/docs/13_human_review_override_and_escalation_policy.md`: human review
  can reduce risk or preserve blocks but cannot approve operational activity
  under `framework_only`.
- `09/docs/05` "Promotion Evaluation Rules": manual override is prohibited.
- `04_risk_policy.md`: the Risk Engine veto cannot be omitted by any process.

Not defined by any source: who may give the approval, its form, and the
content of an authorization record. These are V2 schema gaps; Stage 11 does
not invent them.

Recorded fact. The "Firmas de compromiso" fields at the end of Memo §10 are
blank in the repository copy (OI-23).

## 7. Current status

```text
T1 Paper → Live-small          : blocked (no criterion evaluated; combination policy open)
T2 Live-small → Live-scaled    : blocked (T1 not passed; no criterion evaluated; combination policy open)
paper_to_live_small_ready      = false   (09 closure L125)
live_small_candidate           = false   (09 closure L126)
risk_approval                  = false   (08 doc 17 L136)
stage_11_operational_start_allowed = false (10 closure L95)
```

## 8. Revision history

| Rev | Date | Change |
|---|---|---|
| 0.1 | 2026-12-05 | Created in execution Block 2. |
| 0.2 | 2026-12-05 | Execution Block 3: §5 points to `04`. |
| 0.3 | 2026-12-05 | Status line updated: owner acceptance of the Stage 11 V1 documentary closure. Content unchanged. |
