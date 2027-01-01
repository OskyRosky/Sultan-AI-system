import "server-only";
import { promises as fs } from "node:fs";
import path from "node:path";
import type { Evidence, Job, MarketAsset, MarketRow, Run, Series, Signal, Timeframe } from "@/lib/contract";
import { assetHealth, gaps, health, overview, side, STEP } from "../calculate";
import type { Source } from "../source";
import { added } from "./history";

/** SYNTHETIC. Invented prices, calculated by a copy of the engine of Build. Made by `scripts/make_demo.py`. */
type RawSeries = Omit<Series, "pair" | "timeframe" | "expected" | "gaps" | "row">;
interface Raw { pair: string; series: Record<Timeframe, RawSeries>; signals: (Omit<Signal, "key" | "current"> & { can_be_shown: boolean })[] }
interface RawMarket { synthetic: true; status: { at: string }; market: MarketRow[]; runs: Run[]; jobs: { update: Job | null; signals: Job | null }; evidence: Evidence[] }

const DIR = path.join(process.cwd(), "src/server/demo/data");
const kept = new Map<string, Promise<unknown>>();
function read<T>(name: string): Promise<T> {
  let x = kept.get(name);
  if (!x) kept.set(name, (x = fs.readFile(path.join(DIR, `${name}.json`), "utf-8").then(JSON.parse)));
  return x as Promise<T>;
}
const all = () => read<RawMarket>("market");

async function signals(pair: string, timeframe: Timeframe): Promise<Signal[]> {
  const { status } = await all();
  return (await read<Raw>(pair)).signals.filter((s) => s.can_be_shown && s.timeframe === timeframe)
    .map(({ can_be_shown: _, ...s }) => ({ ...s, key: `${s.pair}-${s.timeframe}-${s.side}-${Date.parse(s.candle) / 1000}`, current: s.published_at <= status.at && Date.parse(status.at) < Date.parse(s.window_end) }));
}
async function series(pair: string, timeframe: Timeframe): Promise<Series> {
  const row = (await all()).market.find((r) => r.pair === pair && r.timeframe === timeframe)!;
  const s = (await read<Raw>(pair)).series[timeframe];
  const older = added(pair, timeframe, Date.parse(s.first) / 1000);      // the invented history before that, as Precios shows it
  return { pair, timeframe, ...s, first: new Date(older.first * 1000).toISOString(), total: older.total + s.total, expected: (s.t[s.t.length - 1] - older.first) / STEP[timeframe] + 1, gaps: [...older.gaps, ...gaps(s.t, timeframe)], row };
}

export const demo: Source = {
  synthetic: true,
  unavailable: async () => null,
  now: async () => (await all()).status.at,
  market: async () => (await all()).market,
  signals, series,
  async overview(minimum) {
    const { market, runs } = await all(), found: Signal[] = [], assets = new Map<string, MarketAsset>();
    for (const r of market) {
      const mine = await signals(r.pair, r.timeframe), a = assets.get(r.pair) ?? { pair: r.pair, contract: r.contract, sides: {} as MarketAsset["sides"] };
      a.sides[r.timeframe] = side(r, await series(r.pair, r.timeframe), mine, minimum);
      assets.set(r.pair, a);
      found.push(...mine);
    }
    return overview(market, [...assets.values()], minimum, found, runs);
  },
  async health() {
    const { market, runs } = await all();
    return health(market, await Promise.all(market.map((r) => series(r.pair, r.timeframe))), runs);
  },
  async asset(pair) {
    const { evidence, jobs } = await all(), of = async (tf: Timeframe) => ({ series: await series(pair, tf), evidence: evidence.find((e) => e.pair === pair && e.timeframe === tf) ?? null });
    return assetHealth(pair, { "4h": await of("4h"), "1d": await of("1d") }, { download: jobs.update, signals: jobs.signals });
  },
};
