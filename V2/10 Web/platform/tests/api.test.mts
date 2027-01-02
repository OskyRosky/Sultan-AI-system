/** The backend, asked over HTTP. Needs the platform running: `npm run start`, and then `npm test`. INVENTED DATA. */
import assert from "node:assert/strict";
import { execFile } from "node:child_process";
import { createHash } from "node:crypto";
import { mkdtempSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import http from "node:http";
import { tmpdir } from "node:os";
import { join as path } from "node:path";
import test from "node:test";
import { assetHealth, overview, side } from "../src/server/calculate.ts";
import { CONTEXT, contextOf, dailyReason, unverified } from "../src/lib/format.ts";
import { at, before, change, exact, fits, join, leads, measure, minus, ofDate, patch, renew, rounds } from "../src/lib/candles.ts";
import { formed, Live, REST } from "../src/server/live.ts";
import { inFolder, type Memory, type Rest } from "../src/server/live-rest.ts";
import { digest, olderThan, print, whole as wholeOf } from "../src/server/digest.ts";
import { page as rowsToPage, technical, whole } from "../src/server/prices.ts";
import { closeOf, daysOf } from "../src/lib/days.ts";
import { printOf } from "../src/lib/print.ts";
import { add, figures, ordered, usable } from "../src/lib/quotes.ts";
import { agree, alike, apart, below, FROM, joined, latest, linked, MEASURES, moves, NONE, measuresOf, part as cut, tipOf } from "../src/lib/technical.ts";
import { EXPLAIN, TOPIC, WORDS } from "../src/lib/technical-words.ts";
import { compare, lacking, place, reaches, share, times, top } from "../src/lib/volume.ts";
import { called, doubtful, FILTER, listed, match, NAME, pageOf, read, SORTS, sorted, START, valid, worth, write } from "../src/lib/market.ts";

const URL_ = process.env.SULTAN_URL ?? "http://127.0.0.1:3001";
const get = async (p: string) => { const r = await fetch(URL_ + p); return { status: r.status, cache: r.headers.get("cache-control"), body: await r.json().catch(() => null) }; };
const market = JSON.parse(readFileSync(new URL("../src/server/demo/data/market.json", import.meta.url), "utf-8"));
const ROUTES = ["overview", "market", "health", "status", "asset?pair=BTCUSDT", "series?pair=BTCUSDT&timeframe=4h", "prices", "price?pair=BTCUSDT&timeframe=4h", "candles?pair=BTCUSDT&timeframe=4h", "live?pair=BTCUSDT", "quotes?timeframe=4h", "quotes?timeframe=1d", "lives"];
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
  assert.ok(signals > 100 && gaps === 94, `${signals} signals, ${gaps} gaps`);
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
test("the source has no key, and only the two addresses of Binance, in one file. The only package of a database is used in another one, that is off", async () => {
  const p = JSON.parse(readFileSync(new URL("../package.json", import.meta.url), "utf-8"));
  assert.deepEqual(Object.keys({ ...p.dependencies, ...p.devDependencies }).filter((n) => /(^|\/)(pg|postgres|ccxt|binance|prisma|knex)/.test(n)), ["pg", "@types/pg"]);
  const all = (readdirSync(new URL("../src/", import.meta.url), { recursive: true }) as string[]).filter((f) => /\.tsx?$/.test(f)).map((f) => [f, readFileSync(new URL(`../src/${f}`, import.meta.url), "utf-8")] as const);
  assert.deepEqual(all.filter(([, x]) => /from "pg"/.test(x)).map(([f]) => f), ["server/operational/prices.ts"]);
  for (const [f, x] of all) assert.ok(!/postgres(ql)?:\/\/|process\.env\.(PG|POSTGRES|DATABASE)|dotenv/i.test(x), f);
  assert.deepEqual(all.filter(([, x]) => /binance\.com/i.test(x)).map(([f]) => f), ["server/live.ts"]); assert.deepEqual(all.find(([f]) => f === "server/live.ts")![1].match(/https?:\/\/[^"`]+/g), ["https://api.binance.com/api/v3/klines", "https://fapi.binance.com/fapi/v1/klines"]);
  for (const [f, x] of all) assert.ok(!/FAKE_BINANCE/.test(x), f);
  const off = (await ask("prices", "operational")).body; assert.deepEqual([off.available, off.data, off.asOf], [false, undefined, null]); assert.match(off.reason, /Sin conexión con los precios reales/);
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

const candles = async (pair: string, tf: string, more = "") => (await ask(`candles?pair=${pair}&timeframe=${tf}${more}`, "demo"));
test("Prices: the page is the contract of Build, and the figures are text from the source to the page", async () => {
  const sql = readFileSync(new URL("../../database/prices.sql", import.meta.url), "utf-8"), p = (await candles("BTCUSDT", "4h")).body.data;
  const columns = /FUNCTION web\.price_candles\([^)]*\) RETURNS TABLE \(([\s\S]*?)\)\nLANGUAGE/.exec(sql)![1].split(",").map((x) => x.trim().split(" ")[0]);
  for (const c of ["pair", "market", "timeframe", "open_time", "close_time", "open", "high", "low", "close", "volume_base", "volume_usdt", "trades", "confirmation", "missing_before", "earlier", "volume_mean"]) assert.ok(columns.includes(c), c);
  assert.equal(p.t.length, 1000); for (const k of ["o", "h", "l", "c", "base", "usdt"]) assert.ok(p[k].length === 1000 && p[k].every((x: Any) => typeof x === "string" && /^\d+(\.\d+)?$/.test(x)), k);
  const s = await seriesOf("BTCUSDT", "4h"), from = p.t.indexOf(s.series.t[s.series.t.length - 1]); assert.equal(from, 999);
  for (let i = 1; i <= 900; i++) { const j = s.series.t.length - i, k = 1000 - i; assert.equal(s.series.t[j], p.t[k]); assert.ok(Math.abs(Number(p.c[k]) / s.series.c[j] - 1) < 1e-5 && Math.abs(Number(p.base[k]) / s.series.v[j] - 1) < 1e-5, "the same candle as the rest of the platform"); }
  assert.ok(p.base.some((x: string, i: number) => Number(x) !== Number(p.usdt[i])), "two volumes");
});
test("Prices: the 58 series from the last candle to the first one, page by page, without losing nor repeating any", async () => {
  let total = 0, holes = 0;
  for (const r of (await ask("prices", "demo")).body.data as Any[]) {
    const now = (await ask(`price?pair=${r.pair}&timeframe=${r.timeframe}`, "demo")).body.data; let held = (await candles(r.pair, r.timeframe)).body.data;
    while (held.earlier) held = join((await candles(r.pair, r.timeframe, `&before=${held.t[0]}`)).body.data, held);
    const step = r.timeframe === "4h" ? 14400 : 86400, id = `${r.pair} ${r.timeframe}`; assert.equal(new Set(held.t).size, held.t.length, id); assert.ok(held.t.every((t: number, i: number) => i === 0 || (t - held.t[i - 1]) / step - 1 === held.missing[i]), id);
    assert.deepEqual([now.coverage.candles, now.coverage.missing, Date.parse(now.coverage.first) / 1000, now.close], [held.t.length, held.missing.reduce((a: number, b: number) => a + b, 0), held.t[0], held.c[held.state.lastIndexOf("c")]], id);
    total += held.t.length; holes += now.coverage.gaps.length;
  }
  assert.equal(total, 525246); assert.ok(holes > 90, String(holes));
});
test("Prices: two pages that do not touch are not joined", async () => {
  const a = (await candles("BTCUSDT", "4h", "&count=50")).body.data, b = (await candles("BTCUSDT", "4h", `&count=50&before=${a.t[0]}`)).body.data;
  assert.equal(join(b, a).t.length, 100); const cut = { ...b, t: b.t.slice(0, -1), missing: b.missing.slice(0, -1) }; assert.throws(() => join(cut, a), /do not touch/); assert.throws(() => join(a, a), /do not touch/); assert.throws(() => join({ ...b, pair: "ETHUSDT" }, a), /different/); assert.throws(() => join(b, { ...a, earlier: false }), /nothing before/);
  const g = (await candles("BTCUSDT", "4h", `&count=5&before=${Date.parse("2018-02-09T08:00:00Z") / 1000 + 1}`)).body.data, h = (await candles("BTCUSDT", "4h", `&count=5&before=${g.t[4]}`)).body.data;      // the joint is exactly on a gap of 7
  const last = { ...g, t: g.t.slice(4), missing: g.missing.slice(4) }; assert.equal(last.missing[0], 7); assert.equal(join(h, last).t.length, 6);
});
test("Prices: a row that does not meet the contract stops everything. It is never corrected", () => {
  const row = (k: number, x: Any = {}) => ({ pair: "BTCUSDT", market: "spot", timeframe: "4h", open_time: new Date((1e9 - (1e9 % 14400) + k * 14400) * 1000).toISOString(), close_time: new Date((1e9 - (1e9 % 14400) + (k + 1) * 14400) * 1000).toISOString(), open: "10.00", high: "12.00", low: "9.00", close: "11.00", volume_base: "5.10", volume_usdt: "55.0", trades: 3, confirmation: "confirmed", missing_before: 0, earlier: true, volume_mean: null, ...x });
  const page = (r: Any[], before: number | null = null, n = 1000) => rowsToPage(r, "BTCUSDT", "4h", before, n);
  const good = page([row(0), row(1), row(4, { missing_before: 2 })])!; assert.deepEqual([good.t.length, good.missing, good.o[0], good.state], [3, [0, 0, 2], "10.00", "ccc"]); assert.equal(page([]), null);
  const bad: [string, Any[]][] = [["repeated", [row(0), row(0)]], ["out of order", [row(1), row(0)]], ["lost and not said", [row(0), row(2)]], ["a gap that is not one", [row(0), row(1, { missing_before: 1 })]], ["a number and not text", [row(0, { close: 11 })]], ["not a figure", [row(0, { open: "NaN" })]], ["negative", [row(0, { low: "-1" })]],
    ["the low over the close", [row(0, { low: "11.5" })]], ["another asset", [row(0, { pair: "ETHUSDT" })]], ["another timeframe", [row(0, { timeframe: "1d" })]], ["a state that is not known", [row(0, { confirmation: "maybe" })]], ["an hour that is not of a candle", [row(0, { open_time: "2001-09-09T01:46:40Z" })]], ["another close", [row(0, { close_time: "2001-09-09T02:00:00Z" })]], ["a first candle with missing ones before", [row(0, { earlier: false, missing_before: 2 })]]];
  for (const [what, r] of bad) assert.throws(() => page(r), undefined, what);
  assert.throws(() => page([row(0), row(1)], null, 1)); assert.throws(() => page([row(0)], Date.parse(row(0).open_time) / 1000));
});
test("Prices: strange questions have no answer", async () => {
  for (const x of ["candles?pair=BTCUSDT&timeframe=5h", "candles?pair=NADAUSDT&timeframe=4h", "candles?pair=BTCUSDT&timeframe=4h&count=0", "candles?pair=BTCUSDT&timeframe=4h&count=1001", "candles?pair=BTCUSDT&timeframe=4h&count=-1", "candles?pair=BTCUSDT&timeframe=4h&before=x", "candles?pair=BTCUSDT&timeframe=4h&before=100000000", "candles?pair=BTCUSDT'&timeframe=4h", "price?pair=BTCUSDT", "price?timeframe=4h"]) assert.equal((await ask(x, "demo")).status, 404, x);
});
test("Prices: the exact value, easier to read and never another one", () => {
  for (const [x, y] of [["60000.00000000", "60,000.00"], ["60000.0", "60,000.00"], ["0.00000373", "0.00000373"], ["549334150715.00", "549,334,150,715.00"], ["1", "1"], ["1234567", "1,234,567"], ["2198.42592000", "2,198.42592"], ["-5.5000", "−5.50"], ["0.10", "0.10"]]) { assert.equal(exact(x), y); assert.equal(Number(exact(x).replaceAll(",", "").replace("−", "-")), Number(x)); }
  assert.deepEqual([exact(null), exact("")], ["—", "—"]);
  assert.deepEqual([minus("0.3", "0.1"), minus("0.00000373", "0.00000374"), minus("49382.95000000", "4349.99"), minus("5", "5")], ["0.2", "-0.00000001", "45032.96000000", "0"]);
});
test("Prices: change, measure and date. Nothing is measured over what is not there", async () => {
  const p = (await candles("BTCUSDT", "4h", `&count=20&before=${Date.parse("2018-02-10T00:00:00Z") / 1000}`)).body.data, g = p.missing.findIndex((n: number) => n > 0);
  assert.equal(p.missing[g], 7); assert.equal(change(p, g), null, "the one before is missing"); assert.equal(change(p, 0), null); assert.ok(Math.abs(change(p, 1)! - (p.c[1] / p.c[0] - 1) * 100) < 1e-9);
  const m = measure(p, p.t[19], p.t[0])!; assert.deepEqual([m.from, m.to, m.candles, m.missing, m.seconds], [p.t[0], p.t[19], 19, 7, 26 * 14400]); assert.equal(m.difference, minus(p.c[19], p.c[0])); assert.ok(Math.abs(m.percent - (Number(p.c[19]) / Number(p.c[0]) - 1) * 100) < 1e-9);
  assert.equal(measure(p, p.t[0], p.t[g] - 14400), null, "a gap is not an end"); assert.equal(at(p.t, p.t[7]), 7); assert.equal(at(p.t, 5), -1);
  const T = (x: string) => Date.parse(x) / 1000; assert.deepEqual([ofDate("2021-04-24", "4h"), ofDate("2021-04-24", "1d"), ofDate("2021-02-30", "1d"), ofDate("x", "4h")], [T("2021-04-24T08:00:00Z"), T("2021-04-24T00:00:00Z"), null, null]);
  for (const [lo, hi] of [[3000, 120000], [58000, 61000], [0.000003, 0.000011], [0.00000001, 3], [1, 1.02]]) { const r = rounds(lo, hi); assert.ok(r.length >= 3 && r.length <= 14 && r.every((x, i) => x >= lo && x <= hi && (!i || x > r[i - 1])), `${lo} ${hi}: ${r}`); }
  assert.deepEqual([rounds(0, 5), rounds(5, 5)], [[], []]);
});
test("Prices: spot and perpetual are never one series, in no place", async () => {
  const a = (await candles("BTCUSDT", "4h", "&count=50")).body.data, b = (await candles("BTCUSDT", "4h", `&count=50&before=${a.t[0]}`)).body.data, other = { ...b, market: "perpetual" };
  assert.equal(join(b, a).market, "spot"); assert.throws(() => join(other, a), /different series.*perpetual.*spot/); assert.throws(() => join(b, { ...a, market: "perpetual" }), /different/); assert.throws(() => renew(a, { ...a, market: "perpetual" }), /different/);
  const row = (k: number, x: Any = {}) => ({ pair: "XMRUSDT", market: "perpetual", timeframe: "4h", open_time: new Date((1e9 - (1e9 % 14400) + k * 14400) * 1000).toISOString(), close_time: new Date((1e9 - (1e9 % 14400) + (k + 1) * 14400) * 1000).toISOString(), open: "10", high: "12", low: "9", close: "11", volume_base: "5", volume_usdt: "55", trades: 3, confirmation: "confirmed", missing_before: 0, earlier: true, volume_mean: null, ...x });
  assert.equal(rowsToPage([row(0), row(1)], "XMRUSDT", "4h", null, 9, "perpetual")!.market, "perpetual");
  assert.throws(() => rowsToPage([row(0), row(1, { market: "spot" })], "XMRUSDT", "4h", null, 9, "perpetual")); assert.throws(() => rowsToPage([row(0, { market: "spot" })], "XMRUSDT", "4h", null, 9, "perpetual")); assert.throws(() => rowsToPage([row(0, { market: "margin" })], "XMRUSDT", "4h", null, 9));
  for (const x of (await ask("prices", "demo")).body.data as Any[]) assert.equal(x.market, x.pair === "XMRUSDT" ? "perpetual" : "spot", x.pair);
});
test("Prices: pages asked for at the same time. What they have in common enters once, and nothing is lost", async () => {
  const whole = (await candles("ETHUSDT", "4h", "&count=1000")).body.data, far = 1000 * 14400, top = whole.t[0]; let book = whole;
  for (const x of [top, top - far, top - 2 * far, top - 3 * far]) { const p = before((await candles("ETHUSDT", "4h", `&before=${x}`)).body.data, book.t[0]); book = join(p, book); }
  let slow = whole; while (slow.t[0] > book.t[0]) slow = join((await candles("ETHUSDT", "4h", `&before=${slow.t[0]}`)).body.data, slow);
  const n = slow.t.length - book.t.length; assert.ok(book.t.length > 4000 && n >= 0); assert.deepEqual([book.t, book.c, book.missing, book.state], [slow.t.slice(n), slow.c.slice(n), slow.missing.slice(n), slow.state.slice(n)]); assert.equal(before(whole, Infinity), whole); assert.equal(before(whole, 0).t.length, 0);
});
test("Prices: the last candles over those that are held. New, confirmed and corrected ones enter, and the rest stays", async () => {
  const all = (await candles("BTCUSDT", "4h", "&count=60")).body.data, K = ["t", "o", "h", "l", "c", "base", "usdt", "trades", "missing", "mean"] as const, part = (a: number, b: number, x: Any = {}): Any => ({ ...all, state: all.state.slice(a, b), tech: cut(all.tech, a, b), ...Object.fromEntries(K.map((k) => [k, all[k].slice(a, b)])), ...x });
  const held = part(0, 50); assert.equal(renew(held, part(30, 50)), held, "nothing new: the same object");
  assert.deepEqual(renew(held, part(30, 60)), { ...all, earlier: true }); assert.deepEqual(renew(held, part(50, 60)), { ...all, earlier: true }, "touching, without one in common");
  const wrong = { ...part(0, 50), c: part(0, 50).c.with(45, "1.00"), state: "c".repeat(49) + "p" }, fixed = renew(wrong, part(40, 60)); assert.equal(fixed.c[45], all.c[45]); assert.equal(fixed.state, all.state); assert.equal(fixed.t.length, 60);
  assert.throws(() => renew(part(0, 40), part(45, 60)), /do not touch/); assert.throws(() => renew(part(0, 60), part(30, 50)), /not there any more/); assert.throws(() => renew(held, { ...part(30, 50), pair: "ETHUSDT" }), /different/);
  assert.equal(renew(part(0, 50, { earlier: false }), part(30, 60)).earlier, false); assert.equal(renew(part(30, 50), part(20, 60, { earlier: true })).t.length, 40, "it can bring more than what is held");
});

const NOON = Date.parse("2027-01-02T13:00:00Z"), FOUR = 14400000;
const kline = (now: number, tf: "4h" | "1d" = "4h", x: Record<number, unknown> = {}) => { const step = tf === "4h" ? FOUR : 86400000, a = Math.floor(now / step) * step, k: unknown[] = [a, "100.10", "103.00", "99.00", "101.20", "5.5", a + step - 1, "555.0", 7, "1", "1", "0"]; for (const [i, v] of Object.entries(x)) k[Number(i)] = v; return [k]; };
const bench = (answer: (url: string, n: number) => Response | Promise<Response>) => { const w = { now: NOON, tick: 0, urls: [] as string[], pass(ms: number) { w.now += ms; w.tick += ms; } }; const live = new Live(async (url) => { w.urls.push(url); return answer(url, w.urls.length); }, { now: () => w.now, tick: () => w.tick }); return { w, live }; };
const quiet = async (f: () => Promise<void>) => { const was = console.warn, said: string[] = []; console.warn = (x: string) => { said.push(x); }; try { await f(); } finally { console.warn = was; } return said; };

test("Price of now: only the candle that is open now, whole and as text. Anything else is not available", () => {
  const of = (b: unknown, tf: "4h" | "1d" = "4h") => formed(b, "BTCUSDT", "spot", tf, NOON);
  assert.deepEqual(of(kline(NOON)), { pair: "BTCUSDT", market: "spot", timeframe: "4h", t: NOON / 1000 - 3600, o: "100.10", h: "103.00", l: "99.00", c: "101.20", base: "5.5", usdt: "555.0", trades: 7, at: "2027-01-02T13:00:00.000Z" });
  assert.equal(of(kline(NOON, "1d"), "1d")!.t, Date.parse("2027-01-02T00:00:00Z") / 1000);
  for (const [what, b] of [["the candle before", kline(NOON - FOUR)], ["the next one", kline(NOON + FOUR)], ["1D for 4h", kline(NOON, "1d")], ["two", [...kline(NOON), ...kline(NOON)]], ["none", []], ["an error of Binance", { code: -1121 }], ["nothing", null], ["text", "x"], ["a number and not text", kline(NOON, "4h", { 4: 101.2 })], ["not a figure", kline(NOON, "4h", { 1: "NaN" })], ["negative", kline(NOON, "4h", { 3: "-1" })], ["zero", kline(NOON, "4h", { 3: "0" })], ["the low over the close", kline(NOON, "4h", { 3: "101.5" })], ["the high under the open", kline(NOON, "4h", { 2: "100.00" })], ["another end", kline(NOON, "4h", { 6: NOON })], ["short", [kline(NOON)[0].slice(0, 6)]], ["volume without text", kline(NOON, "4h", { 7: null })]] as const) assert.equal(of(b), null, what);
});
test("Price of now: each asset to its market, and no other address", async () => {
  const { w, live } = bench((u) => Response.json(kline(w.now, u.includes("1d") ? "1d" : "4h")));
  assert.equal((await live.get("BTCUSDT", "spot", "4h"))!.c, "101.20"); await live.get("XMRUSDT", "perpetual", "4h"); await live.get("BTCUSDT", "spot", "1d");
  assert.deepEqual(w.urls, ["https://api.binance.com/api/v3/klines?symbol=BTCUSDT&interval=4h&limit=1", "https://fapi.binance.com/fapi/v1/klines?symbol=XMRUSDT&interval=4h&limit=1", "https://api.binance.com/api/v3/klines?symbol=BTCUSDT&interval=1d&limit=1"]);
  for (const [p, m] of [["BTCUSDT", "margin"], ["BTC", "spot"], ["BTCUSDT&x=1", "spot"], ["BTCUSDT", ""]]) assert.equal(await live.get(p, m, "4h"), null); assert.equal(w.urls.length, 3);
});
test("Price of now: one question for everybody every ten seconds, also if it fails", async () => {
  const { w, live } = bench(() => Response.json(kline(w.now)));
  const many = await Promise.all(Array.from({ length: 40 }, () => live.get("BTCUSDT", "spot", "4h"))); assert.equal(w.urls.length, 1); assert.ok(many.every((x) => x?.c === "101.20"));
  w.pass(9999); assert.equal((await live.get("BTCUSDT", "spot", "4h"))!.age, 9999); assert.equal(w.urls.length, 1); w.pass(1); await live.get("BTCUSDT", "spot", "4h"); assert.equal(w.urls.length, 2);
  await quiet(async () => { const f = bench(() => new Response("", { status: 500 })); for (let i = 0; i < 20; i++) { assert.equal(await f.live.get("BTCUSDT", "spot", "4h"), null); f.w.pass(1000); } assert.equal(f.w.urls.length, 2); });
});
test("Price of now: if it cannot be asked, it grows old, and after 60 seconds there is none", async () => {
  const { w, live } = bench(() => Response.json(kline(w.now))); await live.get("BTCUSDT", "spot", "4h"); w.pass(5000);
  for (let i = 0; i < 299; i++) await live.get(`A${i}USDT`, "spot", "4h"); assert.equal(w.urls.length, 300, "there is no room for more in this minute");
  w.pass(26000); assert.equal((await live.get("BTCUSDT", "spot", "4h"))!.age, 31000); w.pass(28999); assert.equal((await live.get("BTCUSDT", "spot", "4h"))!.age, 59999);
  w.pass(1); await live.get("B1USDT", "spot", "4h"); assert.equal((await live.get("BTCUSDT", "spot", "4h"))!.age, 60000); w.pass(1); assert.equal(await live.get("BTCUSDT", "spot", "4h"), null); assert.equal(w.urls.filter((x) => x.includes("BTCUSDT")).length, 1);
});
test("Price of now: a good answer and then a failure. There is none at once, it is not the one of before, and it comes back with the next good one", async () => {
  const html = () => new Response("<html>"), old = () => Response.json(kline(NOON - FOUR));
  for (const [what, fail, rest] of [["429", () => new Response("", { status: 429 }), REST], ["418", () => new Response("", { status: 418, headers: { "retry-after": "90" } }), 90000], ["500", () => new Response("", { status: 500 }), 10000], ["503", () => new Response("", { status: 503 }), 10000], ["not JSON", html, 10000], ["the candle before", old, 10000], ["no network", () => { throw new TypeError("fetch failed"); }, 10000]] as [string, () => Response, number][]) {
    let bad = false; const { w, live } = bench(() => (bad ? fail() : Response.json(kline(w.now))));
    await quiet(async () => {
      assert.ok(await live.get("BTCUSDT", "spot", "4h"), what); bad = true; w.pass(9999); assert.ok(await live.get("BTCUSDT", "spot", "4h"), "it has not been asked again yet");
      w.pass(1); assert.equal(await live.get("BTCUSDT", "spot", "4h"), null, `${what}: at once`); assert.equal(w.urls.length, 2); w.pass(1); assert.equal(await live.get("BTCUSDT", "spot", "4h"), null, `${what}: and it goes on`); assert.equal(w.urls.length, 2);
      bad = false; w.pass(rest - 2); assert.equal(await live.get("BTCUSDT", "spot", "4h"), null); assert.equal(w.urls.length, 2); w.pass(1); assert.ok(await live.get("BTCUSDT", "spot", "4h"), `${what}: it comes back`); assert.equal(w.urls.length, 3);
    });
  }
});
test("Price of now: a good answer and then silence. After 3 seconds there is none", async () => {
  let silent = false, tick = 0; const from = performance.now(), count = () => tick + performance.now() - from, urls: string[] = [];
  const live = new Live((u, { signal }) => { urls.push(u); return silent ? new Promise((_, no) => signal.addEventListener("abort", () => no(new Error("aborted")))) : Promise.resolve(Response.json(kline(NOON + count()))); }, { now: () => NOON + count(), tick: count });
  await quiet(async () => { assert.ok(await live.get("BTCUSDT", "spot", "4h")); silent = true; tick += 10000; const t0 = Date.now(); assert.equal(await live.get("BTCUSDT", "spot", "4h"), null); assert.ok(Date.now() - t0 > 2900); silent = false; tick += 10000; assert.ok(await live.get("BTCUSDT", "spot", "4h")); assert.equal(urls.length, 3); });
});
test("Price of now: a rest is of all the assets, also of those that had a good answer", async () => {
  let bad = false; const { w, live } = bench(() => (bad ? new Response("", { status: 429 }) : Response.json(kline(w.now))));
  await quiet(async () => { await live.get("ETHUSDT", "spot", "4h"); w.pass(5000); bad = true; await live.get("BTCUSDT", "spot", "4h"); assert.equal(await live.get("ETHUSDT", "spot", "4h"), null); assert.equal(w.urls.length, 2); });
});
test("Price of now: closing and opening the web does not skip a rest of Binance", async () => {
  const dir = mkdtempSync(path(tmpdir(), "rest-")), folder = path(dir, "a/b");
  try {
    await quiet(async () => {
      const w = { now: NOON, tick: 0, n: 0, status: 418 }, web = () => { const from = w.tick; return new Live(async () => { w.n++; return w.status === 200 ? Response.json(kline(w.now)) : new Response("", { status: w.status, headers: { "retry-after": "300" } }); }, { now: () => w.now, tick: () => w.tick - from }, inFolder(folder, () => w.now, REST)); }, pass = (ms: number) => { w.now += ms; w.tick += ms; };
      assert.equal(await web().get("BTCUSDT", "spot", "4h"), null); assert.equal(w.n, 1); w.status = 200;
      assert.deepEqual(readdirSync(folder), [`${NOON}-${NOON + 300000}`]); const one = statSync(path(folder, `${NOON}-${NOON + 300000}`)); assert.deepEqual([one.mode & 0o777, one.size], [0o600, 0]); assert.equal(statSync(folder).mode & 0o777, 0o700);
      pass(100000); const two = web(); assert.equal(await two.get("BTCUSDT", "spot", "4h"), null); pass(199999); assert.equal(await two.get("XMRUSDT", "perpetual", "4h"), null); assert.equal(await web().get("ETHUSDT", "spot", "1d"), null); assert.equal(w.n, 1, "nobody has asked"); pass(1); assert.ok(await two.get("BTCUSDT", "spot", "4h"));
      assert.ok(await web().get("BTCUSDT", "spot", "4h"), "a rest that has ended does not count"); const n = w.n;
      const other = web(); w.status = 429; pass(10000); await web().get("BTCUSDT", "spot", "4h"); w.status = 200; assert.equal(w.n, n + 1); assert.equal(await other.get("BTCUSDT", "spot", "4h"), null, "another web that is open hears of it too"); assert.equal(w.n, n + 1);
      w.now -= 7200000; const late = web(); assert.equal(await late.get("BTCUSDT", "spot", "4h"), null, "the clock went back"); pass(299999); assert.equal(await late.get("BTCUSDT", "spot", "4h"), null); pass(1); assert.ok(await late.get("BTCUSDT", "spot", "4h"), "and it is counted again only once"); w.now += 7200000;
      pass(400000); writeFileSync(path(folder, ".DS_Store"), "x"); assert.ok(await web().get("BTCUSDT", "spot", "4h"), "what Finder leaves is not a rest");
      for (const text of ["x", "5-1", "5", "1e3-2e9", "binance_rest.json"]) { writeFileSync(path(folder, text), ""); const m = w.n, doubt = web(); assert.equal(await doubt.get("BTCUSDT", "spot", "4h"), null, `a file that says nothing: ${text}`); assert.ok(!readdirSync(folder).includes(text)); pass(59999); assert.equal(await doubt.get("BTCUSDT", "spot", "4h"), null); assert.equal(w.n, m); pass(1); assert.ok(await doubt.get("BTCUSDT", "spot", "4h")); }
    });
    const saved: Rest[] = [], slow: Memory = { read: async () => saved, write: async (x) => { await new Promise((r) => setTimeout(r, saved.length ? 1 : 15)); saved.push(x); } };
    await quiet(async () => { let n = 0; const live = new Live(async () => new Response("", { status: 429, headers: { "retry-after": String([400, 70, 100][n++]) } }), { now: () => NOON, tick: () => 0 }, slow); await Promise.all(["A", "B", "C"].map((x) => live.get(`${x}1USDT`, "spot", "4h"))); }); assert.deepEqual(saved.map((x) => x.until - NOON).sort((a, b) => a - b), [70000, 100000, 400000], "three at once: none is lost");
  } finally { rmSync(dir, { recursive: true }); }
});
test("Price of now: two webs, and Binance asks one for 300 seconds and the other one for 60. In any order, at once or after closing them, nobody asks until the 300 have passed", async () => {
  for (const order of ["long first", "short first", "at once"]) {
    const dir = mkdtempSync(path(tmpdir(), "rest-")), folder = path(dir, "rest");
    try {
      await quiet(async () => {
        const w = { now: NOON, n: 0 }, good = () => Response.json(kline(w.now)), web = (answer: () => Response | Promise<Response>) => new Live(async () => { w.n++; return answer(); }, { now: () => w.now, tick: () => w.now - NOON }, inFolder(folder, () => w.now, REST)), told = (s: number) => () => new Response("", { status: 429, headers: { "retry-after": String(s) } });
        // Both questions are already on their way when the first answer comes: that is how each one gets its own.
        const free: Record<number, () => void> = {}, held = (s: number) => () => new Promise<Response>((r) => { free[s] = () => r(told(s)()); });
        const a = web(held(300)), b = web(held(60)), x = a.get("BTCUSDT", "spot", "4h"), y = b.get("ETHUSDT", "spot", "4h");
        for (let i = 0; i < 400 && w.n < 2; i++) await new Promise((r) => setTimeout(r, 5)); assert.equal(w.n, 2);
        if (order === "at once") { free[300](); free[60](); await Promise.all([x, y]); } else for (const [s, p] of order === "long first" ? [[300, x], [60, y]] as const : [[60, y], [300, x]] as const) { free[s](); await p; }
        assert.equal(readdirSync(folder).length, 2, order);
        for (const at of [0, 59999, 60000, 60001, 150000, 299999]) { w.now = NOON + at; for (const [k, one] of [["the first", a], ["the second", b], ["one that was closed and opened", web(good)]] as const) assert.equal(await one.get("SOLUSDT", "spot", "4h"), null, `${order}, ${at} ms later, ${k}`); assert.equal(w.n, 2, `${order}, ${at} ms later: nobody has asked`); }
        w.now = NOON + 300000; assert.ok(await web(good).get("SOLUSDT", "spot", "4h"), `${order}: and then it comes back`); assert.equal(w.n, 3);
        w.now = NOON + 300000 + 86400001; await web(good).get("SOLUSDT", "spot", "4h"); assert.deepEqual(readdirSync(folder), [], "a day later the old ones are taken away");
      });
    } finally { rmSync(dir, { recursive: true }); }
  }
});
test("Price of now: two webs. When one is told to rest, the other one does not give the price that it keeps either, and not only when it has to ask", async () => {
  const dir = mkdtempSync(path(tmpdir(), "rest-")), folder = path(dir, "rest");
  try {
    await quiet(async () => {
      const w = { now: NOON, n: [0, 0] }, web = (k: 0 | 1, answer: () => Response) => new Live(async () => { w.n[k]++; return answer(); }, { now: () => w.now, tick: () => w.now - NOON }, inFolder(folder, () => w.now, REST)); let bad = false;
      const a = web(0, () => Response.json(kline(w.now))), b = web(1, () => (bad ? new Response("", { status: 429, headers: { "retry-after": "300" } }) : Response.json(kline(w.now))));
      assert.ok(await a.get("BTCUSDT", "spot", "4h")); assert.ok(await a.get("ETHUSDT", "spot", "4h")); assert.ok(await b.get("BTCUSDT", "spot", "4h"));
      w.now += 2000; assert.ok(await a.get("BTCUSDT", "spot", "4h"), "kept, and nobody has been told anything"); assert.deepEqual(w.n, [2, 1]);
      bad = true; assert.equal(await b.get("SOLUSDT", "spot", "4h"), null); w.now += 1000;
      for (const p of ["BTCUSDT", "ETHUSDT"]) assert.equal(await a.get(p, "spot", "4h"), null, `${p}: its answer is 3 seconds old, and is not given`); assert.equal(await b.get("BTCUSDT", "spot", "4h"), null); assert.deepEqual(w.n, [2, 2], "and nobody asks");
      w.now = NOON + 2000 + 299999; assert.equal(await a.get("BTCUSDT", "spot", "4h"), null); assert.deepEqual(w.n, [2, 2]); w.now += 1; bad = false; assert.ok(await a.get("BTCUSDT", "spot", "4h"), "and it comes back, with a new answer"); assert.deepEqual(w.n, [3, 2]);
      // It is told while the answer of the other one is on its way: that answer is good, and it is not given either.
      let go = () => { }; const late = web(0, () => Response.json(kline(w.now))), slow = new Live(async () => { await new Promise<void>((r) => { go = r; }); return Response.json(kline(w.now)); }, { now: () => w.now, tick: () => w.now - NOON }, inFolder(folder, () => w.now, REST)), one = slow.get("BTCUSDT", "spot", "4h");
      await new Promise((r) => setTimeout(r, 30)); bad = true; w.now += 10000; assert.equal(await b.get("XRPUSDT", "spot", "4h"), null); go(); assert.equal(await one, null, "on its way"); assert.equal(await late.get("BTCUSDT", "spot", "4h"), null);
    });
  } finally { rmSync(dir, { recursive: true }); }
});
test("Price of now: forty processes write their rest at the same time. None is lost, and the longest one rules", async () => {
  const dir = mkdtempSync(path(tmpdir(), "rest-")), folder = path(dir, "rest"), from = new URL("../src/server/live-rest.ts", import.meta.url).href;
  try {
    const waits = Array.from({ length: 40 }, (_, i) => 60000 + ((i * 7919) % 40) * 1000), at = Date.now() + 1500;
    await Promise.all(waits.map((ms) => new Promise<void>((done, bad) => execFile(process.execPath, ["--experimental-strip-types", "--no-warnings", "--input-type=module", "-e", `const { inFolder } = await import(${JSON.stringify(from)}); while (Date.now() < ${at}); await inFolder(${JSON.stringify(folder)}, Date.now, 60000).write({ at: ${at}, until: ${at + ms} });`], (e) => (e ? bad(e) : done())))));
    const all = await inFolder(folder, () => at, 60000).read(); assert.deepEqual(all.map((x) => x.until - at).sort((a, b) => a - b), [...waits].sort((a, b) => a - b)); assert.equal(Math.max(...all.map((x) => x.until)), at + 99000);
  } finally { rmSync(dir, { recursive: true }); }
});
test("Price of now: when its candle closes it stops at once, at 00:00 UTC in 4h and in 1D", async () => {
  const end = Date.parse("2027-01-03T00:00:00Z"); let late = false; const { w, live } = bench((u) => { const tf = u.includes("1d") ? "1d" as const : "4h" as const; return Response.json(kline(late ? end - 1 : w.now, tf)); });
  w.now = end - 2000; const a = (await live.get("BTCUSDT", "spot", "4h"))!, d = (await live.get("BTCUSDT", "spot", "1d"))!; assert.deepEqual([a.left, d.left], [2000, 2000]);
  await quiet(async () => {
    w.pass(1999); assert.equal((await live.get("BTCUSDT", "spot", "4h"))!.left, 1); w.pass(1); assert.equal(await live.get("BTCUSDT", "spot", "4h"), null); assert.equal(await live.get("BTCUSDT", "spot", "1d"), null);
    late = true; w.pass(10000); assert.equal(await live.get("BTCUSDT", "spot", "4h"), null, "Binance still gives the one that closed");
    late = false; w.pass(10000); assert.equal((await live.get("BTCUSDT", "spot", "4h"))!.t, end / 1000); assert.equal((await live.get("BTCUSDT", "spot", "1d"))!.t, end / 1000);
  });
});
test("Price of now: with 429 or 418 nobody asks for anything until the time has passed, and 60 seconds at least", async () => {
  for (const [status, after, rest] of [[429, "", 60000], [429, "5", 60000], [418, "300", 300000], [429, new Date(NOON + 120000).toUTCString(), 120000], [403, "", 60000]] as const) {
    const { w, live } = bench((_, n) => (n === 1 ? new Response("SECRET", { status, headers: after ? { "retry-after": after } : {} }) : Response.json(kline(w.now))));
    const said = await quiet(async () => { assert.equal(await live.get("BTCUSDT", "spot", "4h"), null); w.pass(rest - 1); assert.equal(await live.get("ETHUSDT", "spot", "4h"), null, "neither for another asset"); assert.equal(await live.get("XMRUSDT", "perpetual", "4h"), null); });
    assert.equal(w.urls.length, 1, `${status} ${after}`); w.pass(1); assert.ok(await live.get("ETHUSDT", "spot", "4h")); assert.equal(w.urls.length, 2); assert.deepEqual(said, [`Binance, price of now: it answered ${status}`]);
  }
});
test("Price of now: five questions at once, 300 in a minute, and 3 seconds for each one", async () => {
  let inside = 0, most = 0; const free: (() => void)[] = [];
  const a = bench(async () => { most = Math.max(most, ++inside); await new Promise<void>((r) => free.push(r)); inside--; return Response.json(kline(NOON)); });
  const all = Array.from({ length: 29 }, (_, i) => a.live.get(`A${i}USDT`, "spot", "4h")); await new Promise((r) => setTimeout(r, 10)); assert.equal(a.w.urls.length, 5);
  const t = setInterval(() => free.shift()?.(), 0); assert.ok((await Promise.all(all)).every(Boolean)); clearInterval(t); assert.equal(most, 5); assert.equal(a.w.urls.length, 29);
  const b = bench(() => Response.json(kline(b.w.now))); let got = 0; for (let i = 0; i < 320; i++) { if (await b.live.get(`A${i}USDT`, "spot", "4h")) got++; } assert.deepEqual([b.w.urls.length, got], [300, 300]); b.w.pass(60000); assert.ok(await b.live.get("A310USDT", "spot", "4h"));
  const said = await quiet(async () => { const t0 = Date.now(), slow = new Live((_, { signal }) => new Promise((_, no) => signal.addEventListener("abort", () => no(new Error("SECRET")))), { now: () => NOON, tick: () => performance.now() }); assert.equal(await slow.get("BTCUSDT", "spot", "4h"), null); const took = Date.now() - t0; assert.ok(took > 2900 && took < 3400, String(took)); }); assert.deepEqual(said, ["Binance, price of now: no answer in time"]);
});
test("Price of now, in the demonstration: invented, inside of its candle, and one only for 4h and 1D", async () => {
  for (const pair of ["BTCUSDT", "PEPEUSDT", "XMRUSDT"]) { const a = (await ask(`live?pair=${pair}&timeframe=1d`, "demo")).body, d = a.data; assert.equal(a.synthetic, true); assert.equal(d.price.timeframe, "4h"); assert.equal(d.candle.timeframe, "1d"); assert.equal(d.price.t, Date.parse("2026-12-31T00:00:00Z") / 1000); assert.equal(d.market, pair === "XMRUSDT" ? "perpetual" : "spot"); assert.ok(d.price.age >= 0 && d.price.left > 0); }
  for (const x of ["live", "live?pair=NADAUSDT", "live?pair=BTCUSDT&timeframe=1h", "live?pair=BTCUSDT'"]) assert.equal((await ask(x, "demo")).status, 404, x);
});

// --- Market and the asset page with real prices. The same code answers the demonstration, and that is what is asked here
const series = (n: number, step: number, first = 1_700_006_400) => { const t = Array.from({ length: n }, (_, i) => first + i * step), x = t.map((_, i) => `${100 + i}.10`); return { pair: "BTCUSDT", market: "spot", timeframe: step === 14400 ? "4h" : "1d", t, o: x, h: x, l: x, c: x, base: t.map(() => "0.1"), usdt: t.map(() => "0.2"), trades: t.map(() => 1), state: "c".repeat(n), missing: t.map(() => 0), earlier: true } as Any; };
test("Real market: added up as it is written, and never through a binary number", () => {
  assert.equal(add(["0.1", "0.2"]), "0.3"); assert.equal(add(["123456789012345678.00000001", "0.00000009", "7"]), "123456789012345685.00000010"); assert.equal(add(["1", "2"]), "3"); assert.equal(add(["0.05", "0.05"]), "0.10"); assert.equal(add([]), "0");
});
test("Real market: a change goes from one confirmed close to another, at the exact hour. Nothing takes the place of one that is not there", () => {
  for (const [step, n, back] of [[14400, 181, [6, 42, 180]], [86400, 31, [1, 7, 30]]] as const) {
    const p = series(n, step), last = p.t[n - 1], f = figures(p, last)!;
    [f.d1, f.d7, f.d30].forEach((x, k) => { assert.equal(x.against, p.c[n - 1 - back[k]]); assert.equal(x.value, (Number(p.c[n - 1]) / Number(p.c[n - 1 - back[k]]) - 1) * 100); assert.equal(x.from, new Date((p.t[n - 1 - back[k]] + step) * 1000).toISOString()); });
    assert.deepEqual(f.day, step === 14400 ? { base: "0.6", usdt: "1.2" } : { base: "0.1", usdt: "0.2" });
    const cut = (i: number, q = series(n, step)) => { for (const k of ["t", "o", "h", "l", "c", "base", "usdt", "trades", "missing"]) q[k] = q[k].filter((_: Any, j: number) => j !== i); q.state = q.state.slice(1); return q; };
    const g = figures(cut(n - 1 - back[1]), last)!; assert.deepEqual([g.d7.value, g.d7.against, g.d7.why, g.d1.why, g.d30.why], [null, null, "gap", null, null]);          // the one of 7 days is a gap: not the one before, nor the one after
    const u = series(n, step); u.state = u.state.slice(0, n - 1 - back[2]) + "p" + u.state.slice(n - back[2]); assert.deepEqual([figures(u, last)!.d30.value, figures(u, last)!.d30.why], [null, "unconfirmed"]);
    const s = { ...series(3, step), earlier: false }; assert.deepEqual([figures(s, s.t[2])!.d30.why, figures(s, s.t[2])!.d30.value], ["history", null]);
    const o = series(n, step); o.state = o.state.slice(0, -1) + "p"; assert.equal(figures(o, last), null); assert.equal(figures(o, last + step), null);                       // the last one is not confirmed, or is not there: no figure of any kind
    assert.equal(figures(o, last - step)!.d1.against, o.c[n - 2 - back[0]]);                                                                                                // and one that is only read does not enter the ones of the last confirmed one
    if (step === 14400) assert.equal(figures(cut(n - 3), last)!.day, null);                                                                                                // the volume of 24 hours is of the six candles, or is not given
  }
});
test("Real market: the 29 in both timeframes, the same as their candles, and the order has those without a figure at the end", async () => {
  for (const tf of ["4h", "1d"] as const) {
    let d: Any; for (let i = 0; i < 60; i++) { d = (await ask(`quotes?timeframe=${tf}`, "demo")).body.data; if (d.ready >= d.due) break; await new Promise((r) => setTimeout(r, 200)); }
    assert.equal(d.ready, d.due); assert.equal(d.quotes.length, 29); assert.deepEqual(d.series.map((x: Any) => x.total), [29, 29]);
    for (const q of d.quotes) {
      const p = (await ask(`price?pair=${q.pair}&timeframe=${tf}`, "demo")).body.data, b = (await ask(`candles?pair=${q.pair}&timeframe=${tf}&count=250`, "demo")).body.data;
      assert.deepEqual([q.close, q.state, q.market, q.behind], [p.close, p.state, p.market, p.behind], q.pair);
      if (q.figures) assert.deepEqual(q.figures, figures(b, Date.parse(p.openTime) / 1000), q.pair);
    }
    const x = { vista: "tabla", marco: tf, color: "cambio24", orden: "cambio7", dir: "asc", buscar: "", datos: "" } as const;
    for (const dir of ["asc", "desc"] as const) { const l = ordered(d.quotes, { ...x, dir }, called), v = l.map((q) => (usable(q) ? q.figures?.d7.value ?? null : null)), n = v.filter((y) => y !== null) as number[]; assert.deepEqual(v.slice(n.length).filter((y) => y !== null), []); assert.deepEqual(n, [...n].sort((a, b) => (dir === "asc" ? a - b : b - a))); }
    assert.equal(ordered(d.quotes, { ...x, datos: "atrasado" }, called).every((q) => !usable(q)), true); assert.deepEqual(ordered(d.quotes, { ...x, buscar: "monero" }, called).map((q) => q.pair), ["XMRUSDT"]);
  }
});
test("Real market: strange questions have no answer, and the price of now of the 29 is one per asset", async () => {
  for (const r of ["quotes?timeframe=5m", "quotes?timeframe=", "quotes?timeframe=4H", "quotes?timeframe=4h'--"]) assert.equal((await ask(r, "demo")).status, 404, r);
  const l = (await ask("lives", "demo")).body.data.prices; assert.equal(Object.keys(l).length, 29); for (const [p, x] of Object.entries(l) as [string, Any][]) if (x) assert.equal(x.market, p === "XMRUSDT" ? "perpetual" : "spot");
});
test("Real market: its files know nothing of conditions, zones nor signals, and nothing of the demonstration", () => {
  for (const f of ["lib/quotes.ts", "server/quotes.ts", "components/real/market.tsx", "components/real/general.tsx", "components/real/asset.tsx", "components/real/use-quotes.ts"]) { const x = readFileSync(new URL(`../src/${f}`, import.meta.url), "utf-8"); assert.ok(!/useAnswer<[^>]*>\("(market|overview|series|asset|health)"|demo\/|MarketRow|SignalRow/.test(x), f); }
});

// --- Volume
test("Volume: two figures are compared as they are written, and not as binary numbers", () => {
  assert.equal(compare("1234567890123456.00000001", "1234567890123456.00000002"), -1); assert.equal(compare("2", "10"), -1); assert.equal(compare("10.0", "10.00000000"), 0); assert.equal(compare("0.00000002", "0.00000001"), 1); assert.equal(compare("0", "0.00"), 0);
});
const book = (v: number[], more: Any = {}) => { const t = v.map((_, i) => 1_600_041_600 + i * 86400), x = v.map(String); return { pair: "BTCUSDT", market: "spot", timeframe: "1d", t, o: x, h: x, l: x, c: x, base: x, usdt: v.map((y) => String(1000 - y)), trades: v, state: "c".repeat(v.length), missing: v.map(() => 0), mean: v.map(() => 10), earlier: false, ...more } as Any; };
test("Volume: times its mean, only with the mean of Build and a confirmed candle. 1.50 exactly reaches it, and a hair less does not", () => {
  const b = book([15, 14.999999, 30, 20, 20, 20], { mean: [10, 10, null, 0, 10, 10], state: "ccccpd" }); assert.deepEqual([0, 1, 2, 3, 4, 5].map((i) => times(b, i)), [1.5, 14.999999 / 10, null, null, null, null]);
  assert.deepEqual([0, 1, 2, 3, 4, 5].map((i) => reaches(b, i, 1.5)), [true, false, false, false, false, false]); assert.equal(reaches(b, 0, null), false, "without the document, none");
});
test("Volume: the biggest ones of a period. The same volume, the earlier one first; what is not confirmed does not enter", () => {
  const b = book([5, 9, 9, 1, 50, 7, 60], { state: "ccccpcd", mean: [1, 10, 9, null, 1, 7, 1] }); assert.deepEqual(top(b, 0, Infinity, "base"), [1, 2, 5, 0, 3]); assert.deepEqual(top(b, b.t[1], b.t[3], "base"), [1, 2, 3]); assert.deepEqual(top(b, 0, Infinity, "usdt"), [3, 0, 5, 1, 2]); assert.deepEqual(top(b, 0, Infinity, "times"), [0, 2, 5, 1]); assert.equal(top(book(Array.from({ length: 40 }, (_, i) => i)), 0, Infinity, "base").length, 10);
});
test("Volume: the place among the 365 days before. Ties apart, never later candles, and no place without a year", () => {
  const v = Array.from({ length: 800 }, (_, i) => (i * 7919) % 1000), b = book(v), at = 500, before = v.slice(at - 365, at);
  const p = place(b, at, "base"); assert.deepEqual(p, { below: before.filter((x) => x < v[at]).length, equal: before.filter((x) => x === v[at]).length, of: 365, expected: 365, why: null });
  const cut = (n: number) => { const x = book(v.slice(0, n)); return place(x, at, "base"); }; assert.deepEqual(cut(501), p, "without the 299 that come later, the same"); assert.deepEqual(place(book(v.map((x, i) => (i > at ? 1e9 : x))), at, "base"), p); assert.deepEqual(place(book(v.map((x, i) => (i < at - 365 ? 1e9 : x))), at, "base"), p, "nor those of more than a year ago");
  const same = book(v.map((_, i) => (i % 2 ? 5 : 3))); assert.deepEqual([place(same, 501, "base").below, place(same, 501, "base").equal], [183, 182]); assert.equal(share(place(same, 501, "base")), 50);
  assert.equal(share({ below: 364, equal: 1, of: 365, expected: 365, why: null }), 99, "cut, and never rounded up to 100");
  assert.equal(place(b, 364, "base").why, "history"); assert.equal(place(b, 365, "base").why, null); assert.equal(place({ ...b, earlier: true }, 300, "base").why, "coming");
  const gone = (n: number) => { const keep = v.map((_, i) => i < 200 || i >= 200 + n), f = (a: Any[]) => a.filter((_, i) => keep[i]), x = { ...b, t: f(b.t), base: f(b.base), usdt: f(b.usdt), state: f([...b.state]).join("") }; return place(x, at - n, "base"); }; assert.equal(gone(18).why, null); assert.equal(gone(18).of, 347); assert.deepEqual([gone(19).why, gone(19).of], ["coverage", 346]);
  const s = book(v, { state: v.map((_, i) => (i === 450 ? "p" : i === at ? "c" : "c")).join("") }); assert.equal(place(s, at, "base").of, 364); assert.equal(place(s, 450, "base").why, "unconfirmed"); assert.equal(place(b, at, "usdt").below, before.filter((x) => x > v[at]).length);
});
test("Volume: 7 and 30 days end with the last confirmed candle, and with one missing there is no sum", () => {
  for (const [step, n] of [[14400, 181], [86400, 31]] as const) {
    const p = series(n, step), last = p.t[n - 1], f = figures(p, last)!, many = 86400 / step; assert.deepEqual([f.week, f.month], [7, 30].map((d) => ({ base: add(Array(d * many).fill("0.1")), usdt: add(Array(d * many).fill("0.2")), missing: 0 })));
    const i = n - 1 - 10 * many, q = series(n, step); for (const k of ["t", "o", "h", "l", "c", "base", "usdt", "trades", "missing"]) q[k] = q[k].filter((_: Any, j: number) => j !== i); q.state = q.state.slice(1); assert.equal(figures(q, last)!.week.missing, 0); assert.deepEqual(figures(q, last)!.month, { base: null, usdt: null, missing: 1 }); assert.equal(lacking(q, last, 30), 1);
    const u = series(n, step); u.state = u.state.slice(0, -1) + "p"; assert.equal(figures(u, u.t[n - 2])!.week.missing, 0, "the one that was read once does not enter"); assert.equal(lacking(u, last, 1), 1);
  }
});
test("Volume: the order of Market compares the sums as they are written. Ascending and descending, ties by name, and without a sum always at the end", () => {
  const called = () => true, x = { vista: "tabla", marco: "4h", color: "cambio24", buscar: "", datos: "" } as Any, sum = (v: string | null) => ({ base: v, usdt: v, missing: v ? 0 : 1 });
  const row = (pair: string, v: string | null, state = "current") => ({ pair, market: "spot", timeframe: "4h", state, close: "1", figures: { day: v ? { base: v, usdt: v } : null, week: sum(v), month: sum(v) } }) as Any;
  const order = (list: Any[], orden: string, dir: string) => ordered(list, { ...x, orden, dir }, called).map((q) => q.pair.replace("USDT", "")).join(" ");
  assert.equal(Number("900719925.12345678"), Number("900719925.12345679"), "as binary numbers they are the same one: it is the case of ChatGPT");
  const near = [row("AAAUSDT", "900719925.12345678"), row("ZZZUSDT", "900719925.12345679")];
  const all = [row("DDDUSDT", "5.10"), row("MISUSDT", null), row("BBBUSDT", "5.1"), row("OLDUSDT", "999999999999.99999999", "old"), row("CCCUSDT", "123456789012345678.00000002"), row("EEEUSDT", "123456789012345678.00000001"), row("FFFUSDT", "0.00000000"), row("GGGUSDT", "5.100000000000000001")];
  for (const by of ["volumen", "volumen7", "volumen30"]) {
    for (const list of [near, near.toReversed()]) { assert.equal(order(list, by, "desc"), "ZZZ AAA", by); assert.equal(order(list, by, "asc"), "AAA ZZZ", by); }
    for (const list of [all, all.toReversed()]) { assert.equal(order(list, by, "desc"), "CCC EEE GGG BBB DDD FFF MIS OLD", by); assert.equal(order(list, by, "asc"), "FFF BBB DDD GGG EEE CCC MIS OLD", by); }
  }
});
test("Volume: the 58 series of the demonstration, each marked candle against another calculation; and the number is the one of the document", async () => {
  const least = (await ask("methodology/volume", "operational")).body.data; assert.deepEqual(least, { minimum: 1.5, file: "V2/99 History/V2_D2_RULE_1_0.md" }); let marked = 0;
  for (const q of (await ask("prices", "demo")).body.data as Any[]) {
    const b = (await ask(`candles?pair=${q.pair}&timeframe=${q.timeframe}&count=1000`, "demo")).body.data, mine = b.t.flatMap((_: Any, i: number) => (b.state[i] === "c" && b.mean[i] && Number(b.base[i]) / b.mean[i] >= 1.5 ? [i] : [])), got = b.t.flatMap((_: Any, i: number) => (reaches(b, i, 1.5) ? [i] : [])); assert.deepEqual(got, mine); marked += got.length;
    const k = b.t.length - 1; if (b.mean[k] !== null && b.missing.slice(-20).every((x: number) => x === 0)) assert.ok(Math.abs(b.mean[k] - b.base.slice(k - 20, k).reduce((a: number, x: string) => a + Number(x), 0) / 20) < 1e-4 * b.mean[k], q.pair);
  }
  assert.ok(marked > 1000);
});

// --- Technical measures
const IND = ["sma_20", "sma_50", "ema_20", "ema_50", "rsi_14", "macd", "macd_signal", "atr_14", "close_vs_high_52w"] as const, T0 = 1e9 - (1e9 % 14400), hour = (k: number) => new Date((T0 + k * 14400) * 1000).toISOString();
const cutPage = (p: Any, a: number, z: number): Any => ({ ...p, earlier: a > 0 || p.earlier, ...Object.fromEntries(["t", "o", "h", "l", "c", "base", "usdt", "trades", "missing", "mean"].map((k) => [k, p[k].slice(a, z)])), state: p.state.slice(a, z), tech: cut(p.tech, a, z) });
const HOUR = 1_798_800_000_000_000, BY = "a".repeat(64);
const candle = (k: number, x: Any = {}): Any => ({ pair: "BTCUSDT", market: "spot", timeframe: "4h", open_time: hour(k), close_time: hour(k + 1), open: "10", high: "12", low: "9", close: "11", volume_base: "5", volume_usdt: "55", trades: 3, confirmation: "confirmed", missing_before: 0, earlier: true, volume_mean: null, ...x });
const values = { sma_20: 10, sma_50: 9, ema_20: 10.5, ema_50: 9.5, rsi_14: 61.2, macd: -0.4, macd_signal: 0.1, atr_14: 1.5, close_vs_high_52w: 0.8 }, empty_ = Object.fromEntries(IND.map((k) => [k, null]));
const measured = (k: number, x: Any = {}): Any => ({ pair: "BTCUSDT", market: "spot", timeframe: "4h", open_time: hour(k), earlier: true, formulas: 1, ...values, ...x });
const silent = <T,>(f: () => T): [T, string[]] => { const was = console.error, said: string[] = []; console.error = (x: unknown) => { said.push(String(x)); }; try { return [f(), said]; } finally { console.error = was; } };
test("Technical: the measures go with their own candle, by asset, market, timeframe and hour. One out of its place, and none is shown, and the prices stay", () => {
  const rows = [candle(0), candle(1), candle(2, { confirmation: "pending" })], good = [measured(0), measured(1), measured(2, { formulas: null, ...empty_ })], of = (t: Any[], state: Any = "ok") => whole({ rows, tech: { state, by: BY, rows: t, older: { n: 7, sum: "12345678901234567890" } } }, "BTCUSDT", "4h", null, 1000)!;
  const p = of(good); assert.equal(p.tech.state, "ok"); assert.deepEqual(p.tech.mark, { by: BY, rev: [print(good[0]), print(good[1]), null], older: { n: 7, sum: "12345678901234567890" } }); assert.deepEqual(p.tech.v!.sma20, [10, 10, null]); assert.deepEqual([p.tech.v!.macdMean[0], p.tech.v!.high52[0]], [0.1, 0.8]); assert.deepEqual(latest(p, 1).v!.rsi, 61.2); assert.equal(latest(p, 2).v, null, "the one that is not confirmed has none");
  const bad: [string, Any[]][] = [["one less", good.slice(1)], ["another order", [good[1], good[0], good[2]]], ["another asset", [measured(0, { pair: "ETHUSDT" }), ...good.slice(1)]], ["another market", [measured(0, { market: "perpetual" }), ...good.slice(1)]], ["another timeframe", [measured(0, { timeframe: "1d" }), ...good.slice(1)]], ["another hour", [measured(7), ...good.slice(1)]],
    ["another word about the earlier ones", [measured(0, { earlier: false }), ...good.slice(1)]], ["other formulas", [measured(0, { formulas: 2 }), ...good.slice(1)]], ["a value without formulas", [measured(0, { formulas: null }), ...good.slice(1)]], ["a candle that is not confirmed, with measures", [good[0], good[1], measured(2)]],
    ["an RSI of 101", [measured(0, { rsi_14: 101 }), ...good.slice(1)]], ["a mean below zero", [measured(0, { ema_20: -1 }), ...good.slice(1)]], ["over its own highest", [measured(0, { close_vs_high_52w: 1.01 }), ...good.slice(1)]], ["not a number", [measured(0, { macd: NaN }), ...good.slice(1)]], ["text", [measured(0, { macd: "1" }), ...good.slice(1)]]];
  for (const [what, t] of bad) { const [x, said] = silent(() => of(t)); assert.deepEqual(x.tech, { state: "failed", v: null }, what); assert.deepEqual([x.t.length, x.c, said.length], [3, ["11", "11", "11"], 1], what); }
  for (const s_ of ["off", "failed"]) assert.deepEqual(of(good, s_).tech, { state: s_, v: null });
  assert.deepEqual(technical(rowsToPage(rows, "BTCUSDT", "4h", null, 1000)!, { state: "ok", by: BY, rows: good, older: { n: 0, sum: "0" } }).v!.atr, [1.5, 1.5, null]);
});
test("Technical: pages are joined with their measures, and a part without them is never filled nor hidden", () => {
  const some = (a: number, n: number): Any => ({ state: "ok", v: Object.fromEntries(MEASURES.map((k) => [k, Array.from({ length: n }, (_, i) => a + i)])), mark: { by: BY, rev: Array(n).fill(1), older: { n: a, sum: String(a) } } });
  assert.deepEqual(joined(some(0, 2), 2, some(2, 3), 3), some(0, 5)); assert.deepEqual(cut(some(0, 5), 1, 4), some(1, 3)); assert.equal(joined(undefined, 0, some(0, 1), 1).state, "ok");
  const half = joined(some(0, 2), 2, { state: "failed", v: null }, 3); assert.equal(half.state, "failed"); assert.deepEqual(half.v!.rsi, [0, 1, null, null, null]);
  assert.deepEqual(joined(NONE, 2, NONE, 3), NONE); assert.equal(joined({ state: "failed", v: null }, 2, NONE, 3).state, "failed");
  assert.equal(alike(some(0, 5), 2, some(2, 3)), true); assert.equal(alike(some(0, 5), 2, some(3, 3)), false); assert.equal(alike(NONE, 2, some(2, 3)), false); assert.equal(alike(NONE, 0, NONE), true);
});
test("History: one word says whether some candles are still the same, whatever figure of them changes", () => {
  const p = rowsToPage(Array.from({ length: 40 }, (_, k) => candle(k)), "BTCUSDT", "4h", null, 1000)!, word = printOf(p, 10, 30); assert.equal(printOf(structuredClone(p), 10, 30), word); assert.equal(printOf({ ...p, t: p.t.slice(10), state: p.state.slice(10), ...Object.fromEntries(["o", "h", "l", "c", "base", "usdt", "trades", "missing", "mean"].map((k) => [k, (p as Any)[k].slice(10)])) } as Any, 0, 20), word, "the same candles in another page");
  for (const k of ["t", "o", "h", "l", "c", "base", "usdt", "trades", "missing", "mean"]) { const q: Any = structuredClone(p); q[k][17] = typeof q[k][17] === "string" ? `${q[k][17]}1` : (q[k][17] ?? 0) + 1; assert.notEqual(printOf(q, 10, 30), word, k); assert.equal(printOf(q, 18, 30), printOf(p, 18, 30)); }
  assert.notEqual(printOf({ ...p, state: p.state.slice(0, 17) + "p" + p.state.slice(18) }, 10, 30), word); assert.notEqual(printOf(p, 10, 29), word);
});
test("History: only the candles that changed take their place, and the others, and where each one is, stay", () => {
  const rows = (x: Record<number, Any> = {}, out: number[] = []) => Array.from({ length: 60 }, (_, k) => candle(k, x[k])).filter((_, k) => !out.includes(k)), of = (r: Any[]) => rowsToPage(r, "BTCUSDT", "4h", null, 1000)!;
  const held = of(rows()), now = of(rows({ 25: { trades: 999, volume_usdt: "123.45" } })), piece = (p: Any, a: number, z: number): Any => cutPage(p, a, z), end = held.t[30];
  const next = patch(held, piece(now, 20, 30), end)!; assert.equal(next.trades[25], 999); assert.equal(next.usdt[25], "123.45"); assert.deepEqual(next.t, held.t); assert.equal(printOf(next), printOf(now)); assert.equal(next.earlier, held.earlier);
  assert.equal(printOf(patch(held, piece(of(rows({ 59: { trades: 5 } })), 40, 60), null)!), printOf(of(rows({ 59: { trades: 5 } })))); assert.equal(printOf(patch(held, piece(of(rows({ 2: { trades: 5 } })), 0, 10), held.t[10])!), printOf(of(rows({ 2: { trades: 5 } }))));
  // A candle that was missing and is there now: the last ones of the piece reach less far back, and nothing is lost.
  const gap = rows({ 26: { missing_before: 1 } }, [25]), hole = of(gap), full = patch(hole, piece(held, 21, 31), held.t[31])!; assert.equal(full.t.length, 60); assert.equal(printOf(full), printOf(held));
  assert.equal(printOf(patch(held, piece(hole, 19, 29), held.t[30])!), printOf(hole), "and one that is not there any more");
  // It does not touch what is held, or the measures are of another calculation: everything is brought again.
  const loose = piece(now, 20, 30); loose.missing = [3, ...loose.missing.slice(1)]; assert.equal(patch(held, loose, end), null); const t: Any = (by: string) => ({ state: "ok", v: Object.fromEntries(MEASURES.map((k) => [k, Array(60).fill(1)])), mark: { by, rev: Array(60).fill(1), older: { n: 0, sum: "0" } } }), with_ = { ...held, tech: t(BY) };
  assert.equal(patch(with_, piece({ ...now, tech: t("b") }, 20, 30), end), null); assert.equal(patch(with_, piece(now, 20, 30), end), null); const same = patch(with_, piece({ ...now, tech: t(BY) }, 20, 30), end)!; assert.equal(same.trades[25], 999); assert.deepEqual(same.tech, with_.tech);
  const moved = t(BY); moved.mark.rev[22] = 7; assert.equal(patch(with_, piece({ ...now, tech: moved }, 20, 30), end), null, "the candles after it say that there was another thing before");
});
test("Technical: two parts are put together only if they are of the same calculation. One row of any date, and they are not", () => {
  // A series of 1,500 candles, calculated at one moment, as the function gives it: the hour of each row, and the count and the sum of the ones before the page.
  const hours = (n: number, h = HOUR) => Array.from({ length: n }, () => h), page = (all: (number | null)[], a: number, z: number, x: Any = {}): Any => { const old = all.slice(0, a).filter((y) => y !== null) as number[];
    return { pair: "BTCUSDT", market: "spot", timeframe: "4h", earlier: a > 0, ...Object.fromEntries(["o", "h", "l", "c", "base", "usdt"].map((k) => [k, Array(z - a).fill("1")])), trades: Array(z - a).fill(1), missing: Array(z - a).fill(0), mean: Array(z - a).fill(1), t: Array.from({ length: z - a }, (_, i) => T0 + (a + i) * 14400), state: "c".repeat(z - a),
      tech: { state: "ok", v: Object.fromEntries(MEASURES.map((k) => [k, all.slice(a, z).map((y) => (y === null ? null : 5))])), mark: { by: BY, rev: all.slice(a, z), older: { n: old.length, sum: String(old.reduce((u, y) => u + BigInt(y), BigInt(0))) } } }, ...x }; };
  const was = hours(1500), held = join(page(was, 0, 500), page(was, 500, 1500)); assert.ok(leads(page(was, 0, 500), page(was, 500, 1500))); assert.deepEqual(measuresOf(held.tech), { state: "ok", by: BY, total: { n: 1500, sum: String(BigInt(HOUR) * BigInt(1500)) } });
  const total = (all: (number | null)[]) => measuresOf(page(all, all.length - 1, all.length).tech);      // what one candle says of the whole series
  assert.ok(agree(measuresOf(held.tech), total(was)));
  // The case of ChatGPT: a correction of long ago. The last 200 are the same ones, with the same values.
  for (const from of [0, 499, 500, 1299]) { const now = [...was]; now[from] = HOUR + 60_000_000; assert.deepEqual(page(now, 1300, 1500).tech.v, page(was, 1300, 1500).tech.v); assert.deepEqual(page(now, 1300, 1500).tech.mark.rev, page(was, 1300, 1500).tech.mark.rev); assert.equal(agree(measuresOf(held.tech), total(now)), false); assert.equal(fits(held, page(now, 1300, 1500)), false, `row ${from}`); }
  const near = [...was]; near[1400] = HOUR + 1; assert.equal(agree(measuresOf(held.tech), total(near)), false); assert.ok(fits(held, page(near, 1300, 1500)), "only in the last ones: they take their place"); assert.ok(agree(measuresOf(renew(held, page(near, 1300, 1500)).tech), total(near)));
  const more = [...was, HOUR + 9, HOUR + 9]; assert.ok(fits(held, page(more, 1302, 1502)), "two new candles do not bring the history again"); assert.ok(agree(measuresOf(renew(held, page(more, 1302, 1502)).tech), total(more)));
  const none = was.map(() => null); assert.equal(agree(measuresOf(held.tech), total(none)), false, "taken away until Build calculates"); assert.equal(fits(held, page(none, 1300, 1500)), false); assert.ok(agree(measuresOf(page(none, 500, 1500).tech), total(none)));
  const moved = [...was]; moved[3] = HOUR + 5; assert.equal(leads(page(moved, 0, 500), page(was, 500, 1500)), false, "an earlier page of another calculation"); assert.ok(leads(page(moved, 0, 500), page(moved, 500, 1500)));
  // Another SQL, not installed, or without an answer.
  const other = page(was, 1300, 1500); other.tech.mark.by = "b".repeat(64); assert.equal(fits(held, other), false); assert.equal(agree(measuresOf(held.tech), measuresOf(page(was, 0, 1500, { tech: { ...held.tech, mark: { ...held.tech.mark!, by: "b" } } }).tech)), false);
  const off: Any = { state: "off", v: null }, bad: Any = { state: "failed", v: null }; assert.deepEqual([linked(off, held.tech), linked(held.tech, off), linked(off, off), linked(bad, held.tech), linked(held.tech, bad)], [false, false, true, true, true]);
  assert.deepEqual([agree({ state: "off" }, { state: "off" }), agree({ state: "off" }, total(was)), agree({ state: "failed" }, { state: "off" })], [true, false, false]);
  assert.deepEqual(measuresOf(cut(held.tech, 700, 900)), { state: "ok", by: BY, total: { n: 900, sum: String(BigInt(HOUR) * BigInt(900)) } }); assert.deepEqual(before(held, T0 + 900 * 14400).tech.mark, { by: BY, rev: was.slice(0, 900), older: { n: 0, sum: "0" } });
});
test("Technical: the fingerprint of a candle is the one of its nine values, to the last bit, and a page finds its place in the series only if it is the same one", () => {
  const a = measured(0), one = print(a)!; assert.ok(Number.isSafeInteger(one) && one >= 0); assert.equal(print(measured(5)), one, "only its values"); assert.equal(print(measured(0, { formulas: null, ...empty_ })), null);
  for (const k of IND) { assert.notEqual(print({ ...a, [k]: null }), one, k); assert.notEqual(print({ ...a, [k]: a[k] * (1 + 2 ** -52) }), one, `${k}, its last bit`); } assert.notEqual(print({ ...a, macd: null, macd_signal: a.macd }), print({ ...a, macd_signal: null }), "each one in its place");
  const t = Array.from({ length: 1500 }, (_, i) => i * 10), rev = t.map((x) => (x < 100 ? null : 1000 + x)), d = digest(t, rev), sum = (to: number) => ({ n: rev.slice(0, to).filter((x) => x !== null).length, sum: String(rev.slice(0, to).reduce((u: number, x) => u + (x ?? 0), 0)) });
  assert.deepEqual(wholeOf(d), sum(1500)); for (const k of [0, 5, 10, 700, 1499]) assert.deepEqual(olderThan(d, t.slice(k, k + 300), rev.slice(k, k + 300)), sum(k), String(k));
  const other = rev.slice(700, 1000); other[299] = 1; assert.equal(olderThan(d, t.slice(700, 1000), other), null, "another value"); assert.equal(olderThan(d, t.slice(700, 1000).map((x, i) => (i > 5 ? x + 10 : x)), rev.slice(700, 1000)), null, "another candle"); assert.equal(olderThan(d, [15000], [1]), null, "a newer one"); assert.equal(olderThan(d, [], []), null);
  assert.deepEqual(measuresOf({ state: "ok", v: null, mark: { by: BY, rev: rev.slice(700), older: olderThan(d, t.slice(700), rev.slice(700))! } }), { state: "ok", by: BY, total: wholeOf(d) }); assert.notEqual(tipOf(BY, [1, null]), tipOf(BY, [null, 1]));
});
test("Technical: the distances, and nothing where there is no figure", () => {
  assert.deepEqual([apart(110, 100)!.toFixed(6), apart(90, 100)!.toFixed(6), apart(1, null), apart(null, 1), apart(1, 0)], ["10.000000", "-10.000000", null, null, null]);
  assert.deepEqual([moves(200, 5), moves(null, 5), moves(200, null), moves(0, 1)], [2.5, null, null, null]); assert.deepEqual([below(1), below(0.75), below(null)], [0, -25, null]);
});
test("Technical: the 58 series of the demonstration. What the code of Build left, worked out again from the candles that are served", async () => {
  let n = 0;
  for (const pair of Object.keys(NAME).map((x) => `${x}USDT`)) for (const tf of ["4h", "1d"] as const) {
    const b = (await candles(pair, tf)).body.data, v = b.tech.v, c = b.c.map(Number), h = b.h.map(Number), l = b.l.map(Number), last = b.t.length - 1, near = (a: number | null, x: number, size: number, what: string) => { assert.ok(a !== null && Math.abs(a - x) <= 1e-6 * size, `${pair} ${tf} ${what}: ${a} ${x}`); n++; };
    assert.equal(b.tech.state, "ok"); for (const k of MEASURES) assert.equal(v[k].length, b.t.length, k);
    for (const i of [60, 333, 700, last].filter((x) => b.state[x] === "c" && !b.state.slice(0, x).includes("p"))) {
      const mean = (x: number[], m: number) => x.slice(i - m + 1, i + 1).reduce((a, y) => a + y, 0) / m, range = h.map((y: number, j: number) => (j ? Math.max(y - l[j], Math.abs(y - c[j - 1]), Math.abs(l[j] - c[j - 1])) : 0));
      near(v.sma20[i], mean(c, 20), c[i], "sma20"); near(v.sma50[i], mean(c, 50), c[i], "sma50"); near(v.atr[i], mean(range, 14), c[i], "atr");
      near(v.ema20[i], v.ema20[i - 1] + (2 / 21) * (c[i] - v.ema20[i - 1]), c[i], "ema20"); near(v.ema50[i], v.ema50[i - 1] + (2 / 51) * (c[i] - v.ema50[i - 1]), c[i], "ema50"); near(v.macdMean[i], v.macdMean[i - 1] + 0.2 * (v.macd[i] - v.macdMean[i - 1]), c[i], "macdMean");
      if (tf === "1d" && i >= 365) near(v.high52[i], c[i] / Math.max(...h.slice(i - 364, i + 1)), 1, "high52");
      assert.ok(v.rsi[i] >= 0 && v.rsi[i] <= 100);
    }
    for (let i = 0; i <= last; i++) if (b.state[i] !== "c") for (const k of MEASURES) assert.equal(v[k][i], null);
  }
  assert.ok(n > 1000, `${n} values`);
});
test("Technical: Market gives those of the last confirmed candle, and its orders have those without a figure at the end", async () => {
  for (const tf of ["4h", "1d"] as const) {
    let d: Any; for (let i = 0; i < 40; i++) { d = (await ask(`quotes?timeframe=${tf}`, "demo")).body.data; if (d.ready >= d.due) break; await new Promise((ok) => setTimeout(ok, 250)); }
    for (const q of d.quotes.filter((y: Any) => y.figures)) { const b = (await candles(q.pair, tf, "&count=50")).body.data, i = b.t.indexOf(Date.parse(q.closeTime) / 1000 - (tf === "4h" ? 14400 : 86400)); assert.deepEqual(q.figures.tech.v, Object.fromEntries(MEASURES.map((k) => [k, b.tech.v[k][i]])), q.pair); }
    const x = { vista: "tecnica", marco: tf, color: "cambio24", buscar: "", datos: "" } as Any, of: Record<string, (q: Any) => number> = { rsi: (q) => q.figures.tech.v.rsi, sma20: (q) => q.close / q.figures.tech.v.sma20, sma50: (q) => q.close / q.figures.tech.v.sma50, atr: (q) => q.figures.tech.v.atr / q.close, max52: (q) => q.figures.tech.v.high52 };
    for (const by of Object.keys(of)) for (const dir of ["asc", "desc"]) { const l = ordered(d.quotes, { ...x, orden: by, dir }, called), on = l.filter((q) => usable(q) && q.figures), v = on.map(of[by]); assert.deepEqual(l.slice(0, on.length), on); v.forEach((y, i) => { if (i) assert.ok(dir === "asc" ? v[i - 1] <= y + 1e-9 : v[i - 1] >= y - 1e-9, `${tf} ${by} ${dir}`); }); }
  }
});
test("Technical: each measure is explained from the code of Build, and the page knows whether it has changed. No word of advice nor of a signal", async () => {
  const x = (await get("/api/v1/methodology/measures")).body.data; assert.deepEqual([x.same, x.rule, x.file], [true, true, "V2/02 Data Platform/market/indicators.py"]);
  const code = readFileSync(new URL("../../../02 Data Platform/market/indicators.py", import.meta.url), "utf-8");
  for (const y of ["c.rolling(20).mean(), c.rolling(50).mean()", "c.ewm(span=20, adjust=False).mean(), c.ewm(span=50, adjust=False).mean()", "ewm(alpha=1 / 14, adjust=False)", "c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()", "macd.ewm(span=9, adjust=False)", "true_range.rolling(14).mean()", "ratio(c, h.rolling(YEAR[timeframe]).max())", "order >= 14", "order >= 26", "order >= 34", '"4h": 2190, "1d": 365']) assert.ok(code.includes(y), y);
  for (const k of MEASURES) { assert.ok(EXPLAIN[TOPIC[k]] && WORDS[k], k); assert.ok(FROM[k]["4h"] >= 1); }
  const words = [JSON.stringify([EXPLAIN, WORDS]), ...["components/technical.tsx", "components/technical-table.tsx"].map((f) => readFileSync(new URL(`../src/${f}`, import.meta.url), "utf-8").match(/"[^"\n]*"|>[^<{]+</g)!.join(" "))].join(" ");
  assert.doesNotMatch(words, /sobrecompr|sobrevent|compra(r)?\b|vende(r)?\b|alcista|bajista|oportunidad|tendencia|señal de|cruce/i);
  for (const f of ["lib/technical.ts", "components/technical.tsx", "components/technical-table.tsx"]) assert.doesNotMatch(readFileSync(new URL(`../src/${f}`, import.meta.url), "utf-8"), /pivot|zone_|\/signals|"series"|"overview"/, f);
});
test("Technical: the function of Build is only asked for when its page says that it is installed and verified", () => {
  const gate = readFileSync(new URL("../src/server/operational/measured.ts", import.meta.url), "utf-8"), asks = readFileSync(new URL("../src/server/operational/prices.ts", import.meta.url), "utf-8"), sql = readFileSync(new URL("../../database/indicators.sql", import.meta.url), "utf-8");
  assert.match(gate, /INDICATORS_INSTALLED\.md/); const body_ = asks.slice(asks.indexOf("export const operationalPrices")); for (const name of ["candles", "measures", "tip"]) { const f = body_.slice(body_.indexOf(`  ${name}: async`)), g = f.indexOf("await measured()"), h = f.search(/if \(!by\) return/); assert.ok(g > 0 && h > g && h < f.search(/SQL\.indicators|look\(run/), `${name}: it asks only after looking at the page`); }
  const body = sql.slice(sql.indexOf("AS $$"), sql.indexOf("$$;")).replace(/--.*/g, ""); assert.doesNotMatch(body.replace(/macd_signal/g, ""), /pivot|signal|zone|structure|volume|condition/i); assert.deepEqual([...new Set(body.match(/(?<=(FROM|JOIN) )market\.\w+/g))].sort(), ["market.assets", "market.candles", "market.indicators_final"]);
});
