import type { Condition, DataState, Side } from "./contract";

/** R1: two decimals from 1,000 on; five significant figures below. */
export function price(x: number | null | undefined): string {
  if (x === null || x === undefined) return "—";
  if (Math.abs(x) >= 1000) return x.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  if (x === 0) return "0";
  const d = Math.max(0, 4 - Math.floor(Math.log10(Math.abs(x))));
  return x.toFixed(Math.min(d, 12));
}
/** R2: one decimal, in thousands, millions or billions. */
export function amount(x: number | null | undefined): string {
  if (x === null || x === undefined) return "—";
  for (const [n, s] of [[1e12, " B"], [1e9, " mil M"], [1e6, " M"], [1e3, " mil"]] as const) if (Math.abs(x) >= n) return (x / n).toFixed(1) + s;
  return x.toFixed(1);
}
/** R3: two decimals, cut and never rounded up: 1.499 is not 1.50, which is the limit of the rule. */
export const ratio = (x: number | null | undefined) => (x === null || x === undefined ? "—" : (Math.floor(x * 100 + 1e-9) / 100).toFixed(2) + "×");
/** The sign of what is read: a change that is written 0.0% has none. */
export const signOf = (x: number, d = 1) => Math.sign(Number(x.toFixed(d)));
export const percent = (x: number | null | undefined, d = 1) => (x === null || x === undefined ? "—" : `${["−", "", "+"][signOf(x, d) + 1]}${Math.abs(x).toFixed(d)}%`);

const ZONE = "America/Costa_Rica";
const f = (o: Intl.DateTimeFormatOptions, zone: string) => new Intl.DateTimeFormat("es-CR", { timeZone: zone, hourCycle: "h23", ...o });
const day = (zone: string, year: boolean) => f({ day: "2-digit", month: "short", ...(year ? { year: "numeric" } : {}) }, zone);
const hour = (zone: string) => f({ hour: "2-digit", minute: "2-digit" }, zone);
const clean = (s: string) => s.replace(/\./g, "").replace(/ de /g, " ").replace(/-/g, " ");
export const date = (x: string | number | Date, year = true, zone = ZONE) => clean(day(zone, year).format(new Date(x)));
export const time = (x: string | number | Date, zone = ZONE) => hour(zone).format(new Date(x));
/** With its seconds, in Costa Rica: for what changes by the second. */
export const seconds = (x: string) => f({ hour: "2-digit", minute: "2-digit", second: "2-digit" }, ZONE).format(new Date(x));
/** Costa Rica, and UTC beside it. */
export const when = (x: string | null, utc = false) => (x ? `${date(x, false)}, ${time(x)}${utc ? ` (${time(x, "UTC")} UTC)` : ""}` : "—");

export const base = (pair: string) => pair.replace(/USDT$/, "");
export const CONDITION: Record<Condition, string> = { rising: "Al alza", falling: "A la baja", ranging: "Lateral", indeterminate: "Indeterminada" };
export const SIDE: Record<Side, string> = { bullish: "Alcista", bearish: "Bajista" };
export const STATE: Record<string, string> = { issued: "Emitida", "not verified now": "Registrada", silenced: "Silenciada", withdrawn: "Retirada" };
export const VERIFICATION: Record<string, string> = { verified: "Verificada", "verified in part": "Verificada en parte", "not verified now": "No verificada ahora" };
export const DATA: Record<DataState, string> = { current: "Al día", waiting: "Espera lectura", old: "Atrasada", "old, only its date": "Vieja", "no definitive reading": "Sin lectura definitiva" };
export const UNREAD: Record<string, string> = { "second read": "hay velas sin confirmar", structure: "la estructura no está calculada", signals: "las señales no están calculadas", clock: "el reloj no coincide con la última corrida" };
export const CONTEXT: Record<string, string> = { agree: "De acuerdo", disagree: "En desacuerdo", "no daily direction": "Sin dirección diaria", unavailable: "No disponible" };

const PART: Record<string, [string, string]> = {
  candles: ["sus velas", "Sus velas se corrigieron o perdieron su segunda lectura, y no se ha vuelto a calcular."],
  "daily context": ["el contexto de 1 día", "Su contexto de 1 día se apoya en velas diarias que se corrigieron o perdieron su segunda lectura."],
  volume: ["el aviso de volumen", "Su aviso de volumen se apoya en velas diarias que se corrigieron o perdieron su segunda lectura."],
};
/** Which part is not verified, as the producer says it (`doubt`). A part that is not in the list, or none at all, is told as it is. */
export function unverified(s: { verification: string; doubt: string | null }): { parts: string; why: string } | null {
  if (s.verification === "verified") return null;
  const all = (s.doubt ?? "").split(",").map((x) => x.trim()).filter(Boolean), known = all.filter((x) => PART[x]);
  if (!known.length || known.length < all.length) return { parts: "el productor no dice qué parte", why: "El productor no dice qué parte falta." };
  return { parts: known.map((x) => PART[x][0]).join(" y "), why: known.map((x) => PART[x][1]).join(" ") };
}
/** Why the daily context has its label, only with the words that the engine uses. */
export function dailyReason(x: string | null): string | null {
  const fixed: Record<string, string> = { "daily candle not confirmed": "Esa vela diaria no estaba confirmada", "daily candle missing": "Falta esa vela diaria", "fewer than 150 earlier daily candles": "Había menos de 150 velas diarias anteriores", "signals on both sides": "Ese día dio señales de los dos lados", "daily candles not verified now": "Sus velas diarias no se pueden verificar ahora", "bullish signal": "Ese día dio una señal alcista", "bearish signal": "Ese día dio una señal bajista" };
  if (!x) return null;
  const m = /^(rising|falling|ranging|indeterminate), no new signal$/.exec(x);
  return m ? `Ese día cerró ${{ rising: "al alza", falling: "a la baja", ranging: "lateral", indeterminate: "sin dirección clara" }[m[1] as Condition]}` : (fixed[x] ?? null);
}

/**
 * What the producer says today of the daily context of a 4h signal, and nothing that it does not say. That a daily candle had closed proves neither that it was available
 * nor that it was verified. `web.signals` gives the context as it is today, not what was confirmed at the publication, so "then" is never claimed.
 */
export function contextOf(s: { verification: string; doubt: string | null; daily_context: string | null; daily_reason: string | null }): { available: boolean; verified: boolean; said: string } {
  const name = s.daily_context === "unavailable" ? undefined : CONTEXT[s.daily_context ?? ""], why = dailyReason(s.daily_reason);
  if (!name) return { available: false, verified: false, said: `El motor no da ese contexto por disponible${why ? `: ${why[0].toLowerCase()}${why.slice(1)}` : ""}.` };
  const doubt = (s.doubt ?? "").split(",").map((x) => x.trim()), verified = s.verification === "verified" || (s.verification === "verified in part" && doubt.every((x) => x === "volume"));
  return { available: true, verified, said: `Contexto según el motor: ${name.toLowerCase()}. ${verified ? "Hoy consta verificado." : "Hoy no consta verificado."}` };
}
