import type { PriceBrief } from "@/lib/contract";
import { answerPrices } from "@/server/answer";

export const dynamic = "force-dynamic";
/** The last confirmed price of the 58 series. */
export const GET = (req: Request) => answerPrices(req, async (s): Promise<PriceBrief[]> => (await s.prices(null)).map((r) => ({ pair: r.pair, market: r.market, timeframe: r.timeframe as PriceBrief["timeframe"], state: r.price_state as PriceBrief["state"], close: r.close })));
