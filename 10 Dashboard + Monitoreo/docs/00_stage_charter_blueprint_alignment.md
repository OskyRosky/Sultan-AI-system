# 10 Dashboard + Monitoreo — 00 Stage Charter and Blueprint Alignment

- Block: 10.0
- Status: final; reviewed in 10.D (2026-12-05, `10D_closeout_review.md`); Stage 10 closed by `99_dashboard_monitoring_closure.md`
- Date: 2026-12-04 (America/Costa_Rica)
- Repository baseline: HEAD `5cac3852c232bde1b7dd6c0b80f0a3d085c3b4fa`, worktree `?? .claude/`

## 1. Purpose

Stage 10 V1 delivers the documentary architecture of Blueprint Capa 9
(Monitoreo, Dashboard y Alertas) and the transversal T3 surface (Audit, Replay,
Trazabilidad), plus a non-operational, navigable local prototype that serves as
the visual and interaction reference for the future dashboard.

Stage 10 V1 does not monitor anything, alert anyone, read any database, or
answer any operational question with runtime data.

## 2. Authorization

The orchestrators authorized bounded 10.C work on 2026-12-04: the Stage 10 V1
contracts and the local prototype. The decision is recorded in
`00 Inicio/03_decision_log.md` (entry dated 2026-12-04). It resolves 10.A
finding D1 and 10.B decision D-B1.

The authorization does not:

- start Stage 10 operations (`stage_10_operational_start_allowed = false` is preserved);
- start paper or live trading, connect brokers or exchanges, or allocate capital;
- grant risk approval or promote any strategy;
- authorize deployment or publication of the prototype;
- start Stage 11.

## 3. V1/V2 boundary

Authority: `00 Inicio/06_v1_completion_strategy_and_v2_operational_roadmap.md`
§4 (V1 scope, L70: "abrir/cerrar `10 Dashboard + Monitoreo` como
dashboard/monitoring framework"), §5 (V2: real dashboard monitoring, alerts,
performance tracking), §11 ("Un dashboard framework no equivale a monitoreo
vivo").

| In Stage 10 V1 | Deferred to V2 |
|---|---|
| Contracts 00–05 and closure 99 (10.E) | FastAPI read API implementation |
| Ten-question contracts with producers and V1 states | Telemetry collection (OpenTelemetry, Prometheus) |
| Availability semantics and validity rules | Grafana, Alertmanager, Telegram delivery |
| Audit and replay surface contracts | Persisted audit log, Replay Engine, anomaly detection |
| Alert, metric and command catalogs (not implemented) | Control commands `/pausar`, `/reanudar` |
| Local prototype on typed documentary fixtures | Any connection to feeds, databases, brokers, exchanges |

## 4. Blueprint traceability

### 4.1 Capa 9 (DOCX §3.2 and §4 Checklist Capa 9)

| Blueprint item | Stage 10 V1 treatment | Deliverable |
|---|---|---|
| Airflow DAGs documented and monitored | Producer reference only (Stage 02 uses Prefect and launchd) | 03 |
| Prometheus metrics | Metric catalog, `not_implemented` | 03 |
| Grafana real-time dashboards | Target view map; prototype as design reference | 02, prototype |
| Alertmanager routing by severity | Alert catalog with severity, `not_implemented` | 03 |
| Telegram Bot commands `/estado, /portafolio, /señales, /pausar, /reanudar` | Command catalog; read-only commands mapped to views; control commands deferred | 03 |
| Dashboard answering the 10 questions | 10/10 question contracts and routes | 02, prototype |
| Decision log with full reason per signal | Trace contract; `reason_codes` preserved verbatim | 04 |
| Real-time PnL by strategy, asset, motor | Q4 contract; unavailable in V1 | 02 |
| Current drawdown always visible | Q5 contract; unavailable in V1; rules shown | 02 |
| Health of all data feeds | Q8 contract; unverified in V1 | 02 |
| Audit Engine | Provenance and decision references | 04 |
| Replay Engine | Replay requirements; historical replay unavailable | 04 |

### 4.2 Transversal T3 (DOCX §3.2 T3; §4 Transversales)

| Requirement | Treatment | Deliverable |
|---|---|---|
| Complete record per decision (data, version, features, model or rule, prompt, timestamp) | `ProvenanceRef` and `DecisionRecordRef` contracts | 04 |
| Replay of the exact system state at any past instant | Requirements listed; marked unavailable | 04 |
| Immutable audit log | V2 requirement | 04 |
| Anomaly detection | V2 requirement | 03 |

### 4.3 Supporting sources

- Unified Blueprint `00_blueprint_unificado.md` §11 (ten panels) is absorbed as supporting content; the DOCX §8 remains authoritative for the questions.
- Investment Memo `Investment_Memo_Trading.docx` §5.1, §5.2 and §7.2 supply all thresholds displayed.

## 5. Non-operational prototype

Location: `10 Dashboard + Monitoreo/prototype/`.

- Next.js App Router, React, TypeScript, Tailwind CSS, shadcn/ui-style components, Apache ECharts (target renderer).
- Typed local fixtures. Every fixture value cites its owning artifact.
- Supplementary view "Precios históricos" (added 2026-12-05): historical OHLCV from an offline export of Stage 02 curated Parquet, fetched by the browser only from the local server (`/data/ohlcv/`). See 02 §6.
- No network calls from the browser beyond the local Next.js server. No environment variables, no API routes.
- Evidence rules R1–R8 (see 01) are enforced at build time: a fixture that turns a missing value into a number fails `npm run build`.
- Not deployed, not published. The README documents local launch only.

## 6. Preserved upstream states

```text
handoff_to_10 = documentary_only                      (09 closure L116)
stage_10_operational_start_allowed = false            (09 closure L117)
stage_09_operational_start_allowed = false            (09 closure L114)
paper_trading_status = not_started                    (09 closure L102)
paper_trading_ready = false                           (09 closure L113)
live_trading_ready = false                            (09 closure L121)
capital_allocation_ready = false                      (09 closure L120)
risk_approval = false                                 (09 closure L119)
strategy_promotion_status = not_promoted              (09 closure L135)
evidence_completeness_level = framework_only          (06 doc 18 L56; 07 closure L125; 08 doc 17 L44)
confidence_status = confidence_not_available          (09 closure L136)
confidence_score = null                               (09 closure L137)
```

Stage 10 owns none of these values and changes none of them.

## 7. Amendments to 10.A and 10.B

See `10B_architecture_proposal.md` §6 (A1–A8). The material change is A1: V1
now includes a navigable local prototype. Phases 10.A–10.E and blocks
10.0–10.6 coexist: phases are review steps, blocks are documents.

## 8. Non-claims

This charter does not claim monitoring, alerting, data freshness, scheduler
health, readiness, risk approval, capital allocation, promotion, or replay.
Stage 10 closed on 2026-12-05 as a non-operational framework (`99_dashboard_monitoring_closure.md`); this charter claims nothing beyond that closure.
