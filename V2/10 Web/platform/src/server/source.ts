import "server-only";
import type { AssetHealth, Health, MarketRow, Overview, Series, Signal, Timeframe, View } from "@/lib/contract";
import { demo } from "./demo/source";
import { operational } from "./operational/source";

/** What each source has to answer. PostgreSQL will be one more source, behind these same questions. The prices and their history are apart, in price-source.ts. Nothing here writes. */
export interface Source {
  readonly synthetic: boolean;
  /** Null when it can answer. Otherwise the reason, in the words of the screen. */
  unavailable(): Promise<string | null>;
  now(): Promise<string>;
  market(): Promise<MarketRow[]>;
  signals(pair: string, timeframe: Timeframe): Promise<Signal[]>;
  series(pair: string, timeframe: Timeframe): Promise<Series>;
  /** `minimum`: the least high volume, as rule 1.0 writes it. */
  overview(minimum: number | null): Promise<Overview>;
  health(): Promise<Health>;
  asset(pair: string): Promise<AssetHealth>;
}

export const source = (view: View): Source => (view === "demo" ? demo : operational);
