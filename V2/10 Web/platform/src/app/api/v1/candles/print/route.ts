import { printOf } from "@/lib/print";
import { answerPrices, whichPrice } from "@/server/answer";
import { MOST, whole } from "@/server/prices";

export const dynamic = "force-dynamic";
/** The same question as `candles`, and one word instead of the candles (lib/print.ts): what an open page needs to know whether those that it holds are still the ones that there are. */
export const GET = (req: Request) => answerPrices(req, async (s, q) => {
  const w = await whichPrice(s, q), count = q.get("count") ?? "", before = q.get("before");
  if (!w || !/^\d{1,4}$/.test(count) || Number(count) < 1 || Number(count) > MOST || (before !== null && !/^\d{9,10}$/.test(before))) return null;
  const from = before === null ? null : Number(before), p = whole(await s.candles(w.pair, w.timeframe, from === null ? null : new Date(from * 1000).toISOString(), Number(count), true), w.pair, w.timeframe, from, Number(count), w.market);
  return { print: p ? printOf(p) : "" };
});
