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
- `Project Recovery & Historical Reconciliation` completado el 2026-12-01 y corregido el 2026-12-02. 13 documentos en `99 History`, 730 tests verificados con cero fallos, hallazgos H01-H10 resueltos o documentados.

## Siguiente

- `Block 5 — 10 Dashboard + Monitoreo V1 Non-Operational Architecture`. Siguiente actividad de desarrollo.
- `Block 6 — 11 Live Small + Escalamiento V1 Blocked Documentary Architecture`.
- `Block 7 — V1 Closure Package`, condicionado a resolver los pendientes de verificación.

## Decisiones resueltas

- 2026-12-02. Alcance V1 de `11 Live Small + Escalamiento`: Opción A. Pertenece a V1 exclusivamente como arquitectura documental bloqueada y no operativa; implementación y activación diferidas a V2+. El documento de frontera V1/V2 fue enmendado bajo autorización explícita: la sección 10 pasa a siete bloques incorporando `10` y `11`, la sección 12 aclara que el rango `00-11` es literal, y la sección 13 registra la enmienda. Detalle en `99 History/11 Live Small + Escalamiento.md`.
- No quedan decisiones de orquestador pendientes.

## Verificaciones obligatorias antes de cerrar V1

- Auditoría externa final de `05 Strategy Engine`. Sin evidencia en el repositorio. Exigida por `docs/34_block_11_validation_and_closure.md`, `docs/35_strategy_engine_framework_closure.md` y `docs/33_strategy_dossier_handoff_contract.md`, y forzada en código por `reports/strategy_dossier.py`. No es renunciable. La ausencia de registro no prueba que no se haya realizado fuera del repositorio; si ocurrió, corresponde aportar el registro.
- Test de integración permanente y versionado para `06 -> 07 -> 08`. El 2026-12-01 se ejecutó una verificación efímera de integración contractual que confirmó que los contratos calzan y que los bloqueos se propagan, usando artefactos construidos desde fixtures sintéticas. No es evidencia empírica de trading y no dejó artefacto en el repositorio.
- Verificación de los demás handoffs ejecutables donde corresponda.
- Regresión agregada final.
- Auditoría arquitectónica completa de V1.
- `02 Data Platform/flows/test_postgres_connection.py` nunca se ha ejecutado en verificación: requiere conexión viva a PostgreSQL.

## Incertidumbres operativas registradas

- Estado del scheduler launchd de `02 Data Platform`. NO VERIFICADO. El último log en disco es `run_20260623T160505Z.log`. Eso solo establece ausencia de logs posteriores en el repositorio; no establece que el scheduler esté detenido, deshabilitado, fallando o escribiendo en otro sitio. Corre en el host macOS del propietario, no inspeccionado. Verificar directamente antes de concluir.
- Frescura actual de los datos. NO MEDIDA. Requiere conexión viva a PostgreSQL. Cualquier obsolescencia inferida de la ausencia de logs es inferencia, no medición.

## Después

- V2 operational maturity: real backtests, OOS, walk-forward, robustness, governed optimization, empirical confidence, real paper runtime, dashboard monitoring, alerts, performance tracking and eventual live-small only after explicit approval.
