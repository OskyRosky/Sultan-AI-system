import { at, STEP } from "./candles.ts";
import type { CandlePage } from "./contract.ts";

/**
 * What is said of the volume. Only confirmed candles: one that was read once, one in dispute and the one in progress enter nothing.
 * The mean is the one of Build, of the 20 candles before, in coins. Another one is never worked out here: without it there is neither "times" nor a mark.
 */
export type Unit = "base" | "usdt" | "times";
const DAY = 86400;

/** Two figures written as text, exactly: a binary number would make two big ones that are close look the same. */
export function compare(a: string, b: string): number {
  const d = Number(a) - Number(b);
  if (Math.abs(d) > Math.abs(Number(a)) * 1e-12) return Math.sign(d);
  const long = (x: string) => (x.split(".")[1] ?? "").length, n = Math.max(long(a), long(b)), big = (x: string) => { const [w, r = ""] = x.split("."); return BigInt(w + r.padEnd(n, "0")); }, x = big(a), y = big(b);
  return x < y ? -1 : x > y ? 1 : 0;
}

/** Times its mean, as the engine of Build divides it. Null: it is not confirmed, or Build has no mean for it. */
export function times(p: Pick<CandlePage, "state" | "base" | "mean">, i: number): number | null {
  const m = p.mean[i];
  return p.state[i] === "c" && m !== null && m !== undefined && m > 0 ? Number(p.base[i]) / m : null;
}
/** `least`: the minimum that the document of the rule writes, or null if it cannot be read: then none reaches it. */
export const reaches = (p: Pick<CandlePage, "state" | "base" | "mean">, i: number, least: number | null) => { const x = times(p, i); return least !== null && x !== null && x >= least; };

/** The candles with most volume between two hours, both included, the biggest first. The same volume: the earlier one first. */
export function top(p: CandlePage, from: number, to: number, unit: Unit, many = 10): number[] {
  const some: number[] = [];
  for (let i = 0; i < p.t.length; i++) if (p.t[i] >= from && p.t[i] <= to && p.state[i] === "c" && (unit !== "times" || times(p, i) !== null)) some.push(i);
  const way = unit === "times" ? (a: number, b: number) => times(p, b)! - times(p, a)! : (a: number, b: number) => compare(p[unit][b], p[unit][a]);
  return some.sort((a, b) => way(a, b) || a - b).slice(0, many);
}

/** How many candles of a year have to be there, confirmed, for a place to be given. */
export const YEAR = 365, ENOUGH = 0.95;
/**
 * The place of one candle among those of the 365 days **before** it, of its own series. Later ones never count, so it does not change when new ones arrive.
 * `below`: how many had less volume. `equal`: how many had exactly the same; they are not "less", and are told apart. `of`: how many there are, of the `expected`.
 * `why`, and then no place is given: its candle is not confirmed; those of the year have not been brought yet; the series begins later; or too many are missing.
 */
export interface Place { below: number; equal: number; of: number; expected: number; why: null | "unconfirmed" | "coming" | "history" | "coverage" }
export function place(p: CandlePage, i: number, unit: "base" | "usdt"): Place {
  const from = p.t[i] - YEAR * DAY, expected = (YEAR * DAY) / STEP[p.timeframe], out: Place = { below: 0, equal: 0, of: 0, expected, why: null };
  if (p.state[i] !== "c") return { ...out, why: "unconfirmed" };
  if (p.t[0] > from) return { ...out, why: p.earlier ? "coming" : "history" };
  for (let j = i - 1; j >= 0 && p.t[j] >= from; j--) { if (p.state[j] !== "c") continue; out.of++; const c = compare(p[unit][j], p[unit][i]); if (c < 0) out.below++; else if (c === 0) out.equal++; }
  return out.of < expected * ENOUGH ? { ...out, why: "coverage" } : out;
}
/** In whole per cent, cut and never rounded up: 99.9 is not 100. */
export const share = (x: Place) => Math.floor((x.below * 100) / x.of);

/** How many candles of a period that ends with `last` are not there, or are not confirmed. */
export function lacking(p: CandlePage, last: number, days: number): number {
  const step = STEP[p.timeframe];
  let n = 0;
  for (let t = last; t > last - days * DAY; t -= step) { const i = at(p.t, t); if (i < 0 || p.state[i] !== "c") n++; }
  return n;
}
