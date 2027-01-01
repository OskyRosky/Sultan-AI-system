import type { CandlePage, Timeframe } from "./contract.ts";

/** Prices as they are stored: text. Nothing here rounds, fills nor guesses. */
export const STEP: Record<Timeframe, number> = { "4h": 14400, "1d": 86400 };

/**
 * An earlier page before what is held. The two have to touch: the first candle that is held says how many are missing before it, and that is exactly the distance
 * to the last one of the page. If it is not, one was lost or repeated, and the two are not joined.
 */
export function join(page: CandlePage, held: CandlePage): CandlePage {
  if (page.pair !== held.pair || page.timeframe !== held.timeframe) throw new Error("Two different series");
  if (!held.earlier) throw new Error("There is nothing before the first candle");
  const last = page.t[page.t.length - 1], distance = (held.t[0] - last) / STEP[held.timeframe] - 1;
  if (!page.t.length || distance !== held.missing[0]) throw new Error(`The pages do not touch: ${distance} missing, and ${held.missing[0]} were said`);
  const of = <K extends "t" | "o" | "h" | "l" | "c" | "base" | "usdt" | "trades" | "missing" | "mean">(k: K) => (page[k] as unknown[]).concat(held[k]) as CandlePage[K];
  return { ...held, earlier: page.earlier, t: of("t"), o: of("o"), h: of("h"), l: of("l"), c: of("c"), base: of("base"), usdt: of("usdt"), trades: of("trades"), missing: of("missing"), mean: of("mean"), state: page.state + held.state };
}

/** The same value, easier to read: thousands apart, and without the zeros that say nothing at the end. Two decimals at least, if it has any. */
export function exact(x: string | null | undefined): string {
  if (!x) return "—";
  const [whole, rest = ""] = x.split("."), cut = rest.replace(/0+$/, ""), sign = whole.startsWith("-") ? "−" : "";
  return sign + whole.replace("-", "").replace(/\B(?=(\d{3})+$)/g, ",") + (rest ? `.${cut.padEnd(2, "0")}` : "");
}
/** a − b, without going through a binary number. */
export function minus(a: string, b: string): string {
  const d = Math.max(...[a, b].map((x) => (x.split(".")[1] ?? "").length)), big = (x: string) => { const [w, r = ""] = x.split("."); return BigInt(w + r.padEnd(d, "0")); };
  const n = big(a) - big(b), s = (n < BigInt(0) ? -n : n).toString().padStart(d + 1, "0");
  return `${n < BigInt(0) ? "-" : ""}${s.slice(0, s.length - d)}${d ? `.${s.slice(s.length - d)}` : ""}`;
}
/** From the candle just before, in %. Null if that one is not there: another one does not take its place. */
export const change = (p: Pick<CandlePage, "c" | "missing">, i: number): number | null => (i < 1 || p.missing[i] > 0 ? null : (Number(p.c[i]) / Number(p.c[i - 1]) - 1) * 100);

/** From the close of one candle to the close of another, the older one first. Null if one of the two is not in the data. */
export interface Measure { from: number; to: number; a: string; b: string; difference: string; percent: number; candles: number; missing: number; seconds: number }
export function measure(p: Pick<CandlePage, "t" | "c" | "missing">, one: number, other: number): Measure | null {
  const [from, to] = [Math.min(one, other), Math.max(one, other)], i = at(p.t, from), j = at(p.t, to);
  if (i < 0 || j < 0) return null;
  let missing = 0;
  for (let k = i + 1; k <= j; k++) missing += p.missing[k];
  return { from, to, a: p.c[i], b: p.c[j], difference: minus(p.c[j], p.c[i]), percent: (Number(p.c[j]) / Number(p.c[i]) - 1) * 100, candles: j - i, missing, seconds: to - from };
}
/** Where a candle is, or -1. The times are in order. */
export function at(t: number[], x: number): number {
  let a = 0, b = t.length - 1;
  while (a <= b) { const m = (a + b) >> 1; if (t[m] === x) return m; if (t[m] < x) a = m + 1; else b = m - 1; }
  return -1;
}
/** The candle of a date. 1D: the one of that day, that is a UTC day. 4h: the first one that opens on that day in Costa Rica, which is UTC-6 all the year. */
export function ofDate(day: string, tf: Timeframe): number | null {
  if (!/^\d{4}-\d\d-\d\d$/.test(day)) return null;
  const utc = Date.parse(`${day}T00:00:00Z`) / 1000;
  if (!Number.isFinite(utc) || new Date(utc * 1000).toISOString().slice(0, 10) !== day) return null;
  return tf === "1d" ? utc : Math.ceil((utc + 21600) / 14400) * 14400;
}
/** Round prices between two, about five or six, for a logarithmic scale: 1, 2 and 5 if it covers a lot; otherwise, steps of the same size. */
export function rounds(lo: number, hi: number): number[] {
  if (!(lo > 0) || !(hi > lo)) return [];
  const out: number[] = [];
  if (hi / lo > 4) {
    const many = Math.log10(hi / lo) > 2.2;
    for (let e = Math.floor(Math.log10(lo)); e <= Math.ceil(Math.log10(hi)); e++) for (const k of many ? [1] : [1, 2, 5]) out.push(Number(`${k}e${e}`));
  } else {
    const raw = (hi - lo) / 8, e = Math.floor(Math.log10(raw)), step = [1, 2, 5, 10].find((k) => k * 10 ** e >= raw)! * 10 ** e;
    for (let k = Math.ceil(lo / step); k * step <= hi; k++) out.push(Number((k * step).toPrecision(8)));
  }
  return out.filter((x) => x >= lo && x <= hi);
}
