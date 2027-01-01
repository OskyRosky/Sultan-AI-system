import type { LiveAll, View } from "@/lib/contract";
import { answerPrices } from "@/server/answer";
import { live, marketOf } from "@/server/live-source";

export const dynamic = "force-dynamic";
/** The price of now of the 29, provisional, for Market. The same answers, kept for the same ten seconds, and the same limits as those of one asset. */
export const GET = (req: Request) => answerPrices(req, async (s): Promise<LiveAll> => {
  const view: View = s.synthetic ? "demo" : "operational", pairs = await marketOf(view, s, null);
  const all = await Promise.all([...pairs].map(async ([pair, market]) => { const x = await live(view, pair, market, "4h"); return [pair, x && { market, c: x.c, at: x.at, age: x.age, left: x.left }] as const; }));
  return { prices: Object.fromEntries(all) };
}, async () => new Date().toISOString());
