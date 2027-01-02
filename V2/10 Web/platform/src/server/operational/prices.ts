import "server-only";
import { readFile, stat } from "node:fs/promises";
import path from "node:path";
import { Pool, type PoolConfig } from "pg";
import type { Measures, Timeframe } from "@/lib/contract";
import { tipOf } from "@/lib/technical";
import { type Digest, digest, olderThan, print, whole } from "../digest";
import type { PriceSource } from "../price-source";
import { type CandleRow, type Candles, type CoverageRow, FORMULAS, type IndicatorRow, MOST, type PriceRow, SQL, type StatusRow } from "../prices";
import { measured } from "./measured";

/**
 * The real prices: the four functions of `prices.sql`, asked for to PostgreSQL as `sultan_web`, as MARKET_DATA/PRICE_CONTRACT.md says. The key is in `_local/web/database.env`,
 * outside Git, and only the installation of Build writes it. **Without that file there is no connection**, and nothing takes its place. It is looked at in each question: if the
 * installation is taken away, the web stops asking, without being restarted. Nothing of the environment of PostgreSQL (PGHOST, PGPASSWORD, ~/.pgpass) is used, and no other .env
 * is read. Each question is a transaction that only reads, and lasts 5 seconds at most. What fails is logged by its code: never with the address, the key or the text of the error.
 */
const KEY = path.join(process.env.SULTAN_REPO ?? path.resolve(/* turbopackIgnore: true */ process.cwd(), "../../.."), "_local/web/database.env"), USER = "sultan_web";
const OFF = "Sin conexión con los precios reales. Falta instalar las funciones de precios en tu base.";

async function config(): Promise<PoolConfig | null> {
  let text: string;
  try {
    if ((await stat(/* turbopackIgnore: true */ KEY)).mode & 0o077) throw new Error("The file of the key can be read by others");
    text = await readFile(/* turbopackIgnore: true */ KEY, "utf8");
  } catch (e) {
    if ((e as { code?: string }).code === "ENOENT") return null;
    throw e;
  }
  const of = new Map(text.split(/\r?\n/).filter((x) => x.includes("=")).map((x) => [x.slice(0, x.indexOf("=")), x.slice(x.indexOf("=") + 1)] as const)), get = (n: string) => of.get(`WEB_DB_${n}`) ?? "";
  const host = get("HOST"), port = get("PORT"), database = get("NAME");
  // Only this computer, a socket or its own address, and only the user of the web.
  if (!(host.startsWith("/") || host === "127.0.0.1" || host === "localhost") || !/^\d{2,5}$/.test(port) || !/^[\w-]+$/.test(database) || get("USER") !== USER || !get("PASSWORD")) throw new Error("The file of the key is not as the contract says");
  return { host, port: Number(port), database, user: USER, password: get("PASSWORD"), ssl: false, max: 3, connectionTimeoutMillis: 5000, query_timeout: 5000, statement_timeout: 5000, idleTimeoutMillis: 30000,
    application_name: "sultan_web", options: "-c default_transaction_read_only=on -c TimeZone=UTC -c DateStyle=ISO" };
}
let pool: Pool | null = null, made = "";
const code = (e: unknown) => (e as { code?: string })?.code ?? "no code";
async function open(): Promise<Pool> {
  const c = await config(), now = JSON.stringify(c);
  if (pool && now !== made) { void pool.end(); pool = null; }
  if (!c) throw new Error("The real prices are not connected");
  if (!pool) {
    pool = new Pool(c); made = now;
    pool.on("error", (e) => console.error(`The database of the prices: ${code(e)}`));
  }
  return pool;
}

/** PostgreSQL's types as the contract has them: dates in ISO, whole numbers as numbers, and **the figures as the text that they are**. */
const parser = (oid: number) => (x: string) => (oid === 1184 ? new Date(x).toISOString() : oid === 16 ? x === "t" : oid === 20 || oid === 23 || oid === 701 ? Number(x) : x);
const types = { getTypeParser: ((oid: number) => parser(oid)) as never };
/** One question is one transaction that only reads. `then`: another question that sees exactly the same data. */
async function ask<T, U = null>(text: string, values: unknown[] = [], then?: (run: (text: string, values?: unknown[]) => Promise<unknown[]>) => Promise<U>): Promise<{ rows: T[]; more: U | null }> {
  const p = await open();
  try {
    const db = await p.connect();
    let broken = true;
    try {
      await db.query(then ? "BEGIN TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY" : "BEGIN TRANSACTION READ ONLY");
      if ((await db.query("SELECT current_user::text AS who")).rows[0].who !== USER) throw new Error("Not the user of the web");
      const rows = (await db.query({ text, values, types })).rows as T[];
      const more = then ? await then(async (x, y = []) => (await db.query({ text: x, values: y, types })).rows) : null;
      await db.query("COMMIT"); broken = false;
      return { rows, more };
    } finally { db.release(broken); }
  } catch (e) { throw new Error(`The database of the prices did not answer: ${code(e)}`); }
}

/**
 * The measures of a whole series, read once more, from its last candle to its first one, and kept only as fingerprints (digest.ts). Each minute for each chart that is open: some 21 short questions in 4h and 4 in 1D.
 * So a correction of any date is seen, with or without a download, and without asking Build for anything that its function does not give.
 */
type Run = (text: string, values?: unknown[]) => Promise<unknown[]>;
const seen = new Map<string, { by: string; at: number; d: Digest }>(), looking = new Map<string, Promise<Digest>>(), FRESH = 5000, LATE = 1500, NOTHING = { n: 0, sum: "0" };
async function look(run: Run, pair: string, tf: Timeframe, by: string): Promise<Digest> {
  const t: number[] = [], rev: (number | null)[] = [];
  let before: string | null = null;
  for (;;) {
    const page: IndicatorRow[] = (await run(SQL.indicators, [pair, tf, before, MOST])) as IndicatorRow[];
    if (!page.length) break;
    if (page.some((r, i) => r.pair !== pair || r.timeframe !== tf || (r.formulas !== null && r.formulas !== FORMULAS) || (i > 0 && r.open_time <= page[i - 1].open_time)) || (before !== null && page[page.length - 1].open_time >= before)) throw new Error("Measures of another series, or out of order");
    for (let i = page.length - 1; i >= 0; i--) { t.push(Date.parse(page[i].open_time) / 1000); rev.push(print(page[i])); }
    if (!page[0].earlier) break;
    before = page[0].open_time;
  }
  const d = digest(t.reverse(), rev.reverse());
  seen.set(`${pair} ${tf}`, { by, at: performance.now(), d });
  return d;
}

export const operationalPrices: PriceSource = {
  synthetic: false,
  unavailable: async () => ((await config()) ? null : OFF),
  measured,
  candles: async (pair, tf, before, count, bare): Promise<Candles> => {
    const asked = [pair, tf, before, count];
    const by = bare ? null : await measured();
    if (!by) return { rows: (await ask<CandleRow>(SQL.candles, asked)).rows, tech: { state: "off", by, rows: [], older: NOTHING } };
    // In the same transaction, so that all of them see the same data. If the measures fail or take long, the candles that came stay.
    const got = await ask<CandleRow, Candles["tech"]>(SQL.candles, asked, async (run) => {
      await run("SAVEPOINT measures");
      try {
        await run("SET LOCAL statement_timeout = '2s'");
        const rows = (await run(SQL.indicators, asked)) as IndicatorRow[], t = rows.map((r) => Date.parse(r.open_time) / 1000), rev = rows.map(print), held = seen.get(`${pair} ${tf}`);
        // What there is before them comes from the last look at the whole series, if these are still the ones that it saw. If not, it is looked at again, here.
        const older = (held?.by === by && olderThan(held.d, t, rev)) || olderThan(await look(run, pair, tf, by), t, rev);
        if (!older) throw new Error("The page is not in its series");
        return { state: "ok", by, rows, older };
      } catch (e) { console.error(`The measures did not answer: ${code(e)}`); await run("ROLLBACK TO SAVEPOINT measures"); return { state: "failed", by, rows: [], older: NOTHING }; }
    });
    return { rows: got.rows, tech: got.more! };
  },
  measures: async (pair, tf) => {
    const by = await measured(), key = `${pair} ${tf}`;
    if (!by) return { state: "off" };
    const held = seen.get(key), now = (d: Digest): Measures => ({ state: "ok", by, total: whole(d) });
    if (held?.by === by && performance.now() - held.at < FRESH) return now(held.d);
    let mine = looking.get(`${by} ${key}`);
    if (!mine) {
      mine = ask("SELECT 1", [], async (run) => { await run("SET LOCAL statement_timeout = '2s'"); return look(run, pair, tf, by); }).then((x) => x.more!).finally(() => looking.delete(`${by} ${key}`));
      looking.set(`${by} ${key}`, mine);
    }
    const good = mine.then(now, (e): Measures => { console.error(e instanceof Error ? e.message : "The measures did not answer"); return { state: "failed" }; });
    // A price does not wait for it: after a while, what was seen the last time is said, and the next answer brings the new one.
    return held?.by === by ? Promise.race([good, new Promise<Measures>((ok) => setTimeout(() => ok(now(held.d)), LATE))]) : good;
  },
  tip: async (pair, tf, count) => {
    const by = await measured();
    if (!by) return "off";
    try { return tipOf(by, (await ask<IndicatorRow>(SQL.indicators, [pair, tf, null, count])).rows.map(print)); } catch (e) { console.error(e instanceof Error ? e.message : "The measures did not answer"); return "failed"; }
  },
  prices: async (pair) => (await ask<PriceRow>(SQL.prices, [pair])).rows,
  status: async () => (await ask<StatusRow>(SQL.status)).rows,
  coverage: async (pair) => (await ask<CoverageRow>(SQL.coverage, [pair])).rows,
};
