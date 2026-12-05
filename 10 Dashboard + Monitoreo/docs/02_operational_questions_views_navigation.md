# 10 Dashboard + Monitoreo — 02 Operational Questions, Views and Navigation

- Block: 10.2
- Status: final; reviewed in 10.D (2026-12-05, `10D_closeout_review.md`); Stage 10 closed by `99_dashboard_monitoring_closure.md`
- Prototype: `prototype/src/app/`, `prototype/src/fixtures/questions.ts`, `prototype/src/fixtures/producers.ts`

## 1. The ten questions

Verbatim from `01 Blueprint + Memo/Blueprint_Maestro_Trading.docx` §8 "Las 10
Preguntas Operacionales". Preamble: "El dashboard no es decoración. Debe poder
responder estas 10 preguntas en tiempo real. Si no puede responderlas, no está
terminado."

| # | Question | Detail |
|---|---|---|
| 1 | ¿Qué régimen de mercado detecta el sistema ahora mismo? | Trend / chop / volatilidad / risk-on / risk-off / event-driven |
| 2 | ¿Qué señales están activas y con qué score de confianza? | Lista de señales, motor de origen, horizonte, probabilidad estimada |
| 3 | ¿Cuál es el riesgo total del portafolio en este momento? | Exposición por activo, correlación, VaR estimado, leverage actual |
| 4 | ¿Cuál es el PnL de hoy, esta semana y este mes, por estrategia? | Desglose por motor, por activo y por tipo de señal |
| 5 | ¿Cuánto drawdown acumulado tiene el sistema desde su máximo? | Drawdown actual vs límite del mandato, con alerta si supera el 50% del límite |
| 6 | ¿Qué hizo el agente de noticias en las últimas 6 horas? | Eventos clasificados, impacto estimado, activos afectados, confiabilidad |
| 7 | ¿Qué hizo el motor técnico en las últimas 24 horas? | Señales generadas, ejecutadas, bloqueadas por risk engine, y por qué |
| 8 | ¿Qué pipelines de datos fallaron o tienen retraso? | Estado de cada feed con timestamp de última actualización exitosa |
| 9 | ¿Qué cambió en el sistema respecto a ayer? | Delta de señales, delta de exposición, nuevos veteos del risk engine |
| 10 | ¿El sistema está en condiciones para live o solo para paper? | Semáforo verde / amarillo / rojo basado en condiciones del mandato |

## 2. Navigation map

| Route | Screen (Spanish UI) | Questions | Adjacent links |
|---|---|---|---|
| `/` | Resumen | Q10 (+ paper promotion panel) | trace example, `/signals`, `/data-health`, `/portfolio` |
| `/context` | Contexto de mercado | Q1, Q6 | `/signals`, `/data-health` |
| `/history` | Precios históricos (supplementary) | none; historical context | `/data-health`, `/context` |
| `/signals` | Señales y motores | Q2, Q7 | trace example, `/changes` |
| `/portfolio` | Riesgo y rendimiento | Q3, Q4, Q5 | `/#promocion-paper`, `/changes` |
| `/data-health` | Pipelines y feeds | Q8 | `/context`, `/` |
| `/changes` | Cambios diarios | Q9 | `/signals`, `/portfolio` |
| `/trace/[kind]/[id]` | Explorador de trazas | investigation | `/signals`, `/` |

Navigation rules: the active route is marked (`aria-current="page"`);
selection state lives in the URL (`?periodo=` on `/portfolio`, `?nodo=` on
`/trace`), so direct links and browser back/forward work; unknown trace IDs
render "Traza no documentada" without inventing artifacts.

## 3. Question contracts

Columns: producer and owner; intended source fields; window; V1 state; V2 dependencies.

| Q | Producer (owner) | Intended source fields | Window | V1 state | V2 dependencies |
|---|---|---|---|---|---|
| 1 | Regime Detection Engine, Capa 4 (`04 Research Layer/research/regime_analysis.py`); Motor A interpretation (`07 …/docs/03_motor_a_context_regime_activation.md`) | regime classification per dimension, classifier version, timestamp | Current | `unavailable` · `regime_runtime_not_implemented` | Persisted classifications; verified fresh data (Q8) |
| 2 | Signal Fusion, `FusedSignalCandidate` (`07 …/src/contracts.py` L176); confidence policy (07 doc 09) | `fused_signal_candidate_id`, source motor, horizon, `confidence_status`, `confidence_score` | Active now | Active list `not_evaluated` (not an empty list); `confidence_status = confidence_not_available` declared; `confidence_score = null` unavailable | Motor B empirical evidence; empirical confidence; persisted signal register |
| 3 | Risk Engine (08) and Motor D (`09 …/docs/02_motor_d_portfolio_construction_contract.md`) | exposure by asset, correlation, VaR, leverage | Snapshot now | Measurements `unavailable` (`paper_account_initialized = false`, 09 closure L105); limits shown as rules from Memo §5.2 (20% per asset, 60% total, 5 positions, 1x leverage) | Paper account state; Motor D; VaR methodology |
| 4 | Motor E ledger and daily PnL pipeline (09 closure V2 carry-forward L204–205) | PnL total and by strategy, motor, asset, signal type | Day / week / month — **boundaries not established** (D-B4) | `unavailable` for all three periods (`daily_pnl_available = false`, L129) | Ledger; PnL pipeline; period policy |
| 5 | System equity series and drawdown pipeline (L206); limit from Memo §5.1 | current drawdown, peak, share of limit | Since equity peak | Measurements `unavailable` (`mdd_available = false`, L131). Rules: limit 20% (Memo §5.1 "Drawdown máximo del sistema"), warning 10% derived (Blueprint §8 Q5 "50% del límite" × 20%), action "Kill-switch completo" (Memo §5.1) | Equity series; drawdown pipeline; alert delivery |
| 6 | Motor C (`07 …/docs/04_motor_c_event_llm_classifier_contract.md`) | classified events, impact, duration, affected assets, `source_reliability_label`, prompt version | Trailing 6 h | `unavailable` · `motor_c_contract_only` | Real Motor C; event store; prompt versioning |
| 7 | Motor B (05/06); `Stage08RiskDecision.reason_codes` (`08 …/src/contracts.py` L78); Motor E | generated, executed, blocked-by-risk counts; reasons | Trailing 24 h | Counts `unavailable` · `no_persisted_decision_log`; framework-level block `declared` and `blocked` (authority 08) | Persisted decision log per signal; Motor E |
| 8 | Stage 02 (`02 Data Platform/sql/002_operational_views.sql`: `v_pipeline_runs_latest` L62, `v_ohlcv_operational_health` L95, `v_ohlcv_reconciliation_health` L206; tables `ingestion_runs`, `data_quality_checks`) | last success: `latest_stored_after_run`, `finished_at` where `status = success`; delay: `latest_freshness_lag_seconds`, `missing_closed_candles_after_run`; health: `health_status`, `is_caught_up_after_run`, `latest_quality_check_status` | Current per feed (BTCUSDT and ETHUSDT, 1d and 4h) — **delay threshold not defined** (02 closure §12) | All feed fields `unverified` · `no_db_access_in_v1`. Log-file observation shown separately as historical evidence | Read-only health collector; freshness thresholds; alerts |
| 9 | Read-API derivation over persisted daily snapshots of Q2, Q3 and Stage 08 decisions | signals delta, exposure delta, new vetoes | Today vs yesterday — **day boundary not established** (D-B4) | Snapshots and deltas `unavailable` · `no_persisted_snapshots`; R4 forbids deriving deltas | Daily snapshot persistence; day-boundary policy |
| 10 | Governance flags (09 closure; 08 doc 17); Memo §7.2 | paper and live readiness; blocking reasons; five promotion criteria | Current | **Answerable**: paper `blocked`, live `blocked`, light red. Promotion criteria `not_evaluated`; `paper_trade_count = 0` and duration 0 declared | Live evaluation of the five simultaneous criteria |

### 3.1 Traffic-light rule (Q10)

V1 rule: red when both paper and live are blocked by their upstream
authorities. Amber and green conditions are not defined in V1; defining them
is a V2 decision tied to the mandate. Stage 10 does not compute readiness; it
summarizes upstream blocks.

### 3.2 System drawdown vs paper MDD promotion criterion

| | System drawdown (Q5) | Paper MDD promotion criterion (Q10) |
|---|---|---|
| Screen | `/portfolio` · Drawdown del sistema | `/` · Criterio de promoción paper → live-small |
| Rule | 20% of allocated capital; warning at 10%; kill-switch | MDD in paper `< 15%` (strict), one of five simultaneous criteria |
| Source | Memo §5.1; Blueprint §8 Q5 | Memo §7.2 (Paper → Live-small); `09 …/docs/05_promotion_criteria_v2_roadmap.md` |
| V1 state | Measurement unavailable; rules shown | Not evaluated; raw flags `mdd_available = false`, `mdd_threshold_passed = false` |

Neither is derived from the other, and they never share a panel.

### 3.3 Window assumptions (not approved policy)

- Q4 "hoy / esta semana / este mes" and Q9 "ayer": the time zone for period
  boundaries (UTC or America/Costa_Rica) and the week convention are not
  established. The prototype labels them "Supuesto · decisión pendiente".
- Q6 (6 h) and Q7 (24 h) are rolling windows stated by the Blueprint.
- Q8 "retraso": no formal threshold exists.

## 4. Investigation flow

Entry points: Resumen "Dónde empezar una investigación"; `/signals` "Abrir el
ejemplo documental de traza (origen sintético)"; sidebar "Explorador de trazas".

Path: source snapshot and version → Motor B diagnostic → Stage 07
normalization → fused signal and risk handoff → Stage 08 risk decision and
reason → execution outcome. The Stage 08 decision and its owner stay pinned
above the chain; no node can render as more permissive than the veto. Link
definitions, statuses and gap behaviour are specified in
`04_audit_replay_surface_contract.md` §3–§4.

## 5. Coverage check

10/10 questions are mapped to a route, a producer, an evidence reference and a
V1 state. The prototype renders each question verbatim with
`data-question="n"`; the 10.C browser check found all ten on both desktop and
mobile (see 05).

## 6. Supplementary view: Precios históricos (added 2026-12-05)

Route `/history?par={SYMBOL}&intervalo={TIMEFRAME}`, sidebar entry directly
below "Contexto de mercado". Labelled "Datos históricos locales". Read-only.

| Item | Specification |
|---|---|
| Producer (owner) | 02 Data Platform, curated OHLCV Parquet `data/curated/ohlcv/{SYMBOL}/{TIMEFRAME}/ohlcv_{run_id}.parquet` |
| Contract | `02 Data Platform/schemas/ohlcv_contract.md` (fields, unique key, validation rules) |
| Preparation | Offline `prototype/scripts/export_ohlcv.py`; writes `prototype/public/data/ohlcv/{SYMBOL}_{TIMEFRAME}.json` and `manifest.json`; Parquet untouched; export git-ignored |
| Duplicate rule | Same as the `ohlcv_curated` upsert (`02 …/flows/ingest_ohlcv_flow.py`, `ON CONFLICT (exchange, symbol, timeframe, timestamp) DO UPDATE`): latest `ingested_at`, then `validated_at`, wins. Unresolvable ties stop the export |
| Gap policy | Reported and drawn as empty slots with an amber band; never filled |
| Selectors | Pairs and intervals come from the manifest; intervals are filtered per pair |
| Chart | Apache ECharts candlestick and volume on one shared UTC category axis of candle open times; tooltip with UTC time, open, high, low, close, volume; inside zoom and range slider |
| Empty states | Missing manifest: server-rendered "Serie no disponible" with the export command. Missing or inconsistent series file: client-side "Serie no disponible" with the reason |
| Governance | Does not answer any of the ten questions in real time; Q8 health and freshness stay unverified; paper and live remain blocked; `stage_10_operational_start_allowed = false` |

Verified source state (export generated 2026-12-05T15:19:56Z; regenerated by the owner at 2026-12-05T15:35:26Z with identical series SHA-256; Parquet listing unchanged through 10.D):

| Pair · interval | Source files | Rows read | Duplicate rows | Conflicting candles (resolved) | Valid candles | First candle (UTC) | Last candle (UTC) | Gaps |
|---|---|---|---|---|---|---|---|---|
| BTCUSDT · 1d | 342 | 7,065 | 3,668 | 2 (2026-05-10, 2026-05-11) | 3,397 | 2017-08-17 00:00 | 2026-12-04 00:00 | none |
| BTCUSDT · 4h | 343 | 24,033 | 3,668 | 2 (2026-05-10 20:00, 2026-05-11 16:00) | 20,365 | 2017-08-17 04:00 | 2026-12-04 20:00 | 8 gaps, 16 candles |
| ETHUSDT · 1d | 342 | 7,065 | 3,668 | 2 (2026-05-10, 2026-05-11) | 3,397 | 2017-08-17 00:00 | 2026-12-04 00:00 | none |
| ETHUSDT · 4h | 343 | 24,033 | 3,668 | 2 (2026-05-10 20:00, 2026-05-11 16:00) | 20,365 | 2017-08-17 04:00 | 2026-12-04 20:00 | 8 gaps, 16 candles |

All rows pass the contract validation rules; 0 unresolved conflicts. The
conflicting candles are earlier versions with partial volume (for example BTCUSDT
1d 2026-05-11: 303.35 vs 12,951.76) superseded by later runs, consistent with
the overlap re-fetch described in `02 …/docs/13_data_gap_repair_and_backtesting_readiness.md`.
The 4h gaps (identical for both pairs) are: 2018-02-08 00:00 → 2018-02-09 08:00
(7), 2018-06-26 00:00 → 12:00 (2), 2018-07-04 (1), 2018-11-14 (1), 2019-03-12 (1),
2019-05-15 (2), 2019-08-15 (1), 2020-02-19 08:00 → 16:00 (1). Their cause is not
documented in Stage 02 and is not inferred here.
