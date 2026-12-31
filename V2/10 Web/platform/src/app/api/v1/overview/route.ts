import { answer } from "@/server/answer";

export const dynamic = "force-dynamic";
export const GET = (req: Request) => answer(req, (s) => s.overview());
