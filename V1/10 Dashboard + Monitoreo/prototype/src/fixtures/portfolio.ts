/**
 * Q3-Q5 fixtures. Measurements are unavailable; documented limits are rules.
 * System drawdown (Q5) is kept separate from the paper MDD promotion
 * criterion (Q10, see governance.ts).
 */
import { assertFields, unavailable, type Field } from "@/lib/evidence";
import { blueprintQ, P, s09, src } from "./sources";

const noAccount = [
  { code: "paper_account_initialized=false", text: "No hay cuenta de paper inicializada ni posiciones." },
];
const accountSrc = [s09(105, "paper_account_initialized", "false"), blueprintQ(3)];

export const Q3_MEASUREMENTS: Field<number>[] = [
  unavailable("exposure_by_asset", "Exposición por activo", noAccount, accountSrc, "%"),
  unavailable("correlation", "Correlación entre posiciones", noAccount, accountSrc),
  unavailable("var_estimate", "VaR estimado", noAccount, accountSrc, "%"),
  unavailable("leverage_current", "Leverage actual", noAccount, accountSrc, "x"),
];

const memo52 = (item: string) =>
  src("01 Blueprint + Memo", P.memoDocx, `§5.2 Límites de exposición y posicionamiento — ${item}`);
const memo51 = (item: string) => src("01 Blueprint + Memo", P.memoDocx, `§5.1 Límites de pérdida — ${item}`);

const rule = (id: string, label: string, value: string, sources: ReturnType<typeof src>[], origin: "declared" | "derived" = "declared", note?: string): Field<string> => ({
  id,
  label,
  value,
  origin,
  availability: "available",
  evaluation: "not_applicable",
  blocking: "none",
  rule: true,
  reasons: [{ code: "documented_rule", text: note ?? "Regla documentada del mandato. No es una medición." }],
  sources,
  asOf: null,
});

export const Q3_LIMITS: Field<string>[] = [
  rule("limit_exposure_asset", "Exposición máxima por activo", "20% del capital asignado", [memo52("Exposición máxima por activo individual")]),
  rule("limit_exposure_total", "Exposición máxima total simultánea", "60% del capital asignado", [memo52("Exposición máxima total simultánea")]),
  rule("limit_positions", "Posiciones abiertas simultáneas", "Máximo 5", [memo52("Posiciones abiertas simultáneas máx.")]),
  rule("limit_leverage", "Leverage máximo", "1x (sin leverage hasta Fase 5)", [memo52("Leverage máximo")]),
];

export type PnlPeriod = "dia" | "semana" | "mes";
export const PNL_PERIODS: { key: PnlPeriod; label: string; window: string }[] = [
  { key: "dia", label: "Hoy", window: "Día en curso — límite de día pendiente de decisión (D-B4)" },
  { key: "semana", label: "Esta semana", window: "Semana en curso — convención de semana pendiente de decisión (D-B4)" },
  { key: "mes", label: "Este mes", window: "Mes en curso — zona horaria de corte pendiente de decisión (D-B4)" },
];

const pnlReasons = [
  { code: "daily_pnl_available=false", text: "No existe pipeline de PnL: el runtime de paper no se ha iniciado." },
];
const pnlSrc = [s09(129, "daily_pnl_available", "false"), blueprintQ(4)];

export const PNL_BREAKDOWNS = ["estrategia", "motor", "activo", "tipo de señal"] as const;

export const Q4_PNL: Record<PnlPeriod, Field<number>[]> = Object.fromEntries(
  PNL_PERIODS.map((p) => [
    p.key,
    [
      unavailable(`pnl_${p.key}_total`, `PnL total — ${p.label.toLowerCase()}`, pnlReasons, pnlSrc, "USD"),
      ...PNL_BREAKDOWNS.map((b) =>
        unavailable(`pnl_${p.key}_by_${b.replace(/ /g, "_")}`, `PnL por ${b}`, pnlReasons, pnlSrc, "USD"),
      ),
    ],
  ]),
) as Record<PnlPeriod, Field<number>[]>;

const ddReasons = [{ code: "no_equity_series", text: "No existe serie de equity: el runtime de paper no se ha iniciado." }];
const ddSrc = [s09(131, "mdd_available", "false"), blueprintQ(5)];

export const Q5_MEASUREMENTS: Field<number>[] = [
  unavailable("current_drawdown_pct", "Drawdown actual desde el máximo", ddReasons, ddSrc, "%"),
  unavailable("equity_peak", "Máximo de equity (peak)", ddReasons, ddSrc, "USD"),
  unavailable("limit_consumed_pct", "Porción del límite consumida", [
    ...ddReasons,
    { code: "R4_no_derivation_from_unavailable", text: "No se deriva un porcentaje a partir de un valor no disponible." },
  ], ddSrc, "%"),
];

export const Q5_RULES: Field<string>[] = [
  rule("system_dd_limit", "Límite de drawdown del sistema", "20% del capital asignado", [memo51("Drawdown máximo del sistema")]),
  rule(
    "system_dd_warning",
    "Umbral de alerta (50% del límite)",
    "10% del capital asignado",
    [blueprintQ(5), memo51("Drawdown máximo del sistema")],
    "derived",
    "Derivado de dos reglas documentadas: 50% (Blueprint §8, pregunta 5) × 20% (Memo §5.1). No es una medición.",
  ),
  rule("system_dd_kill_switch", "Acción al alcanzar el límite", "Kill-switch completo y revisión formal del blueprint", [memo51("Drawdown máximo del sistema, acción automática")]),
];

export const Q5_DAILY_LIMITS: Field<string>[] = [
  rule("loss_daily", "Pérdida máxima diaria", "4% del capital asignado", [memo51("Pérdida máxima diaria")]),
  rule("loss_weekly", "Pérdida máxima semanal", "8% del capital asignado", [memo51("Pérdida máxima semanal")]),
  rule("loss_monthly", "Pérdida máxima mensual", "12% del capital asignado", [memo51("Pérdida máxima mensual")]),
];

assertFields("portfolio", [
  ...Q3_MEASUREMENTS,
  ...Q3_LIMITS,
  ...Object.values(Q4_PNL).flat(),
  ...Q5_MEASUREMENTS,
  ...Q5_RULES,
  ...Q5_DAILY_LIMITS,
]);
