import "server-only";
import type { Measures, Timeframe, View } from "@/lib/contract";
import * as demo from "./demo/history";
import { operationalPrices } from "./operational/prices";
import type { Candles, CoverageRow, PriceRow, StatusRow } from "./prices";

/** Who answers the functions of prices, and the one of the measures with its candles. Apart from the rest (source.ts): a price does not wait for a signal. */
export interface PriceSource {
  readonly synthetic: boolean;
  unavailable(): Promise<string | null>;
  /** The fingerprint of the function of the measures, if it is there to be asked for. */
  measured(): Promise<string | null>;
  /** Of which calculation the measures of one whole series are now. It never stops a price: if it fails, it says so. */
  measures(pair: string, timeframe: Timeframe): Promise<Measures>;
  /** The same of its last candles alone, for Market. */
  tip(pair: string, timeframe: Timeframe, count: number): Promise<string>;
  /** `bare`: without the measures, that are not asked for. */
  candles(pair: string, timeframe: Timeframe, before: string | null, count: number, bare?: boolean): Promise<Candles>;
  prices(pair: string | null): Promise<PriceRow[]>;
  status(): Promise<StatusRow[]>;
  coverage(pair: string): Promise<CoverageRow[]>;
}
const invented: PriceSource = { synthetic: true, unavailable: async () => null, measured: async () => demo.BY, measures: demo.measures, tip: demo.tip, candles: demo.candles, prices: demo.prices, status: demo.status, coverage: demo.coverage };
export const priceSource = (view: View): PriceSource => (view === "demo" ? invented : operationalPrices);
