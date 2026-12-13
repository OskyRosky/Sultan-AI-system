# Operacion Local con Prefect

## Objetivo

Prefect se usa en esta etapa para orquestar y observar el flow local `ingest_ohlcv_flow`. No ejecuta logica de trading, backtesting ni ordenes.

## Iniciar Prefect Server local

Desde la raiz del proyecto:

```bash
cd "/Users/sultan/Trading/Sultan-AI-system"
poetry run prefect server start
```

La UI queda disponible en:

```text
http://127.0.0.1:4200
```

La API local queda en:

```text
http://127.0.0.1:4200/api
```

Si la CLI no apunta al server local:

```bash
poetry run prefect config set PREFECT_API_URL=http://127.0.0.1:4200/api
```

## Work pool local

Work pool creado:

```text
sultan-local-pool
```

Tipo:

```text
process
```

Para iniciar un worker local:

```bash
cd "/Users/sultan/Trading/Sultan-AI-system"
poetry run prefect worker start --pool sultan-local-pool
```

El worker debe estar activo para que un deployment ejecute runs.

## Flow y deployment

Flow:

```text
ingest_ohlcv_flow
```

Deployment:

```text
ingest_ohlcv_flow/sultan-ohlcv-daily
```

Entrypoint:

```text
02 Data Platform/flows/ingest_ohlcv_flow.py:ingest_ohlcv_flow
```

Work pool:

```text
sultan-local-pool
```

Schedule:

```text
0 10 * * *
```

Timezone:

```text
America/Costa_Rica
```

Hora operativa local:

```text
10:00 a.m. Costa Rica
```

El schedule anterior era `0 1 * * *`. Fue reemplazado por `0 10 * * *`.

## Modo diario incremental

El deployment diario debe operar con:

```text
SULTAN_OHLCV_MODE=incremental
```

`full_history` queda reservado para bootstrap inicial o recargas controladas. En operacion diaria, el flow consulta PostgreSQL para obtener `MAX(timestamp)` en `ohlcv_curated` por `exchange + symbol + timeframe`, luego descarga desde `MAX(timestamp) + intervalo` hasta el presente.

Si la computadora estuvo apagada o Prefect no estuvo activo durante varios dias, el siguiente run incremental hace catch-up desde el ultimo timestamp persistido. No borra datos y no duplica barras porque `ohlcv_curated` usa upsert idempotente con `ON CONFLICT`.

## Hardening del flow

- La conexion CCXT a Binance usa `enableRateLimit = True` y `SULTAN_CCXT_TIMEOUT_MS = 60000` ms por defecto.
- Las llamadas `fetch_ohlcv` reintentan errores transitorios de red/API (`RequestTimeout`, `NetworkError`, `ExchangeNotAvailable`, `DDoSProtection`) con `SULTAN_CCXT_MAX_RETRIES = 3` y `SULTAN_CCXT_RETRY_BACKOFF_SECONDS = 10` por defecto.
- El flow registra `ingestion_runs.status = running` antes de llamar a Binance. Si ocurre una excepcion inesperada, incluido un fallo temprano de red, el mismo `run_id` se actualiza a `status = failed`, `finished_at`, `error_message` y metadata con `failed_stage`, `error_type`, `retry_attempts`, `max_retries`, `retry_backoff_seconds` y `last_error`.
- La excepcion se relanza para que Prefect marque el flow run como failed.
- El deployment diario no cambio: sigue usando `ingest_ohlcv_flow/sultan-ohlcv-daily`, work pool `sultan-local-pool`, cron `0 10 * * *` y timezone `America/Costa_Rica`.

## Ver flow y deployment

Listar flows:

```bash
poetry run prefect flow ls
```

Listar deployments:

```bash
poetry run prefect deployment ls
```

Inspeccionar el deployment:

```bash
poetry run prefect deployment inspect "ingest_ohlcv_flow/sultan-ohlcv-daily"
```

En la UI:

- Abrir `http://127.0.0.1:4200`.
- Ir a `Flows` para ver `ingest_ohlcv_flow`.
- Ir a `Deployments` para ver `sultan-ohlcv-daily`.
- Ir a `Work Pools` para ver `sultan-local-pool`.
- Ir a `Flow Runs` para ver historial de ejecuciones.

## Ejecutar manualmente el deployment

Con Prefect Server y worker activos:

```bash
poetry run prefect deployment run "ingest_ohlcv_flow/sultan-ohlcv-daily"
```

Tambien se puede ejecutar desde la UI usando el boton de run del deployment.

Nota operativa: este deployment ejecuta el modo configurado en `.env`. Para operacion diaria debe quedar en `incremental`.

## Confirmar que alimento PostgreSQL

Resumen OHLCV:

```bash
psql "postgresql://sultan_user:sultan_local_password@localhost:5432/sultan_ai" \
  -c "SELECT * FROM public.v_ohlcv_summary ORDER BY symbol, timeframe;"
```

Ultimos runs:

```bash
psql "postgresql://sultan_user:sultan_local_password@localhost:5432/sultan_ai" \
  -c "SELECT run_id, flow_name, source_name, status, rows_fetched, rows_validated, rows_inserted, error_message FROM public.ingestion_runs ORDER BY started_at DESC LIMIT 5;"
```

Data quality:

```bash
psql "postgresql://sultan_user:sultan_local_password@localhost:5432/sultan_ai" \
  -c "SELECT run_id, check_status, rows_checked, rows_failed, gaps_found, freshness_lag_seconds, data_quality_score, error_message FROM public.data_quality_checks ORDER BY checked_at DESC LIMIT 5;"
```

Para confirmar catch-up incremental, revisar tambien `ingestion_runs.metadata`, donde queda el ultimo timestamp existente y el timestamp inicial usado para fetch por cada `symbol/timeframe`.

## Detener Prefect Server

En la terminal donde corre el server:

```text
Ctrl+C
```

Para detener un worker, usar `Ctrl+C` en la terminal del worker.

## Si Prefect no aparece

- Confirmar que el server esta activo: `poetry run prefect server start`.
- Confirmar que la CLI apunta a `http://127.0.0.1:4200/api`.
- Confirmar que el work pool existe: `poetry run prefect work-pool ls`.
- Confirmar que el deployment existe: `poetry run prefect deployment ls`.
- Si el deployment aparece como `NOT_READY`, iniciar el worker: `poetry run prefect worker start --pool sultan-local-pool`.

## Scheduler operativo actual con launchd

Repair Block 3B dejo Prefect Server/deployments fuera del camino operativo diario mientras exista el bloqueo SQLite:

```text
sqlite3.OperationalError: database is locked
```

El scheduler operativo actual es `launchd`, ejecutando directamente el mismo flow reconciliador incremental.

Script:

```text
02 Data Platform/scripts/run_ohlcv_reconciliation.sh
```

LaunchAgents:

```text
~/Library/LaunchAgents/com.sultan.ohlcv.reconciliation.morning.plist
~/Library/LaunchAgents/com.sultan.ohlcv.reconciliation.evening.plist
```

Labels:

```text
com.sultan.ohlcv.reconciliation.morning
com.sultan.ohlcv.reconciliation.evening
```

Horarios:

```text
10:05 America/Costa_Rica
18:05 America/Costa_Rica
```

Nota (2026-12-12, archivo de V1): la carpeta real ahora es `V1/02 Data Platform`. La ruta de abajo, usada por los LaunchAgents, se mantiene válida mediante el symlink `02 Data Platform -> V1/02 Data Platform` en la raíz del repositorio; los plist no se modificaron. El script ejecuta `V1/02 Data Platform/flows/ingest_ohlcv_flow.py` y escribe sus logs en `V1/02 Data Platform/logs/ohlcv_reconciliation/`.

Ambos LaunchAgents ejecutan:

```bash
/bin/bash "/Users/sultan/Trading/Sultan-AI-system/02 Data Platform/scripts/run_ohlcv_reconciliation.sh"
```

El script fuerza:

```text
SULTAN_OHLCV_MODE=incremental
PREFECT_API_URL=
```

`RunAtLoad` queda en `false` para evitar una ingesta inmediata al cargar los agentes. `KeepAlive` no se usa para evitar loops.

Comandos de carga:

```bash
launchctl bootstrap gui/501 ~/Library/LaunchAgents/com.sultan.ohlcv.reconciliation.morning.plist
launchctl bootstrap gui/501 ~/Library/LaunchAgents/com.sultan.ohlcv.reconciliation.evening.plist
```

Comandos de descarga:

```bash
launchctl bootout gui/501 ~/Library/LaunchAgents/com.sultan.ohlcv.reconciliation.morning.plist
launchctl bootout gui/501 ~/Library/LaunchAgents/com.sultan.ohlcv.reconciliation.evening.plist
```

Inspeccion:

```bash
launchctl print gui/501/com.sultan.ohlcv.reconciliation.morning
launchctl print gui/501/com.sultan.ohlcv.reconciliation.evening
```

Logs:

```text
02 Data Platform/logs/ohlcv_reconciliation/
```

Cada ejecucion crea un log `run_<timestamp>.log`. launchd tambien escribe:

```text
launchd_morning.out.log
launchd_morning.err.log
launchd_evening.out.log
launchd_evening.err.log
```

Prueba manual validada:

- `run_id`: `0e0a1b7c-e538-4f96-afa4-99465741b521`.
- `status`: `success`.
- `rows_fetched`: `12`.
- `rows_validated`: `8`.
- `rows_inserted`: `8`.
- `rows_new`: `0`.
- `rows_existing`: `8`.
- `rows_open_excluded`: `4`.
- Duplicados posteriores: `0`.
- Velas abiertas posteriores en PostgreSQL: `0`.
- `health_status`: `caught_up` para las cuatro series.
