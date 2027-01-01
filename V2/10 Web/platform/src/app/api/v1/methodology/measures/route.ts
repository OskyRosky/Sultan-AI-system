import { measuresSource } from "@/server/methodology";

export const dynamic = "force-dynamic";
/** Whether the explanations of the technical measures are still those of the code of Build. The same for both views. */
export async function GET() {
  return Response.json({ view: "operational", synthetic: false, available: true, asOf: new Date().toISOString(), data: await measuresSource() }, { headers: { "Cache-Control": "no-store" } });
}
