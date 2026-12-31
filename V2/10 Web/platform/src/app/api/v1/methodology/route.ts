import { methodology } from "@/server/methodology";

export const dynamic = "force-dynamic";
const headers = { "Cache-Control": "no-store" };
/** The official documents are the same for both views: they are real, and not data of the market. */
export async function GET() {
  try {
    return Response.json({ view: "operational", synthetic: false, available: true, asOf: new Date().toISOString(), data: await methodology() }, { headers });
  } catch (e) {
    console.error(e);
    return Response.json({ view: "operational", synthetic: false, available: false, asOf: null, reason: "No se pudieron leer los documentos oficiales del repositorio." }, { headers });
  }
}
