import "server-only";
import type { Timeframe, View } from "@/lib/contract";
import * as demo from "./demo/history";
import { operationalPrices } from "./operational/prices";
import type { CandleRow, CoverageRow, PriceRow, StatusRow } from "./prices";

/** Who answers the four functions of prices. Apart from the rest (source.ts): a price does not wait for a signal. */
export interface PriceSource {
  readonly synthetic: boolean;
  unavailable(): Promise<string | null>;
  candles(pair: string, timeframe: Timeframe, before: string | null, count: number): Promise<CandleRow[]>;
  prices(pair: string | null): Promise<PriceRow[]>;
  status(): Promise<StatusRow[]>;
  coverage(pair: string): Promise<CoverageRow[]>;
}
const invented: PriceSource = { synthetic: true, unavailable: async () => null, candles: demo.candles, prices: demo.prices, status: demo.status, coverage: demo.coverage };
export const priceSource = (view: View): PriceSource => (view === "demo" ? invented : operationalPrices);
