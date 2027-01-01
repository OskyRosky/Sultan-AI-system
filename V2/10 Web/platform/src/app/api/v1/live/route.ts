import type { LiveNow, View } from "@/lib/contract";
import { answerPrices } from "@/server/answer";
import { live, marketOf } from "@/server/live-source";

export const dynamic = "force-dynamic";
/**
 * The price of now, provisional. It is one only for each asset: the close of its 4h candle in progress. `candle` is the one of the timeframe that is asked for, to be drawn.
 * It goes through the same door as the real prices: until they are connected, Binance is not asked either.
 */
export const GET = (req: Request) => answerPrices(req, async (s, q): Promise<LiveNow | null> => {
  const view: View = s.synthetic ? "demo" : "operational", pair = q.get("pair") ?? "", timeframe = q.get("timeframe") ?? "4h";
  if ((timeframe !== "4h" && timeframe !== "1d") || !/^[A-Z0-9]{2,12}USDT$/.test(pair)) return null;
  const market = await marketOf(view, s, pair);
  if (!market) return null;
  const [price, other] = await Promise.all([live(view, pair, market, "4h"), timeframe === "1d" ? live(view, pair, market, "1d") : null]);
  return { pair, market, price, candle: timeframe === "1d" ? other : price };
}, async () => new Date().toISOString());
