/** The backend, asked over HTTP. Needs the platform running: `npm run start`, and then `npm test`. INVENTED DATA. */
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import http from "node:http";
import test from "node:test";
import { assetHealth } from "../src/server/calculate.ts";

const URL_ = process.env.SULTAN_URL ?? "http://127.0.0.1:3001";
const get = async (p: string) => { const r = await fetch(URL_ + p); return { status: r.status, cache: r.headers.get("cache-control"), body: await r.json().catch(() => null) }; };
const market = JSON.parse(readFileSync(new URL("../src/server/demo/data/market.json", import.meta.url), "utf-8"));
const ROUTES = ["overview", "market", "health", "status", "asset?pair=BTCUSDT", "series?pair=BTCUSDT&timeframe=4h"];
const ask = (r: string, view: string) => get(`/api/v1/${r}${r.includes("?") ? "&" : "?"}view=${view}`);

test("the operational view gives no data, and it is the one by default", async () => {
  for (const r of ROUTES) for (const a of [await ask(r, "operational"), await get(`/api/v1/${r}`)]) {
    assert.equal(a.status, 200);
    assert.deepEqual([a.body.view, a.body.available, a.body.synthetic, a.body.asOf, "data" in a.body], ["operational", false, false, null, false], r);
  }
});
test("every answer of the demonstration says that it is synthetic, and none is kept", async () => {
  for (const r of ROUTES) { const a = await ask(r, "demo"); assert.equal(a.body.synthetic, true, r); assert.equal(a.cache, "no-store", r); }
});
test("the universe is the 29 assets of Build, in two timeframes", async () => {
  const a = await ask("market", "demo"), list = readFileSync(new URL("../../../99 History/V2_1_ASSET_LIST.md", import.meta.url), "utf-8");
  const pairs = [...new Set(a.body.data.map((r: { pair: string }) => r.pair))] as string[];
  assert.equal(pairs.length, 29); assert.equal(a.body.data.length, 58);
  for (const p of pairs) assert.ok(new RegExp(`\\b${p.replace("USDT", "")}(USDT)?\\b`).test(list), p);
});
test("the 58 series: columns of one length, gaps counted, signals on their candle", async () => {
  let signals = 0, gaps = 0;
  for (const m of market.market) {
    const { series: s, signals: x, minimum } = (await get(`/api/v1/series?view=demo&pair=${m.pair}&timeframe=${m.timeframe}`)).body.data;
    for (const k of ["o", "h", "l", "c", "v", "m", "k"]) assert.equal(s[k].length, s.t.length, `${m.pair} ${k}`);
    assert.equal(s.expected - s.total, s.gaps.reduce((n: number, g: { missing: number }) => n + g.missing, 0), m.pair);
    s.t.forEach((_: number, i: number) => assert.ok(s.l[i] <= Math.min(s.o[i], s.c[i]) && s.h[i] >= Math.max(s.o[i], s.c[i]), `${m.pair} ${i}`));
    assert.equal(minimum, 1.5);
    for (const g of x) { assert.equal(Date.parse(g.published_at) - Date.parse(g.candle), m.timeframe === "4h" ? 14.4e6 : 86.4e6); assert.ok(g.volume_ratio >= minimum, "a signal without high volume"); }
    signals += x.length; gaps += s.gaps.length;
  }
  assert.ok(signals > 100 && gaps === 1, `${signals} signals, ${gaps} gaps`);
});
test("General adds what the series say", async () => {
  const o = (await ask("overview", "demo")).body.data, rows = market.market;
  assert.equal(o.seriesCurrent, rows.filter((r: { data_state: string }) => r.data_state === "current").length);
  for (const b of o.breadth) assert.equal(b.rising + b.falling + b.ranging + b.indeterminate + b.unread, 29);
  for (const k of ["positions", "pnl", "profit", "fearGreed", "probability"]) assert.ok(!(k in o), k);
});
test("what is not in the closed lists is refused, always with the same answer", async () => {
  for (const q of ["pair=XXX&timeframe=4h", "pair=btcusdt&timeframe=4h", "pair=BTCUSDT&timeframe=5h", "pair=../market&timeframe=4h", "pair=&timeframe=", "pair=BTCUSDT'--&timeframe=4h"]) {
    const a = await get(`/api/v1/series?view=demo&${q}`);
    assert.deepEqual([a.status, a.body], [404, { error: "Not found" }], q);
  }
  assert.equal((await get("/api/v1/market?view=real")).status, 404);
});
test("only this computer, and only reading", async () => {
  const at = new URL(URL_);
  const status = (host: string) => new Promise((ok, no) => http.get({ host: at.hostname, port: at.port, path: "/api/v1/market?view=demo", headers: { host } }, (r) => { r.resume(); ok(r.statusCode); }).on("error", no));
  for (const h of ["example.com", "192.168.1.20:3001", "sultan.local"]) assert.equal(await status(h), 404, h);
  assert.equal(await status(at.host), 200);
  for (const method of ["POST", "PUT", "PATCH", "DELETE"]) assert.equal((await fetch(`${URL_}/api/v1/market`, { method })).status, 405, method);
});
test("the methodology is read from the frozen rule and its fingerprint is the approved one", async () => {
  const m = (await get("/api/v1/methodology")).body.data, rule = readFileSync(new URL("../../../99 History/V2_D2_RULE_1_0.md", import.meta.url), "utf-8").replace(/[`*]/g, "");
  assert.equal(m.rule.matches, true); assert.equal(m.rule.elements.length, 11); assert.equal(m.rule.broken.length, 7);
  for (const e of m.rule.elements) assert.ok(rule.includes(e.text), e.name);
});
test("every explanation names its part of a document, and all are still the ones it was written from", async () => {
  const m = (await get("/api/v1/methodology")).body.data;
  assert.equal(Object.keys(m.origins).length, 19);
  for (const [id, o] of Object.entries(m.origins) as [string, { same: boolean | null; file: string }][]) assert.equal(o.same, true, `${id}: ${o.file}`);
  assert.equal(m.inventory.length, 26);
  for (const a of m.inventory) { const raw = readFileSync(new URL(`../../../../${a.file}`, import.meta.url)); assert.equal(a.fingerprint, createHash("sha256").update(raw).digest("hex"), a.file); assert.equal(a.bytes, raw.length); }
  assert.ok(!m.inventory.some((a: { file: string }) => /\.env|secret|results|SHARED/i.test(a.file)));
});
test("the health of the 29 assets, in 4h and 1D, says only what a producer left", async () => {
  let warned = 0;
  for (const pair of new Set(market.market.map((r: { pair: string }) => r.pair)) as Set<string>) {
    const a = (await get(`/api/v1/asset?view=demo&pair=${pair}`)).body.data;
    assert.equal(a.pair, pair);
    for (const tf of ["4h", "1d"]) {
      const s = a.sides[tf], e = market.evidence.find((x: { pair: string; timeframe: string }) => x.pair === pair && x.timeframe === tf), step = tf === "4h" ? 14.4e6 : 86.4e6, id = `${pair} ${tf}`;
      const state = (x: string) => s.stages.find((g: { id: string }) => g.id === x).state;
      assert.deepEqual(s.stages.map((g: { id: string }) => g.id), ["download", "availability", "verification", "indicators", "structure", "signals"], id);
      assert.equal(Date.parse(s.lastDownloaded), Date.parse(e.last_saved) + step, id); assert.equal(Date.parse(s.lastConfirmed), Date.parse(e.last_final) + step, id);
      assert.equal(s.expected - s.present, s.missing, id); assert.equal(s.gaps.reduce((n: number, g: { missing: number }) => n + g.missing, 0), s.missing, id);
      assert.equal(state("verification") === "ok", e.waiting + e.disputed === 0, id); assert.equal(state("availability") === "ok", s.missing === 0, id);
      if (!e.indicators_valid) assert.notEqual(state("indicators"), "ok", id);
      if (!e.structure_valid) assert.notEqual(state("structure"), "ok", id);
      for (const g of s.gaps) assert.equal(g.why, null, "no document gives a reason, and then none is given");
      warned += s.stages.filter((g: { state: string }) => g.state !== "ok").length;
    }
  }
  assert.ok(warned > 5);
});
test("without a record of the producer the state is `none`, and never a good one", () => {
  const m = market.market.find((r: { pair: string; timeframe: string }) => r.pair === "BTCUSDT" && r.timeframe === "4h"), t = [Date.parse(m.last_closed_at) / 1000 - 14400];
  const series = (tf: string) => ({ pair: "BTCUSDT", timeframe: tf, t, o: [1], h: [1], l: [1], c: [1], v: [1], m: [null], k: "-", first: m.candle, total: 1, expected: 1, gaps: [], row: m });
  const a = assetHealth("BTCUSDT", { "4h": { series: series("4h"), evidence: null }, "1d": { series: series("1d"), evidence: null } } as never, { download: null, signals: null });
  for (const s of Object.values(a.sides)) { assert.ok(s.stages.every((g) => g.state === "none" && g.word === "Sin evidencia")); assert.deepEqual([s.lastDownloaded, s.lastConfirmed], [null, null]); }
});
test("an asset out of the list is refused, as any other thing", async () => {
  for (const q of ["pair=XXX", "pair=btcusdt", "pair=", "pair=../evidence", ""]) { const a = await get(`/api/v1/asset?view=demo&${q}`); assert.deepEqual([a.status, a.body], [404, { error: "Not found" }], q); }
});
test("the cut is the moment of the data, and not the clock", async () => {
  const a = (await get("/api/v1/status?view=demo")).body;
  assert.equal(a.data.cut, a.asOf); assert.ok(Date.now() - Date.parse(a.data.cut) > 3.6e6);
  assert.ok(market.market.every((r: { last_closed_at: string }) => Date.parse(r.last_closed_at) <= Date.parse(a.data.cut)));
});
test("the demonstration has signals of the reserve, to prove that they are not drawn", async () => {
  for (const [pair, side] of [["SOLUSDT", "bearish"], ["ADAUSDT", "bullish"]]) {
    const x = (await get(`/api/v1/series?view=demo&pair=${pair}&timeframe=4h`)).body.data.signals.filter((g: { on_chart: boolean }) => !g.on_chart);
    assert.deepEqual(x.map((g: { side: string; current: boolean }) => [g.side, g.current]), [[side, true]], pair);
  }
});
test("the source has no address, key nor package of a database or an exchange", async () => {
  const p = JSON.parse(readFileSync(new URL("../package.json", import.meta.url), "utf-8"));
  assert.ok(!Object.keys({ ...p.dependencies, ...p.devDependencies }).some((n) => /^(pg|postgres|ccxt|binance|prisma|knex)/.test(n)));
  for (const v of Object.values({ ...p.dependencies, ...p.devDependencies })) assert.match(v as string, /^\d+\.\d+\.\d+$/);
});
