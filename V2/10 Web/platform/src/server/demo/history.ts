import "server-only";
import { promises as fs } from "node:fs";
import path from "node:path";
import { promisify } from "node:util";
import { gunzip } from "node:zlib";
import type { Measures, Timeframe } from "@/lib/contract";
import { tipOf } from "@/lib/technical";
import { type Digest, digest, olderThan, print, whole } from "../digest";
import type { CandleRow, Candles, CoverageRow, IndicatorRow, PriceRow, StatusRow } from "../prices";

/**
 * SYNTHETIC. It answers as the four functions of `prices.sql`, with invented candles, so that the page is used with a history as long as the real one.
 * From June 2025 on they were made by `scripts/make_demo.py` and read through the functions of Build. Before that, they are invented here, always the same ones,
 * back to the date on which each asset begins. `scripts/check_prices.py` puts them in a disposable PostgreSQL and compares it with what is answered here.
 */
interface Column { t: number[]; o: string[]; h: string[]; l: string[]; c: string[]; b: string[]; q: string[]; n: number[]; f: string; m: (number | null)[] }
const DIR = path.join(process.cwd(), "src/server/demo/data/prices"), STEP: Record<Timeframe, number> = { "4h": 14400, "1d": 86400 }, DAY = 86400, FOUR = 14400;

/** First 4h candle of each asset at Binance. Public dates; the prices are not. */
const BEGINS: Record<string, string> = {
  ADA: "2018-04-17T04", AVAX: "2020-09-22T04", BCH: "2019-11-28T08", BNB: "2017-11-06T00", BTC: "2017-08-17T04", DASH: "2019-03-28T04", DOGE: "2019-07-05T12", DOT: "2020-08-18T20", ETC: "2018-06-12T00", ETH: "2017-08-17T04",
  FET: "2019-02-28T08", FIL: "2020-10-15T16", HBAR: "2019-09-29T04", LINK: "2019-01-16T08", LTC: "2017-12-13T00", NEAR: "2020-10-14T04", PEPE: "2023-05-05T16", RUNE: "2020-09-04T04", SHIB: "2021-05-10T08", SOL: "2020-08-11T04",
  SUSHI: "2020-09-01T08", TAO: "2024-04-11T12", TRX: "2018-06-11T08", TWT: "2021-01-27T08", UNI: "2020-09-17T00", WOO: "2022-02-08T04", XLM: "2018-05-31T08", XMR: "2020-02-03T08", XRP: "2018-05-04T08",
};
/** Invented gaps of 4h: opening of the first candle that is missing, and how many. */
const HOLES: [number, number][] = ([["2018-02-08T04", 7], ["2018-06-26T04", 2], ["2019-05-15T04", 2], ["2020-02-19T12", 1], ["2021-04-25T04", 1], ["2023-03-24T12", 1]] as const).map(([d, n]) => [Date.parse(`${d}:00:00Z`) / 1000, n]);
const begins = (pair: string) => Date.parse(`${BEGINS[pair.replace("USDT", "")]}:00:00Z`) / 1000;
const hole = (t: number) => HOLES.some(([a, n]) => t >= a && t < a + n * FOUR);

/** Numbers that seem to be drawn by lot, and are always the same for an asset. */
function lot(seed: string) {
  let a = [...seed].reduce((x, c) => Math.imul(x ^ c.charCodeAt(0), 16777619), 2166136261) >>> 0;
  const one = () => { a = (a + 0x6d2b79f5) | 0; let x = Math.imul(a ^ (a >>> 15), 1 | a); x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x; return ((x ^ (x >>> 14)) >>> 0) / 4294967296; };
  return () => Math.sqrt(-2 * Math.log(1 - one())) * Math.cos(2 * Math.PI * one());
}

function invent(pair: string, held: Record<Timeframe, Column>): Record<Timeframe, Column> {
  const g = lot(pair), four = held["4h"], end = four.t[0], start = begins(pair), n = (end - start) / FOUR, top = Number(four.o[0]), digits = Math.max(2, 5 - Math.floor(Math.log10(top))), usual = four.b.slice(0, 60).reduce((s, x) => s + Number(x), 0) / 60;
  const o: number[] = new Array(n), h = [...o], l = [...o], c = [...o], v = [...o];
  let x = Math.log(top), close = top;
  for (let i = n - 1; i >= 0; i--) {                                       // backwards, so that it ends exactly where the other begins
    const years = (end - (start + i * FOUR)) / (365.25 * DAY), aim = Math.log(top) - 0.28 * years + 0.9 * Math.sin((years * 2 * Math.PI) / 3.7);
    x += (aim - x) * 0.004 + g() * 0.014;
    const open = Number(Math.exp(x).toFixed(digits));
    o[i] = open; c[i] = close; h[i] = Math.max(open, close) * (1 + Math.abs(g()) * 0.006); l[i] = Math.min(open, close) * (1 - Math.abs(g()) * 0.006); v[i] = usual * Math.exp(g() * 0.35);
    close = open;
  }
  const empty = (): Column => ({ t: [], o: [], h: [], l: [], c: [], b: [], q: [], n: [], f: "", m: [] }), a = empty(), d = empty(), p = (y: number) => y.toFixed(digits);
  let day: { t: number; o: number; h: number; l: number; c: number; b: number; q: number; n: number } | null = null;
  const put = (z: Column, k: NonNullable<typeof day>) => { z.t.push(k.t); z.o.push(p(k.o)); z.h.push(p(k.h)); z.l.push(p(k.l)); z.c.push(p(k.c)); z.b.push(k.b.toFixed(4)); z.q.push(k.q.toFixed(2)); z.n.push(k.n); z.f += "c"; z.m.push(null); };
  for (let i = 0; i < n; i++) {
    const t = start + i * FOUR;
    if (hole(t)) continue;
    const k = { t, o: o[i], h: Math.max(Number(p(h[i])), o[i], c[i]), l: Math.min(Number(p(l[i])), o[i], c[i]), c: c[i], b: v[i], q: v[i] * ((o[i] + c[i]) / 2), n: 400 + Math.round(Math.abs(g()) * 900) };
    put(a, k);
    const D = Math.floor(t / DAY) * DAY;
    if (day && day.t === D) { day.h = Math.max(day.h, k.h); day.l = Math.min(day.l, k.l); day.c = k.c; day.b += k.b; day.q += k.q; day.n += k.n; } else { if (day) put(d, day); day = { ...k, t: D }; }
  }
  if (day) put(d, day);
  const whole = (older: Column, newer: Column): Column => {
    const z = { t: older.t.concat(newer.t), o: older.o.concat(newer.o), h: older.h.concat(newer.h), l: older.l.concat(newer.l), c: older.c.concat(newer.c), b: older.b.concat(newer.b), q: older.q.concat(newer.q), n: older.n.concat(newer.n), f: older.f + newer.f, m: older.m.concat(newer.m) };
    let sum = 0;
    z.b.forEach((b, i) => { if (i >= 20 && z.m[i] === null && z.f[i] === "c" && i < older.t.length + 20) z.m[i] = Number((sum / 20).toPrecision(6)); sum += Number(b) - (i >= 20 ? Number(z.b[i - 20]) : 0); });
    return z;
  };
  return { "4h": whole(a, four), "1d": whole(d, held["1d"]) };
}

const kept = new Map<string, Promise<unknown>>();
const once = <T,>(key: string, make: () => Promise<T>) => { let x = kept.get(key); if (!x) { x = make(); x.catch(() => kept.delete(key)); kept.set(key, x); } return x as Promise<T>; };
const unzip = promisify(gunzip);
const columns = (pair: string) => once(pair, async () => invent(pair, JSON.parse((await unzip(await fs.readFile(path.join(DIR, `${pair}.json.gz`)))).toString("utf-8"))));
/** The measures of the last candles of each invented series: calculated by the code of Build, and read through `indicators.sql` (scripts/make_technical.py). Before `from` there are none. */
const NAMES = ["sma_20", "sma_50", "ema_20", "ema_50", "rsi_14", "macd", "macd_signal", "atr_14", "close_vs_high_52w"] as const;
interface Measured { from: number; v: Record<(typeof NAMES)[number], (number | null)[]> }
const technical = (pair: string) => once(`technical ${pair}`, async () => JSON.parse((await unzip(await fs.readFile(path.join(DIR, "../technical", `${pair}.json.gz`)))).toString("utf-8")) as Record<Timeframe, Measured>);
const last = () => once("now", async () => JSON.parse(await fs.readFile(path.join(DIR, "now.json"), "utf-8")) as { status: StatusRow; prices: PriceRow[] });
const iso = (t: number) => new Date(t * 1000).toISOString(), WORD: Record<string, string> = { c: "confirmed", p: "pending", d: "disputed" };
const contract = async (pair: string) => (await last()).prices.find((r) => r.pair === pair)?.market;

/** What the older part adds to a series, without making it. */
export function added(pair: string, tf: Timeframe, from: number): { first: number; total: number; gaps: { from: string; to: string; missing: number }[] } {
  const start = begins(pair), n = tf === "1d" ? (from - Math.floor(start / DAY) * DAY) / DAY : (from - start) / FOUR, mine = tf === "1d" ? [] : HOLES.filter(([t]) => t > start && t < from);
  return { first: tf === "1d" ? Math.floor(start / DAY) * DAY : start, total: n - mine.reduce((s, [, k]) => s + k, 0), gaps: mine.map(([t, k]) => ({ from: iso(t), to: iso(t + (k - 1) * FOUR), missing: k })) };
}

/** There is no installation here, and they are never calculated again. */
export const BY = "demo";

/** As web.price_candles: before a moment, at most so many, the oldest first. Anything that is not right, no rows. */
export async function candles(pair: string, tf: Timeframe, before: string | null, count: number): Promise<Candles> {
  const nothing: Candles = { rows: [], tech: { state: "ok", by: BY, rows: [], older: { n: 0, sum: "0" } } };
  if (!Number.isInteger(count) || count < 1 || count > 1000) return nothing;
  const market = await contract(pair);
  if (!market || !(tf in STEP)) return nothing;
  const z = (await columns(pair))[tf], y = (await technical(pair))[tf], limit = before === null ? Infinity : Date.parse(before) / 1000;
  let end = z.t.length;
  while (end > 0 && z.t[end - 1] >= limit) end--;
  const start = Math.max(0, end - count);
  const at = (i: number) => (z.t[i] >= y.from ? i - z.t.length + y.v.sma_20.length : -1);      // they are the last ones of the series
  const tech = z.t.slice(start, end).map((t, k): IndicatorRow => {
    const j = z.f[start + k] === "c" ? at(start + k) : -1, v = Object.fromEntries(NAMES.map((n) => [n, j < 0 ? null : y.v[n][j]])) as Record<(typeof NAMES)[number], number | null>;
    return { pair, market, timeframe: tf, open_time: iso(t), earlier: start > 0, formulas: j < 0 ? null : 1, ...v };
  });
  const rows = z.t.slice(start, end).map((t, k): CandleRow => {
    const i = start + k;
    return { pair, market, timeframe: tf, open_time: iso(t), close_time: iso(t + STEP[tf]), open: z.o[i], high: z.h[i], low: z.l[i], close: z.c[i], volume_base: z.b[i], volume_usdt: z.q[i], trades: z.n[i],
      confirmation: WORD[z.f[i]], missing_before: i ? (t - z.t[i - 1]) / STEP[tf] - 1 : 0, earlier: start > 0, volume_mean: z.m[i] };
  });
  return { rows, tech: { state: "ok", by: BY, rows: tech, older: start ? olderThan(await series(pair, tf), z.t.slice(start, end), tech.map(print))! : { n: 0, sum: "0" } } };
}
/** The whole series, once: here nothing is calculated again. */
const series = (pair: string, tf: Timeframe): Promise<Digest> => once(`digest ${pair} ${tf}`, async () => {
  const z = (await columns(pair))[tf], y = (await technical(pair))[tf], first = z.t.length - y.v.sma_20.length;
  return digest(z.t, z.t.map((t, i) => { const j = z.f[i] === "c" && t >= y.from ? i - first : -1; return j < 0 ? null : print({ formulas: 1, ...Object.fromEntries(NAMES.map((n) => [n, y.v[n][j]])) } as unknown as IndicatorRow); }));
});
export const measures = async (pair: string, tf: Timeframe): Promise<Measures> => ({ state: "ok", by: BY, total: whole(await series(pair, tf)) });
export const tip = async (pair: string, tf: Timeframe, count: number) => tipOf(BY, (await series(pair, tf)).rev.slice(-count));
export const prices = async (pair: string | null) => (await last()).prices.filter((r) => pair === null || r.pair === pair);
export const status = async () => [(await last()).status];
/** As web.price_coverage. */
export async function coverage(pair: string): Promise<CoverageRow[]> {
  const all = await columns(pair);
  return (["4h", "1d"] as const).flatMap((tf): CoverageRow[] => {
    const t = all[tf].t, holes = t.flatMap((x, i) => { const n = i ? (x - t[i - 1]) / STEP[tf] - 1 : 0; return n > 0 ? [{ gap_from: iso(t[i - 1] + STEP[tf]), gap_until: iso(x), gap_candles: n }] : []; });
    const row = { pair, timeframe: tf, candles: t.length, missing: holes.reduce((s, x) => s + x.gap_candles, 0), first_open: iso(t[0]), last_open: iso(t[t.length - 1]) };
    return holes.length ? holes.map((x) => ({ ...row, ...x })) : [{ ...row, gap_from: null, gap_until: null, gap_candles: null }];
  });
}
