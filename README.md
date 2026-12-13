# Sultan-AI-system

Sultan es un sistema algorítmico de trading con AI, diseñado con enfoque data-first, risk-first y audit-first.

El objetivo inicial es construir una plataforma cuantitativa para investigación, validación, backtesting, paper trading y, solo después de superar controles estrictos, live-small. El alcance inicial es crypto, empezando por BTC y ETH.

## Estado actual

Este repositorio ya contiene las capas iniciales de datos, features, research, strategy framework y backtesting framework. La prioridad sigue siendo operar con enfoque data-first, research-first, risk-first y audit-first antes de cualquier paper trading o live-small.

`06 Backtesting Engine` queda cerrado como motor de raw execution scaffold, raw diagnostics y handoff contractual. Su artefacto terminal es `RawDiagnosticsHandoffContract`; no autoriza paper trading, live trading ni despliegue.

`08 Risk Engine` queda cerrado como framework no operativo con un minimal executable dry-run V1 para validar el handoff de Stage 07 y preservar bloqueos. No crea risk approval, no autoriza Paper Trading, no aprueba capital allocation, no aprueba Live Small y no desbloquea Stage 09.

`09 Paper Trading` quedó cerrado el 2026-06-22 como arquitectura no operativa V1, con 8 bloques documentales que definen Motor D y Motor E como contratos. Sigue operativamente bloqueado: `paper_trading_ready = false`, `stage_09_operational_start_allowed = false`, `handoff_to_10 = documentary_only`. El [Pre-Stage 09 Readiness Plan](<V1/00 Inicio/05_pre_stage_09_readiness_plan.md>) se conserva como referencia histórica; su secuencia `General -> 02 -> 06 -> General` fue superada por la frontera V1/V2.

`10 Dashboard + Monitoreo` quedó cerrado el 2026-12-05 como framework de dashboard y monitoreo V1 no operativo, con un prototipo local sobre fixtures documentales. Recibe de `09` únicamente contexto documental (`handoff_to_10 = documentary_only`) y entrega a `11` solo continuidad documental (`handoff_to_11 = documentary_only`).

`11 Live Small + Escalamiento` pertenece a V1 exclusivamente como arquitectura documental bloqueada y no operativa, según decisión de los orquestadores del 2026-12-02, y quedó cerrada por aceptación del propietario el 2026-12-05. Su implementación y activación operativa quedan diferidas a V2+. El documento de frontera V1/V2 fue enmendado ese día para reconciliar alcance, secuencia y criterio de cierre; la enmienda está registrada en su sección 13. La autorización humana explícita es necesaria pero no suficiente para una activación live futura: también deben satisfacerse los requisitos empíricos, operativos, de promoción y de riesgo obligatorios.

Secuencia oficial de bloques tras la enmienda:

```text
Block 1 — 06→07 Contract Alignment                                  [completado]
Block 2 — 07 Minimal Executable Dry-Run                             [completado]
Block 3 — 08 Minimal Executable Dry-Run                             [completado]
Block 4 — 09 Non-Operational Framework Charter                      [completado]
Block 5 — 10 Dashboard + Monitoreo V1 Non-Operational Architecture  [completado 2026-12-05]
Block 6 — 11 Live Small + Escalamiento V1 Blocked Documentary Arch. [completado 2026-12-05]
Block 7 — V1 Closure Package                                        [completado: V1 aceptado formalmente 2026-12-12]
```

Fase actual (2026-12-12): V1 Final Verification & Closure, registrada en [V1/99 History/V1_FINAL_VERIFICATION_AND_CLOSURE.md](<V1/99 History/V1_FINAL_VERIFICATION_AND_CLOSURE.md>). Bloques aceptados por el propietario tras revisión independiente de ChatGPT: A (auditoría externa de `05 Strategy Engine`, hallazgos A-01 a A-04 corregidos), B (tests de integración permanentes `04 -> 05` y `06 -> 07 -> 08` y matriz de handoffs) y C (regresión agregada final). El V1 Closure Package (Bloque D) fue aceptado el 2026-12-12 y está en [V1/99 History/V1_CLOSURE_D_DOCUMENTATION_AND_CLOSURE_PACKAGE.md](<V1/99 History/V1_CLOSURE_D_DOCUMENTATION_AND_CLOSURE_PACKAGE.md>); la auditoría arquitectónica final (Bloque E) fue aceptada y el propietario aceptó formalmente V1 como Proof of Concept el 2026-12-12 (Bloque F). El cierre no implica edge empírico, rentabilidad ni readiness operativa, y no autoriza paper trading, live trading ni asignación de capital. `05 Strategy Engine` se describe como framework completo con auditoría externa aceptada (2026-12-12); no está validado empíricamente.

Texto anterior (2026-12-02), conservado como histórico: el V1 Closure Package global estaba pendiente con la auditoría externa de `05`, el test de integración permanente `06 -> 07 -> 08`, la verificación de los demás handoffs, la regresión agregada final y la auditoría arquitectónica completa de V1.

El estado reconciliado y verificado del proyecto está en [V1/99 History/MASTER_STATUS.md](<V1/99 History/MASTER_STATUS.md>), revisión 3.6 del 2026-12-12. Regresión final del Bloque C (Python 3.11.9 con `poetry.lock`): 747 tests de etapas y 33 de integración pasan, cero fallos; Stage 10 typecheck y build pasan, browser checks 126/127 (favicon 404 con Chrome del sistema); compuertas documentales de `11` re-verificadas. Sin verificar y llevados a V2: conexión a PostgreSQL, lectura real `02 -> 03`, salud del scheduler launchd y frescura de los datos. Limitación de reproducibilidad: 177 de 286 tests de `06` requieren cuatro archivos Parquet locales no versionados (F-17).

Operación real, capital allocation, activación de Paper Trading y Live Small permanecen bloqueados.

La frontera oficial entre cierre estructural V1 y maduración operativa V2 está definida en [V1/00 Inicio/06_v1_completion_strategy_and_v2_operational_roadmap.md](<V1/00 Inicio/06_v1_completion_strategy_and_v2_operational_roadmap.md>). El contrato de alineación 06→07 para Motor B raw diagnostics está definido en `V1/07 Signal Fusion + LLM Motors/docs/14_motor_b_raw_diagnostics_adapter_contract.md`.

`07 Signal Fusion + LLM Motors` tiene un minimal executable dry-run V1 para validar contratos y handoffs con mocks sintéticos. No procesa evidencia real, no llama LLMs, no genera confidence, no produce señales operativas y no desbloquea Paper Trading.

## Reglas iniciales

- No ejecutar trades reales al inicio.
- El LLM puede analizar noticias, eventos, sentimiento y explicar señales, pero no puede ejecutar órdenes.
- El Risk Engine tiene autoridad absoluta de veto.
- Todo resultado debe ser auditable, reproducible y trazable.
- BTC y ETH son los primeros activos soportados.

## Documento principal

El documento rector del proyecto es:

[V1/01 Blueprint + Memo/00_blueprint_unificado.md](<V1/01 Blueprint + Memo/00_blueprint_unificado.md>)

## Estructura numerada por etapas

Desde el cierre de V1 (2026-12-12) las carpetas de etapas `00`–`11` y `99 History` están archivadas dentro de `V1/`. En la raíz quedan los recursos compartidos (`data/`, `tests/`, `scripts/`, `pyproject.toml`, `poetry.lock`) y un symlink `02 Data Platform -> V1/02 Data Platform` que mantiene la ruta que usan los LaunchAgents de ingesta.

- `V1/00 Inicio/`: visión general, propósito, objetivos, decisiones iniciales y backlog fundacional.
- `V1/01 Blueprint + Memo/`: blueprint unificado, investment memo, arquitectura, roadmap y política de riesgo.
- `V1/02 Data Platform/`: ingesta, almacenamiento, calidad, metadata y lineage de datos OHLCV.
- `V1/03 Feature Engineering/`: definición, generación, validación y storage de features técnicas.
- `V1/04 Research Layer/`: research cuantitativo auditado y framework de evidencia.
- `V1/05 Strategy Engine/`: construcción gobernada de candidatos, reglas, quality gates y dossiers.
- `V1/06 Backtesting Engine/`: framework/director de evaluación histórica gobernada.
- `V1/07 Signal Fusion + LLM Motors/`: framework V1 con dry-run ejecutable (Motor A y C como contratos/mocks, Signal Fusion); operación real en V2.
- `V1/08 Risk Engine/`: framework V1 con dry-run ejecutable; veto absoluto y bloqueos preservados; controles operativos en V2.
- `V1/09 Paper Trading/`: arquitectura V1 no operativa (Motor D y E como contratos); runtime de paper en V2.
- `V1/10 Dashboard + Monitoreo/`: framework V1 no operativo con prototipo local; observabilidad real en V2.
- `V1/11 Live Small + Escalamiento/`: arquitectura documental V1 bloqueada; cualquier activación queda fuera de V1.

## Nota sobre 07 Signal Fusion + LLM Motors

`07` no debe rehacer Motor A desde cero. Parte del trabajo de Motor A ya existe parcialmente en `04 Research Layer`, especialmente `Regime Detection v1`. La futura etapa 07 debe tomar ese trabajo como input parcial, completar lo que falte del Motor A macro/fundamental, agregar Motor C como LLM/event classifier y construir la fusión de señales entre Motor A, Motor B y Motor C.

No se debe construir `07`, `08 Risk Engine`, paper trading ni live-small hasta validar los outputs reales de las etapas previas y sus límites. (Nota 2026-12-12: `07` y `08` se construyeron después como frameworks V1 con dry-run no operativo, conforme a la frontera V1/V2; la restricción sigue vigente para su operación real, paper trading y live-small.)

## Estructura técnica conservada

- `src/sultan/`: paquete principal del sistema.
- `data/`: zonas de datos raw, curated y features.
- `configs/`: configuración versionable no secreta.
- `notebooks/`: investigación exploratoria.
- `tests/`: pruebas.
- `scripts/`: utilidades operativas.
- `logs/`: logs locales no versionados.
