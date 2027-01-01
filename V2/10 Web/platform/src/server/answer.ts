import "server-only";
import type { Timeframe, View } from "@/lib/contract";
import { priceSource, type PriceSource } from "./price-source";
import { source, type Source } from "./source";

const headers = { "Cache-Control": "no-store" };
const refuse = () => Response.json({ error: "Not found" }, { status: 404, headers });

/** One way to answer for every route: the view is checked, a source that cannot answer says why, and an error never tells its detail. */
async function reply<S extends { synthetic: boolean; unavailable(): Promise<string | null> }, T>(req: Request, of: (v: View) => S, moment: (s: S) => Promise<string>, ask: (s: S, q: URLSearchParams) => Promise<T | null>): Promise<Response> {
  const q = new URL(req.url).searchParams, view = q.get("view") ?? "operational";
  if (view !== "demo" && view !== "operational") return refuse();
  try {
    const s = of(view), reason = await s.unavailable();
    if (reason) return Response.json({ view, synthetic: false, available: false, asOf: null, reason }, { headers });
    const data = await ask(s, q);
    return data === null ? refuse() : Response.json({ view, synthetic: s.synthetic, available: true, asOf: await moment(s), data }, { headers });
  } catch (e) {
    console.error(e);
    return Response.json({ error: "Not available" }, { status: 503, headers });
  }
}
export const answer = <T>(req: Request, ask: (s: Source, q: URLSearchParams) => Promise<T | null>) => reply(req, source, (s) => s.now(), ask);
/** The prices, that do not depend on the signals. */
export const answerPrices = <T>(req: Request, ask: (s: PriceSource, q: URLSearchParams) => Promise<T | null>, moment = async (s: PriceSource) => (await s.status())[0].at) => reply(req, priceSource, moment, ask);

/** Asset and timeframe against closed lists. Anything else, null. */
export async function which(s: Source, q: URLSearchParams): Promise<{ pair: string; timeframe: Timeframe } | null> {
  const pair = q.get("pair") ?? "", timeframe = q.get("timeframe") ?? "";
  if (timeframe !== "4h" && timeframe !== "1d") return null;
  return (await s.market()).some((r) => r.pair === pair) ? { pair, timeframe } : null;
}
/** The same, for the prices. A series that the contract does not have is not one. */
export async function whichPrice(s: PriceSource, q: URLSearchParams): Promise<{ pair: string; timeframe: Timeframe; market: string } | null> {
  const pair = q.get("pair") ?? "", timeframe = q.get("timeframe") ?? "";
  if ((timeframe !== "4h" && timeframe !== "1d") || !/^[A-Z0-9]{2,12}USDT$/.test(pair)) return null;
  const row = (await s.prices(pair)).find((r) => r.pair === pair && r.timeframe === timeframe);
  return row ? { pair, timeframe, market: row.market } : null;
}
