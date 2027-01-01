import { mkdir, readdir, rm, writeFile } from "node:fs/promises";
import path from "node:path";

/** Until when Binance said that nobody asks. `at`: when it said so. In milliseconds, by the clock. */
export interface Rest { at: number; until: number }
/** All the rests that were written down and may still count. Who reads obeys every one of them, so the longest one rules. */
export interface Memory { read: () => Promise<Rest[]>; write: (x: Rest) => Promise<void> }

const NAME = /^(\d{1,16})-(\d{1,16})$/, LATER = 86400000;
/**
 * They are kept in a folder, so that closing and opening the web does not skip them, and all the webs that are open share them. **Each rest is an empty file whose name is its two hours**: no price, asset nor key.
 * A rest is only added. Nobody reads one to write it again, so two webs that are told at the same moment cannot undo each other, and a short one cannot take the place of a longer one.
 * What cannot be understood counts as a rest that begins now: when in doubt, nobody asks.
 */
export const inFolder = (folder: string, now: () => number, least: number): Memory => ({
  async read() {
    const doubt = () => ({ at: now(), until: now() + least }), out: Rest[] = [];
    let names: string[];
    try { names = await readdir(folder); } catch (e) { return (e as { code?: string }).code === "ENOENT" ? [] : [doubt()]; }
    for (const name of names) {
      if (name.startsWith(".")) continue;      // what Finder leaves
      const m = NAME.exec(name), x = m && { at: Number(m[1]), until: Number(m[2]) };
      if (x && x.until >= x.at) {
        // One that ended is taken away a day later, and not before: if the clock was ahead for a moment, it still counts.
        if (now() - x.until > LATER) await rm(path.join(folder, name), { force: true }).catch(() => { }); else out.push(x);
      } else {
        const d = doubt();
        out.push(d);
        await this.write(d).then(() => rm(path.join(folder, name), { force: true })).catch(() => { });      // first the doubt is written down, and then that file goes
      }
    }
    return out;
  },
  async write(x) {
    await mkdir(folder, { recursive: true, mode: 0o700 });
    await writeFile(path.join(folder, `${x.at}-${x.until}`), "", { mode: 0o600 });
  },
});
