/* ONLY FOR THE TESTS. Loaded before the web with `node --require`, it takes the place of `fetch`: nobody reaches Binance. What it answers, and what time it is, are read from the file
   FAKE_BINANCE, and each question is written in FAKE_BINANCE + ".log". The code of the web has no switch for this. */
const fs = require("node:fs"), file = process.env.FAKE_BINANCE, real = Date.now;
const order = () => { try { return JSON.parse(fs.readFileSync(file, "utf8")); } catch { return {}; } };
let kept = {}, read = 0, going = 0;
const now_ = () => { const t = real(); if (t - read > 40) { read = t; kept = order(); } return kept; };
if (file) {
  Date.now = () => real() + (now_().shift ?? 0);
  const answer = async (input, init) => {
    const url = new URL(String(input instanceof Request ? input.url : input)), o = order(), q = url.searchParams, step = q.get("interval") === "1d" ? 86400000 : 14400000;
    fs.appendFileSync(`${file}.log`, JSON.stringify({ t: real(), url: url.href, method: init?.method, redirect: init?.redirect, going }) + "\n");      // going: how many are on their way, this one included
    if (o.delay) await new Promise((r) => setTimeout(r, o.delay));
    if (o.mode === "silence") return new Promise((_, no) => init.signal.addEventListener("abort", () => no(new Error("aborted"))));
    if (o.mode === "down") throw new TypeError("fetch failed");
    if (typeof o.mode === "number") return new Response("{\"code\":-1003,\"msg\":\"SECRET TEXT OF BINANCE\"}", { status: o.mode, headers: o.after ? { "retry-after": String(o.after) } : {} });
    if (o.mode === "html") return new Response("<html>not json</html>");
    const start = Math.floor(Date.now() / step) * step - (o.mode === "before" ? step : 0), p = o.prices?.[q.get("symbol")] ?? o.price ?? "61234.56000000", hi = String(Number(p) * 1.01), lo = String(Number(p) * 0.99);
    return Response.json([[start, p, hi, lo, p, o.base ?? "12.50000000", start + step - 1, o.usdt ?? "765432.00000000", 321, "0", "0", "0"]]);
  };
  globalThis.fetch = async (input, init) => { going++; try { return await answer(input, init); } finally { going--; } };
}
