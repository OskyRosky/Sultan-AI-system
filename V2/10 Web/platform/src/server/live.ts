import type { Forming, Timeframe } from "../lib/contract.ts";
import type { Memory } from "./live-rest.ts";

/**
 * The price of now and the candle in progress, asked to Binance. **Provisional**: it is the only figure that does not come from PostgreSQL. It is written nowhere, neither in the database nor in a file,
 * and no indicator, zone, condition or signal uses it. The rules are those of MARKET_DATA/PRICE_CONTRACT.md, "Price of now and candle in progress".
 *
 * **If a question fails, there is no price of now**, for whatever reason: the one that was there is thrown away, and it does not wait to be old. It comes back with the next good answer.
 * While Binance has asked for a rest, there is none for any asset, also if it was another web that was told, and also if the web is closed and opened.
 *
 * Who asks and what time it is come from outside, so that the demonstration and the tests go through this same door without asking Binance.
 */
export const KEEP = 10000, WAIT = 3000, TOGETHER = 5, IN_A_MINUTE = 300, REST = 60000, OLD = 60000;
const STEP: Record<Timeframe, number> = { "4h": 14400000, "1d": 86400000 }, FIGURE = /^\d+(\.\d+)?$/;
/** The only two addresses. Neither another one as a spare, nor a redirection. */
const PLACE: Record<string, string> = { spot: "https://api.binance.com/api/v3/klines", perpetual: "https://fapi.binance.com/fapi/v1/klines" };

export type Ask = (url: string, init: { method: "GET"; cache: "no-store"; redirect: "error"; signal: AbortSignal }) => Promise<Response>;
export interface Clock { /** The hour, in milliseconds. */ now: () => number; /** A count that never goes back. */ tick: () => number }
interface Good { candle: Omit<Forming, "age" | "left">; now: number; tick: number }
interface Kept { now: number; tick: number; good: Good | null; flying: Promise<void> | null }

/** An answer of Binance, or null if it is not exactly the candle that is open now. Nothing is corrected. */
export function formed(body: unknown, pair: string, market: string, timeframe: Timeframe, now: number): Omit<Forming, "age" | "left"> | null {
  const k = Array.isArray(body) && body.length === 1 ? (body[0] as unknown) : null, step = STEP[timeframe], start = Math.floor(now / step) * step;
  if (!Array.isArray(k) || k.length < 9 || k[0] !== start || k[6] !== start + step - 1) return null;
  const figures = [1, 2, 3, 4, 5, 7].map((i) => k[i] as unknown);
  if (!figures.every((x): x is string => typeof x === "string" && x.length < 40 && FIGURE.test(x)) || !Number.isInteger(k[8]) || (k[8] as number) < 0) return null;
  const [o, h, l, c, base, usdt] = figures as string[];
  if (!(Number(l) > 0) || Number(l) > Math.min(Number(o), Number(c)) || Number(h) < Math.max(Number(o), Number(c))) return null;
  return { pair, market, timeframe, t: start / 1000, o, h, l, c, base, usdt, trades: k[8] as number, at: new Date(now).toISOString() };
}

export class Live {
  private kept = new Map<string, Kept>(); private asked: number[] = []; private until = -Infinity; private going = 0; private line: (() => void)[] = []; private said = "";
  private readonly ask: Ask; private readonly clock: Clock; private readonly memory: Memory | null; private known = new Set<string>();
  constructor(ask: Ask, clock: Clock, memory: Memory | null = null) { this.ask = ask; this.clock = clock; this.memory = memory; }

  private get resting() { return this.clock.tick() < this.until; }
  /** What any other web, or this one before being closed, was told. Each one is counted once, and none makes another one shorter. If the clock has gone back since then, the whole rest is counted again. */
  private async recall() {
    const all = (await this.memory?.read().catch(() => null)) ?? [], now = this.clock.now();
    for (const x of all) {
      const name = `${x.at}-${x.until}`;
      if (this.known.has(name)) continue;
      this.known.add(name);
      const left = now < x.at ? x.until - x.at : x.until - now;
      if (left > 0) { this.until = Math.max(this.until, this.clock.tick() + left); this.tell("it had asked for a rest, that has not ended"); }
    }
  }

  /** How long ago, by the clock or by the count, whichever says more: one of them stops while the computer sleeps. If the clock goes back, nobody knows. */
  private since(x: { now: number; tick: number }) { const d = this.clock.now() - x.now; return d < 0 ? Infinity : Math.max(d, this.clock.tick() - x.tick); }

  /** The candle in progress, or null: "no disponible". Everybody who asks for the same one within ten seconds gets the same answer, and with one question. */
  async get(pair: string, market: string, timeframe: Timeframe): Promise<Forming | null> {
    if (!/^[A-Z0-9]{2,12}USDT$/.test(pair) || !(market in PLACE)) return null;
    const key = `${market} ${pair} ${timeframe}`;
    let k = this.kept.get(key);
    if (!k) this.kept.set(key, (k = { now: 0, tick: -Infinity, good: null, flying: null }));
    if (!k.flying && this.since(k) >= KEEP && !this.resting) { const mine = k; mine.flying = this.bring(mine, pair, market, timeframe).finally(() => { mine.flying = null; }); }
    if (k.flying) await k.flying;
    await this.recall();                                                    // another web may have been told to rest since then: what is kept here is not given either
    if (this.resting) return null;
    const g = k.good, now = this.clock.now(), step = STEP[timeframe];
    if (!g) return null;
    const age = this.since(g), left = g.candle.t * 1000 + step - now;
    if (age > OLD || left <= 0 || left > step) { k.good = null; return null; }      // too old, or its candle has closed: it is not in progress any more, and it is not a closed one either
    return { ...g.candle, age, left };
  }

  private async bring(k: Kept, pair: string, market: string, timeframe: Timeframe) {
    if (this.going >= TOGETHER) await new Promise<void>((go) => this.line.push(go)); else this.going++;
    const stop = new AbortController();
    let limit: ReturnType<typeof setTimeout> | undefined;
    try {
      await this.recall();
      const tick = this.clock.tick();
      this.asked = this.asked.filter((x) => tick - x < 60000);
      if (this.resting || this.asked.length >= IN_A_MINUTE) return;
      this.asked.push(tick); k.now = this.clock.now(); k.tick = tick;
      limit = setTimeout(() => stop.abort(), WAIT);
      const r = await this.ask(`${PLACE[market]}?symbol=${pair}&interval=${timeframe}&limit=1`, { method: "GET", cache: "no-store", redirect: "error", signal: stop.signal });
      if (r.status !== 200) {
        // The daily job uses the same address of Internet: a ban would stop it too. 403 and 451 are not in the contract, and get the same rest.
        if ([403, 418, 429, 451].includes(r.status)) { const after = r.headers.get("retry-after") ?? "", s = /^\d+$/.test(after) ? Number(after) * 1000 : Date.parse(after) - this.clock.now(); const wait = Math.max(REST, Number.isFinite(s) ? s : 0), at = Math.floor(this.clock.now()), rest = { at, until: at + Math.ceil(wait) };
          this.until = Math.max(this.until, this.clock.tick() + wait); this.known.add(`${rest.at}-${rest.until}`);
          await this.memory?.write(rest).catch(() => this.tell("its rest could not be written down")); }
        void r.body?.cancel().catch(() => { });
        k.good = null;
        return this.tell(`it answered ${r.status}`);
      }
      const text = await r.text(), candle = text.length < 2000 ? formed(JSON.parse(text), pair, market, timeframe, this.clock.now()) : null;
      if (!candle) { k.good = null; return this.tell("an answer that is not the candle in progress"); }
      k.good = { candle, now: this.clock.now(), tick: this.clock.tick() };
      this.tell("");
    } catch { k.good = null; this.tell(stop.signal.aborted ? "no answer in time" : "no answer"); } finally {
      clearTimeout(limit);
      const next = this.line.shift();
      if (next) next(); else this.going--;
    }
  }
  /** Once for each change, without the asset nor the text of what came. */
  private tell(x: string) { if (x !== this.said) { this.said = x; if (x) console.warn(`Binance, price of now: ${x}`); } }
}
