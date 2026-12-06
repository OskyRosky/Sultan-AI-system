# 11 Live Small + Escalamiento — 04 Kill-Switch, Suspension, Downgrade and Rollback

- Component: 11.4
- Status: accepted by the owner on 2026-12-05 as part of the Stage 11 V1 documentary closure (`99_live_small_scaling_closure.md` §8); confers no operational authorization
- Date: 2026-12-05 (America/Costa_Rica), execution Block 3
- Repository baseline: HEAD `2d6f8fd`
- Related: `01_input_contracts_governance_state.md`, `02_environment_transition_gates_authorization.md`, `03_live_environments_capital_risk_limits.md`, `open_issues_register.md`

## 1. Purpose

This contract maps the future protective controls of the live environments:
kill-switch, automatic deactivation, suspension and loss-limit responses; the
later formal review, downgrade, rollback and reactivation; and the monitoring
and audit evidence each control would need.

Nothing here is implemented, tested or active. No kill-switch exists
(`kill_switch_ready = false`, `kill_switch_tested = false`, `09/docs/99`
L108–L109). Source wording is quoted in Spanish from the `.docx` files in
`01 Blueprint + Memo/`. No threshold or procedure is created.

## 2. Authority and direction of change

V1 scope. This document describes how controls would behave in future live
environments that do not exist. In V1 there is no live account, no exchange
connection, no credential, no position and no runtime control
(`live_access_allowed = false`, `live_credentials_allowed = false`,
`exchange_connection_eligibility = blocked`; `01` §6). Nothing in this
document grants any person, process or component authority to open, fund,
connect to, operate, trade in, close positions in or otherwise act on any
live or paper account in V1. The words "permitted", "automatic" and "no
approval needed" below describe the direction of a future control, not a
present permission.

1. The Risk Engine holds independent veto authority. The Kill Switch is its
   emergency authority; it "may operate independently of Human Review",
   "cannot be used to enable trading" and is "a conservative emergency and
   veto mechanism only" (`08/docs/05` "Kill Switch Authority").
2. Memo §5: "Estos límites son inapelables. El Risk Engine los aplica
   automáticamente. Ninguna señal, modelo o agente puede superarlos."
3. In a future live environment, risk-reducing changes (containment, stop,
   pause, suspension, downgrade) would be permitted without prior approval; Stage 08 "can downgrade
   conservatively, but cannot promote" (`08/docs/10` "Promotion and Downgrade
   Authority").
4. Risk-increasing changes (resumption, reactivation, re-promotion) follow the
   transition rules of `02` §2 and §6: every requirement satisfied, Risk Engine
   not vetoing, and explicit human approval. Missing evidence or authorization
   keeps the blocked state.
5. Prohibited by `01 Blueprint + Memo/04_risk_policy.md`: automatic exposure
   scaling and automatic changes to risk limits.

## 3. Control catalog

Columns: trigger and prescribed action are source wording; "Authority" is
the owner stated by the source or by the Stage 10 alert catalog
(`10/docs/03` §3); "Evidence" is what a future activation would need to
record. Stage 08 category and template mapping is in `03` §5.

### 3.1 Loss and drawdown limits (Memo §5.1)

| ID | Trigger | Prescribed action | Authority | Evidence | Open issue |
|---|---|---|---|---|---|
| C-01 | Per trade, live-small: "1% del capital real ($15 sobre $1,500)" | "Stop loss automático. La posición se cierra sin excepción." | Risk Engine (Memo §5) | Position loss record; close record | OI-08, OI-09 |
| C-02 | Per trade, live-scaled: "1.5% del capital asignado" | "Stop loss automático. Nunca superar este umbral por ningún motivo." | Risk Engine (Memo §5) | As C-01 | OI-08, OI-09, OI-19 |
| C-03 | Daily: "4% del capital asignado" | "Cierre de todas las posiciones abiertas. Sin nuevas entradas ese día." | Risk Engine (Memo §5; `10/docs/03` §3) | Daily PnL; close records; entry block for the day | OI-09, OI-24 |
| C-04 | Weekly: "8% del capital asignado" | "Pausa del sistema. Revisión de señales y estrategias activas." | Risk Engine (same) | Weekly PnL; pause record; review record | OI-09, OI-10 |
| C-05 | Monthly: "12% del capital asignado" | "Stop total del sistema. Revisión de mandato antes de reactivar." | Risk Engine (same) | Monthly PnL; stop record; mandate review record | OI-09, OI-10 |
| C-06 | System drawdown: "20% del capital asignado ($300)" | "Kill-switch completo. Revisión formal del blueprint antes de continuar." | Risk Engine kill-switch (Memo §5; `10/docs/03` §3) | Equity and drawdown series; kill-switch activation record; review record | OI-09, OI-16, OI-24 |

### 3.2 Automatic deactivation (Memo §7.2; Blueprint §7)

The Memo labels the row "Desactivación automática" without stating its
scope; the Blueprint labels it "Desactivación de Estrategia" and adds: "N/A —
la desactivación no tiene condición de bloqueo. La seguridad prevalece."
(OI-24).

| ID | Memo §7.2 trigger | Blueprint §7 trigger | Authority | Evidence | Open issue |
|---|---|---|---|---|---|
| C-07 | "Drawdown > 20%" | "drawdown > límite del mandato" | Risk Engine | Drawdown series | OI-16, OI-24 (see §4) |
| C-08 | "cambio de régimen que invalide la hipótesis" | "cambio de régimen que invalide la hipótesis" | Not defined in existing contracts | Regime classification history; strategy hypothesis reference | OI-24 |
| C-09 | "fallo de datos" | "fallo de datos de entrada" | Data failure alerts owned by 02 Data Platform (`10/docs/03` §3) | Pipeline run and data quality records | OI-24 |
| C-10 | "slippage > 2x el estimado" | "slippage consistentemente > estimado" | `10/docs/03` §3: "09 Motor E / 08" | Fill records; slippage estimate reference | OI-16, OI-24 (see §4) |

### 3.3 Blueprint Capa 7 controls without a Memo counterpart

Source: Blueprint §3.2 "Capa 7 · Risk Engine" and §4 "Componentes por Capa —
Checklist Maestro", Capa 7.

| ID | Source wording | Note | Open issue |
|---|---|---|---|
| C-11 | "circuit breaker por pricing anómalo" | No trigger value or action in any source | OI-22, OI-24 |
| C-12 | "kill-switch total si el modelo cambia de distribución" | No trigger definition in any source | OI-22, OI-24 |
| C-13 | "Kill-switch total manual y automático" | Manual invocation authority undefined; `04_risk_policy.md` lists "Kill-switch manual" and "Kill-switch automático" as future minimum controls | OI-10, OI-24 |

Blueprint §2 principle "Kill-switch obligatorio": "El sistema debe poder
detenerse completamente en segundos ante cualquier anomalía, pérdida anormal
o fallo de datos." No response-time value is stated.

### 3.4 Stage 08 governance kill-switch triggers

`08/docs/05` "Kill Switch Trigger Taxonomy" lists fifteen declarative
triggers (for example `kill_switch_trigger_live_trading_bypass_attempt`,
`kill_switch_trigger_capital_allocation_attempt`,
`kill_switch_trigger_synthetic_evidence_as_real`,
`kill_switch_trigger_unknown_critical_risk`). They apply to every
environment and are owned by Stage 08. None corresponds to a market
condition in §3.1–§3.3: the taxonomy has no drawdown, loss, data-failure,
slippage or regime trigger, and `08/docs/05` states the Kill Switch is not an
"ordinary drawdown limit" (OI-22).

## 4. Source formulations that differ

Precedence is open in every row. Stage 11 selects none.

| Topic | Formulation | Source |
|---|---|---|
| Drawdown | "20% del capital asignado ($300)" → "Kill-switch completo" | Memo §5.1 |
| Drawdown | "Drawdown > 20%" → automatic deactivation | Memo §7.2 |
| Drawdown | "< 20% del capital asignado" — "Coincide con el kill-switch. Nunca debe alcanzarse en live normal." | Memo §6 |
| Drawdown | "drawdown > límite del mandato" → strategy deactivation | Blueprint §7 |
| Drawdown | "Drawdown máximo del sistema (circuit breaker)" | Blueprint §4 Checklist, Capa 7 |
| Drawdown warning | "Drawdown > 50% del límite (10%)" alert, severity proposed | `10/docs/03` §3 (Blueprint §8 Q5 × Memo §5.1) |
| Daily loss | "4% del capital asignado" → "Cierre de todas las posiciones abiertas. Sin nuevas entradas ese día." | Memo §5.1 |
| Daily loss | "Límite de pérdida diaria con kill-switch automático" | Blueprint §4 Checklist, Capa 7 |
| Slippage | "0.3% sobre el precio de señal. Si el fill ocurre con mayor slippage, la operación se registra como anomalía y se analiza." | Memo §5.3 |
| Slippage | "slippage > 2x el estimado" → automatic deactivation | Memo §7.2 |
| Slippage | "slippage consistentemente > estimado" → strategy deactivation | Blueprint §7 |
| Slippage | "circuit breaker por slippage disparado" | Blueprint §3.2 Capa 7; §4 Checklist, Capa 7 |

Observations, not resolutions:

- The 20% value appears as "máximo" (§5.1), "> 20%" (§7.2) and "< 20%"
  (§6); the treatment of exactly 20% is not stated.
- The dollar figure $300 corresponds to a $1,500 basis (OI-09).
- "Estimado" (slippage estimate) is not defined in any source; the 0.3%
  tolerance and the 2x multiple are different rules.

## 5. Lifecycle: containment, review, authorization

| Phase | What happens | Approval needed | Source |
|---|---|---|---|
| A. Immediate containment | The prescribed action of §3 (stop loss, close all, pause, total stop, kill-switch, deactivation), in a future live environment only | None in a future live environment; risk-reducing; automatic per Memo §5. Not applicable in V1: no live environment exists | Memo §5, §5.1, §7.2; Blueprint §7 "La seguridad prevalece."; `08/docs/05` |
| B. Formal review | Review before any resumption | Review must be completed | See below |
| C. Reactivation | Resumption of trading in an environment | Every requirement satisfied, Risk Engine not vetoing, explicit human approval (`02` §6) | V1/V2 boundary §13; `08/docs/13`; `09/docs/05` |

Formal review requirements stated by the sources:

- Memo §10: "Revisión por evento: cualquier activación de drawdown máximo o
  kill-switch obliga a revisión formal antes de reactivar."
- Memo §5.1, drawdown: "Revisión formal del blueprint antes de continuar."
- Memo §5.1, monthly loss: "Revisión de mandato antes de reactivar."
- Memo §5.1, weekly loss: "Revisión de señales y estrategias activas."
- `10/docs/03` §4: `/reanudar` is subordinate to the Risk Engine;
  "resumption after a kill-switch requires formal review".

Undefined by every source (OI-10):

- who conducts a formal review, its content, its output and how it is recorded;
- resumption criteria after a weekly pause (C-04);
- the day boundary that ends the daily entry block (C-03; `10/docs/02` §3.3);
- whether reactivation returns to the same environment or must re-pass T1 or
  T2;
- any cooldown value (`08/docs/09` lists `post_kill_switch_cooldown_template`
  and `post_loss_cooldown_template` without values).

Until these are defined, a contained environment stays stopped. Phase C
cannot start.

## 6. Downgrade and rollback

| Kind | Defined by | Status |
|---|---|---|
| Strategy-level downgrade (blocked, review required, suspended, degraded, rejected) | `08/docs/10` "Conservative Downgrade Rule", "Downgrade Trigger Taxonomy" | Documentary; risk-reducing; permitted by Stage 08 as a documentary state only |
| Environment downgrade live-scaled → live-small | No source | Undefined |
| Environment downgrade live → paper | No source | Undefined |
| Capital rollback (for example from live-scaled to live-small capital) | No source | Undefined |
| Per-trade limit rollback after a revision (Memo §5.1: 1% → 1.5%; 1.5% → 2%) | No source | Undefined |

What a definition would require (decision, not evidence available today):
an owner decision or a revised mandate (Memo §10 requires a new mandate
version for changes to daily, weekly or drawdown limits); a stated trigger,
target environment, capital effect and record; and Risk Engine authority over
the transition. Until then, any condition that would call for a downgrade is
handled by the containment of §5 phase A, and the environment stays stopped
until phase C.

## 7. Monitoring and audit mapping

The Stage 10 handoff is documentary only (`handoff_to_11 = documentary_only`,
`10/docs/99` L94). Every alert and command below has delivery status
`not_implemented` and proposed severities (`10/docs/03` §3).

| Control | Must be observable | Existing alert or command (`10/docs/03`) | Must be auditable | Existing audit contract | Gap |
|---|---|---|---|---|---|
| C-01, C-02 per-trade stop | Position loss vs limit | None | Stop and close record | `04_risk_policy.md` "Auditoría" fields | No alert; no record owner |
| C-03, C-04, C-05 loss limits | Daily, weekly, monthly PnL vs limit | "Pérdida diaria 4% / semanal 8% / mensual 12%" (owner 08) | Limit, decision, reason | `08/docs/05` "Veto and Kill Switch Output Record"; `08/docs/14` "Required Audit Trace Components" | Period boundaries undefined (`10/docs/02` §3.3); PnL pipeline V2 only |
| C-06 kill-switch on drawdown | Current drawdown vs 20% | "Drawdown > 50% del límite (10%)"; "Drawdown del sistema 20%"; "Kill-switch activado" (owner 08) | Kill-switch trigger, severity, outcome | `08/docs/05` output record (`kill_switch_triggered`, `kill_switch_trigger_category`, `kill_switch_severity`, `kill_switch_outcome`); `08/docs/14` "Kill Switch trigger ref" | No `08/docs/05` trigger category for drawdown (OI-22) |
| C-07 drawdown deactivation | As C-06 | As C-06 | Deactivation record | None for deactivation | No deactivation record schema |
| C-08 regime deactivation | Regime classification vs strategy hypothesis | None | Regime record; deactivation record | None | No alert, owner or record |
| C-09 data failure | Pipeline and data freshness | "Pipeline fallado"; "Datos atrasados" (owner 02; threshold not defined) | Pipeline run records | `10/docs/02` Q8 producers | Freshness threshold undefined |
| C-10 slippage | Fill price vs signal price and estimate | "Slippage > 2× estimado" (owner "09 Motor E / 08") | Fill records | `10/docs/04` §7 item 8 (Motor E records, once Motor E exists) | No Memo §5.3 0.3% anomaly alert; estimate undefined |
| C-11, C-12 Blueprint-only | Pricing anomaly; model distribution | None | — | None | No definition, alert or record |
| C-13 manual kill-switch | Invocation | `/pausar` deferred, subordinate to 08 and kill-switch | Invoker, time, reason | `08/docs/14` "human review record ref", "reviewer metadata" | Manual authority undefined |
| Formal review and reactivation (§5) | Review status | `/reanudar` deferred | Review record; authorization record | `08/docs/13` (human review); `08/docs/14` | No review or authorization record schema |
| Downgrade (§6) | Strategy or environment state | None | Downgrade record | `08/docs/10` "Promotion/Downgrade Output Record" (strategy level only) | No environment-level record |

V2 replay evidence relevant to these controls (`10/docs/04` §7): immutable
persistence with ID and hash (item 1); rule and policy versions of 07 and 08
at decision time (item 4); persisted `reason_codes` and `blocking_gaps` on
`Stage08RiskDecision` (item 5); Motor E execution records (item 8).

Audit rule: traceability gaps "preserve or increase blocking" and "cannot be
filled by inference" (`08/docs/14` "Traceability Gap Taxonomy"). Audit
completeness is not approval (`08/docs/14` "Audit Is Not Approval Rule").

## 8. Kill-switch testing (OI-05)

Kill-switch testing is a future evidence requirement:

- Memo §7.2 M5: "Kill-switch probado y funcionando."; Blueprint §7 B4
  "Kill-switch probado." and BX4 "Fallo en kill-switch." (`02` §3).
- `09/docs/04` "Kill-Switch Rules": the kill-switch must exist before any
  paper runtime, be testable, block new orders, cancel or stop pending
  execution flow where applicable, be auditable, have its test result
  recorded, block runtime when its state is missing or unknown, and be
  validated before operational start.

No source defines the test protocol, its scenarios, pass criteria or record
format. `09/docs/05` lists kill-switch test evidence as a V2 schema gap.

The checks performed in execution Block 3 are documentary consistency checks
between sources and contracts. They are not kill-switch tests and produce no
kill-switch evidence. `kill_switch_tested = false` is unchanged.

## 9. Isolation during containment (OI-21)

The paper-side rules of `09/docs/04` prohibit fallback from paper to live and
require ambiguity to block startup. No source defines the live-side
equivalent: how containment in live-small or live-scaled is isolated from
the other environment, or how credentials are revoked or scoped after a
kill-switch. Undefined; carried to future activation.

## 10. Current state

```text
kill_switch_ready                  = false     (09 closure L108)
kill_switch_tested                 = false     (09 closure L109)
live_trading_ready                 = false     (09 closure L121)
live_trading_status                = blocked   (08 doc 17 L54) / not_allowed (09 closure L18)
risk_approval                      = false     (08 doc 17 L136)
capital_allocation_ready           = false     (09 closure L120)
stage_11_operational_start_allowed = false     (10 closure L95)
```

No control in this document is implemented or active.

## 11. Revision history

| Rev | Date | Change |
|---|---|---|
| 0.1 | 2026-12-05 | Created in execution Block 3. |
| 0.2 | 2026-12-05 | Execution Block 4 (finding F-01): added the V1 scope statement to §2 and qualified §2 item 3, §5 phase A and §6 so that containment wording cannot be read as authority to operate any account in V1. |
| 0.3 | 2026-12-05 | Status line updated: owner acceptance of the Stage 11 V1 documentary closure. Content unchanged. |
