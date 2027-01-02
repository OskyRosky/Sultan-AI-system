import { createHash } from "node:crypto";
import type { Sum } from "../lib/contract.ts";
import type { IndicatorRow } from "./prices.ts";

/**
 * Of which calculation the measures of a page are. **It comes from what Build gives, and from nothing else:** each row has the fingerprint of its nine values, and a series has the sum of them all.
 * If one value of any date changes, appears or goes, the sum is another one. It needs no column more of the function, nor to know when nor why Build calculated.
 */
const NINE = ["sma_20", "sma_50", "ema_20", "ema_50", "rsi_14", "macd", "macd_signal", "atr_14", "close_vs_high_52w"] as const;
/** The fingerprint of the nine values of one candle, to the last bit, in 48 bits. Null without measures. */
export function print(r: IndicatorRow): number | null {
  if (r.formulas === null) return null;
  const b = Buffer.alloc(NINE.length * 9);
  NINE.forEach((k, i) => { const x = r[k]; b[i * 9] = x === null ? 0 : 1; b.writeDoubleBE(x ?? 0, i * 9 + 1); });
  return createHash("sha256").update(b).digest().readUIntBE(0, 6);
}
/** A whole series. `n` and `sum`: how many rows with measures there are before each candle, and the sum of their fingerprints; the last one, of all. */
export interface Digest { at: Map<number, number>; t: number[]; rev: (number | null)[]; n: number[]; sum: bigint[] }
export function digest(t: number[], rev: (number | null)[]): Digest {
  const n = [0], sum = [BigInt(0)];
  rev.forEach((x, i) => { n.push(n[i] + (x === null ? 0 : 1)); sum.push(sum[i] + BigInt(x ?? 0)); });
  return { at: new Map(t.map((x, i) => [x, i])), t, rev, n, sum };
}
export const whole = (d: Digest): Sum => ({ n: d.n[d.t.length], sum: String(d.sum[d.t.length]) });
/** What there is before a page, if the page is the one that the digest has, candle by candle. Null: the series changed since, and it has to be looked at again. */
export function olderThan(d: Digest, t: number[], rev: (number | null)[]): Sum | null {
  const i = t.length ? d.at.get(t[0]) : undefined;
  return i === undefined || !t.every((x, k) => d.t[i + k] === x && d.rev[i + k] === rev[k]) ? null : { n: d.n[i], sum: String(d.sum[i]) };
}
