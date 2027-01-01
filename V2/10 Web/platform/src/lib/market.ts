import type { Condition, MarketAsset, MarketSide, Move, Side, Timeframe } from "./contract";

/** A signal is valid only when the engine says `issued` (V2_3_SIGNALS.md). One that is recorded and cannot be verified now is another thing, and never counts as one in force. */
export const valid = (s: { state: string }) => s.state === "issued";
export const doubtful = (s: { state: string }) => s.state === "not verified now";

/** The common name of each asset, only to be able to search it. The list of the 29 is of Build (V2_1_ASSET_LIST.md), and comes from the backend. */
export const NAME: Record<string, string> = {
  ADA: "Cardano", AVAX: "Avalanche", BCH: "Bitcoin Cash", BNB: "BNB", BTC: "Bitcoin", DASH: "Dash", DOGE: "Dogecoin", DOT: "Polkadot", ETC: "Ethereum Classic", ETH: "Ethereum",
  FET: "Fetch.ai", FIL: "Filecoin", HBAR: "Hedera", LINK: "Chainlink", LTC: "Litecoin", NEAR: "NEAR Protocol", PEPE: "Pepe", RUNE: "THORChain", SHIB: "Shiba Inu", SOL: "Solana",
  SUSHI: "SushiSwap", TAO: "Bittensor", TRX: "TRON", TWT: "Trust Wallet", UNI: "Uniswap", WOO: "WOO", XLM: "Stellar", XMR: "Monero", XRP: "XRP",
};

export const VIEWS = ["mapa", "tabla", "tecnica"] as const, COLORS = ["cambio24", "cambio7", "cambio30", "condicion", "volumen"] as const;
export const SORTS = ["activo", "precio", "cambio24", "cambio7", "cambio30", "condicion4h", "condicion1d", "volumen", "volumen7", "volumen30", "rsi", "sma20", "sma50", "atr", "max52", "soporte", "resistencia", "senal", "datos"] as const;
export const FILTER = {
  condicion: { "": "Todas", alza: "Al alza", lateral: "Lateral", indeterminada: "Indeterminada", baja: "A la baja", sin: "Sin lectura al día" },
  senal: { "": "Todas", alcista: "Alcista vigente", bajista: "Bajista vigente", sinverificar: "Registrada, sin verificar", ninguna: "Sin señal en 5 días" },
  volumen: { "": "Todo", alto: "Alto", ordinario: "Ordinario" },
  datos: { "": "Todos", aldia: "Al día", espera: "Por leer o por confirmar", atrasado: "Atrasados" },
} as const;
export type View = (typeof VIEWS)[number];
export type Color = (typeof COLORS)[number];
export type Sort = (typeof SORTS)[number];
export interface Query { vista: View; marco: Timeframe; color: Color; orden: Sort; dir: "asc" | "desc"; buscar: string; condicion: keyof typeof FILTER.condicion; senal: keyof typeof FILTER.senal; volumen: keyof typeof FILTER.volumen; datos: keyof typeof FILTER.datos }
export const START: Query = { vista: "mapa", marco: "4h", color: "cambio24", orden: "activo", dir: "asc", buscar: "", condicion: "", senal: "", volumen: "", datos: "" };

/** The address is written by anybody: each value against its closed list. Anything else is the initial one. */
export function read(q: { get(k: string): string | null }): Query {
  const one = <T extends string>(k: keyof Query, list: readonly T[]) => (list.includes(q.get(k) as T) ? (q.get(k) as T) : (START[k] as T)), keys = <T extends object>(x: T) => Object.keys(x) as (keyof T & string)[];
  return {
    vista: one("vista", VIEWS), marco: one("marco", ["4h", "1d"] as const), color: one("color", COLORS), orden: one("orden", SORTS), dir: one("dir", ["asc", "desc"] as const), buscar: (q.get("buscar") ?? "").slice(0, 40),
    condicion: one("condicion", keys(FILTER.condicion)), senal: one("senal", keys(FILTER.senal)), volumen: one("volumen", keys(FILTER.volumen)), datos: one("datos", keys(FILTER.datos)),
  };
}
export const write = (x: Query) => new URLSearchParams((Object.keys(START) as (keyof Query)[]).filter((k) => x[k] !== START[k]).map((k) => [k, x[k]])).toString();
export const filtered = (x: Query) => (["buscar", "condicion", "senal", "volumen", "datos"] as const).filter((k) => x[k] !== "").length;

const plain = (x: string) => x.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase().trim();
const WORD: Record<Condition, keyof typeof FILTER.condicion> = { rising: "alza", ranging: "lateral", indeterminate: "indeterminada", falling: "baja" };
const SIDES: Record<Side, string> = { bullish: "alcista", bearish: "bajista" };
export const fresh = (s: MarketSide) => s.state === "current";

/** By its symbol, its pair or its common name. */
export const called = (pair: string, text: string) => { const base = pair.replace(/USDT$/, ""), t = plain(text); return !t || [base, pair, `${base}/USDT`, NAME[base] ?? ""].some((n) => plain(n).includes(t)); };
/** The filters, one after another. A figure that is not up to date answers for nothing: it is found by the state of its data, by its signal or by its name. */
export function match(a: MarketAsset, x: Query): boolean {
  const s = a.sides[x.marco], on = fresh(s);
  if (!called(a.pair, x.buscar)) return false;
  if (x.condicion && (on && s.condition ? WORD[s.condition] : "sin") !== x.condicion) return false;
  if (x.senal && !(x.senal === "ninguna" ? s.signals.length === 0 : x.senal === "sinverificar" ? s.signals.some(doubtful) : s.signals.some((g) => valid(g) && SIDES[g.side] === x.senal))) return false;
  if (x.volumen && !(on && s.volumeHigh === (x.volumen === "alto"))) return false;
  if (x.datos && (on ? "aldia" : s.state.startsWith("old") ? "atrasado" : "espera") !== x.datos) return false;
  return true;
}

const RANK: Record<Condition, number> = { rising: 3, ranging: 2, indeterminate: 1, falling: 0 }, STATE = ["current", "waiting", "no definitive reading", "old", "old, only its date"];
const away = (z: MarketSide["support"]) => (z ? Math.abs(z.away) : null);
/** What a column is ordered by. Null: there is no figure that is up to date. */
export function worth(a: MarketAsset, by: Sort, tf: Timeframe): number | string | null {
  const s = a.sides[tf], now = <T,>(v: T, of = s) => (fresh(of) ? v : null), cond = (k: Timeframe) => { const o = a.sides[k]; return fresh(o) && o.condition ? RANK[o.condition] : null; };
  switch (by) {
    case "activo": case "volumen7": case "volumen30": case "rsi": case "sma20": case "sma50": case "atr": case "max52": return a.pair;      // those are of other tables
    case "precio": return now(s.close);
    case "cambio24": return now(s.moves.d1.value);
    case "cambio7": return now(s.moves.d7.value);
    case "cambio30": return now(s.moves.d30.value);
    case "condicion4h": return cond("4h");
    case "condicion1d": return cond("1d");
    case "volumen": return now(s.volumeRatio);
    case "soporte": return now(away(s.support));
    case "resistencia": return now(away(s.resistance));
    case "senal": return s.signals.find(valid)?.published ?? null;
    case "datos": return STATE.indexOf(s.state);
  }
}
/** Without a figure, always at the end, in one direction and in the other. A tie, by name. It is an order, and not a recommendation. */
export function sorted(list: MarketAsset[], by: Sort, dir: "asc" | "desc", tf: Timeframe): MarketAsset[] {
  const way = dir === "asc" ? 1 : -1;
  return list.map((a) => ({ a, v: worth(a, by, tf) })).sort((x, y) => {
    if (x.v === null || y.v === null) return x.v === y.v ? x.a.pair.localeCompare(y.a.pair) : x.v === null ? 1 : -1;
    return (typeof x.v === "string" ? x.v.localeCompare(String(y.v)) : x.v - Number(y.v)) * way || x.a.pair.localeCompare(y.a.pair);
  }).map((x) => x.a);
}
/** What Market shows, in its order: the map by its colour, the table by its column. The asset page goes forwards and backwards in it. */
export function listed(all: MarketAsset[], x: Query): MarketAsset[] {
  const some = all.filter((a) => match(a, x));
  return x.vista === "mapa" ? sorted(some, BY_COLOR[x.color](x.marco), "desc", x.marco) : sorted(some, x.orden, x.dir, x.marco);
}
/** The page of an asset. `m`: how Market was, to go back to it. */
export const pageOf = (pair: string, m = "") => `/activo?activo=${pair}${m ? `&m=${encodeURIComponent(m)}` : ""}`;
export const move = (s: MarketSide, c: Color): Move | null => (c === "cambio24" ? s.moves.d1 : c === "cambio7" ? s.moves.d7 : c === "cambio30" ? s.moves.d30 : null);
export const BY_COLOR: Record<Color, (tf: Timeframe) => Sort> = { cambio24: () => "cambio24", cambio7: () => "cambio7", cambio30: () => "cambio30", condicion: (tf) => (tf === "4h" ? "condicion4h" : "condicion1d"), volumen: () => "volumen" };
