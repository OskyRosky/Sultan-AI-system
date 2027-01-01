/** The backend, asked over HTTP. Needs the platform running: `npm run start`, and then `npm test`. INVENTED DATA. */
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readdirSync, readFileSync } from "node:fs";
import http from "node:http";
import test from "node:test";
import { assetHealth, overview, side } from "../src/server/calculate.ts";
import { CONTEXT, contextOf, dailyReason, unverified } from "../src/lib/format.ts";
import { closeOf, daysOf } from "../src/lib/days.ts";
import { called, doubtful, FILTER, listed, match, NAME, pageOf, read, SORTS, sorted, START, valid, worth, write } from "../src/lib/market.ts";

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
/* Phase 3, Market. */
type Any = any; // eslint-disable-line
const DAY = 86400, LONG: Record<string, number> = { "4h": 14400, "1d": 86400 };
const board = async () => (await ask("overview", "demo")).body.data as Any;
const seriesOf = async (pair: string, tf: string) => (await get(`/api/v1/series?view=demo&pair=${pair}&timeframe=${tf}`)).body.data as Any;
const rowOf = (pair: string, tf: string) => market.market.find((r: Any) => r.pair === pair && r.timeframe === tf);

test("Market: exactly the 29 assets of Build, and 58 asset and timeframe", async () => {
  const o = await board(), pairs = o.market.map((a: Any) => a.pair);
  assert.equal(pairs.length, 29); assert.equal(new Set(pairs).size, 29);
  assert.deepEqual([...pairs].sort(), [...new Set(market.market.map((r: Any) => r.pair))].sort());
  assert.equal(o.market.flatMap((a: Any) => Object.keys(a.sides)).length, 58);
  for (const a of o.market) { assert.deepEqual(Object.keys(a.sides).sort(), ["1d", "4h"]); assert.ok(NAME[a.pair.replace("USDT", "")], a.pair); for (const tf of ["4h", "1d"]) assert.equal(a.sides[tf].timeframe, tf); }
  assert.equal(o.minimum, 1.5);
});
test("Market: every figure is the one of its series, and each change is between two closes at the exact hour", async () => {
  let changes = 0;
  for (const a of (await board()).market) for (const tf of ["4h", "1d"]) {
    const x = a.sides[tf], r = rowOf(a.pair, tf), { series: s, signals } = await seriesOf(a.pair, tf), id = `${a.pair} ${tf}`, shown = ["current", "waiting", "old"].includes(r.data_state);
    assert.deepEqual([x.state, x.closedAt, x.condition, x.close, x.volumeRatio], [r.data_state, r.closed_at, r.condition, r.close, r.volume_ratio], id);
    for (const [k, lo, hi] of [["support", r.support_low, r.support_high], ["resistance", r.resistance_low, r.resistance_high]] as const) {
      if (lo === null) { assert.equal(x[k], null, id); continue; }
      assert.deepEqual([x[k].low, x[k].high], [lo, hi], id);
      const far = r.close > hi ? (hi - r.close) / r.close : r.close < lo ? (lo - r.close) / r.close : 0; assert.ok(Math.abs(x[k].away - far * 100) < 1e-9, id);
    }
    assert.deepEqual(x.signals.map((g: Any) => [g.key, g.state, g.verification]), signals.filter((g: Any) => g.current && g.state !== "silenced").sort((p: Any, q: Any) => q.published_at.localeCompare(p.published_at) || p.side.localeCompare(q.side)).map((g: Any) => [g.key, g.state, g.verification]), id);
    if (!shown) continue;
    const at = Date.parse(r.candle) / 1000, close = new Map<number, number>(s.t.map((t: number, i: number) => [t, s.c[i]]));
    assert.ok(Math.abs(close.get(at)! / r.close - 1) < 1e-5, `${id}: the last close`);
    for (const [k, days] of [["d1", 1], ["d7", 7], ["d30", 30]] as const) {
      const then = close.get(at - days * DAY); changes++;
      assert.equal(Date.parse(x.moves[k].from) / 1000, at - days * DAY + LONG[tf], `${id} ${k}: the hour of the close that it is compared with`);
      if (then === undefined) assert.deepEqual([x.moves[k].value, x.moves[k].why], [null, "gap"], id); else assert.ok(Math.abs(x.moves[k].value - ((close.get(at)! - then) / then) * 100) < 1e-9, `${id} ${k}`);
    }
    x.spark.forEach((v: number | null, i: number) => assert.equal(v, close.get(at - (x.spark.length - 1 - i) * LONG[tf]) ?? null, `${id}: the line, place ${i}`));
  }
  assert.equal(changes, 54 * 3, "58 series, and 4 that by their state give no figure");
});
test("Market: each state of the data allows what the contract says, and nothing else", async () => {
  const seen = new Set<string>();
  for (const a of (await board()).market) for (const tf of ["4h", "1d"]) {
    const x = a.sides[tf], figures = [x.close, x.condition, x.volumeRatio, x.volumeHigh, x.support, x.resistance, ...Object.values(x.moves).map((m: Any) => m.value)]; seen.add(x.state);
    if (x.state === "old, only its date") { assert.ok(figures.every((v) => v === null) && x.behind === null && x.reason === null && x.nextAt === null && x.closedAt); assert.deepEqual([x.spark, x.signals], [[], []]); }
    if (x.state === "no definitive reading") { assert.ok(figures.every((v) => v === null) && x.reason); assert.deepEqual(x.spark, []); }
    if (x.state === "waiting") assert.ok(x.close !== null && x.behind === 1 && x.nextAt > x.closedAt);
    if (x.state === "old") assert.ok(x.close !== null && x.behind >= 2);
  }
  assert.equal(seen.size, 5, "the demonstration has the five states");
});
test("Market: a missing candle of reference gives no change, and neither a neighbour, a zero nor another timeframe takes its place", async () => {
  const { series: s, signals } = await seriesOf("BNBUSDT", "4h"), r = rowOf("BNBUSDT", "4h"), end = Date.parse(r.candle) / 1000;
  const without = (...gone: number[]) => { const keep = s.t.map((t: number) => !gone.includes(t)), cut = (k: string) => s[k].filter((_: Any, i: number) => keep[i]); return { ...s, t: cut("t"), c: cut("c") }; };
  const whole = side(r, s, signals, 1.5), one = side(r, without(end - 7 * DAY), signals, 1.5);
  assert.deepEqual([one.moves.d7.value, one.moves.d7.why], [null, "gap"]); assert.deepEqual([one.moves.d1, one.moves.d30], [whole.moves.d1, whole.moves.d30]);
  const all = side(r, without(end - DAY, end - 7 * DAY, end - 30 * DAY), signals, 1.5).moves; assert.ok(Object.values(all).every((m) => m.value === null && m.why === "gap"));
  const young = side(r, { ...without(...s.t.filter((t: number) => t < end - 10 * DAY)), first: new Date((end - 10 * DAY) * 1000).toISOString() }, signals, 1.5).moves; assert.deepEqual([young.d7.why, young.d30.value, young.d30.why], [null, null, "history"]);
  const hole = side(r, without(end - 3 * 14400), signals, 1.5).spark; assert.equal(hole.at(-4), null); assert.equal(hole.filter((v) => v === null).length, 1);
  const list = [{ pair: "AUSDT", contract: "spot", sides: { "4h": one, "1d": one } }, { pair: "BUSDT", contract: "spot", sides: { "4h": whole, "1d": whole } }];
  for (const dir of ["asc", "desc"] as const) assert.equal(sorted(list, "cambio7", dir, "4h")[1].pair, "AUSDT", "without a figure, at the end");
});
test("Market: 4h and 1D do not mix", async () => {
  const o = await board(), differ = o.market.filter((a: Any) => a.sides["4h"].condition !== a.sides["1d"].condition), eth = o.market.find((a: Any) => a.pair === "ETHUSDT").sides;
  assert.ok(differ.length > 5); assert.deepEqual([eth["4h"].condition, eth["1d"].condition], [null, rowOf("ETHUSDT", "1d").condition]);
  for (const a of o.market) for (const [tf, k] of [["4h", "condicion4h"], ["1d", "condicion1d"]] as const) for (const other of ["4h", "1d"] as const) assert.equal(worth(a, k, other), worth(a, k, tf), "the column of a condition does not depend on the timeframe that is open");
});
test("Market: the reserve. With the hidden signals or without them, the same answer, order and counts", async () => {
  const rows = market.market, some: Any[] = [], every: Any[] = [], A: Any[] = [], B: Any[] = [];
  for (const pair of [...new Set(rows.map((r: Any) => r.pair))] as string[]) {
    const x: Any = { pair, contract: "spot", sides: {} }, y: Any = { pair, contract: "spot", sides: {} };
    for (const tf of ["4h", "1d"]) {
      const { series: s, signals } = await seriesOf(pair, tf), now = signals.filter((g: Any) => g.current), past = signals.filter((g: Any) => !g.current);
      const invented = ["bullish", "bearish"].map((d) => ({ ...(signals[0] ?? { key: "x", published_at: "2026-06-01T00:00:00Z", verification: "verified" }), side: d, state: "issued", key: `hidden-${d}`, current: false, published_at: "2026-12-20T00:00:00Z" }));
      x.sides[tf] = side(rowOf(pair, tf), s, now, 1.5); y.sides[tf] = side(rowOf(pair, tf), s, [...invented, ...past, ...now], 1.5); some.push(...now); every.push(...invented, ...past, ...now);
    }
    A.push(x); B.push(y);
  }
  assert.ok(every.length > some.length + 100);
  assert.deepEqual(overview(rows, B, 1.5, every, market.runs), overview(rows, A, 1.5, some, market.runs));
  for (const marco of ["4h", "1d"] as const) {
    for (const senal of Object.keys(FILTER.senal) as (keyof typeof FILTER.senal)[]) assert.deepEqual(B.filter((a) => match(a, { ...START, marco, senal })).map((a) => a.pair), A.filter((a) => match(a, { ...START, marco, senal })).map((a) => a.pair));
    for (const k of SORTS) for (const dir of ["asc", "desc"] as const) assert.deepEqual(sorted(B, k, dir, marco).map((a) => a.pair), sorted(A, k, dir, marco).map((a) => a.pair));
  }
  const said = JSON.stringify((await board()).market); assert.doesNotMatch(said, /on_chart|reserv|hidden|silenced/i);
});
test("Market: filters, alone and together, and every order, against another way of calculating them", async () => {
  const all = (await board()).market as Any[], words: Any = { alza: "rising", lateral: "ranging", indeterminada: "indeterminate", baja: "falling" }, keys = (x: object) => Object.keys(x) as Any[]; let tried = 0;
  for (const marco of ["4h", "1d"] as const) for (const condicion of keys(FILTER.condicion)) for (const senal of keys(FILTER.senal)) for (const volumen of keys(FILTER.volumen)) for (const datos of keys(FILTER.datos)) {
    const want = all.filter((a) => { const s = a.sides[marco], on = s.state === "current";
      return (!condicion || (condicion === "sin" ? !(on && s.condition) : on && s.condition === words[condicion])) && (!senal || (senal === "ninguna" ? !s.signals.length : senal === "sinverificar" ? s.signals.some((g: Any) => g.state === "not verified now") : s.signals.some((g: Any) => g.state === "issued" && g.side === (senal === "alcista" ? "bullish" : "bearish")))) && (!volumen || (on && s.volumeRatio !== null && s.volumeRatio >= 1.5 === (volumen === "alto"))) && (!datos || (datos === "aldia" ? on : datos === "atrasado" ? s.state.startsWith("old") : ["waiting", "no definitive reading"].includes(s.state))); });
    assert.deepEqual(all.filter((a) => match(a, { ...START, marco, condicion, senal, volumen, datos })), want); tried++;
  }
  assert.equal(tried, 2 * 6 * 5 * 3 * 4);
  for (const b of (await board()).breadth) for (const [k, c] of [["rising", "alza"], ["ranging", "lateral"], ["indeterminate", "indeterminada"], ["falling", "baja"], ["unread", "sin"]] as const) assert.equal(all.filter((a) => match(a, { ...START, marco: b.timeframe, condicion: c })).length, b[k], `${b.timeframe} ${k}`);
  for (const [text, pairs] of [["btc", ["BTCUSDT"]], ["  Bitcoin ", ["BCHUSDT", "BTCUSDT"]], ["ETHER", ["ETCUSDT", "ETHUSDT"]], ["xmr/usdt", ["XMRUSDT"]], ["usdt", null], ["zzz", []], ["<b>", []]] as const) assert.deepEqual(all.filter((a) => match(a, { ...START, buscar: text })).map((a) => a.pair).sort(), pairs ?? all.map((a) => a.pair).sort(), text);
  for (const marco of ["4h", "1d"] as const) for (const k of SORTS) for (const dir of ["asc", "desc"] as const) {
    const got = sorted(all, k, dir, marco), v = got.map((a) => worth(a, k, marco)), last = v.findIndex((x) => x === null), known = last < 0 ? v : v.slice(0, last);
    assert.equal(new Set(got).size, 29); assert.ok(last < 0 || v.slice(last).every((x) => x === null), `${k}: what has no figure up to date goes last`);
    for (let i = 1; i < known.length; i++) assert.ok(dir === "asc" ? known[i - 1]! <= known[i]! : known[i - 1]! >= known[i]!, `${k} ${dir}`);
  }
});
test("Market: only a signal that is issued is in force. One that is recorded and not verified now is another thing in counts, filters and order", async () => {
  const o = await board(), eth = o.market.find((a: Any) => a.pair === "ETHUSDT"), sol = o.market.find((a: Any) => a.pair === "SOLUSDT"), of = (senal: Any, marco: Any = "4h") => o.market.filter((a: Any) => match(a, { ...START, marco, senal })).map((a: Any) => a.pair);
  assert.deepEqual(eth.sides["4h"].signals.map((g: Any) => [g.state, g.verification, g.doubt]), [["not verified now", "not verified now", "candles"], ["not verified now", "not verified now", "candles"]]);
  assert.ok(!of("alcista").includes("ETHUSDT") && !of("bajista").includes("ETHUSDT") && !of("ninguna").includes("ETHUSDT")); assert.deepEqual([of("sinverificar"), of("sinverificar", "1d")], [["ETHUSDT"], []]);
  const all = o.market.flatMap((a: Any) => [a.sides["4h"], a.sides["1d"]]).flatMap((s: Any) => s.signals);
  assert.deepEqual([o.signalsCurrent, o.signalsUnverified], [all.filter(valid).length, all.filter(doubtful).length]); assert.deepEqual([o.signalsCurrent, o.signalsUnverified], [7, 2]);
  assert.equal(worth(eth, "senal", "4h"), null, "it has no date of a signal in force"); for (const dir of ["asc", "desc"] as const) assert.ok(sorted(o.market, "senal", dir, "4h").findIndex((a: Any) => a.pair === "ETHUSDT") >= 6);
  assert.deepEqual(sol.sides["4h"].signals.map((g: Any) => [g.state, g.verification, g.doubt]), [["issued", "verified in part", "daily context"]]); assert.ok(of("bajista").includes("SOLUSDT"));
});
test("a signal that is verified in part says which part, only with the evidence of the producer", async () => {
  assert.equal(unverified({ verification: "verified", doubt: null }), null);
  assert.equal(unverified({ verification: "verified in part", doubt: "daily context" })!.parts, "el contexto de 1 día"); assert.equal(unverified({ verification: "verified in part", doubt: "volume" })!.parts, "el aviso de volumen");
  assert.equal(unverified({ verification: "verified in part", doubt: "daily context,volume" })!.parts, "el contexto de 1 día y el aviso de volumen"); assert.equal(unverified({ verification: "not verified now", doubt: "candles" })!.parts, "sus velas");
  for (const doubt of [null, "", "something new", "volume,something new"]) assert.equal(unverified({ verification: "verified in part", doubt })!.parts, "el productor no dice qué parte", String(doubt));
  for (const f of readdirSync(new URL("../src/server/demo/data/", import.meta.url)).filter((x) => x.endsWith("USDT.json"))) for (const s of JSON.parse(readFileSync(new URL(`../src/server/demo/data/${f}`, import.meta.url), "utf-8")).signals) if (s.timeframe === "4h") assert.ok(dailyReason(s.daily_reason), s.daily_reason);
});
test("Market: the address keeps the view, and only takes values of its lists", () => {
  const x = { ...START, vista: "tabla", marco: "1d", orden: "cambio30", dir: "desc", buscar: "bit coin&x=1", condicion: "alza", senal: "ninguna", volumen: "alto", datos: "aldia", color: "volumen" } as const;
  assert.deepEqual(read(new URLSearchParams(write(x))), x); assert.equal(write(START), "");
  assert.deepEqual(read(new URLSearchParams("vista=x&marco=5m&color=<script>&orden=__proto__&dir=up&condicion=constructor&senal=toString&volumen=9&datos=null")), START);
  assert.equal(read(new URLSearchParams({ buscar: "a".repeat(500) })).buscar.length, 40);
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
  assert.equal(Object.keys(m.origins).length, 20);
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
test("health tells what is observed, and gives nobody the blame nor a cause that is not recorded", async () => {
  const said = [JSON.stringify((await get("/api/v1/health?view=demo")).body.data)];
  for (const pair of new Set(market.market.map((r: { pair: string }) => r.pair)) as Set<string>) said.push(JSON.stringify((await get(`/api/v1/asset?view=demo&pair=${pair}`)).body.data));
  const all = said.join("\n");
  assert.doesNotMatch(all, /Binance|exchange|segunda lectura|se corrigi|porque/i);
  for (const x of ["Hueco de 3 velas en los datos guardados", "Hay velas sin confirmar", "La causa no está registrada", "El motivo no está registrado"]) assert.ok(all.includes(x), x);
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

test("Asset: the daily candle of a 4h one. Never one that had not closed at that moment", () => {
  const T = (x: string) => Date.parse(x) / 1000, day = "2026-12-22T00:00:00Z";
  for (const [open, known] of [["2026-12-22T00:00:00Z", "2026-12-21T00:00:00Z"], ["2026-12-22T12:00:00Z", "2026-12-21T00:00:00Z"], ["2026-12-22T16:00:00Z", "2026-12-21T00:00:00Z"], ["2026-12-22T20:00:00Z", day]]) { const d = daysOf(T(open)); assert.deepEqual([d.own, d.closed], [T(day), T(known)], open); }
  for (let t = T("2026-01-01T00:00:00Z"); t < T("2027-01-01T00:00:00Z"); t += 14400) { const d = daysOf(t); assert.equal(d.at, t + 14400); assert.ok(closeOf(d.closed) <= d.at && closeOf(d.closed) + 86400 > d.at, "the last one that had closed"); assert.ok(d.own <= t && t < closeOf(d.own)); assert.equal(d.own === d.closed, d.at === closeOf(d.own)); }
});
test("Asset: that day is the one that the engine recorded in every 4h signal, and 1D signals have none", async () => {
  let n = 0;
  for (const pair of [...new Set(market.market.map((r: Any) => r.pair))] as string[]) for (const tf of ["4h", "1d"]) for (const s of (await seriesOf(pair, tf)).signals) {
    if (tf === "1d") { assert.equal(s.daily_candle, null); continue; }
    const d = daysOf(Date.parse(s.candle) / 1000); assert.equal(Date.parse(s.daily_candle) / 1000, d.closed, s.key); assert.equal(Date.parse(s.published_at) / 1000, d.at, s.key); assert.ok(closeOf(d.closed) <= Date.parse(s.published_at) / 1000); n++;
  }
  assert.ok(n > 60, String(n));
});
test("Asset: before and next follow Market, and the address keeps how Market was", async () => {
  const all = (await board()).market as Any[];
  for (const vista of ["mapa", "tabla"] as const) for (const x of [{ ...START, vista }, { ...START, vista, marco: "1d", orden: "cambio30", dir: "desc", color: "cambio7", condicion: "alza" }] as const) {
    const got = listed(all, x).map((a) => a.pair), some = all.filter((a) => match(a, x)).map((a) => a.pair); assert.deepEqual([...got].sort(), some.sort());
    const by = vista === "tabla" ? x.orden : x.color, way = vista === "tabla" ? x.dir : "desc"; assert.deepEqual(got, sorted(all.filter((a) => match(a, x)), by, way, x.marco).map((a) => a.pair));
  }
  const m = write({ ...START, vista: "tabla", buscar: "a&b=c d", condicion: "alza" }), q = new URLSearchParams(pageOf("BTCUSDT", m).split("?")[1]); assert.deepEqual([q.get("activo"), q.get("m")], ["BTCUSDT", m]); assert.equal(read(new URLSearchParams(q.get("m")!)).buscar, "a&b=c d"); assert.equal(pageOf("BTCUSDT"), "/activo?activo=BTCUSDT");
  assert.ok(called("ETHUSDT", "Éther") && called("ETHUSDT", "eth/usdt") && called("ETHUSDT", "") && !called("ETHUSDT", "btc"));
});

test("Asset: closed, available and verified are three things. The last two only with the evidence of the producer", async () => {
  const say = (x: Any) => contextOf({ verification: "verified", doubt: null, daily_context: "agree", daily_reason: "rising, no new signal", ...x });
  assert.deepEqual(say({}), { available: true, verified: true, said: "Contexto según el motor: de acuerdo. Hoy consta verificado." });
  for (const x of [{ verification: "not verified now", doubt: "candles" }, { verification: "verified in part", doubt: "daily context" }, { verification: "verified in part", doubt: "daily context,volume" }, { verification: "verified in part", doubt: null }, { verification: "verified in part", doubt: "something new" }, { verification: "something new" }])
    { const g = say(x); assert.deepEqual([g.available, g.verified], [true, false], JSON.stringify(x)); assert.ok(g.said.endsWith("Hoy no consta verificado.")); }
  assert.equal(say({ verification: "verified in part", doubt: "volume" }).verified, true, "the volume is another part");
  for (const daily_context of ["unavailable", null, "", "something new"]) for (const daily_reason of ["daily candle not confirmed", "daily candle missing", "fewer than 150 earlier daily candles", "daily candles not verified now", null])
    { const g = say({ daily_context, daily_reason }); assert.deepEqual([g.available, g.verified], [false, false]); assert.ok(g.said.startsWith("El motor no da ese contexto por disponible") && !/consta verificad/.test(g.said)); }
  // every 4h signal: nothing about that moment beyond that the candle had closed
  let n = 0, off = 0;
  for (const pair of [...new Set(market.market.map((r: Any) => r.pair))] as string[]) for (const s of (await seriesOf(pair, "4h")).signals) { const g = contextOf(s); n++; off += +!g.available; assert.equal(g.available, s.daily_context !== "unavailable"); assert.equal(g.verified, g.available && s.verification === "verified"); assert.ok(!/entonces|conocía/.test(g.said)); }
  assert.ok(n > 60 && off > 10, `${n} ${off}`); assert.equal(contextOf((await seriesOf("SOLUSDT", "4h")).signals.find((s: Any) => s.current)).said, "El motor no da ese contexto por disponible: sus velas diarias no se pueden verificar ahora.");
});
