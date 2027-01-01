import { at, STEP } from "./candles.ts";
import type { CandlePage, Figures, Quote, Shift, Timeframe, Traded } from "./contract.ts";
import { lacking } from "./volume.ts";

/** What Market and the asset page say of a real price. Only confirmed candles of one series: no indicator, condition, zone nor signal, and nothing of the price of now. */
const DAY = 86400, iso = (t: number) => new Date(t * 1000).toISOString();
/** How many candles are needed for a change of 30 days, the close of the first one included. */
export const NEEDS: Record<Timeframe, number> = { "4h": 181, "1d": 31 };
const SPARK: Record<Timeframe, number> = { "4h": 42, "1d": 30 };

/** Added up as they are written, without going through a binary number. */
export function add(list: string[]): string {
  const d = Math.max(0, ...list.map((x) => (x.split(".")[1] ?? "").length)), n = list.reduce((a, x) => { const [w, r = ""] = x.split("."); return a + BigInt(w + r.padEnd(d, "0")); }, BigInt(0)), s = n.toString().padStart(d + 1, "0");
  return d ? `${s.slice(0, -d)}.${s.slice(-d)}` : s;
}

/** `last`: opening of the last confirmed candle, by the contract. Null if that candle is not in the page, or is not confirmed there. */
export function figures(p: CandlePage, last: number): Figures | null {
  const n = at(p.t, last), step = STEP[p.timeframe];
  if (n < 0 || p.state[n] !== "c") return null;
  const shift = (days: number): Shift => {
    const open = last - days * DAY, i = at(p.t, open), from = iso(open + step);
    if (i < 0) return { value: null, from, against: null, why: !p.earlier && open < p.t[0] ? "history" : "gap" };
    return p.state[i] === "c" ? { value: (Number(p.c[n]) / Number(p.c[i]) - 1) * 100, from, against: p.c[i], why: null } : { value: null, from, against: null, why: "unconfirmed" };
  };
  const many = DAY / step, all = Array.from({ length: many }, (_, k) => at(p.t, last - (many - 1 - k) * step)), whole = all.every((i) => i >= 0 && p.state[i] === "c");
  const traded = (days: number): Traded => {
    const missing = lacking(p, last, days), k = missing ? [] : Array.from({ length: (days * DAY) / step }, (_, j) => at(p.t, last - j * step));
    return missing ? { base: null, usdt: null, missing } : { base: add(k.map((i) => p.base[i])), usdt: add(k.map((i) => p.usdt[i])), missing };
  };
  return {
    d1: shift(1), d7: shift(7), d30: shift(30), day: whole ? { base: add(all.map((i) => p.base[i])), usdt: add(all.map((i) => p.usdt[i])) } : null, week: traded(7), month: traded(30),
    spark: Array.from({ length: SPARK[p.timeframe] }, (_, k) => { const i = at(p.t, last - (SPARK[p.timeframe] - 1 - k) * step); return i < 0 || p.state[i] !== "c" ? null : Number(p.c[i]); }),
  };
}

/** A price that can be shown as the last confirmed one. `waiting` is normal: from the close of a candle until the next download. */
export const usable = (q: Pick<Quote, "state">) => q.state === "current" || q.state === "waiting";

export type Color = "cambio24" | "cambio7" | "cambio30";
export type Sort = "activo" | "precio" | Color | "volumen" | "volumen7" | "volumen30" | "datos";
export const COLORS: readonly Color[] = ["cambio24", "cambio7", "cambio30"], SORTS: readonly Sort[] = ["activo", "precio", "cambio24", "cambio7", "cambio30", "volumen", "volumen7", "volumen30", "datos"];
export const STATES = { "": "Todos", aldia: "Al día", espera: "Falta confirmar", atrasado: "Atrasados" } as const;
export const shiftOf = (q: Quote, c: Color): Shift | null => (q.figures ? { cambio24: q.figures.d1, cambio7: q.figures.d7, cambio30: q.figures.d30 }[c] : null);

/** What of the address of Market is used here. What it says of condition, signals or volume against its mean is of the demonstration, and is left alone. */
export interface View { vista: "mapa" | "tabla"; marco: Timeframe; color: Color; orden: Sort; dir: "asc" | "desc"; buscar: string; datos: keyof typeof STATES }
const RANK = ["current", "waiting", "old", "no data", "clock"];
function worth(q: Quote, by: Sort): number | string | null {
  const now = <T,>(x: T) => (usable(q) ? x : null);
  switch (by) {
    case "activo": return q.pair;
    case "precio": return now(q.close === null ? null : Number(q.close));
    case "cambio24": case "cambio7": case "cambio30": return now(shiftOf(q, by)?.value ?? null);
    case "volumen": return now(q.figures?.day ? Number(q.figures.day.usdt) : null);
    case "volumen7": return now(q.figures?.week.usdt ? Number(q.figures.week.usdt) : null);
    case "volumen30": return now(q.figures?.month.usdt ? Number(q.figures.month.usdt) : null);
    case "datos": return RANK.indexOf(q.state);
  }
}
/** Without a figure, always at the end. A tie, by name. An order, and not a recommendation. */
export function ordered(all: Quote[], x: View, called: (pair: string, text: string) => boolean): Quote[] {
  const [by, way] = x.vista === "mapa" ? [x.color, -1] : [x.orden, x.dir === "asc" ? 1 : -1];
  return all.filter((q) => called(q.pair, x.buscar) && (!x.datos || { aldia: q.state === "current", espera: q.state === "waiting", atrasado: !usable(q) }[x.datos])).map((q) => ({ q, v: worth(q, by) })).sort((a, b) => {
    if (a.v === null || b.v === null) return a.v === b.v ? a.q.pair.localeCompare(b.q.pair) : a.v === null ? 1 : -1;
    return (typeof a.v === "string" ? a.v.localeCompare(String(b.v)) : a.v - Number(b.v)) * way || a.q.pair.localeCompare(b.q.pair);
  }).map((y) => y.q);
}
