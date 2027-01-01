import { answerPrices, whichPrice } from "@/server/answer";
import { now } from "@/server/prices";

export const dynamic = "force-dynamic";
/** The last confirmed price of one series, its state, when it was brought, and what there is of its history. */
export const GET = (req: Request) => answerPrices(req, async (s, q) => {
  const w = await whichPrice(s, q);
  return w && now(...(await Promise.all([s.prices(w.pair), s.status(), s.coverage(w.pair)])), w.pair, w.timeframe);
});
