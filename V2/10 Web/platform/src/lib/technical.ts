import type { CandlePage, Latest, MeasureId, Technical, Timeframe } from "./contract.ts";

/**
 * The technical measures. **None is calculated here:** they come from Build, candle by candle. What is worked out is how far the close is from one of them, to say it in per cent.
 * They describe what the price did. None says what it will do, and rule 1.0 does not use them, except for an ATR of its own.
 */
export const MEASURES: readonly MeasureId[] = ["sma20", "sma50", "ema20", "ema50", "rsi", "macd", "macdMean", "atr", "high52"];
/** The first candle of a series that has each one, counted from 1, by the formulas of Build. */
export const FROM: Record<MeasureId, Record<Timeframe, number>> = {
  sma20: { "4h": 20, "1d": 20 }, sma50: { "4h": 50, "1d": 50 }, ema20: { "4h": 1, "1d": 1 }, ema50: { "4h": 1, "1d": 1 }, rsi: { "4h": 15, "1d": 15 }, macd: { "4h": 27, "1d": 27 }, macdMean: { "4h": 35, "1d": 35 }, atr: { "4h": 14, "1d": 14 }, high52: { "4h": 2190, "1d": 365 },
};
export const NONE: Technical = { state: "off", v: null };

const each = (f: (k: MeasureId) => (number | null)[]) => Object.fromEntries(MEASURES.map((k) => [k, f(k)])) as Record<MeasureId, (number | null)[]>;
/** The measures of two parts of one series, the older first. If one of the parts has none, its candles stay empty, and it is said that it failed: it is never filled. */
export function joined(a: Technical | undefined, n: number, b: Technical | undefined, m: number): Technical {
  const x = a ?? NONE, y = b ?? NONE;
  if (!n) return y;
  if (!m) return x;
  if (!x.v && !y.v) return { state: x.state === "failed" || y.state === "failed" ? "failed" : y.state, v: null };
  const empty = (k: number) => new Array<null>(k).fill(null);
  return { state: x.v && y.v && x.state === "ok" && y.state === "ok" ? "ok" : "failed", v: each((k) => (x.v?.[k] ?? empty(n)).concat(y.v?.[k] ?? empty(m))) };
}
export const part = (x: Technical | undefined, a: number, z?: number): Technical => (x?.v ? { state: x.state, v: each((k) => x.v![k].slice(a, z)) } : (x ?? NONE));
/** Whether the measures of `tail` are already the ones that are held from `n` on. */
export const alike = (held: Technical | undefined, n: number, tail: Technical | undefined) => (held?.state ?? "off") === (tail?.state ?? "off") && (!held?.v || !tail?.v ? !held?.v === !tail?.v : MEASURES.every((k) => tail.v![k].every((x, i) => x === held.v![k][n + i])));

/** Those of one candle. Only if it is confirmed: another one has none, whatever came. */
export function latest(p: Pick<CandlePage, "state" | "tech">, i: number): Latest {
  const t = p.tech ?? NONE;
  return { state: t.state, v: t.v && p.state[i] === "c" ? (Object.fromEntries(MEASURES.map((k) => [k, t.v![k][i] ?? null])) as Record<MeasureId, number | null>) : null };
}
/** They did not answer, or Build has not calculated this candle yet: it has to be asked again, whatever else changes. The EMA is there from the first candle, so without it there is no row. */
export const lacks = (l: Latest) => l.state === "failed" || (l.state === "ok" && l.v?.ema20 === null);
/** Whether Build calculated the series again further back than `tail`: the first candle of the tail, that was held, has other measures. Then those that are held before it are not good either. */
export function rewritten(held: Pick<CandlePage, "t" | "state" | "tech">, tail: Pick<CandlePage, "t" | "state" | "tech">): boolean {
  const n = held.t.indexOf(tail.t[0]);
  if (n < 1 || held.state[n] !== "c" || tail.state[0] !== "c" || !held.tech.v || !tail.tech.v) return false;
  return MEASURES.some((k) => held.tech.v![k][n] !== tail.tech.v![k][0]);
}
/** How far one price is from another, in %. Null without one of the two. */
export const apart = (close: number | null, of: number | null | undefined): number | null => (close === null || of === null || of === undefined || !(of > 0) ? null : (close / of - 1) * 100);
/** How much it usually moves in one candle, in % of its close. */
export const moves = (close: number | null, atr: number | null | undefined): number | null => (close === null || !(close > 0) || atr === null || atr === undefined ? null : (atr / close) * 100);
/** How far below the highest of 52 weeks, in %. Build keeps close / highest: 1 is the highest itself. */
export const below = (ratio: number | null | undefined): number | null => (ratio === null || ratio === undefined ? null : (ratio - 1) * 100);
