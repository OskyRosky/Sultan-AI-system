/**
 * Q8 fixture. Producers and intended fields come from Stage 02 SQL views.
 * Current health and freshness are UNVERIFIED: Stage 10 V1 does not connect
 * to PostgreSQL. Log-file observations are historical evidence, kept apart.
 */
import { assertFields, type Field } from "@/lib/evidence";
import { blueprintQ, P, src } from "./sources";

const SQL = "02 Data Platform/sql/002_operational_views.sql";

export interface ProducerTable {
  name: string;
  kind: "tabla" | "vista";
  locator: string;
  path: string;
}

export const Q8_PRODUCERS: ProducerTable[] = [
  { name: "ingestion_runs", kind: "tabla", path: "02 Data Platform/sql/001_create_data_platform_tables.sql", locator: "CREATE TABLE ingestion_runs" },
  { name: "data_quality_checks", kind: "tabla", path: "02 Data Platform/sql/001_create_data_platform_tables.sql", locator: "CREATE TABLE data_quality_checks (freshness_lag_seconds, L60)" },
  { name: "v_pipeline_runs_latest", kind: "vista", path: SQL, locator: "L62" },
  { name: "v_ohlcv_operational_health", kind: "vista", path: SQL, locator: "L95" },
  { name: "v_ohlcv_reconciliation_health", kind: "vista", path: SQL, locator: "L206" },
];

export interface IntendedField {
  label: string;
  source: string;
  note: string;
}

export const Q8_INTENDED_FIELDS: IntendedField[] = [
  {
    label: "Última actualización exitosa",
    source: "v_ohlcv_reconciliation_health.latest_stored_after_run · v_pipeline_runs_latest.finished_at (status = success)",
    note: "Por símbolo y timeframe.",
  },
  {
    label: "Retraso",
    source: "v_ohlcv_operational_health.latest_freshness_lag_seconds · v_ohlcv_reconciliation_health.missing_closed_candles_after_run",
    note: "El umbral de retraso aceptable no está definido (02 closure §12).",
  },
  {
    label: "Salud",
    source: "v_ohlcv_reconciliation_health.health_status · is_caught_up_after_run · latest_quality_check_status",
    note: "Valor fuente preservado tal como lo emite Etapa 02.",
  },
];

export const FEEDS = [
  { id: "binance_btcusdt_1d", symbol: "BTCUSDT", timeframe: "1d" },
  { id: "binance_btcusdt_4h", symbol: "BTCUSDT", timeframe: "4h" },
  { id: "binance_ethusdt_1d", symbol: "ETHUSDT", timeframe: "1d" },
  { id: "binance_ethusdt_4h", symbol: "ETHUSDT", timeframe: "4h" },
] as const;

const unverifiedReasons = [
  { code: "no_db_access_in_v1", text: "Etapa 10 V1 no se conecta a PostgreSQL; el estado actual no está medido." },
  { code: "freshness_not_measured", text: "La existencia de logs recientes no prueba la frescura de los datos." },
];

const unverified = (id: string, label: string, viewLocator: string): Field<string> => ({
  id,
  label,
  value: null,
  origin: "none",
  availability: "unverified",
  evaluation: "not_applicable",
  blocking: "none",
  reasons: unverifiedReasons,
  sources: [src("02 Data Platform", SQL, viewLocator), blueprintQ(8)],
  asOf: null,
});

export const FEED_STATUS: Record<string, Field<string>[]> = Object.fromEntries(
  FEEDS.map((f) => [
    f.id,
    [
      unverified(`${f.id}_last_success`, "Última actualización exitosa", "v_ohlcv_reconciliation_health (L206)"),
      unverified(`${f.id}_delay`, "Retraso", "v_ohlcv_operational_health (L95)"),
      unverified(`${f.id}_health`, "Salud", "v_ohlcv_reconciliation_health.health_status"),
    ],
  ]),
);

export const FRESHNESS_THRESHOLD: Field<string> = {
  id: "freshness_threshold",
  label: "Umbral formal de frescura",
  value: null,
  origin: "none",
  availability: "unavailable",
  evaluation: "not_applicable",
  blocking: "none",
  reasons: [{ code: "threshold_not_defined", text: "Pendiente de definición; listado como trabajo futuro por Etapa 02." }],
  sources: [src("02 Data Platform", P.s02Closure, "§12 Pendientes para futuras etapas — Umbrales formales de freshness")],
  asOf: null,
};

/**
 * Historical log evidence. Observed by read-only directory listing on the
 * owner's machine during Stage 10.C. These are file observations, not
 * measurements of feed health; the folder is git-ignored (.gitignore L32).
 */
export const LOG_OBSERVATION = {
  path: P.s02Logs,
  observedAtUtc: "2026-12-05T00:50Z",
  observedBy: "Inspección de solo lectura de Etapa 10.C",
  fileCount: 337,
  earliestRunLog: "run_20260606T225045Z.log",
  latestRunLog: "run_20261205T000505Z.log",
  latestRunEnding: "Flow run finalizado en estado Completed(), con errores de emisión de eventos de Prefect",
  gitTracked: false,
  conflictsWith: "99 History/MASTER_STATUS.md §11 (registraba run_20260623T160505Z.log como el último log)",
};

assertFields("data-health", [...Object.values(FEED_STATUS).flat(), FRESHNESS_THRESHOLD]);
