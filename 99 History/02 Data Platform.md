# 02 Data Platform — Historical Record

- Stage: `02 Data Platform`
- Document revision: 1.2
- Reconciled on: 2026-12-01 (America/Costa_Rica)
- Execution timestamp: 2026-12-02 UTC
- Verification method: direct read-only repository inspection

## 1. Original objective and Blueprint alignment

Blueprint Capa 1 (Fuentes de Datos) and Capa 2 (Ingesta y Almacenamiento).
Provide trustworthy, traceable, reconciled OHLCV data as the foundation of
the data-first principle.

## 2. Scope and responsibilities

- OHLCV ingestion from Binance via CCXT.
- Curated storage in PostgreSQL and Parquet.
- Data quality validation and reconciliation health reporting.
- Orchestration and daily operation.
- Gap detection and repair.

## 3. Historical development summary

Built from 2026-05-03. Closed as v1, then reopened for a documented data gap
in `BTCUSDT` and `ETHUSDT` on `1d` and `4h`. The gap was repaired through a
controlled incremental reconciliation run, documented in
`docs/13_data_gap_repair_and_backtesting_readiness.md`. The operational
scheduler was migrated from Prefect Server to `launchd` with two daily runs
at 10:05 and 18:05 America/Costa_Rica. 18 commits, 2026-05-03 to 2026-06-08.

## 4. Major architectural decisions

- Only closed candles are accepted into curated Parquet and
  `public.ohlcv_curated`; open candles are rejected.
- Raw Binance/CCXT responses are preserved for audit.
- Idempotent upserts with conservative overlap.
- No candle imputation and no synthetic gap filling.
- `launchd` is the operational scheduler; Prefect remains as flow/task
  framework only, because the local SQLite backend was blocked.

## 5. Implemented components and relevant files

| Path | Purpose |
| --- | --- |
| `flows/ingest_ohlcv_flow.py` | Ingestion and reconciliation flow |
| `flows/config.py` | Flow configuration |
| `docs/13_data_gap_repair_and_backtesting_readiness.md` | Gap repair record |
| `docs/99_data_platform_v1_closure.md` | Stage closure |
| `logs/ohlcv_reconciliation/` | Per-run reconciliation logs |

## 6. Inputs, outputs, dependencies, handoff contracts

- Inputs: Binance via CCXT.
- Outputs: `public.ohlcv_curated` and curated Parquet.
- Consumers: `03 Feature Engineering`.
- Coverage: `BTCUSDT` and `ETHUSDT`, `1d` and `4h`, history from 2017-08-17.

## 7. Testing history and current verification results

One test file exists, `flows/test_postgres_connection.py`. NOT EXECUTED
during this reconciliation: it requires a live PostgreSQL connection and
therefore has external side effects, which the read-only scope forbids.

## 8. Audit history and resolved findings

The data gap was treated as an open item across several later conversations.
Repository evidence shows it was in fact repaired and documented. This
record corrects that assumption.

## 9. Relevant Git commits

18 commits, 2026-05-03 to 2026-06-08.

Material commits:

| Commit | Date | Artifact |
| --- | --- | --- |
| `30363e7` | 2026-05-11 | Stage closure `99_data_platform_v1_closure.md` |
| `00f924a` | 2026-06-06 | Data gap repair record `13_data_gap_repair_and_backtesting_readiness.md` |

## 10. Current implementation and closure status

```text
stage_status      = closed_v1_operational_local_platform
data_gap_status   = repaired
scheduler         = launchd, configured for two daily runs
scheduler_state   = unverified_as_of_2026-12-01
data_freshness    = unverified_as_of_2026-12-01
last_log_on_disk  = run_20260623T160505Z.log
```

This is the only stage with a real operational component. The launchd
scheduler produced reconciliation logs daily through 2026-06-23, the date of
the last log on disk. Its current state has not been verified.

## 11. Known limitations, gaps, technical debt

- Reconciliation logs stop at `run_20260623T160505Z.log`. The scheduler has
  produced no runs since. Data is therefore stale by roughly five months
  as of this reconciliation.
- Prefect Server is not usable locally; the SQLite backend was blocked.
- Universe is limited to two symbols and two timeframes. The Investment Memo
  contemplates altcoins in the top 20, which are not ingested.

## 12. Remaining V1 work

None. The stage is closed and the gap is repaired. Restarting the scheduler
is an operational action, not a V1 structural task.

## 13. Deferred V2 work

- Verify scheduler state and data freshness, then bring data current if
  required, before any paper runtime.
- Extend the universe beyond BTC and ETH.
- Resolve the Prefect Server backend or formalize launchd as permanent.

## 14. Closure criteria

Satisfied: validated data in PostgreSQL, documented quality checks,
reproducible orchestration, repaired gap, closure document present.

## 15. Recommended next actions

Before any V2 paper runtime, verify the launchd scheduler state directly on
the host and measure data freshness against PostgreSQL. Restart ingestion
only if that check shows it is needed. Neither action is required for V1
closure.

## 16. Evidence references

- `02 Data Platform/docs/99_data_platform_v1_closure.md`
- `02 Data Platform/docs/13_data_gap_repair_and_backtesting_readiness.md`
- `02 Data Platform/logs/ohlcv_reconciliation/`

## 17. Document revision history

| Rev | Date | Change |
| --- | --- | --- |
| 1.0 | 2026-12-01 | Created during Project Recovery & Historical Reconciliation |
| 1.1 | 2026-12-01 | Revision 2 reconciliation. Applied findings H01-H10. Date corrected from the UTC execution timestamp to the America/Costa_Rica reporting timezone. |
| 1.2 | 2026-12-02 | Unsupported conclusions about scheduler state and data freshness replaced with explicit unverified markers. |
