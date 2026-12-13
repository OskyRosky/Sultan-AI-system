# 02 Data Platform — Historical Record

- Stage: `02 Data Platform`
- Document revision: 1.3
- Last updated on: 2026-12-12 (America/Costa_Rica), V1 closure Block D reconciliation (D-B6)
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
scheduler_health          = unverified (as of 2026-12-12)
database_connectivity     = unverified (live check not executed, D-03)
live_02_to_03_read        = unverified (not executed, D-03)
data_freshness            = unverified (not measured, D-03)
reconciliation_logs_seen  = run_20260606* .. run_20261213T000505Z.log (observed 2026-12-12)
```

This is the only stage with a real operational component. Four things are kept
separate (V1 closure Block D, D-B6):

1. Observed logs. A read-only listing on 2026-12-12 found 349 files in the
   git-ignored `02 Data Platform/logs/ohlcv_reconciliation/`, with run logs on
   189 distinct days from 2026-06-06 to 2026-12-13 (UTC file names). Between
   2026-06-24 and 2026-12-13 only 2026-10-10 and 2026-11-22 have no run log.
   The latest, `run_20261213T000505Z.log`, ends with "Finished OHLCV
   reconciliation run"; recent logs also contain Prefect event-emission
   ERROR lines.
2. Scheduler health. Log production is consistent with launchd running, but
   the launchd job on the owner's macOS host was not inspected and the meaning
   of the Prefect errors was not analysed. UNVERIFIED.
3. Database connectivity and the live 02 → 03 read. Not executed (D-03, no
   authorization). UNVERIFIED.
4. Data freshness. Requires a live query of `ohlcv_curated`. NOT MEASURED.

Superseded text (revision 1.2 and earlier): "The launchd scheduler produced
reconciliation logs daily through 2026-06-23, the date of the last log on
disk. Its current state has not been verified." The logs on disk now extend
to 2026-12-13; the earlier statement described the listing available on
2026-12-01.

## 11. Known limitations, gaps, technical debt

- CORRECTED 2026-12-12. Revision 1.0 stated: "Reconciliation logs stop at
  `run_20260623T160505Z.log`. The scheduler has produced no runs since. Data
  is therefore stale by roughly five months as of this reconciliation."
  Revision 1.2 already marked scheduler state and freshness as unverified.
  The 2026-12-12 listing shows run logs continuing to 2026-12-13 (§10). No
  conclusion about staleness or about a stopped scheduler is supported.
- Recent reconciliation logs contain Prefect event-emission ERROR lines
  (`EventsWorker`); runs still end with "Finished". Not analysed in V1.
- Prefect Server is not usable locally; the SQLite backend was blocked.
- Universe is limited to two symbols and two timeframes. The Investment Memo
  contemplates altcoins in the top 20, which are not ingested.

## 12. Remaining V1 work

None. The stage is closed and the gap is repaired. Restarting the scheduler
is an operational action, not a V1 structural task.

## 13. Deferred V2 work

- Verify, separately: database connectivity, the live 02 → 03 read,
  launchd scheduler health on the host (including the Prefect event errors),
  and data freshness in `ohlcv_curated`; bring data current if required,
  before any paper runtime (carried from V1 closure Block C, D-03).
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
| 1.3 | 2026-12-12 | V1 closure Block D (D-B6): §10 separates observed logs, scheduler health, database connectivity / live 02 → 03 read, and data freshness; log observation updated to 2026-12-13; §11 stale-data statement corrected with original wording preserved; §13 V2 items split per D-03. |
