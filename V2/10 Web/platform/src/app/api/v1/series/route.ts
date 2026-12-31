import { answer, which } from "@/server/answer";
import { minimumVolume } from "@/server/methodology";

export const dynamic = "force-dynamic";
/** One series with its signals: `?view=demo&pair=BTCUSDT&timeframe=4h`. */
export const GET = (req: Request) => answer(req, async (s, q) => {
  const w = await which(s, q);
  if (!w) return null;
  const [series, signals, minimum] = await Promise.all([s.series(w.pair, w.timeframe), s.signals(w.pair, w.timeframe), minimumVolume()]);
  return { series, signals, minimum };
});
