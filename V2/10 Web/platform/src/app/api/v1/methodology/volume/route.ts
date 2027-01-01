import { volumeLimit } from "@/server/methodology";

export const dynamic = "force-dynamic";
/** The number to compare the volume of a candle with, read from the document of the rule. It is the same for both views, and says nothing of any signal. */
export async function GET() {
  return Response.json({ view: "operational", synthetic: false, available: true, asOf: new Date().toISOString(), data: await volumeLimit() }, { headers: { "Cache-Control": "no-store" } });
}
