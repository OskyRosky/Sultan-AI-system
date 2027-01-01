import "server-only";
import path from "node:path";
import type { Timeframe, View } from "@/lib/contract";
import { demoClock, inventedBinance } from "./demo/live";
import { Live, REST } from "./live";
import { inFile } from "./live-rest";
import type { PriceSource } from "./price-source";

/** Outside of Git, beside the key of the web and apart from what is of Build. */
const FILE = path.join(process.env.SULTAN_REPO ?? path.resolve(/* turbopackIgnore: true */ process.cwd(), "../../.."), "_local/web_live/binance_rest.json"), now = () => Date.now();

/** One for the demonstration, that asks nobody, and another one for Binance. The second is only reached when the prices of PostgreSQL are connected: see the route. */
const both: Record<View, Live> = { demo: new Live(inventedBinance, demoClock), operational: new Live((url, init) => fetch(url, init), { now, tick: () => performance.now() }, inFile(FILE, now, REST)) };

/** Spot or perpetual, as the contract of prices says. It does not change, so the database is not asked every ten seconds. */
const markets: Record<View, Map<string, string>> = { demo: new Map(), operational: new Map() };
export async function marketOf(view: View, s: PriceSource, pair: null): Promise<Map<string, string>>;
export async function marketOf(view: View, s: PriceSource, pair: string): Promise<string | null>;
export async function marketOf(view: View, s: PriceSource, pair: string | null) {
  const known = markets[view];
  if (pair === null ? !known.size : !known.has(pair)) for (const r of await s.prices(null)) known.set(r.pair, r.market);
  return pair === null ? known : (known.get(pair) ?? null);
}
export const live = (view: View, pair: string, market: string, timeframe: Timeframe) => both[view].get(pair, market, timeframe);
