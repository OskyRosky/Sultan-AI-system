import { NextResponse, type NextRequest } from "next/server";

/** Only this computer: any other host name is refused, and nothing is ever written. */
export function proxy(req: NextRequest) {
  const host = (req.headers.get("host") ?? "").replace(/:\d+$/, "").toLowerCase();
  if (host !== "127.0.0.1" && host !== "localhost") return new NextResponse("Not found", { status: 404 });
  if (req.method !== "GET" && req.method !== "HEAD") return new NextResponse("Read only", { status: 405 });
  return NextResponse.next();
}
