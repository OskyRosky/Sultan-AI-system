import { answer } from "@/server/answer";

export const dynamic = "force-dynamic";
/** The moment of the data, `cut`. It is not the clock of the computer. */
export const GET = (req: Request) => answer(req, async (s) => ({ cut: await s.now() }));
