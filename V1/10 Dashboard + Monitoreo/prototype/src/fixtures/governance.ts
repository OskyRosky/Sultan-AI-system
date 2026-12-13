/**
 * Governance fixture for Q10 (Resumen).
 * Every value is copied from its owning artifact; Stage 10 owns none of them.
 */
import { assertFields, type Field } from "@/lib/evidence";
import { P, s09, src } from "./sources";

const blockedFlag = (
  id: string,
  label: string,
  rawValue: string,
  authority: string,
  line: number,
  field: string,
  reasonCode: string,
  reasonText: string,
  extraSources: ReturnType<typeof src>[] = [],
): Field<string | boolean> => ({
  id,
  label,
  value: rawValue === "false" ? false : rawValue,
  origin: "declared",
  availability: "available",
  evaluation: "not_applicable",
  blocking: "blocked",
  authority,
  reasons: [{ code: reasonCode, text: reasonText }],
  sources: [s09(line, field, rawValue), ...extraSources],
  asOf: null,
});

export const PAPER_BLOCKERS: Field<string | boolean>[] = [
  blockedFlag(
    "paper_trading_ready",
    "Paper trading listo",
    "false",
    "09 Paper Trading",
    113,
    "paper_trading_ready",
    "paper_trading_ready=false",
    "El cierre de Etapa 09 declara que paper trading no está listo.",
  ),
  blockedFlag(
    "stage_09_operational_start_allowed",
    "Inicio operativo de Etapa 09",
    "false",
    "09 Paper Trading",
    114,
    "stage_09_operational_start_allowed",
    "stage_09_operational_start_allowed=false",
    "No se permite iniciar la operación de paper trading.",
  ),
  blockedFlag(
    "paper_trading_status",
    "Estado de paper trading",
    "not_started",
    "09 Paper Trading",
    102,
    "paper_trading_status",
    "paper_trading_status=not_started",
    "El runtime de paper trading nunca se inició.",
  ),
  blockedFlag(
    "risk_approval",
    "Aprobación de riesgo",
    "false",
    "08 Risk Engine",
    119,
    "risk_approval",
    "risk_approval=false",
    "El Risk Engine no ha aprobado ninguna decisión; su veto prevalece.",
    [src("08 Risk Engine", P.s08Closure, "§Stage 08 dry-run preserves, L136", "risk_approval", "false")],
  ),
];

export const LIVE_BLOCKERS: Field<string | boolean>[] = [
  blockedFlag(
    "live_trading_ready",
    "Live trading listo",
    "false",
    "09 Paper Trading (estado heredado); 11 Live Small sin iniciar",
    121,
    "live_trading_ready",
    "live_trading_ready=false",
    "Live trading no está listo y no hay autorización de live.",
  ),
  blockedFlag(
    "capital_allocation_ready",
    "Asignación de capital",
    "false",
    "08 Risk Engine / Investment Memo",
    120,
    "capital_allocation_ready",
    "capital_allocation_ready=false",
    "No hay capital asignado ni permiso para asignarlo.",
  ),
  blockedFlag(
    "paper_to_live_small_ready",
    "Promoción paper → live-small",
    "false",
    "09 Paper Trading",
    125,
    "paper_to_live_small_ready",
    "paper_to_live_small_ready=false",
    "Los cinco criterios simultáneos de promoción no se han evaluado.",
  ),
  blockedFlag(
    "live_access_allowed",
    "Acceso a live",
    "false",
    "09 Paper Trading",
    122,
    "live_access_allowed",
    "live_access_allowed=false",
    "No se permite acceso ni credenciales de live.",
  ),
];

export const STAGE10_FLAGS: Field<string | boolean>[] = [
  {
    id: "handoff_to_10",
    label: "Handoff 09 → 10",
    value: "documentary_only",
    origin: "declared",
    availability: "available",
    evaluation: "not_applicable",
    blocking: "none",
    reasons: [
      {
        code: "handoff_to_10=documentary_only",
        text: "Etapa 10 solo recibe documentación; no recibe estado operativo, trades, PnL ni MDD.",
      },
    ],
    sources: [s09(116, "handoff_to_10", "documentary_only")],
    asOf: null,
  },
  blockedFlag(
    "stage_10_operational_start_allowed",
    "Inicio operativo de Etapa 10",
    "false",
    "09 Paper Trading (cierre) y frontera V1/V2",
    117,
    "stage_10_operational_start_allowed",
    "stage_10_operational_start_allowed=false",
    "Este tablero es un prototipo documental: sin runtime, sin feeds, sin alertas.",
  ),
];

export const EVIDENCE_MATURITY: Field<string | number>[] = [
  {
    id: "evidence_completeness_level",
    label: "Madurez de evidencia (Motor B)",
    value: "framework_only",
    origin: "declared",
    availability: "available",
    evaluation: "not_applicable",
    blocking: "none",
    reasons: [
      {
        code: "evidence_completeness_level=framework_only",
        text: "Existen frameworks y dry-runs sintéticos; no hay backtest real, OOS, walk-forward ni robustez.",
      },
    ],
    sources: [
      src("06 Backtesting Engine", P.s06MotorBContract, "L56", "evidence_completeness_level", "framework_only"),
      src("07 Signal Fusion + LLM Motors", P.s07Closure, "§7 Motor B Current State Summary, L125", "evidence_completeness_level", "framework_only"),
      src("08 Risk Engine", P.s08Closure, "§Current Framework-Only Closure Baseline, L44", "evidence_completeness_level", "framework_only"),
    ],
    asOf: null,
  },
  {
    id: "confidence_status",
    label: "Estado de confianza",
    value: "confidence_not_available",
    origin: "declared",
    availability: "available",
    evaluation: "not_applicable",
    blocking: "none",
    reasons: [
      { code: "confidence_status=confidence_not_available", text: "No existe confianza empírica." },
    ],
    sources: [s09(136, "confidence_status", "confidence_not_available")],
    asOf: null,
  },
  {
    id: "confidence_score",
    label: "Score de confianza",
    value: null,
    origin: "declared",
    availability: "unavailable",
    evaluation: "not_applicable",
    blocking: "none",
    reasons: [
      { code: "confidence_score=null", text: "El valor fuente es null. No se muestra como 0." },
      { code: "confidence_not_available", text: "Sin evidencia empírica no se calcula score." },
    ],
    sources: [s09(137, "confidence_score", "null")],
    asOf: null,
  },
  {
    id: "strategy_promotion_status",
    label: "Promoción de estrategia",
    value: "not_promoted",
    origin: "declared",
    availability: "available",
    evaluation: "not_applicable",
    blocking: "none",
    reasons: [{ code: "strategy_promotion_status=not_promoted", text: "Ninguna estrategia está promovida." }],
    sources: [
      s09(135, "strategy_promotion_status", "not_promoted"),
      src("08 Risk Engine", "08 Risk Engine/docs/03_motor_b_evidence_and_eligibility_gate.md", "L246", "promotion_status", "not_promoted"),
    ],
    asOf: null,
  },
];

/** Declared zeros. These are declared by the closure, not measured. */
export const DECLARED_ZEROS: Field<number>[] = [
  {
    id: "paper_trade_count",
    label: "Trades de paper",
    value: 0,
    origin: "declared",
    availability: "available",
    evaluation: "not_evaluated",
    blocking: "none",
    reasons: [
      {
        code: "paper_runtime_not_started",
        text: "Cero declarado por el cierre de Etapa 09. No es una medición de inactividad: el runtime de paper no se ha iniciado.",
      },
    ],
    sources: [s09(127, "paper_trade_count", "0")],
    asOf: null,
    context: "runtime de paper no iniciado",
  },
  {
    id: "paper_trading_duration_weeks",
    label: "Semanas de paper",
    value: 0,
    unit: "semanas",
    origin: "declared",
    availability: "available",
    evaluation: "not_evaluated",
    blocking: "none",
    reasons: [
      {
        code: "paper_runtime_not_started",
        text: "Cero declarado por el cierre de Etapa 09. No hubo campaña de paper.",
      },
    ],
    sources: [s09(128, "paper_trading_duration_weeks", "0")],
    asOf: null,
    context: "runtime de paper no iniciado",
  },
];

const memoPromotion = src(
  "01 Blueprint + Memo",
  P.memoDocx,
  "§7.2 Condiciones de promoción entre entornos, Paper → Live-small",
);
const s09Promotion = src("09 Paper Trading", P.s09Promotion, "§Promotion Evaluation Rules");

export interface PromotionCriterion {
  id: string;
  label: string;
  threshold: Field<string>;
  status: Field<number>;
}

const criterion = (
  id: string,
  label: string,
  thresholdText: string,
  rawFlags: ReturnType<typeof s09>[],
): PromotionCriterion => ({
  id,
  label,
  threshold: {
    id: `${id}_threshold`,
    label: "Regla documentada",
    value: thresholdText,
    origin: "declared",
    availability: "available",
    evaluation: "not_applicable",
    blocking: "none",
    rule: true,
    reasons: [{ code: "documented_rule", text: "Regla del Investment Memo. No es una medición." }],
    sources: [memoPromotion, s09Promotion],
    asOf: null,
  },
  status: {
    id: `${id}_status`,
    label: "Evaluación",
    value: null,
    origin: "none",
    availability: "unavailable",
    evaluation: "not_evaluated",
    blocking: "none",
    reasons: [
      {
        code: "not_evaluated_paper_runtime_not_started",
        text: "El flag fuente es false porque nunca se evaluó, no porque haya fallado.",
      },
    ],
    sources: rawFlags,
    asOf: null,
  },
});

export const PAPER_PROMOTION_GATE: PromotionCriterion[] = [
  criterion("positive_pnl_4_weeks", "PnL positivo documentado", "Mínimo 4 semanas de paper con PnL positivo documentado", [
    s09(129, "daily_pnl_available", "false"),
    s09(130, "positive_pnl_4_weeks", "false"),
  ]),
  criterion("min_20_trades", "Trades ejecutados", "Mínimo 20 trades ejecutados", [s09(127, "paper_trade_count", "0")]),
  criterion("paper_mdd_lt_15", "MDD en paper", "MDD en paper < 15% (estricto)", [
    s09(131, "mdd_available", "false"),
    s09(132, "mdd_threshold_passed", "false"),
  ]),
  criterion("backtest_paper_gap_lt_20", "Gap backtest/paper", "Gap backtest/paper < 20%", [
    s09(133, "backtest_paper_gap_available", "false"),
    s09(134, "backtest_paper_gap_threshold_passed", "false"),
  ]),
  criterion("kill_switch_tested", "Kill-switch", "Kill-switch probado y funcionando", [
    s09(108, "kill_switch_ready", "false"),
    s09(109, "kill_switch_tested", "false"),
  ]),
];

assertFields("governance", [
  ...PAPER_BLOCKERS,
  ...LIVE_BLOCKERS,
  ...STAGE10_FLAGS,
  ...EVIDENCE_MATURITY,
  ...DECLARED_ZEROS,
  ...PAPER_PROMOTION_GATE.flatMap((c) => [c.threshold, c.status]),
]);
