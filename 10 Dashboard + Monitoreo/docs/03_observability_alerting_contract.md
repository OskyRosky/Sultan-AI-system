# 10 Dashboard + Monitoreo — 03 Observability and Alerting Contract

- Block: 10.3
- Status: final; reviewed in 10.D (2026-12-05, `10D_closeout_review.md`); Stage 10 closed by `99_dashboard_monitoring_closure.md`
- Implementation status of everything below: `not_implemented` (V2)

## 1. Principles

- Catalogs, not runtime. Nothing here is collected, routed or delivered in V1.
- Every trigger has an owner. Stage 10 displays and routes in V2; it never decides.
- Control commands are deferred and subordinate to Risk Engine and kill-switch authority.
- Each item is classified **(a) pre-paper prerequisite**, which must work before
  the Stage 09 paper runtime starts (MASTER_STATUS §9 L282–284), or **(b)
  paper-populated**, which can only show data once paper runtime produces it.

## 2. Metric catalog

Source: Blueprint DOCX §3.2 Capa 9.

| Metric | Producer (owner) | Class | V1 state | Notes |
|---|---|---|---|---|
| Uptime de feeds | Stage 02 run records | (a) | unverified | Q8 |
| Retraso de datos | Stage 02 `latest_freshness_lag_seconds` | (a) | unverified | Threshold undefined (02 closure §12) |
| Latencia de señales | Stage 07 runtime (V2) | (a) | unavailable | No signal runtime |
| PnL intradía | Motor E ledger / PnL pipeline (09, V2) | (b) | unavailable | Q4 |
| Drawdown actual | Equity series (09, V2) | (b) | unavailable | Q5 |
| Salud del modelo | Stage 07/08 (V2) | (b) | unavailable | Undefined metric; needs definition |
| Readiness light | Governance flags (09, 08) | (a) | answerable (red) | Q10 |
| Kill-switch state | Risk Engine (08) | (a) | unavailable (`kill_switch_ready = false`) | Must exist before paper |

## 3. Alert catalog

Sources: Blueprint DOCX §3.2 Capa 9 (Telegram alerts); §8 Q5; Investment Memo §5.1 and §7.2.

| Alert | Trigger owner | Severity (proposed) | Intended channel | Class | Threshold source |
|---|---|---|---|---|---|
| Pipeline fallado | 02 Data Platform | high | Telegram / Alertmanager | (a) | Blueprint Capa 9 |
| Datos atrasados | 02 Data Platform | medium | Telegram / Alertmanager | (a) | Threshold not defined |
| Kill-switch activado | 08 Risk Engine | critical | Telegram + escalation | (a) | Blueprint Capa 9 |
| Riesgo elevado | 08 Risk Engine | high | Telegram | (b) | Blueprint Capa 9 |
| Señal detectada | 07 Signal Fusion | info | Telegram | (b) | Blueprint Capa 9 |
| Orden ejecutada | 09 Motor E | info | Telegram | (b) | Blueprint Capa 9 |
| Evento macro en 15 minutos | 07 Motor C / calendar | medium | Telegram | (a) | Blueprint Capa 9 |
| Drawdown > 50% del límite (10%) | 08 Risk Engine | high | Telegram / Alertmanager | (b) | Blueprint §8 Q5 × Memo §5.1 |
| Drawdown del sistema 20% | 08 Risk Engine (kill-switch) | critical | Telegram + escalation | (b) | Memo §5.1 |
| Pérdida diaria 4% / semanal 8% / mensual 12% | 08 Risk Engine | critical | Telegram | (b) | Memo §5.1 |
| Slippage > 2× estimado | 09 Motor E / 08 | high | Telegram | (b) | Memo §7.2 (desactivación automática) |

Severity values are proposals for V2 review. Delivery status for every row: `not_implemented`.

## 4. Command catalog

Source: Blueprint DOCX §4 Checklist Capa 9.

| Command | Type | Maps to | V1 / V2 | Authority |
|---|---|---|---|---|
| `/estado` | read-only | `/` (Q10) | V2 | none required |
| `/portafolio` | read-only | `/portfolio` (Q3–Q5) | V2 | none required |
| `/señales` | read-only | `/signals` (Q2, Q7) | V2 | none required |
| `/pausar` | control | — | Deferred | Subordinate to 08 Risk Engine and kill-switch; Stage 10 never executes it |
| `/reanudar` | control | — | Deferred | Subordinate to 08 Risk Engine; resumption after a kill-switch requires formal review (Memo §5.1) |

## 5. Dependencies and operators

- Producers: Stage 02 (data), 07 (signals, events), 08 (risk, kill-switch), 09 (portfolio, execution, PnL).
- Operators: the owner as the single human reviewer (Investment Memo); escalation rotation is a Blueprint Option B item (PagerDuty/Alertmanager), not V1.
- Tooling candidates, not decisions: OpenTelemetry, Prometheus, Grafana, Alertmanager, Telegram Bot API (`python-telegram-bot` is already a declared dependency, `pyproject.toml` L7, with no alert implementation).

## 6. Historical gap

Investment Memo Fase 0 exit condition "Alertas Telegram activas" has no
evidence in the repository (`02 …/docs/06_prefect_orchestration.md` L100
deferred Telegram). Recorded as a historical gap, not as satisfied.
