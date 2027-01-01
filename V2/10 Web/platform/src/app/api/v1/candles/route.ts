import { answerPrices, whichPrice } from "@/server/answer";
import { MOST, whole } from "@/server/prices";

export const dynamic = "force-dynamic";
/** A page of candles, the oldest first: `?view=demo&pair=BTCUSDT&timeframe=4h&count=1000`. To go back, `before`: opening of the first one that is held, in seconds. With them, the measures of Build for the same candles, if they are there. */
export const GET = (req: Request) => answerPrices(req, async (s, q) => {
  const w = await whichPrice(s, q), count = q.get("count") ?? String(MOST), before = q.get("before");
  if (!w || !/^\d{1,4}$/.test(count) || Number(count) < 1 || Number(count) > MOST || (before !== null && !/^\d{9,10}$/.test(before))) return null;
  const from = before === null ? null : Number(before);
  return whole(await s.candles(w.pair, w.timeframe, from === null ? null : new Date(from * 1000).toISOString(), Number(count)), w.pair, w.timeframe, from, Number(count), w.market);
});
