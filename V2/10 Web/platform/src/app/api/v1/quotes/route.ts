import { answerPrices } from "@/server/answer";
import { quotes } from "@/server/quotes";

export const dynamic = "force-dynamic";
/** The 29 in one timeframe: last confirmed close, its state, its changes and its volume of 24 hours. Only of the prices: nothing of the engine. */
export const GET = (req: Request) => answerPrices(req, async (s, q) => {
  const tf = q.get("timeframe") ?? "4h";
  return tf === "4h" || tf === "1d" ? quotes(s.synthetic ? "demo" : "operational", s, tf) : null;
});
