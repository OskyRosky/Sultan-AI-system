import type { CandlePage } from "./contract.ts";

/** Every figure of one candle that Build gives, as it is written: the seven of Binance, the trades, whether it is confirmed, what is missing before it and its mean of volume. */
const row = (p: CandlePage, i: number) => `${p.t[i]}|${p.o[i]}|${p.h[i]}|${p.l[i]}|${p.c[i]}|${p.base[i]}|${p.usdt[i]}|${p.trades[i]}|${p.state[i]}|${p.missing[i]}|${p.mean[i]}\n`;
/**
 * One word for some candles, in order: 53 bits, the same in the server and in the page. With it, a page knows whether what it holds is still what there is without bringing it again.
 * It is to notice a change, and not to protect from anybody: nothing is decided by it but asking again.
 */
export function printOf(p: CandlePage, a = 0, z = p.t.length): string {
  let x = 0xdeadbeef, y = 0x41c6ce57;
  for (let i = a; i < z; i++) for (const s = row(p, i), n = { k: 0 }; n.k < s.length; n.k++) { const c = s.charCodeAt(n.k); x = Math.imul(x ^ c, 2654435761); y = Math.imul(y ^ c, 1597334677); }
  x = Math.imul(x ^ (x >>> 16), 2246822507) ^ Math.imul(y ^ (y >>> 13), 3266489909);
  y = Math.imul(y ^ (y >>> 16), 2246822507) ^ Math.imul(x ^ (x >>> 13), 3266489909);
  return `${z - a}-${(4294967296 * (2097151 & y) + (x >>> 0)).toString(36)}`;
}
