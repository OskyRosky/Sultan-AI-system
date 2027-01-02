import { answerPrices, whichPrice } from "@/server/answer";
import { now } from "@/server/prices";

export const dynamic = "force-dynamic";
/** The last confirmed price of one series, its state, when it was brought, what there is of its history, and of which calculation its measures are. */
export const GET = (req: Request) => answerPrices(req, async (s, q) => {
  const w = await whichPrice(s, q);
  if (!w) return null;
  const [prices, status, coverage, measures] = await Promise.all([s.prices(w.pair), s.status(), s.coverage(w.pair), s.measures(w.pair, w.timeframe)]);
  return now(prices, status, coverage, w.pair, w.timeframe, measures);
});
