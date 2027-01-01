import type { CandlePage, Coverage, PriceNow, PriceState, Timeframe } from "../lib/contract.ts";

/**
 * The contract of prices of Build, `V2/10 Web/database/prices.sql`, seen from the web. One row is what PostgreSQL gives; here it is checked and put in columns.
 * The demonstration and the real database go through this same door. **A row that does not meet the contract stops the answer: it is never corrected, filled nor hidden.**
 */
export interface CandleRow {
  pair: string; market: string; timeframe: string; open_time: string; close_time: string; open: string; high: string; low: string; close: string; volume_base: string; volume_usdt: string;
  trades: number | string; confirmation: string; missing_before: number; earlier: boolean; volume_mean: number | null;
}
export interface PriceRow {
  pair: string; market: string; timeframe: string; price_state: string; behind: number | null; last_closed_at: string; open_time: string | null; close_time: string | null;
  close: string | null; pending: number; disputed: number;
}
export interface StatusRow { at: string; clock_ok: boolean; last_success: string | null; last_status: string | null }
export interface CoverageRow { pair: string; timeframe: string; candles: number; missing: number; first_open: string; last_open: string; gap_from: string | null; gap_until: string | null; gap_candles: number | null }

/** The four questions, with the words of the database. Who connects it only has to give `ask`, as the user `sultan_web`. */
export const SQL = {
  candles: "SELECT * FROM web.price_candles($1, $2, $3, $4)",
  prices: "SELECT * FROM web.prices($1)",
  status: "SELECT * FROM web.price_status()",
  coverage: "SELECT * FROM web.price_coverage($1)",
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
  const out: CandlePage = { pair, market, timeframe, earlier: rows[0].earlier, t: [], o: [], h: [], l: [], c: [], base: [], usdt: [], trades: [], state: "", missing: [], mean: [] }, step = LENGTH[timeframe];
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

const STATES: PriceState[] = ["current", "waiting", "old", "no data", "clock"];
export function now(prices: PriceRow[], status: StatusRow[], coverage: CoverageRow[], pair: string, timeframe: Timeframe): PriceNow {
  const r = prices.find((x) => x.pair === pair && x.timeframe === timeframe), s = status[0], mine = coverage.filter((x) => x.pair === pair && x.timeframe === timeframe);
  must(!!r && !!s, `Without state: ${pair} ${timeframe}`);
  must(STATES.includes(r!.price_state as PriceState) && (r!.close === null || FIGURE.test(r!.close)), `A state that is not known: ${pair} ${timeframe}`);
  return {
    pair, market: r!.market, timeframe, state: r!.price_state as PriceState, behind: r!.behind, lastClosed: r!.last_closed_at, openTime: r!.open_time, closeTime: r!.close_time, close: r!.close, pending: r!.pending, disputed: r!.disputed,
    brought: { lastSuccess: s.last_success, lastStatus: s.last_status },
    coverage: mine.length ? { candles: mine[0].candles, missing: mine[0].missing, first: mine[0].first_open, last: mine[0].last_open, gaps: mine.filter((x) => x.gap_from).map((x) => ({ from: x.gap_from!, until: x.gap_until!, candles: x.gap_candles! })) } : null,
  } satisfies PriceNow & { coverage: Coverage | null };
}
