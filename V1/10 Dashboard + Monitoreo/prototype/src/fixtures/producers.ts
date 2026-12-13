/**
 * Producer specifications per question (Q1-Q9).
 * Contract: 10 Dashboard + Monitoreo/docs/02_operational_questions_views_navigation.md.
 */
import { assertFields, unavailable, type Field, type SourceRef } from "@/lib/evidence";
import { blueprintQ, P, s09, src } from "./sources";

export interface ProducerSpec {
  question: number;
  producer: string;
  ownerStage: string;
  artifacts: SourceRef[];
  expectedInputs: string[];
  whyUnavailable: string;
  v2Needs: string[];
}

export const PRODUCERS: Record<number, ProducerSpec> = {
  1: {
    question: 1,
    producer: "Regime Detection Engine (Capa 4) e interpretación de Motor A",
    ownerStage: "04 Research Layer / 07 Signal Fusion + LLM Motors",
    artifacts: [
      src("04 Research Layer", P.s04Regime, "módulo regime_analysis"),
      src("07 Signal Fusion + LLM Motors", P.s07MotorA, "Motor A context regime activation"),
      blueprintQ(1),
    ],
    expectedInputs: [
      "Clasificación trend / chop / sideways",
      "Volatilidad alta / baja",
      "Risk-on / risk-off",
      "Event-driven / normal",
      "Timestamp y versión del clasificador",
    ],
    whyUnavailable:
      "Etapa 04 solo produce diagnósticos en memoria; no existe clasificador en runtime ni historial de régimen persistido.",
    v2Needs: ["Clasificaciones persistidas con timestamp y versión", "Datos frescos verificados (Q8)"],
  },
  6: {
    question: 6,
    producer: "Motor C — clasificador LLM de eventos (sin autoridad de ejecución)",
    ownerStage: "07 Signal Fusion + LLM Motors",
    artifacts: [src("07 Signal Fusion + LLM Motors", P.s07MotorC, "§8 Motor C Input Contract"), blueprintQ(6)],
    expectedInputs: [
      "Eventos clasificados (bullish / bearish / neutral)",
      "Impacto estimado y duración",
      "Activos afectados",
      "source_reliability_label",
      "Versión de prompt y modelo",
    ],
    whyUnavailable: "Motor C existe solo como contrato; no hay implementación ni almacén de eventos.",
    v2Needs: ["Motor C real con versionado de prompts", "Almacén de eventos con timestamp"],
  },
  2: {
    question: 2,
    producer: "Signal Fusion determinístico — FusedSignalCandidate",
    ownerStage: "07 Signal Fusion + LLM Motors",
    artifacts: [
      src("07 Signal Fusion + LLM Motors", P.s07Contracts, "class FusedSignalCandidate, L176"),
      src("07 Signal Fusion + LLM Motors", P.s07Confidence, "confidence status aggregation policy"),
      blueprintQ(2),
    ],
    expectedInputs: ["ID de señal", "Motor de origen", "Horizonte", "confidence_status", "confidence_score"],
    whyUnavailable:
      "Solo existen candidatos de dry-run sintéticos (signal_scope = dry_run_contract_validation). No son señales activas.",
    v2Needs: ["Evidencia empírica de Motor B", "Confianza empírica", "Registro persistido de señales"],
  },
  7: {
    question: 7,
    producer: "Motor B y decisiones del Risk Engine (Stage08RiskDecision.reason_codes)",
    ownerStage: "05/06 (Motor B) y 08 Risk Engine",
    artifacts: [
      src("06 Backtesting Engine", P.s06MotorBContract, "Motor B Output Contract"),
      src("08 Risk Engine", P.s08Contracts, "class Stage08RiskDecision, L78"),
      blueprintQ(7),
    ],
    expectedInputs: ["Señales generadas", "Señales ejecutadas", "Señales bloqueadas por el Risk Engine", "reason_codes y blocking_gaps"],
    whyUnavailable:
      "No existe registro persistido de decisiones por señal ni ejecución. La ventana de 24 horas no se puede calcular.",
    v2Needs: ["Log persistido de decisiones por señal", "Motor E (ejecución)"],
  },
  3: {
    question: 3,
    producer: "Risk Engine (Etapa 08) y Motor D — construcción de portafolio",
    ownerStage: "08 Risk Engine / 09 Paper Trading",
    artifacts: [src("09 Paper Trading", P.s09MotorD, "Motor D contract"), s09(105, "paper_account_initialized", "false"), blueprintQ(3)],
    expectedInputs: ["Posiciones abiertas", "Exposición por activo", "Matriz de correlación", "VaR estimado", "Leverage actual"],
    whyUnavailable: "No hay cuenta de paper inicializada ni posiciones; Motor D es solo contrato.",
    v2Needs: ["Estado de cuenta paper", "Motor D operativo", "Metodología de VaR"],
  },
  4: {
    question: 4,
    producer: "Ledger de Motor E y pipeline de PnL diario (V2)",
    ownerStage: "09 Paper Trading",
    artifacts: [src("09 Paper Trading", P.s09Closure, "§V2 Carry-Forward Items, L204-205"), s09(129, "daily_pnl_available", "false"), blueprintQ(4)],
    expectedInputs: ["Ledger de órdenes y fills", "PnL diario por estrategia, motor, activo y tipo de señal"],
    whyUnavailable: "No existe runtime de paper, ledger ni pipeline de PnL.",
    v2Needs: ["Ledger de órdenes/fills/reconciliación", "Pipeline de PnL diario", "Política de límites de período"],
  },
  5: {
    question: 5,
    producer: "Serie de equity del sistema y pipeline de drawdown (V2); límite del Investment Memo",
    ownerStage: "09 Paper Trading (datos) / Investment Memo (límite)",
    artifacts: [src("09 Paper Trading", P.s09Closure, "§V2 Carry-Forward Items, L206"), s09(131, "mdd_available", "false"), blueprintQ(5)],
    expectedInputs: ["Serie de equity", "Máximo histórico (peak)", "Límite del mandato"],
    whyUnavailable: "No existe serie de equity: el runtime de paper no se ha iniciado.",
    v2Needs: ["Serie de equity", "Pipeline de drawdown", "Entrega de alertas"],
  },
  8: {
    question: 8,
    producer: "Data Platform (Etapa 02) — tablas y vistas de salud en PostgreSQL",
    ownerStage: "02 Data Platform",
    artifacts: [src("02 Data Platform", P.s02Monitoring, "§Estado confirmado; §Reconciliation health"), src("02 Data Platform", P.s02Flow, "write_quality_report, L1321"), blueprintQ(8)],
    expectedInputs: ["ingestion_runs", "data_quality_checks", "v_ohlcv_operational_health", "v_ohlcv_reconciliation_health"],
    whyUnavailable: "Etapa 10 V1 no se conecta a PostgreSQL. El estado actual no está verificado.",
    v2Needs: ["Colector de salud de solo lectura", "Umbrales formales de frescura", "Alertas"],
  },
  9: {
    question: 9,
    producer: "Derivación de la API de lectura a partir de dos snapshots diarios persistidos (V2)",
    ownerStage: "10 Dashboard + Monitoreo (derivación) sobre datos de 07 y 08",
    artifacts: [blueprintQ(9)],
    expectedInputs: ["Snapshot de señales (hoy y ayer)", "Snapshot de exposición (hoy y ayer)", "Vetos del Risk Engine (hoy y ayer)"],
    whyUnavailable: "No existen snapshots diarios persistidos; ningún delta se calcula sobre datos no disponibles.",
    v2Needs: ["Persistencia diaria de snapshots", "Definición del límite de día"],
  },
};

/* ---------- Q1 / Q6 ---------- */
const notImpl = (code: string, text: string) => [{ code, text }];

export const Q1_REGIME = unavailable(
  "regime_classification",
  "Régimen detectado",
  notImpl("regime_runtime_not_implemented", "No hay clasificación de régimen en runtime."),
  [src("04 Research Layer", P.s04Regime, "diagnósticos en memoria"), blueprintQ(1)],
);

export const Q6_EVENTS = unavailable(
  "events_last_6h",
  "Eventos clasificados (6 h)",
  notImpl("motor_c_contract_only", "Motor C solo existe como contrato."),
  [src("07 Signal Fusion + LLM Motors", P.s07MotorC, "Motor C contract"), blueprintQ(6)],
);

/* ---------- Q2 / Q7 ---------- */
export const Q2_ACTIVE_SIGNALS: Field<number> = {
  id: "active_signals",
  label: "Señales activas",
  value: null,
  origin: "none",
  availability: "unavailable",
  evaluation: "not_evaluated",
  blocking: "none",
  reasons: [
    {
      code: "no_operational_signal_producer",
      text: "No se evaluaron señales activas. Esto no equivale a una lista vacía medida.",
    },
  ],
  sources: [src("07 Signal Fusion + LLM Motors", P.s07Normalizer, "_candidate(): signal_direction = no_operational_signal"), blueprintQ(2)],
  asOf: null,
};

export const Q7_COUNTS: Field<number>[] = [
  ["generated", "Señales generadas (24 h)"],
  ["executed", "Señales ejecutadas (24 h)"],
  ["blocked_by_risk", "Bloqueadas por el Risk Engine (24 h)"],
].map(([id, label]) =>
  unavailable(
    `q7_${id}`,
    label,
    notImpl("no_persisted_decision_log", "No existe registro persistido de decisiones por señal."),
    [src("08 Risk Engine", P.s08Contracts, "class Stage08RiskDecision, L78"), blueprintQ(7)],
  ),
);

/** Framework-level statement: why everything is blocked, independent of any window. */
export const Q7_FRAMEWORK_BLOCK: Field<string> = {
  id: "q7_framework_block",
  label: "Bloqueo a nivel de framework",
  value: "blocked",
  origin: "declared",
  availability: "available",
  evaluation: "not_applicable",
  blocking: "blocked",
  authority: "08 Risk Engine (veto)",
  reasons: [
    {
      code: "evidence_completeness_level=framework_only",
      text: "Con evidencia framework_only, toda decisión del Risk Engine resulta bloqueada. No es una medición de las últimas 24 horas.",
    },
  ],
  sources: [
    src("08 Risk Engine", P.s08Closure, "§Current Framework-Only Closure Baseline", "downstream_operational_eligibility", "blocked"),
    src("99 History", P.masterStatus, "§8, L236-239"),
  ],
  asOf: null,
};

assertFields("producers", [Q1_REGIME, Q6_EVENTS, Q2_ACTIVE_SIGNALS, ...Q7_COUNTS, Q7_FRAMEWORK_BLOCK]);
