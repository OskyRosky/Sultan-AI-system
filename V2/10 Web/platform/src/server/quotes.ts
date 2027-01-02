import "server-only";
import type { Figures, PriceState, Quote, Quotes, Timeframe, View } from "@/lib/contract";
import { figures, NEEDS } from "@/lib/quotes";
import { tipOf } from "@/lib/technical";
import type { PriceSource } from "./price-source";
import { Broken, type PriceRow, whole } from "./prices";

/**
 * Market with real prices. The last confirmed price of the 58 series is one question to the database, and is asked each time. The changes and the volume of 24 hours need the candles of each
 * series, one question for each: they are worked out behind, two at once so that the other pages keep a connection, and kept until a download of Build changes something. Nothing is written.
 * With the measures installed, each minute one short question for each series says whether its last measures are still the same, with or without a download. Then they are brought again.
 */
const TOGETHER = 2, AGAIN = 60000;
interface Kept { mark: string; figures: Figures | null; tip: string; at: number }
interface Work { done: Map<string, Kept>; wanted: Map<string, PriceRow & { mark: string; look: boolean }>; going: number; failed: number }
const all: Record<View, Work> = { demo: { done: new Map(), wanted: new Map(), going: 0, failed: -Infinity }, operational: { done: new Map(), wanted: new Map(), going: 0, failed: -Infinity } };

async function go(w: Work, s: PriceSource) {
  w.going++;
  try {
    for (;;) {
      const next = w.wanted.entries().next();
      if (next.done) return;
      const [key, r] = next.value, tf = r.timeframe as Timeframe;
      w.wanted.delete(key);
      const was = w.done.get(key);
      if (r.look && was && was.tip === await s.tip(r.pair, tf, 1 + r.pending + r.disputed)) { was.at = performance.now(); continue; }
      const p = whole(await s.candles(r.pair, tf, null, NEEDS[tf] + r.pending + r.disputed), r.pair, tf, null, NEEDS[tf] + r.pending + r.disputed, r.market), f = p && figures(p, Date.parse(r.open_time!) / 1000);
      // The close of the candles has to be the one of the price. If it is not, a download came in between, and the next answer asks again.
      w.done.set(key, { mark: r.mark, figures: f && p.c[p.t.indexOf(Date.parse(r.open_time!) / 1000)] === r.close ? f : null, tip: p?.tech.mark ? tipOf(p.tech.mark.by, p.tech.mark.rev.slice(-(1 + r.pending + r.disputed))) : p?.tech.state ?? "off", at: performance.now() });
    }
  } catch (e) {
    w.failed = performance.now(); w.wanted.clear();
    console.error(e instanceof Broken ? e : `Figures of Market: ${e instanceof Error ? e.message : "failed"}`);
  } finally { w.going--; }
}

const STATES: PriceState[] = ["current", "waiting", "old", "no data", "clock"];
export async function quotes(view: View, s: PriceSource, timeframe: Timeframe): Promise<Quotes> {
  const [rows, [st], by] = await Promise.all([s.prices(null), s.status(), s.measured()]), w = all[view], count = (tf: Timeframe) => { const of = rows.filter((r) => r.timeframe === tf), n = (x: string) => of.filter((r) => r.price_state === x).length; return { timeframe: tf, total: of.length, current: n("current"), waiting: n("waiting"), old: n("old"), none: n("no data") + n("clock") }; };
  const out: Quote[] = [];
  let due = 0, ready = 0;
  for (const r of rows) {
    if (r.timeframe !== timeframe) continue;
    if (!STATES.includes(r.price_state as PriceState) || (r.market !== "spot" && r.market !== "perpetual") || (r.close !== null && !/^\d+(\.\d+)?$/.test(r.close))) throw new Broken(`A price that is not as the contract says: ${r.pair} ${timeframe}`);
    const key = `${r.market} ${r.pair} ${timeframe}`, mark = JSON.stringify([st.last_success, st.last_finished, r.open_time, r.close, r.pending, r.disputed, by]), held = w.done.get(key), good = held?.mark === mark, can = r.close !== null && r.open_time !== null && r.price_state !== "no data" && r.price_state !== "clock";
    if (can) {
      due++;
      const look = good && !!by && performance.now() - held.at > AGAIN;      // what there is stays in sight meanwhile
      if (good && !look) ready++;
      if ((!good || look) && performance.now() - w.failed > 5000) w.wanted.set(key, { ...r, mark, look });
    }
    out.push({ pair: r.pair, market: r.market, timeframe, state: r.price_state as PriceState, behind: r.behind, lastClosed: r.last_closed_at, closeTime: r.close_time, close: r.close, pending: r.pending, disputed: r.disputed, figures: can && good ? held.figures : null });
  }
  while (w.wanted.size && w.going < Math.min(TOGETHER, w.wanted.size + w.going)) void go(w, s);
  return { timeframe, quotes: out.sort((a, b) => a.pair.localeCompare(b.pair)), ready, due, series: [count("4h"), count("1d")], brought: { lastSuccess: st.last_success, lastStatus: st.last_status, lastEnd: st.last_finished }, clock: st.clock_ok };
}
