# Backlog

## Ahora

- Desde el cierre de V1 las carpetas de etapas y `99 History` están en `V1/`; las rutas de las secciones históricas de abajo se conservan como fueron escritas.

- Mantener alineada la estructura física del repositorio con la secuencia oficial 00-11 del Blueprint Maestro.
- Usar `V1/00 Inicio/06_v1_completion_strategy_and_v2_operational_roadmap.md` como frontera oficial entre cierre estructural V1 y maduración operativa V2.
- Consultar `V1/99 History/MASTER_STATUS.md` como referencia principal de estado verificado.
- V1 cerrado: aceptado formalmente por el propietario el 2026-12-12 como Proof of Concept (`V1/99 History/V1_FINAL_VERIFICATION_AND_CLOSURE.md`). Pendiente solo el commit manual de cierre del propietario. Siguiente: planificación de V2, que requiere su propia autorización; no se inicia desarrollo V2 sin ella.

## Bloques completados

- `Block 1 — 06→07 Contract Alignment` completado como documentación contractual.
- `Block 2 — 07 Minimal Executable Dry-Run` completado como V1 contract validation only. 15 tests.
- `Block 3 — 08 Minimal Executable Dry-Run` completado como V1 contract validation only. 16 tests.
- `Block 4 — 09 Non-Operational Framework Charter` completado y auditado el 2026-06-22. 8 bloques, cierre formal, bloqueos preservados.
- `Project Recovery & Historical Reconciliation` completado el 2026-12-01 y corregido el 2026-12-02. 13 documentos en `99 History`, 730 tests verificados con cero fallos, hallazgos H01-H10 resueltos o documentados.
- `Block 5 — 10 Dashboard + Monitoreo` cerrado el 2026-12-05 como framework no operativo con prototipo local aceptado.
- `Block 6 — 11 Live Small + Escalamiento` cerrado el 2026-12-05 por aceptación del propietario como arquitectura documental bloqueada.
- V1 Final Verification & Closure, 2026-12-12: Bloque A (auditoría externa de `05`, A-01 a A-04 corregidos), Bloque B (integración `04 -> 05` y `06 -> 07 -> 08`, D-04) y Bloque C (regresión final: 747 tests de etapas y 33 de integración, cero fallos) aceptados tras revisión de ChatGPT.

## Siguiente

- `Block 7 — V1 Closure Package`: completado. Bloques D, E y F aceptados el 2026-12-12 (`V1/99 History/V1_CLOSURE_D_DOCUMENTATION_AND_CLOSURE_PACKAGE.md`, `V1/99 History/V1_CLOSURE_E_FINAL_ARCHITECTURAL_AUDIT.md`).

## Decisiones resueltas

- 2026-12-02. Alcance V1 de `11 Live Small + Escalamiento`: Opción A. Pertenece a V1 exclusivamente como arquitectura documental bloqueada y no operativa; implementación y activación diferidas a V2+. El documento de frontera V1/V2 fue enmendado bajo autorización explícita: la sección 10 pasa a siete bloques incorporando `10` y `11`, la sección 12 aclara que el rango `00-11` es literal, y la sección 13 registra la enmienda. Detalle en `V1/99 History/11 Live Small + Escalamiento.md`.
- 2026-12-12. D-01 (auditor independiente: ChatGPT), D-03 (PostgreSQL no ejecutado; llevado a V2) y D-04 (cobertura de handoffs) resueltos.
- Pendientes para revisión del Bloque D: D-02 / OI-13 (cubrir el seguimiento con MASTER_STATUS y el tracker de cierre en lugar de crear un documento duplicado) y D-05 (carpetas vacías `V1/`, `V2/`, `V3/` y ZIP de entrega de `10`).

## Verificaciones obligatorias antes de cerrar V1

Estado 2026-12-12: las cinco primeras verificaciones están hechas y aceptadas (Bloques A, B y C). Falta la auditoría arquitectónica completa (Bloque E). La prueba de PostgreSQL no se ejecutó y se lleva a V2 (D-03). Texto original conservado:


- Auditoría externa final de `05 Strategy Engine`. Sin evidencia en el repositorio. Exigida por `docs/34_block_11_validation_and_closure.md`, `docs/35_strategy_engine_framework_closure.md` y `docs/33_strategy_dossier_handoff_contract.md`, y forzada en código por `reports/strategy_dossier.py`. No es renunciable. La ausencia de registro no prueba que no se haya realizado fuera del repositorio; si ocurrió, corresponde aportar el registro.
- Test de integración permanente y versionado para `06 -> 07 -> 08`. El 2026-12-01 se ejecutó una verificación efímera de integración contractual que confirmó que los contratos calzan y que los bloqueos se propagan, usando artefactos construidos desde fixtures sintéticas. No es evidencia empírica de trading y no dejó artefacto en el repositorio.
- Verificación de los demás handoffs ejecutables donde corresponda.
- Regresión agregada final.
- Auditoría arquitectónica completa de V1.
- `02 Data Platform/flows/test_postgres_connection.py` nunca se ha ejecutado en verificación: requiere conexión viva a PostgreSQL.

## Incertidumbres operativas registradas

Actualización 2026-12-12 (D-B6): los logs de reconciliación continúan hasta 2026-12-13 (solo faltan 2026-10-10 y 2026-11-22 desde el 2026-06-24). Eso es observación de logs, no verificación de la salud del scheduler. Conexión a PostgreSQL, lectura real `02 -> 03`, salud del scheduler y frescura de los datos siguen SIN VERIFICAR y pasan a V2. Texto original conservado:


- Estado del scheduler launchd de `02 Data Platform`. NO VERIFICADO. El último log en disco es `run_20260623T160505Z.log`. Eso solo establece ausencia de logs posteriores en el repositorio; no establece que el scheduler esté detenido, deshabilitado, fallando o escribiendo en otro sitio. Corre en el host macOS del propietario, no inspeccionado. Verificar directamente antes de concluir.
- Frescura actual de los datos. NO MEDIDA. Requiere conexión viva a PostgreSQL. Cualquier obsolescencia inferida de la ausencia de logs es inferencia, no medición.

## Después

- V2 operational maturity: real backtests, OOS, walk-forward, robustness, governed optimization, empirical confidence, real paper runtime, dashboard monitoring, alerts, performance tracking and eventual live-small only after explicit approval.
