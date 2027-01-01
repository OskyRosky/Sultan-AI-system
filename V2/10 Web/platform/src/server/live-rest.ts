import { mkdir, readFile, rename, writeFile } from "node:fs/promises";
import path from "node:path";

/** Until when Binance said that nobody asks. `at`: when it said so. In milliseconds, by the clock. */
export interface Rest { at: number; until: number }
export interface Memory { read: () => Promise<Rest | null>; write: (x: Rest) => Promise<void> }

/**
 * It is kept in a file, so that closing and opening the web does not skip it, and two webs that are open share it. **Only the two hours are there**: no price, asset nor key.
 * If the file cannot be understood, it counts as a rest that begins now: when in doubt, nobody asks.
 */
export const inFile = (file: string, now: () => number, least: number): Memory => ({
  async read() {
    let text: string;
    try { text = await readFile(file, "utf8"); } catch (e) { if ((e as { code?: string }).code === "ENOENT") return null; return { at: now(), until: now() + least }; }
    try { const x = JSON.parse(text) as Rest; if (Number.isFinite(x.at) && Number.isFinite(x.until) && x.until >= x.at) return { at: x.at, until: x.until }; } catch { /* below */ }
    const x = { at: now(), until: now() + least };
    await this.write(x).catch(() => { });
    return x;
  },
  async write(x) {
    await mkdir(path.dirname(file), { recursive: true, mode: 0o700 });
    const part = `${file}.${process.pid}`;
    await writeFile(part, `${JSON.stringify(x)}\n`, { mode: 0o600 });
    await rename(part, file);
  },
});
