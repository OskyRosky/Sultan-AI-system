import { print } from "./digest.ts";
import type { CandlePage, Coverage, MeasureId, Measures, PriceNow, PriceState, Sum, Technical, Timeframe } from "../lib/contract.ts";

/**
 * The contract of prices of Build, `V2/10 Web/database/prices.sql`, seen from the web. One row is what PostgreSQL gives; here it is checked and put in columns.
 * The demonstration and the real database go through this same door. **A row that does not meet the contract stops the answer: it is never corrected, filled nor hidden.**
 */
export interface CandleRow {
  pair: string; market: string; timeframe: string; open_time: string; close_time: string; open: string; high: string; low: string; close: string; volume_base: string; volume_usdt: string;
  trades: number | string; confirmation: string; missing_before: number; earlier: boolean; volume_mean: number | null;
}
/** One row of `web.price_indicators`, of Build. The names are those of its table. */
export interface IndicatorRow {
  pair: string; market: string; timeframe: string; open_time: string; earlier: boolean; formulas: number | null;
  sma_20: number | null; sma_50: number | null; ema_20: number | null; ema_50: number | null; rsi_14: number | null; macd: number | null; macd_signal: number | null; atr_14: number | null; close_vs_high_52w: number | null;
}
/** The candles of a page and, for the same ones, what there is of its measures. */
export interface Candles { rows: CandleRow[]; tech: { state: Technical["state"]; /** Fingerprint of the SQL that is installed and verified. */ by: string | null; rows: IndicatorRow[]; /** What there is before them: see digest.ts. */ older: Sum } }
export interface PriceRow {
  pair: string; market: string; timeframe: string; price_state: string; behind: number | null; last_closed_at: string; open_time: string | null; close_time: string | null;
  close: string | null; pending: number; disputed: number;
}
export interface StatusRow { at: string; clock_ok: boolean; last_success: string | null; last_status: string | null; last_finished: string | null }
export interface CoverageRow { pair: string; timeframe: string; candles: number; missing: number; first_open: string; last_open: string; gap_from: string | null; gap_until: string | null; gap_candles: number | null }

/** The questions, with the words of the database. The one of the measures is only asked when it is installed and verified. Who connects it only has to give `ask`, as the user `sultan_web`. */
export const SQL = {
  candles: "SELECT * FROM web.price_candles($1, $2, $3, $4)",
  prices: "SELECT * FROM web.prices($1)",
  status: "SELECT * FROM web.price_status()",
  coverage: "SELECT * FROM web.price_coverage($1)",
  indicators: "SELECT * FROM web.price_indicators($1, $2, $3, $4)",
} as const;
export const MOST = 1000;
const LENGTH: Record<Timeframe, number> = { "4h": 14400, "1d": 86400 }, STATE: Record<string, string> = { confirmed: "c", pending: "p", disputed: "d" };
const FIGURE = /^\d+(\.\d+)?$/, sec = (x: string) => Date.parse(x) / 1000;

export class Broken extends Error { }
const must = (ok: boolean, what: string) => { if (!ok) throw new Broken(what); };

/** `before`: opening of the first candle of the page before, in seconds. `market`: the one that the contract gives to the asset, spot or perpetual. */
export function page(rows: CandleRow[], pair: string, timeframe: Timeframe, before: number | null, count: number, market = rows[0]?.market): CandlePage | null {
  if (!rows.length) return null;
  must(rows.length <= count, "More candles than were asked for");
  must(market === "spot" || market === "perpetual", `A market that is not known: ${pair}`);
  const out: CandlePage = { pair, market, timeframe, earlier: rows[0].earlier, t: [], o: [], h: [], l: [], c: [], base: [], usdt: [], trades: [], state: "", missing: [], mean: [], tech: { state: "off", v: null } }, step = LENGTH[timeframe];
  rows.forEach((r, i) => {
    const t = sec(r.open_time), last = out.t[i - 1], say = `${pair} ${timeframe} ${r.open_time}`;
    must(r.pair === pair && r.timeframe === timeframe && r.market === out.market && r.earlier === out.earlier, `Of another series: ${say}`);
    must(Number.isInteger(t) && t % step === 0 && sec(r.close_time) === t + step, `An hour that is not of a candle: ${say}`);
    must(before === null || t < before, `Not before the page that is held: ${say}`);
    must(Number.isInteger(r.missing_before) && r.missing_before >= 0 && (i === 0 || (t - last) / step - 1 === r.missing_before), `Repeated, lost or out of order: ${say}`);
    for (const x of [r.open, r.high, r.low, r.close, r.volume_base, r.volume_usdt]) must(typeof x === "string" && FIGURE.test(x), `Not a figure as text: ${say}`);
    must(Number(r.low) <= Math.min(Number(r.open), Number(r.close)) && Number(r.high) >= Math.max(Number(r.open), Number(r.close)), `Impossible prices: ${say}`);
    must(r.confirmation in STATE, `A state that is not known: ${say}`);
    out.t.push(t); out.o.push(r.open); out.h.push(r.high); out.l.push(r.low); out.c.push(r.close); out.base.push(r.volume_base); out.usdt.push(r.volume_usdt);
    out.trades.push(Number(r.trades)); out.state += STATE[r.confirmation]; out.missing.push(r.missing_before); out.mean.push(r.volume_mean);
  });
  must(out.earlier || out.missing[0] === 0, "The first candle of all cannot have missing ones before");
  return out;
}

const COLUMN: Record<MeasureId, keyof IndicatorRow> = { sma20: "sma_20", sma50: "sma_50", ema20: "ema_20", ema50: "ema_50", rsi: "rsi_14", macd: "macd", macdMean: "macd_signal", atr: "atr_14", high52: "close_vs_high_52w" };
/** The version of indicators.py that the explanations of the page were written from. Another one is not shown with them. */
export const FORMULAS = 1;
/**
 * The measures, candle by candle with the page: the same asset, market, timeframe, opening and order. **If one is not in its place, none is shown, and the prices stay.** They never stop a price.
 * A candle that is not confirmed has none, and a value that cannot be is not accepted.
 */
export function technical(p: CandlePage, got: Candles["tech"]): Technical {
  if (got.state !== "ok" || !got.by) return { state: got.state === "ok" ? "failed" : got.state, v: null };
  const bad = (r: IndicatorRow, i: number) => {
    const all = Object.values(COLUMN).map((c) => r[c] as number | null), on = (x: number | null, ok: (x: number) => boolean) => x === null || ok(x);
    return r.pair !== p.pair || r.market !== p.market || r.timeframe !== p.timeframe || sec(r.open_time) !== p.t[i] || r.earlier !== p.earlier || all.some((x) => x !== null && !(typeof x === "number" && Number.isFinite(x))) || (r.formulas === null ? all.some((x) => x !== null) : r.formulas !== FORMULAS || p.state[i] !== "c")
      || ![r.sma_20, r.sma_50, r.ema_20, r.ema_50].every((x) => on(x, (y) => y > 0)) || !on(r.rsi_14, (x) => x >= 0 && x <= 100) || !on(r.atr_14, (x) => x >= 0) || !on(r.close_vs_high_52w, (x) => x > 0 && x <= 1);
  };
  const wrong = got.rows.length !== p.t.length ? "another number of candles" : got.rows.findIndex(bad) >= 0 ? `of ${got.rows[got.rows.findIndex(bad)].open_time}` : null;
  if (wrong) { console.error(`The measures of ${p.pair} ${p.timeframe} are not as the contract says: ${wrong}`); return { state: "failed", v: null }; }
  return { state: "ok", v: Object.fromEntries(Object.entries(COLUMN).map(([k, c]) => [k, got.rows.map((r) => r[c])])) as Technical["v"], mark: { by: got.by, rev: got.rows.map(print), older: got.older } };
}
/** A page with its measures. */
export function whole(got: Candles, pair: string, timeframe: Timeframe, before: number | null, count: number, market?: string): CandlePage | null {
  const p = page(got.rows, pair, timeframe, before, count, market);
  return p && { ...p, tech: technical(p, got.tech) };
}

const STATES: PriceState[] = ["current", "waiting", "old", "no data", "clock"];
export function now(prices: PriceRow[], status: StatusRow[], coverage: CoverageRow[], pair: string, timeframe: Timeframe, measures: Measures = { state: "off" }): PriceNow {
  const r = prices.find((x) => x.pair === pair && x.timeframe === timeframe), s = status[0], mine = coverage.filter((x) => x.pair === pair && x.timeframe === timeframe);
  must(!!r && !!s, `Without state: ${pair} ${timeframe}`);
  must(STATES.includes(r!.price_state as PriceState) && (r!.close === null || FIGURE.test(r!.close)), `A state that is not known: ${pair} ${timeframe}`);
  return {
    pair, market: r!.market, timeframe, state: r!.price_state as PriceState, behind: r!.behind, lastClosed: r!.last_closed_at, openTime: r!.open_time, closeTime: r!.close_time, close: r!.close, pending: r!.pending, disputed: r!.disputed,
    brought: { lastSuccess: s.last_success, lastStatus: s.last_status, lastEnd: s.last_finished }, measures,
    coverage: mine.length ? { candles: mine[0].candles, missing: mine[0].missing, first: mine[0].first_open, last: mine[0].last_open, gaps: mine.filter((x) => x.gap_from).map((x) => ({ from: x.gap_from!, until: x.gap_until!, candles: x.gap_candles! })) } : null,
  } satisfies PriceNow & { coverage: Coverage | null };
}
