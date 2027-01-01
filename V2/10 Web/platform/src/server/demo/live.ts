import "server-only";
import type { Timeframe } from "@/lib/contract";
import type { Ask, Clock } from "../live";
import { candles, status } from "./history";

/** SYNTHETIC. It answers as Binance does, with an invented candle, and asks nobody. The clock begins at the cut of the demonstration and goes on for three and a half hours, always inside of the same 4h candle. */
const began = performance.now(), LAPS = 12600000, CUT = Date.parse((await status())[0].at);
export const demoClock: Clock = { now: () => CUT + ((performance.now() - began) % LAPS), tick: () => performance.now() };

export const inventedBinance: Ask = async (url) => {
  const q = new URL(url).searchParams, pair = q.get("symbol")!, tf = q.get("interval") as Timeframe, now = demoClock.now(), start = Math.floor(now / 14400000) * 14400000;
  const last = (await candles(pair, "4h", null, 1)).rows[0], open = Number(last.close), digits = Math.min(8, Math.max(2, 5 - Math.floor(Math.log10(open)))), text = (x: number) => x.toFixed(digits);
  // The same walk for 4h and 1D, which began at the same moment: a little up and a little down, always the same for a moment.
  const at = (s: number) => open * (1 + 0.004 * Math.sin(s / 1900) + 0.0016 * Math.sin(s / 260) + 0.0006 * Math.sin(s / 37)), secs = Math.round((now - start) / 1000), close = at(secs);
  let high = open, low = open;
  for (let s = 0; s <= secs; s += 10) { const x = at(s); high = Math.max(high, x); low = Math.min(low, x); }
  const coins = Number(last.volume_base) * (secs / 14400), step = tf === "1d" ? 86400000 : 14400000, day = Math.floor(now / step) * step;
  return Response.json([[day, text(open), text(Math.max(high, close)), text(Math.min(low, close)), text(close), coins.toFixed(4), day + step - 1, (coins * open).toFixed(2), Math.round(secs / 9), "0", "0", "0"]]);
};
