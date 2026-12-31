import { answer } from "@/server/answer";

export const dynamic = "force-dynamic";
/** The health of one asset, in 4h and 1D: `?view=demo&pair=BTCUSDT`. */
export const GET = (req: Request) => answer(req, async (s, q) => { const pair = q.get("pair") ?? ""; return (await s.market()).some((r) => r.pair === pair) ? s.asset(pair) : null; });
