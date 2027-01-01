import "server-only";
import { readFile, stat } from "node:fs/promises";
import path from "node:path";
import { Pool, type PoolConfig } from "pg";
import type { PriceSource } from "../price-source";
import { type CandleRow, type CoverageRow, type PriceRow, SQL, type StatusRow } from "../prices";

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
async function ask<T>(text: string, values: unknown[] = []): Promise<T[]> {
  const p = await open();
  try {
    const db = await p.connect();
    let broken = true;
    try {
      await db.query("BEGIN TRANSACTION READ ONLY");
      if ((await db.query("SELECT current_user::text AS who")).rows[0].who !== USER) throw new Error("Not the user of the web");
      const rows = (await db.query({ text, values, types: { getTypeParser: ((oid: number) => parser(oid)) as never } })).rows as T[];
      await db.query("COMMIT"); broken = false;
      return rows;
    } finally { db.release(broken); }
  } catch (e) { throw new Error(`The database of the prices did not answer: ${code(e)}`); }
}

export const operationalPrices: PriceSource = {
  synthetic: false,
  unavailable: async () => ((await config()) ? null : OFF),
  candles: (pair, tf, before, count) => ask<CandleRow>(SQL.candles, [pair, tf, before, count]),
  prices: (pair) => ask<PriceRow>(SQL.prices, [pair]),
  status: () => ask<StatusRow>(SQL.status),
  coverage: (pair) => ask<CoverageRow>(SQL.coverage, [pair]),
};
