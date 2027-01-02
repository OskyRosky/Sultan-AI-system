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
  pair: string; contract: string; timeframe: Timeframe; data_state: DataState; unread_reason: string | null; waiting: number | null;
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
  daily_candle: string | null; daily_context: string | null; daily_reason: string | null; late: boolean; corrected: boolean;
}

/** Columns, and not one object for each candle: a tenth of the weight. `k`: condition after each close (u, d, r, i, -). */
export interface Series {
  pair: string; timeframe: Timeframe; t: number[]; o: number[]; h: number[]; l: number[]; c: number[]; v: number[]; m: (number | null)[]; k: string;
  first: string; total: number; expected: number; gaps: { from: string; to: string; missing: number }[]; row: MarketRow;
}

/** A change of price between two closed candles of the same series. `from`: the close it is compared with. Null, and why, if that exact candle is not there. */
export interface Move { value: number | null; from: string | null; why: "gap" | "history" | null }
/** `away`: how far the zone is from the close, in %. Below zero, the zone is below; 0, the price is inside. */
export interface Zone { low: number; high: number; away: number }
/** `doubt`: which part the producer cannot verify now. */
export interface MarketSignal { key: string; side: Side; state: string; verification: string; doubt: string | null; published: string }
/** One asset in one timeframe, as Market shows it. What its state does not allow to show is null already here, and not in the page. */
export interface MarketSide {
  timeframe: Timeframe; state: DataState; reason: string | null; behind: number | null; closedAt: string | null; nextAt: string | null;
  close: number | null; moves: { d1: Move; d7: Move; d30: Move }; condition: Condition | null; enoughHistory: boolean | null;
  volumeRatio: number | null; volumeHigh: boolean | null; support: Zone | null; resistance: Zone | null; signals: MarketSignal[]; spark: (number | null)[];
}
export interface MarketAsset { pair: string; contract: string; sides: Record<Timeframe, MarketSide> }
export interface Breadth { timeframe: Timeframe; rising: number; ranging: number; indeterminate: number; falling: number; unread: number }

export interface Overview {
  assets: number; seriesCurrent: number; seriesTotal: number; market: MarketAsset[]; minimum: number | null; breadth: Breadth[];
  signals: Signal[]; signalsCurrent: number; signalsUnverified: number; lastRun: Run | null; failedRuns: number;
}

export interface Run { at: string; status: "ok" | "failed"; seconds: number }
export interface CoverageRow { pair: string; timeframe: Timeframe; state: DataState; reason: string | null; first: string; last: string | null; present: number; missing: number; coverage: number; behind: number | null }
export interface Health { runs: Run[]; coverage: CoverageRow[]; incidents: { level: "bad" | "warn"; where: string; what: string; at: string | null }[]; feeds: { name: string; detail: string; state: "ok" | "warn" | "bad"; at: string | null }[] }

/** What a producer of Build left written. `none`: it left nothing, and then nothing is said. */
export type StageState = "ok" | "warn" | "bad" | "none";
export type StageId = "download" | "availability" | "verification" | "indicators" | "structure" | "signals";
export interface Stage { id: StageId; state: StageState; word: string; detail: string; producer: string }
export interface AssetSide {
  timeframe: Timeframe; overall: DataState; reason: string | null; behind: number | null;
  lastDownloaded: string | null; lastConfirmed: string | null; first: string; present: number; expected: number; missing: number;
  stages: Stage[]; gaps: { from: string; to: string; missing: number; why: { text: string; source: string } | null }[];
}
export interface AssetHealth { pair: string; jobs: { download: Job | null; signals: Job | null }; sides: Record<Timeframe, AssetSide>; incidents: Health["incidents"] }
export interface Job { status: string; at: string }
/** One series, as its producers left it. Null: that producer wrote nothing about it. */
export interface Evidence {
  pair: string; timeframe: Timeframe; last_saved: string | null; last_final: string | null; waiting: number; disputed: number;
  indicators_through: string | null; indicators_valid: boolean; structure_through: string | null; structure_valid: boolean;
  signals_read: boolean | null; signals_new_through: string | null; signals_through: string | null;
}

/** Where an explanation in Spanish comes from. `same`: that part of the document is still the one it was written from. Null: it cannot be read. */
export interface Origin { file: string; place: string; same: boolean | null }
export type OriginId = "mission" | "prototype" | "motors" | "version" | "delivery" | "milestones" | "flags" | "assets" | "final" | "steps" | "signals" | "daily" | "corrections" | "schedule" | "access" | "reserve" | "question" | "reading" | "principles" | "rule";
export interface Artifact { file: string; title: string; role: string; group: string; kind: "documento" | "código"; fingerprint: string | null; bytes: number }
export interface Methodology {
  rule: { file: string; approved: string; fingerprint: string; matches: boolean; elements: { name: string; text: string }[]; broken: string[]; results: { name: string; text: string }[] };
  blocks: { id: string; work: string; phase: string; delivery: string }[];
  origins: Record<OriginId, Origin>;
  inventory: Artifact[];
}

/**
 * Prices, apart from the signals. What `web.price_candles`, `web.prices`, `web.price_status` and `web.price_coverage` give (V2/10 Web/database/prices.sql, of Build).
 * Every figure of Binance is text, digit by digit. Columns, and not one object for each candle. `t`: opening, in seconds UTC.
 */
export interface CandlePage {
  pair: string; market: string; timeframe: Timeframe; earlier: boolean;
  t: number[]; o: string[]; h: string[]; l: string[]; c: string[]; base: string[]; usdt: string[]; trades: number[];
  /** One letter for each candle. c: confirmed; p: read once; d: the second read gave other values. */
  state: string;
  /** Candles that are missing just before this one. They are never filled. */
  missing: number[];
  /** Of the 20 candles before, in coins. Calculated, and not a figure of Binance. */
  mean: (number | null)[];
  tech: Technical;
}
/** The nine measures of Build, by their name here. What each one is: lib/technical.ts. */
export type MeasureId = "sma20" | "sma50" | "ema20" | "ema50" | "rsi" | "macd" | "macdMean" | "atr" | "high52";
/**
 * What `web.price_indicators` gives for the same candles (V2/10 Web/database/indicators.sql). Nothing here is calculated by the web. Null in a candle: it is not confirmed, Build has not calculated it, or there is not enough history.
 * `off`: the function is not installed and verified in this database. `failed`: it is, and it did not answer, or its answer was not for these candles. In both, `v` is null: nothing takes its place.
 */
export interface Technical { state: "ok" | "off" | "failed"; v: Record<MeasureId, (number | null)[]> | null; /** Of which calculation they are. Only with `ok`. */ mark?: Mark }
/** Rows with measures, and the sum of the fingerprints of their values (server/digest.ts). If one value of any date changes, appears or goes, the sum is another one. */
export interface Sum { n: number; sum: string }
/** `by`: fingerprint of the SQL that was installed and verified. `rev`: fingerprint of the nine values of each candle, null without measures. `older`: the rows of the series before the first candle. */
export interface Mark { by: string; rev: (number | null)[]; older: Sum }
/** What there is now of the measures of one series, without bringing them. `total`: all its rows, of any date. */
export type Measures = { state: "off" } | { state: "failed" } | { state: "ok"; by: string; total: Sum }
export type PriceState = "current" | "waiting" | "old" | "no data" | "clock";
export interface Coverage { candles: number; missing: number; first: string; last: string; gaps: { from: string; until: string; candles: number }[] }
export interface PriceNow {
  pair: string; market: string; timeframe: Timeframe; state: PriceState; behind: number | null; lastClosed: string; openTime: string | null; closeTime: string | null;
  close: string | null; pending: number; disputed: number; brought: { lastSuccess: string | null; lastStatus: string | null; /** End of the last one, whatever its result. */ lastEnd: string | null }; coverage: Coverage | null;
  /** It is asked each minute, so that an open page knows of an installation, of its removal or of a calculation of any date. */ measures: Measures;
}
export type PriceBrief = Pick<PriceNow, "pair" | "market" | "timeframe" | "state" | "close">;

/** The candle in progress of Binance. **Provisional**, and never one of `CandlePage`. Figures as text. `at`: when Binance answered. `age` and `left`: how long ago that was, and how long until it closes, in milliseconds, by the server. */
export interface Forming { pair: string; market: string; timeframe: Timeframe; t: number; o: string; h: string; l: string; c: string; base: string; usdt: string; trades: number; at: string; age: number; left: number }
export interface LiveNow { pair: string; market: string; price: Forming | null; candle: Forming | null }

/** A change between two confirmed closes of the same series. `from`: when the older one closed; `against`: its figure, as it is stored. Null, and why: that candle is not there, its series begins later, or it is not confirmed. */
export interface Shift { value: number | null; from: string; against: string | null; why: "gap" | "history" | "unconfirmed" | null }
/** What was traded in a period that ends with the last confirmed close, added up with every digit. `missing`: how many of its candles are not there or are not confirmed; then there is no sum. */
export interface Traded { base: string | null; usdt: string | null; missing: number }
/** What comes out of the confirmed candles of one series, and of nothing else. `day`: what was traded in the 24 hours before the close, added up; null if one of its candles is not there. `week` and `month`: in 7 and 30 days. `spark`: closes, with null where a candle is missing. */
export interface Figures { d1: Shift; d7: Shift; d30: Shift; day: { base: string; usdt: string } | null; week: Traded; month: Traded; spark: (number | null)[]; /** The measures of that candle. */ tech: Latest }
/** The nine measures of one candle, or why there are none. */
export interface Latest { state: Technical["state"]; v: Record<MeasureId, number | null> | null }
/** One series in Market. `figures`: null while they are being worked out, or if it has no price that can be used. */
export interface Quote { pair: string; market: string; timeframe: Timeframe; state: PriceState; behind: number | null; lastClosed: string; closeTime: string | null; close: string | null; pending: number; disputed: number; figures: Figures | null }
/** `quotes`: the 29 in one timeframe. `series`: the state of the 58. `ready`: of how many the figures are there already, and were looked at in the last minute. */
export interface Quotes { timeframe: Timeframe; quotes: Quote[]; ready: number; due: number; series: { timeframe: Timeframe; total: number; current: number; waiting: number; old: number; none: number }[]; brought: PriceNow["brought"]; clock: boolean }
/** The price of now of all of them, for Market. */
export interface LiveAll { prices: Record<string, Pick<Forming, "market" | "c" | "at" | "age" | "left"> | null> }
