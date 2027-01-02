import type { CandlePage, Timeframe } from "./contract.ts";
import { alike as same, joined, linked, part } from "./technical.ts";

/** Prices as they are stored: text. Nothing here rounds, fills nor guesses. */
export const STEP: Record<Timeframe, number> = { "4h": 14400, "1d": 86400 };

/** The same asset, market and timeframe. Spot and perpetual are never one series. */
const alike = (a: CandlePage, b: CandlePage) => { if (a.pair !== b.pair || a.market !== b.market || a.timeframe !== b.timeframe) throw new Error(`Two different series: ${a.pair} ${a.market} ${a.timeframe}, and ${b.pair} ${b.market} ${b.timeframe}`); };
const LISTS = ["t", "o", "h", "l", "c", "base", "usdt", "trades", "missing", "mean"] as const;

/**
 * The last candles, asked for again, over those that are held: what was confirmed, corrected or is new takes its place, and the older ones stay.
 * It is the same series, market included, and the two parts have to touch exactly, as in `join`. If nothing changed, it gives back the same object.
 */
export function renew(held: CandlePage, tail: CandlePage): CandlePage {
  alike(tail, held);
  if (!tail.t.length) throw new Error("Nothing came");
  let n = held.t.length;
  while (n > 0 && held.t[n - 1] >= tail.t[0]) n--;
  if (held.t[held.t.length - 1] > tail.t[tail.t.length - 1]) throw new Error("Candles that are held are not there any more");
  if (n && (tail.t[0] - held.t[n - 1]) / STEP[held.timeframe] - 1 !== tail.missing[0]) throw new Error("The last candles do not touch those that are held");
  if (n + tail.t.length === held.t.length && tail.state === held.state.slice(n) && LISTS.every((k) => tail[k].every((x, i) => x === held[k][n + i])) && same(held.tech, n, tail.tech)) return held;
  const of = <K extends (typeof LISTS)[number]>(k: K) => (held[k].slice(0, n) as unknown[]).concat(tail[k]) as CandlePage[K];
  return { ...tail, earlier: n ? held.earlier : tail.earlier, t: of("t"), o: of("o"), h: of("h"), l: of("l"), c: of("c"), base: of("base"), usdt: of("usdt"), trades: of("trades"), missing: of("missing"), mean: of("mean"), state: held.state.slice(0, n) + tail.state, tech: joined(part(held.tech, 0, n), n, tail.tech, tail.t.length) };
}

/**
 * An earlier page before what is held. The two have to touch: the first candle that is held says how many are missing before it, and that is exactly the distance
 * to the last one of the page. If it is not, one was lost or repeated, and the two are not joined.
 */
export function join(page: CandlePage, held: CandlePage): CandlePage {
  alike(page, held);
  if (!held.earlier) throw new Error("There is nothing before the first candle");
  const last = page.t[page.t.length - 1], distance = (held.t[0] - last) / STEP[held.timeframe] - 1;
  if (!page.t.length || distance !== held.missing[0]) throw new Error(`The pages do not touch: ${distance} missing, and ${held.missing[0]} were said`);
  const of = <K extends "t" | "o" | "h" | "l" | "c" | "base" | "usdt" | "trades" | "missing" | "mean">(k: K) => (page[k] as unknown[]).concat(held[k]) as CandlePage[K];
  return { ...held, earlier: page.earlier, t: of("t"), o: of("o"), h: of("h"), l: of("l"), c: of("c"), base: of("base"), usdt: of("usdt"), trades: of("trades"), missing: of("missing"), mean: of("mean"), state: page.state + held.state, tech: joined(page.tech, page.t.length, held.tech, held.t.length) };
}

/** The candles of a page that are before a moment. Two pages that are asked for at the same time can have some in common, because of the gaps: `join` still looks at how they touch. */
export function before(page: CandlePage, moment: number): CandlePage {
  let n = page.t.length;
  while (n > 0 && page.t[n - 1] >= moment) n--;
  if (n === page.t.length) return page;
  const of = <K extends (typeof LISTS)[number]>(k: K) => (page[k] as unknown[]).slice(0, n) as CandlePage[K];
  return { ...page, t: of("t"), o: of("o"), h: of("h"), l: of("l"), c: of("c"), base: of("base"), usdt: of("usdt"), trades: of("trades"), missing: of("missing"), mean: of("mean"), state: page.state.slice(0, n), tech: part(page.tech, 0, n) };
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

/** Whether the candles that were asked for again, or an earlier page, can be put with those that are held: their measures are of the same calculation (lib/technical.ts). If not, everything is brought again. */
export function fits(held: CandlePage, tail: CandlePage): boolean {
  let n = held.t.length;
  while (n > 0 && held.t[n - 1] >= tail.t[0]) n--;
  return !n || linked(part(held.tech, 0, n), tail.tech);
}
export const leads = (page: CandlePage, held: CandlePage) => !page.t.length || linked(page.tech, held.tech);

/**
 * Some candles of any date, asked for again, in the place of those that are held from the first one of them until `end` (not included; null, until the last one). The others stay, and so does the place of each one.
 * Null: they cannot be put there, because the candle after them or the measures are of something else. Then everything is brought again.
 */
export function patch(held: CandlePage, fresh: CandlePage, end: number | null): CandlePage | null {
  alike(fresh, held);
  const cut = fresh.t.findIndex((x) => x >= held.t[0]);
  if (cut < 0) return null;
  const from = fresh.t[cut], upTo = (x: number) => { let n = held.t.length; while (n > 0 && held.t[n - 1] >= x) n--; return n; };
  const a = upTo(from), z = end === null ? held.t.length : upTo(end), last = fresh.t[fresh.t.length - 1], step = STEP[held.timeframe];
  if (held.t[held.t.length - 1] > last && end === null) return null;
  if ((a && (from - held.t[a - 1]) / step - 1 !== fresh.missing[cut]) || (z < held.t.length && (held.t[z] - last) / step - 1 !== held.missing[z])) return null;
  const older = part(held.tech, 0, a), mine = part(fresh.tech, cut), later = part(held.tech, z), n = fresh.t.length - cut, m = held.t.length - z;
  if (fresh.tech.state !== held.tech.state || (a && !linked(older, mine)) || (m && !linked(mine, later))) return null;
  const of = <K extends (typeof LISTS)[number]>(k: K) => (held[k].slice(0, a) as unknown[]).concat(fresh[k].slice(cut), held[k].slice(z)) as CandlePage[K];
  return { ...held, t: of("t"), o: of("o"), h: of("h"), l: of("l"), c: of("c"), base: of("base"), usdt: of("usdt"), trades: of("trades"), missing: of("missing"), mean: of("mean"), state: held.state.slice(0, a) + fresh.state.slice(cut) + held.state.slice(z), tech: joined(joined(older, a, mine, n), a + n, later, m) };
}
