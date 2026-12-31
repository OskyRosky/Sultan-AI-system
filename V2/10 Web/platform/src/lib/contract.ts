/**
 * What the backend answers. The same for the demonstration and for the operational view, so that
 * connecting PostgreSQL changes one source of the server and no page.
 * Fields of market and signals: `V2/99 History/V2_7_CONTRACT.md`.
 */
export type View = "demo" | "operational";
export type Timeframe = "4h" | "1d";
export type Side = "bullish" | "bearish";
export type Condition = "rising" | "falling" | "ranging" | "indeterminate";
export type DataState = "current" | "waiting" | "old" | "old, only its date" | "no definitive reading";

export type Answer<T> =
  | { view: View; synthetic: boolean; available: true; asOf: string; data: T }
  | { view: View; synthetic: false; available: false; asOf: null; reason: string };

export interface MarketRow {
  pair: string; timeframe: Timeframe; data_state: DataState; unread_reason: string | null; waiting: number | null;
  candle: string | null; closed_at: string | null; last_closed_at: string | null; behind: number | null;
  condition: Condition | null; enough_history: boolean | null; candle_signal: Side | "both" | "none" | null;
  close: number | null; volume: number | null; volume_mean: number | null; volume_ratio: number | null;
  support_low: number | null; support_high: number | null; resistance_low: number | null; resistance_high: number | null;
}

export interface Signal {
  key: string; pair: string; timeframe: Timeframe; current: boolean; on_chart: boolean; side: Side;
  candle: string; published_at: string; window_end: string; state: string; verification: string; doubt: string | null;
  origin: string; rule: string; condition: Condition;
  zone_low: number; zone_high: number; zone_pivots: number; zone_touches: number; close: number;
  volume: number; volume_mean: number; volume_ratio: number; distance: number; invalidation: number; target: number;
  daily_context: string | null; daily_reason: string | null; late: boolean; corrected: boolean;
}

/** Columns, and not one object for each candle: a tenth of the weight. `k`: condition after each close (u, d, r, i, -). */
export interface Series {
  pair: string; timeframe: Timeframe; t: number[]; o: number[]; h: number[]; l: number[]; c: number[]; v: number[]; m: (number | null)[]; k: string;
  first: string; total: number; expected: number; gaps: { from: string; to: string; missing: number }[]; row: MarketRow;
}

export interface Tile { pair: string; close: number | null; change: number | null; condition: Condition | null; state: DataState; spark: number[] }
export interface Breadth { timeframe: Timeframe; rising: number; ranging: number; indeterminate: number; falling: number; unread: number }

export interface Overview {
  assets: number; seriesCurrent: number; seriesTotal: number; tiles: Record<Timeframe, Tile[]>; breadth: Breadth[];
  signals: Signal[]; signalsCurrent: number; signalsUnconfirmed: number; lastRun: Run | null; failedRuns: number;
}

export interface Run { at: string; status: "ok" | "failed"; seconds: number }
export interface CoverageRow { pair: string; timeframe: Timeframe; state: DataState; reason: string | null; first: string; last: string | null; present: number; missing: number; coverage: number; behind: number | null }
export interface Health { runs: Run[]; coverage: CoverageRow[]; incidents: { level: "bad" | "warn"; where: string; what: string; at: string | null }[]; feeds: { name: string; detail: string; state: "ok" | "warn" | "bad"; at: string | null }[] }

export interface Methodology {
  rule: { file: string; approved: string; fingerprint: string; matches: boolean; elements: { name: string; text: string }[]; broken: string[]; results: { name: string; text: string }[] };
  blocks: { id: string; work: string; phase: string; delivery: string }[];
  documents: { file: string; title: string; role: string; fingerprint: string; bytes: number }[];
}
