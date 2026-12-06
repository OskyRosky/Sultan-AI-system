# 11 Live Small + Escalamiento — 03 Live Environments, Capital and Risk Limits

- Component: 11.3
- Status: accepted by the owner on 2026-12-05 as part of the Stage 11 V1 documentary closure (`99_live_small_scaling_closure.md` §8); confers no operational authorization
- Date: 2026-12-05 (America/Costa_Rica), execution Block 2
- Repository baseline: HEAD `2d6f8fd`
- Related: `01_input_contracts_governance_state.md`, `02_environment_transition_gates_authorization.md`, `open_issues_register.md`

## 1. Purpose

This contract documents the boundaries and isolation of the Paper,
Live-small and Live-scaled environments, the capital values stated by the
sources, and the risk limits that would apply, mapped to Stage 08 policy
references.

Every value is cited from the Investment Memo v1.1 or the Blueprint Maestro
v1.1 with its stated basis. No value is created, changed or reconciled. No
value is active, and no capital is allocatable.

Operational responses (the Memo §5.1 "Acción automática" column), suspension,
downgrade, rollback and monitoring are documented in
`04_suspension_downgrade_rollback.md` (component 11.4, execution Block 3).

## 2. Environment boundaries

| Attribute | Paper | Live-small | Live-scaled |
|---|---|---|---|
| Purpose (Memo §7.1) | "Ejecución de señales en tiempo real sobre capital virtual. Mismo monto que el live-small." | "Capital real mínimo. Primer contacto con ejecución real y fricción real." | "Escala progresiva solo con métricas validadas de live-small." |
| Capital in play (Memo §7.1) | "$1,500 simulados" | "$1,500 reales" | "Hasta $3,000" |
| Real money | No | Yes | Yes |
| Memo phase (§2.2) | Fase 4 | Fase 5 inicio | Fase 5 escala |
| Entry condition | Backtest → Paper rules (Memo §7.2; Blueprint §7); outside Stage 11 | T1 (`02` §3) | T2 (`02` §4) |
| Owning stage | 09 Paper Trading | 11 (documentary) | 11 (documentary) |
| V1 state | Not started; non-operational (`09/docs/99` L102) | Never existed; `live_trading_ready = false` | Never existed |

## 3. Isolation

Source rules:

- Memo §7.2 note: "Los entornos son estancos. Ningún dato, código o decisión
  de un entorno se mezcla con otro sin un proceso formal de promoción
  documentado."
- Blueprint §2, "Entornos separados y estancos": research, backtest, paper and
  live are independent; data, code and decisions are not mixed.
- `09/docs/04` "Environment Isolation Rules", "Credential Safety Rules" and
  "Paper/Live Separation Rules": V2 requirements written from the paper side
  (explicit environment identifier; safe default mode; ambiguity blocks
  startup; no fallback from paper to live; no live credentials in paper).

Stage 11 carries these rules as the minimum reference for both live
environments. No source defines live-side isolation requirements (for
example, separation between live-small and live-scaled, live credential
scoping, or the live startup path); this is registered as OI-21 and is not
invented here.

Current state: `environment_isolation_ready = false`,
`credential_safety_ready = false`, `paper_live_separation_ready = false`,
`live_credentials_allowed = false` (`09/docs/99` L110–L112, L123).

## 4. Capital

### 4.1 Investment Memo values

| Item | Source text | Source | Stated basis |
|---|---|---|---|
| Total available | "~$4,000 USD" | §2.1 | Operator capital |
| Assigned to the system, Fase 0–3 | "$1,500 USD (37.5% del total) — para infraestructura y backtesting. Sin operaciones reales." | §2.1 | % of ~$4,000 |
| Reserve | "$2,500 USD — bloqueado hasta completar paper trading validado. No tocar." | §2.1 | Outside the system |
| Paper notional | "$1,500 USD nocionales simulados — NO es capital real." | §2.1 | Notional |
| Live-small | "$1,500 USD reales — primer despliegue con dinero real, solo tras cumplir condiciones de promoción de paper." | §2.1 | Real capital |
| Live-scaled | "Hasta $3,000 USD — solo si métricas de live-small son positivas por 8 semanas consecutivas." | §2.1 | Not stated whether total or additional (OI-19) |
| Reserve release | "El capital de reserva ($2,500) no entra al sistema hasta que el paper trading haya producido al menos 4 semanas de resultados documentados y positivos. Esta regla es inapelable." | §2.1 note | — |

### 4.2 Blueprint capital constraints

| Item | Source text | Source |
|---|---|---|
| Live entry | "Pasar a live con capital mínimo (máximo 5-10% del capital total)" | §5 Fase 5 |
| Scaling | "Escalar capital solo si las métricas de live igualan o superan el paper" | §5 Fase 5 |
| Scaling manner | "Las decisiones de escalado de capital deben ser graduales, con períodos de observación, y siempre dentro de los límites del Investment Memo." | §4 Supuestos Operativos |

### 4.3 Capital discrepancy (OI-01)

On the Memo's ~$4,000 total, the Blueprint's 5–10% equals $200–$400, while
the Memo sets live-small at $1,500 (37.5%). The two sources are recorded side
by side. The discrepancy is open; Stage 11 does not select a value.

Attribution note (OI-18): `09/docs/04` L144 describes the `$1,500` paper
notional as a "Blueprint notional capital requirement". The figure appears in
the Memo (§2.1, §2.2, §7.1) and not in the Blueprint. Stage 09 is closed and is
not modified.

## 5. Risk limits and Stage 08 mapping

Stage 08 references are category names from `08/docs/04_risk_policy_registry.md`
("Allowed Risk Policy Categories") and template names from
`08/docs/09_exposure_position_and_capital_constraint_framework.md`. Stage 08
holds no policy entry with Memo values; every category and template is
documentary and not active. "None" means Stage 08 has no matching category or
template (OI-22).

### 5.1 Loss limits (Memo §5.1)

| Limit | Percentage and stated basis | Dollar figure in source | Environment stated | Stage 08 category | Stage 08 template |
|---|---|---|---|---|---|
| Max loss per trade | 1% "del capital real"; revisable to 1.5% "tras 8 semanas positivas documentadas" | "$15 sobre $1,500" | Live-small | `loss_limit_policy`, `stop_condition_policy` | None per trade; nearest `stop_condition_template` |
| Max loss per trade | 1.5% "del capital asignado"; revision to 2% "solo si las métricas de los 3 meses previos lo justifican" | None | Live-scaled | `loss_limit_policy`, `stop_condition_policy` | None per trade; nearest `stop_condition_template` |
| Max daily loss | 4% "del capital asignado" | None | Not stated | `loss_limit_policy` | `daily_loss_limit_template` |
| Max weekly loss | 8% "del capital asignado" | None | Not stated | `loss_limit_policy` | `weekly_loss_limit_template` |
| Max monthly loss | 12% "del capital asignado" | None | Not stated | `loss_limit_policy` | `monthly_loss_limit_template` |
| Max system drawdown | 20% "del capital asignado" | "($300)" | Not stated | `drawdown_policy` | `max_drawdown_template`; kill-switch authority in `08/docs/05` |

### 5.2 Exposure and positioning limits (Memo §5.2)

| Limit | Percentage and stated basis | Dollar figure in source | Stage 08 category | Stage 08 template |
|---|---|---|---|---|
| Max exposure per asset | 20% "del capital asignado" | "($300 por activo)" | `exposure_policy` | `max_asset_exposure_template` |
| Max total simultaneous exposure | 60% "del capital asignado"; "el 40% restante en cash siempre" | "($900)" | `exposure_policy` | `max_total_exposure_template` |
| Max open positions | "5 posiciones. No abrir la 6ª sin cerrar una existente." | — | `position_size_policy` | `max_open_positions_template` |
| Max leverage | "1x — sin leverage hasta Fase 5 y validación completada. Sin excepciones." | — | None | None |
| BTC+ETH concentration | "Hasta 40% del capital asignado entre ambos juntos" | — | `concentration_policy` | `max_asset_concentration_template` |
| Altcoin concentration | "Máximo 15% del capital asignado por altcoin individual" | — | `concentration_policy` | `max_asset_concentration_template` |

### 5.3 Operating limits (Memo §5.3)

| Limit | Source wording (summary) | Stage 08 category | Stage 08 template |
|---|---|---|---|
| Event blackout | No new positions 30 minutes before or after key macro releases (FOMC, CPI, NFP) | `event_risk_policy` | `event_no_trade_zone_template` |
| Max tolerated slippage | 0.3% over signal price; larger slippage is recorded as an anomaly | None | None |
| Order types | Limit orders first; market orders only for emergency close | None (Motor E, `09/docs/03`) | None |
| Exchanges | Binance primary; Coinbase or Kraken as backup only | `exchange_risk_policy` | — |

### 5.4 Mandate constraints on limit changes

- Memo §5 introduction: the limits are applied by the Risk Engine; a change
  requires formal revision of the Investment Memo, not a silent adjustment.
- Memo §10: a change to daily, weekly or drawdown limits, or the addition of
  leverage, requires a new mandate version.
- `04_risk_policy.md`: automatic changes to risk limits and automatic
  exposure scaling are prohibited.

## 6. Percentages and dollar figures (OI-09)

- Memo percentages are stated on "capital asignado", except the live-small
  per-trade limit, which is stated on "capital real".
- Memo dollar figures ($15, $300, $900) correspond to a $1,500 basis.
- Under live-scaled (up to $3,000) the percentage and the dollar figure give
  different amounts. Which governs in live-scaled is open. What "capital
  asignado" means in live-scaled is also open (OI-19).
- Stage 11 records both, with source and basis, and selects neither.

## 7. Current state

```text
capital_allocation_ready          = false     (09 closure L120; 08 doc 17 L141)
capital_allocation_eligibility    = blocked   (08 doc 17 L58)
notional_capital_configured       = false     (09 closure L106)
live_trading_ready                = false     (09 closure L121)
live_access_allowed               = false     (09 closure L122)
live_credentials_allowed          = false     (09 closure L123)
```

All limits in §5 are documentary references. None is active in any
environment.

## 8. Revision history

| Rev | Date | Change |
|---|---|---|
| 0.1 | 2026-12-05 | Created in execution Block 2. |
| 0.2 | 2026-12-05 | Execution Block 3: §1 points to `04`. |
| 0.3 | 2026-12-05 | Status line updated: owner acceptance of the Stage 11 V1 documentary closure. Content unchanged. |
