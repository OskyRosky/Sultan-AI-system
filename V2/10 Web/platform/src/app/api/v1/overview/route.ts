import { answer } from "@/server/answer";
import { minimumVolume } from "@/server/methodology";

export const dynamic = "force-dynamic";
/** General: the 29 assets in 4h and 1D, the condition of the market and the signals in force. */
export const GET = (req: Request) => answer(req, async (s) => s.overview(await minimumVolume()));
