import "server-only";
import type { Timeframe, View } from "@/lib/contract";
import { demoClock, inventedBinance } from "./demo/live";
import { Live } from "./live";
import type { PriceSource } from "./price-source";

/** One for the demonstration, that asks nobody, and another one for Binance. The second is only reached when the prices of PostgreSQL are connected: see the route. */
const both: Record<View, Live> = { demo: new Live(inventedBinance, demoClock), operational: new Live((url, init) => fetch(url, init), { now: () => Date.now(), tick: () => performance.now() }) };

/** Spot or perpetual, as the contract of prices says. It does not change, so the database is not asked every ten seconds. */
const markets: Record<View, Map<string, string>> = { demo: new Map(), operational: new Map() };
export async function marketOf(view: View, s: PriceSource, pair: string): Promise<string | null> {
  const known = markets[view];
  if (!known.has(pair)) for (const r of await s.prices(null)) known.set(r.pair, r.market);
  return known.get(pair) ?? null;
}
export const live = (view: View, pair: string, market: string, timeframe: Timeframe) => both[view].get(pair, market, timeframe);
