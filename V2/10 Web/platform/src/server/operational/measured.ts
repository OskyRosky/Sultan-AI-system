import "server-only";
import { createHash } from "node:crypto";
import { readFile } from "node:fs/promises";
import path from "node:path";

/**
 * The fingerprint of the function of the measures, if it can be asked for in the owner's database. **Only when the page that its installation writes says "installed and verified", with the fingerprint of the SQL that is in the repository.**
 * Without that page, nothing is asked: neither the function nor whether it exists. It is looked at each time, so that it begins, or stops, without opening the web again.
 */
const ROOT = process.env.SULTAN_REPO ?? path.resolve(/* turbopackIgnore: true */ process.cwd(), "../../..");
export const PAGE = "V2/99 History/MARKET_DATA/INDICATORS_INSTALLED.md", SQL_FILE = "V2/10 Web/database/indicators.sql", TITLE = "# The technical measures in the owner's database: installed and verified";

export async function measured(): Promise<string | null> {
  try {
    const [page, sql] = await Promise.all([PAGE, SQL_FILE].map((f) => readFile(path.join(/* turbopackIgnore: true */ ROOT, f))));
    const text = page.toString("utf8"), by = createHash("sha256").update(sql).digest("hex");
    return text.split(/\r?\n/)[0].trim() === TITLE && text.includes(by) ? by : null;
  } catch { return null; }
}
