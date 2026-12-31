import "server-only";
import type { Timeframe, View } from "@/lib/contract";
import { source, type Source } from "./source";

const headers = { "Cache-Control": "no-store" };
const refuse = () => Response.json({ error: "Not found" }, { status: 404, headers });

/** One way to answer for every route: the view is checked, a source that cannot answer says why, and an error never tells its detail. */
export async function answer<T>(req: Request, ask: (s: Source, q: URLSearchParams) => Promise<T | null>): Promise<Response> {
  const q = new URL(req.url).searchParams, view = q.get("view") ?? "operational";
  if (view !== "demo" && view !== "operational") return refuse();
  const s = source(view as View);
  const reason = await s.unavailable();
  if (reason) return Response.json({ view, synthetic: false, available: false, asOf: null, reason }, { headers });
  try {
    const data = await ask(s, q);
    return data === null ? refuse() : Response.json({ view, synthetic: s.synthetic, available: true, asOf: await s.now(), data }, { headers });
  } catch (e) {
    console.error(e);
    return Response.json({ error: "Not available" }, { status: 503, headers });
  }
}

/** Asset and timeframe against closed lists. Anything else, null. */
export async function which(s: Source, q: URLSearchParams): Promise<{ pair: string; timeframe: Timeframe } | null> {
  const pair = q.get("pair") ?? "", timeframe = q.get("timeframe") ?? "";
  if (timeframe !== "4h" && timeframe !== "1d") return null;
  return (await s.market()).some((r) => r.pair === pair) ? { pair, timeframe } : null;
}
