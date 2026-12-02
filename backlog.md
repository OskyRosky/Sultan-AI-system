# Backlog

## Ahora

- Mantener alineada la estructura física del repositorio con la secuencia oficial 00-11 del Blueprint Maestro.
- Usar `00 Inicio/06_v1_completion_strategy_and_v2_operational_roadmap.md` como frontera oficial entre cierre estructural V1 y maduración operativa V2.
- Consultar `99 History/MASTER_STATUS.md` como referencia principal de estado verificado.
- Ejecutar el siguiente paso inmediato: construir `10 Dashboard + Monitoreo` como framework no operativo V1, bloque por bloque, siguiendo el patrón de gobernanza de `07`, `08` y `09`.

## Bloques completados

- `Block 1 — 06→07 Contract Alignment` completado como documentación contractual.
- `Block 2 — 07 Minimal Executable Dry-Run` completado como V1 contract validation only. 15 tests.
- `Block 3 — 08 Minimal Executable Dry-Run` completado como V1 contract validation only. 16 tests.
- `Block 4 — 09 Non-Operational Framework Charter` completado y auditado el 2026-06-22. 8 bloques, cierre formal, bloqueos preservados.
- `Project Recovery & Historical Reconciliation` completado el 2026-12-01. 13 documentos en `99 History`, 730 tests verificados.

## Siguiente

- `Block 5 — 10 Dashboard + Monitoreo` como framework no operativo.
- `Block 6 — V1 Closure Package`, condicionado a resolver los pendientes de verificación.

## Decisiones pendientes de orquestador

- Alcance V1 de `11 Live Small + Escalamiento`. El documento de frontera V1/V2 se contradice: la sección 4 lo incluye como framework bloqueado, la sección 10 lo omite de la secuencia oficial de bloques. Detalle completo en `99 History/11 Live Small + Escalamiento.md`.
- Si se resuelve incluirlo, corresponde además enmendar el documento de frontera para eliminar la contradicción interna.

## Verificaciones obligatorias antes de cerrar V1

- Auditoría externa final de `05 Strategy Engine`. Nunca realizada. Exigida por `docs/34_block_11_validation_and_closure.md`, `docs/35_strategy_engine_framework_closure.md` y `docs/33_strategy_dossier_handoff_contract.md`, y forzada en código por `reports/strategy_dossier.py`. No es renunciable.
- Tests de integración versionados entre `06 -> 07 -> 08`. La cadena fue verificada manualmente el 2026-12-01 y funciona, pero ningún test del repositorio la cubre: cada etapa usa fixtures sintéticas locales.
- `02 Data Platform/flows/test_postgres_connection.py` nunca se ha ejecutado en verificación: requiere conexión viva a PostgreSQL.

## Incertidumbres operativas registradas

- Estado del scheduler launchd de `02 Data Platform`. El último log de reconciliación es `run_20260623T160505Z.log`. Eso solo establece ausencia de logs posteriores, no que el scheduler esté detenido. Verificar directamente en el host antes de concluir.
- Frescura de los datos históricos. No verificada directamente; requiere conexión a PostgreSQL.

## Después

- V2 operational maturity: real backtests, OOS, walk-forward, robustness, governed optimization, empirical confidence, real paper runtime, dashboard monitoring, alerts, performance tracking and eventual live-small only after explicit approval.
