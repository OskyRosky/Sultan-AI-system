import type { CandlePage, Latest, MeasureId, Measures, Sum, Technical, Timeframe } from "./contract.ts";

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
const plus = (a: Sum, rev: readonly (number | null)[]): Sum => { let n = a.n, sum = BigInt(a.sum); for (const x of rev) if (x !== null) { n++; sum += BigInt(x); } return { n, sum: String(sum) }; };
const even = (a: Sum, b: Sum) => a.n === b.n && a.sum === b.sum;
/** What the whole series had when these were brought, or that there is nothing. */
export const measuresOf = (t: Technical): Measures => (t.state === "ok" && t.mark ? { state: "ok", by: t.mark.by, total: plus(t.mark.older, t.mark.rev) } : { state: t.state === "off" ? "off" : "failed" });
/** The last candles alone, in one word, to know if the ones that Market shows are still those. */
export const tipOf = (by: string, rev: readonly (number | null)[]) => `${by} ${rev.map((x) => x ?? "-").join(" ")}`;
/** Whether what is held is still what there is: the same installation, and no row of any date calculated again, added or taken away. */
export const agree = (a: Measures, b: Measures) => a.state === b.state && (a.state !== "ok" || b.state !== "ok" || (a.by === b.by && even(a.total, b.total)));
/**
 * Whether two parts, one just before the other, are of the same calculation: what the later one says that there was before it is exactly what the earlier one has. **If not, they are never put together.**
 * One that did not answer has nothing to be mixed. One that is not installed cannot be next to one that is.
 */
export function linked(older: Technical, later: Technical): boolean {
  if (older.state === "ok" && later.state === "ok") return !!older.mark && !!later.mark && older.mark.by === later.mark.by && even(plus(older.mark.older, older.mark.rev), later.mark.older);
  return (older.state === "off") === (later.state === "off");
}

/** The measures of two parts of one series, the older first, that are `linked`. If one of the parts has none, its candles stay empty, and it is said that it failed: it is never filled. */
export function joined(a: Technical | undefined, n: number, b: Technical | undefined, m: number): Technical {
  const x = a ?? NONE, y = b ?? NONE;
  if (!n) return y;
  if (!m) return x;
  if (!x.v && !y.v) return { state: x.state === "failed" || y.state === "failed" ? "failed" : y.state, v: null };
  const empty = (k: number) => new Array<null>(k).fill(null), good = x.v && y.v && x.state === "ok" && y.state === "ok", v = each((k) => (x.v?.[k] ?? empty(n)).concat(y.v?.[k] ?? empty(m)));
  return good && x.mark && y.mark ? { state: "ok", v, mark: { by: y.mark.by, rev: x.mark.rev.concat(y.mark.rev), older: x.mark.older } } : { state: "failed", v };
}
export const part = (x: Technical | undefined, a: number, z?: number): Technical => (x?.v ? { state: x.state, v: each((k) => x.v![k].slice(a, z)), ...(x.mark ? { mark: { by: x.mark.by, rev: x.mark.rev.slice(a, z), older: a ? plus(x.mark.older, x.mark.rev.slice(0, a)) : x.mark.older } } : {}) } : (x ?? NONE));
/** Whether the measures of `tail` are already the ones that are held from `n` on, and of the same calculation. */
export const alike = (held: Technical | undefined, n: number, tail: Technical | undefined) => (held?.state ?? "off") === (tail?.state ?? "off") && (!held?.v || !tail?.v ? !held?.v === !tail?.v : MEASURES.every((k) => tail.v![k].every((x, i) => x === held.v![k][n + i])) && held.mark?.by === tail.mark?.by && !!tail.mark?.rev.every((x, i) => x === held.mark?.rev[n + i]));

/** Those of one candle. Only if it is confirmed: another one has none, whatever came. */
export function latest(p: Pick<CandlePage, "state" | "tech">, i: number): Latest {
  const t = p.tech ?? NONE;
  return { state: t.state, v: t.v && p.state[i] === "c" ? (Object.fromEntries(MEASURES.map((k) => [k, t.v![k][i] ?? null])) as Record<MeasureId, number | null>) : null };
}
/** How far one price is from another, in %. Null without one of the two. */
export const apart = (close: number | null, of: number | null | undefined): number | null => (close === null || of === null || of === undefined || !(of > 0) ? null : (close / of - 1) * 100);
/** How much it usually moves in one candle, in % of its close. */
export const moves = (close: number | null, atr: number | null | undefined): number | null => (close === null || !(close > 0) || atr === null || atr === undefined ? null : (atr / close) * 100);
/** How far below the highest of 52 weeks, in %. Build keeps close / highest: 1 is the highest itself. */
export const below = (ratio: number | null | undefined): number | null => (ratio === null || ratio === undefined ? null : (ratio - 1) * 100);
