/**
 * Local historical OHLCV export (Stage 02 curated Parquet → JSON).
 * Produced offline by `scripts/export_ohlcv.py`; never fetched from a market.
 */
import { promises as fs } from "node:fs";
import path from "node:path";

export interface OhlcvGap {
  after: string;
  before: string;
  missing_candles: number;
}

export interface OhlcvDataset {
  file: string;
  sha256: string;
  symbol: string;
  timeframe: string;
  exchanges: string[];
  sources: string[];
  source_files: number;
  rows_read: number;
  contract_invalid_rows: number;
  duplicate_rows: number;
  conflicting_keys: number;
  unresolved_conflicts: number;
  valid_candles: number;
  first_candle_utc: string;
  last_candle_utc: string;
  gaps: OhlcvGap[];
  missing_candles_total: number;
  latest_ingested_at_utc: string;
}

export interface OhlcvManifest {
  generated_at_utc: string;
  generator: string;
  source: string;
  resolution_rule: string;
  gap_policy: string;
  datasets: OhlcvDataset[];
}

export const OHLCV_PUBLIC_PATH = "/data/ohlcv";
export const TIMEFRAME_LABEL: Record<string, string> = { "1d": "1 día", "4h": "4 horas" };
export const TIMEFRAME_MS: Record<string, number> = { "1d": 86_400_000, "4h": 14_400_000 };

/** Reads the manifest from the prototype's own public folder (server side only). */
export async function readOhlcvManifest(): Promise<OhlcvManifest | null> {
  try {
    const file = path.join(process.cwd(), "public", "data", "ohlcv", "manifest.json");
    const raw = await fs.readFile(file, "utf-8");
    const m = JSON.parse(raw) as OhlcvManifest;
    return Array.isArray(m.datasets) ? m : null;
  } catch {
    return null;
  }
}

/** "2026-12-04T20:00:00Z" → "2026-12-04 20:00 UTC" */
export function fmtUtc(iso: string): string {
  return iso.replace("T", " ").replace(/:00Z$/, "").replace(/Z$/, "") + " UTC";
}

export function closeTimeUtc(iso: string, timeframe: string): string {
  const ms = Date.parse(iso) + (TIMEFRAME_MS[timeframe] ?? 0);
  return new Date(ms).toISOString().replace(/\.000Z$/, "Z");
}
