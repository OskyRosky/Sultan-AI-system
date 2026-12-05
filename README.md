# Sultan-AI-system

Sultan es un sistema algorítmico de trading con AI, diseñado con enfoque data-first, risk-first y audit-first.

El objetivo inicial es construir una plataforma cuantitativa para investigación, validación, backtesting, paper trading y, solo después de superar controles estrictos, live-small. El alcance inicial es crypto, empezando por BTC y ETH.

## Estado actual

Este repositorio ya contiene las capas iniciales de datos, features, research, strategy framework y backtesting framework. La prioridad sigue siendo operar con enfoque data-first, research-first, risk-first y audit-first antes de cualquier paper trading o live-small.

`06 Backtesting Engine` queda cerrado como motor de raw execution scaffold, raw diagnostics y handoff contractual. Su artefacto terminal es `RawDiagnosticsHandoffContract`; no autoriza paper trading, live trading ni despliegue.

`08 Risk Engine` queda cerrado como framework no operativo con un minimal executable dry-run V1 para validar el handoff de Stage 07 y preservar bloqueos. No crea risk approval, no autoriza Paper Trading, no aprueba capital allocation, no aprueba Live Small y no desbloquea Stage 09.

`09 Paper Trading` quedó cerrado el 2026-06-22 como arquitectura no operativa V1, con 8 bloques documentales que definen Motor D y Motor E como contratos. Sigue operativamente bloqueado: `paper_trading_ready = false`, `stage_09_operational_start_allowed = false`, `handoff_to_10 = documentary_only`. El [Pre-Stage 09 Readiness Plan](<00 Inicio/05_pre_stage_09_readiness_plan.md>) se conserva como referencia histórica; su secuencia `General -> 02 -> 06 -> General` fue superada por la frontera V1/V2.

`10 Dashboard + Monitoreo` es el siguiente componente a desarrollar. Recibe de `09` únicamente contexto documental, por lo que en V1 solo puede diseñar contratos de dashboard y monitoreo contra requisitos V2 documentados.

`11 Live Small + Escalamiento` pertenece a V1 exclusivamente como arquitectura documental bloqueada y no operativa, según decisión de los orquestadores del 2026-12-02. Su implementación y activación operativa quedan diferidas a V2+. El documento de frontera V1/V2 fue enmendado ese día para reconciliar alcance, secuencia y criterio de cierre; la enmienda está registrada en su sección 13. La autorización humana explícita es necesaria pero no suficiente para una activación live futura: también deben satisfacerse los requisitos empíricos, operativos, de promoción y de riesgo obligatorios.

Secuencia oficial de bloques tras la enmienda:

```text
Block 1 — 06→07 Contract Alignment                                  [completado]
Block 2 — 07 Minimal Executable Dry-Run                             [completado]
Block 3 — 08 Minimal Executable Dry-Run                             [completado]
Block 4 — 09 Non-Operational Framework Charter                      [completado]
Block 5 — 10 Dashboard + Monitoreo V1 Non-Operational Architecture  [siguiente]
Block 6 — 11 Live Small + Escalamiento V1 Blocked Documentary Arch. [pendiente]
Block 7 — V1 Closure Package                                        [pendiente]
```

El V1 Closure Package global sigue pendiente, y con él varias verificaciones obligatorias: la auditoría externa final de `05 Strategy Engine`, sin evidencia en el repositorio y no renunciable; un test de integración permanente y versionado para `06 -> 07 -> 08`; la verificación de los demás handoffs ejecutables donde corresponda; una regresión agregada final; y la auditoría arquitectónica completa de V1. `05 Strategy Engine` debe describirse como framework completo con auditoría externa final pendiente, nunca simplemente como cerrado.

El estado reconciliado y verificado del proyecto está en [99 History/MASTER_STATUS.md](<99 History/MASTER_STATUS.md>), revisión 3.0 del 2026-12-02: 730 tests verificados con cero fallos y un test de conexión a PostgreSQL no ejecutado, verificación ejecutable de integración contractual `06 -> 07 -> 08` sobre artefactos construidos desde fixtures sintéticas, y la lista completa de pendientes e incertidumbres. Dos condiciones quedan explícitamente sin verificar: el estado del scheduler launchd de `02 Data Platform` y la frescura actual de los datos.

Operación real, capital allocation, activación de Paper Trading y Live Small permanecen bloqueados.

La frontera oficial entre cierre estructural V1 y maduración operativa V2 está definida en [00 Inicio/06_v1_completion_strategy_and_v2_operational_roadmap.md](<00 Inicio/06_v1_completion_strategy_and_v2_operational_roadmap.md>). El contrato de alineación 06→07 para Motor B raw diagnostics está definido en `07 Signal Fusion + LLM Motors/docs/14_motor_b_raw_diagnostics_adapter_contract.md`.

`07 Signal Fusion + LLM Motors` tiene un minimal executable dry-run V1 para validar contratos y handoffs con mocks sintéticos. No procesa evidencia real, no llama LLMs, no genera confidence, no produce señales operativas y no desbloquea Paper Trading.

## Reglas iniciales

- No ejecutar trades reales al inicio.
- El LLM puede analizar noticias, eventos, sentimiento y explicar señales, pero no puede ejecutar órdenes.
- El Risk Engine tiene autoridad absoluta de veto.
- Todo resultado debe ser auditable, reproducible y trazable.
- BTC y ETH son los primeros activos soportados.

## Documento principal

El documento rector del proyecto es:

[01 Blueprint + Memo/00_blueprint_unificado.md](<01 Blueprint + Memo/00_blueprint_unificado.md>)

## Estructura numerada por etapas

- `00 Inicio/`: visión general, propósito, objetivos, decisiones iniciales y backlog fundacional.
- `01 Blueprint + Memo/`: blueprint unificado, investment memo, arquitectura, roadmap y política de riesgo.
- `02 Data Platform/`: ingesta, almacenamiento, calidad, metadata y lineage de datos OHLCV.
- `03 Feature Engineering/`: definición, generación, validación y storage de features técnicas.
- `04 Research Layer/`: research cuantitativo auditado y framework de evidencia.
- `05 Strategy Engine/`: construcción gobernada de candidatos, reglas, quality gates y dossiers.
- `06 Backtesting Engine/`: framework/director de evaluación histórica gobernada.
- `07 Signal Fusion + LLM Motors/`: etapa futura para completar Motor A, agregar Motor C y construir Signal Fusion.
- `08 Risk Engine/`: etapa futura para controles de riesgo, veto y kill-switch.
- `09 Paper Trading/`: etapa futura para operación simulada en tiempo real.
- `10 Dashboard + Monitoreo/`: etapa futura para métricas, alertas y observabilidad.
- `11 Live Small + Escalamiento/`: etapa futura para exposición mínima bajo controles estrictos.

## Nota sobre 07 Signal Fusion + LLM Motors

`07` no debe rehacer Motor A desde cero. Parte del trabajo de Motor A ya existe parcialmente en `04 Research Layer`, especialmente `Regime Detection v1`. La futura etapa 07 debe tomar ese trabajo como input parcial, completar lo que falte del Motor A macro/fundamental, agregar Motor C como LLM/event classifier y construir la fusión de señales entre Motor A, Motor B y Motor C.

No se debe construir `07`, `08 Risk Engine`, paper trading ni live-small hasta validar los outputs reales de las etapas previas y sus límites.

## Estructura técnica conservada

- `src/sultan/`: paquete principal del sistema.
- `data/`: zonas de datos raw, curated y features.
- `configs/`: configuración versionable no secreta.
- `notebooks/`: investigación exploratoria.
- `tests/`: pruebas.
- `scripts/`: utilidades operativas.
- `logs/`: logs locales no versionados.
