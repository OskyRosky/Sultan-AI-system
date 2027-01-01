"use client";

import clsx from "clsx";
import { BarChart, CandlestickChart, LineChart, ScatterChart } from "echarts/charts";
import { AxisPointerComponent, DataZoomComponent, GridComponent, MarkAreaComponent, MarkLineComponent, TooltipComponent } from "echarts/components";
import * as echarts from "echarts/core";
import { CanvasRenderer } from "echarts/renderers";
import { CalendarSearch, Hand, Maximize2, MessageSquareText, Minimize2, RotateCcw, Ruler, SquareDashedMousePointer, ZoomIn, ZoomOut } from "lucide-react";
import * as React from "react";
import { at as where, exact, measure, ofDate, rounds, STEP } from "@/lib/candles";
import type { CandlePage, Forming, MeasureId, Series, Signal } from "@/lib/contract";
import { amount, base, CONDITION, date, price, ratio, SIDE, time } from "@/lib/format";
import { doubtful, valid } from "@/lib/market";
import { latest, moves } from "@/lib/technical";
import { WORDS } from "@/lib/technical-words";
import { reaches, times as timesOf, YEAR } from "@/lib/volume";
import { Measured, moment, Ohlcv } from "./chart-parts";
import { useShell } from "./shell";
import { Choose, MeansLegend, OF, PANE, PaneLegend, signed, useDrawn } from "./technical";
import type { Past } from "./use-history";
import { Legend, sightOf, useLeast, useUnit, VolumeBar } from "./volume-tools";

echarts.use([BarChart, CandlestickChart, LineChart, ScatterChart, AxisPointerComponent, DataZoomComponent, GridComponent, MarkAreaComponent, MarkLineComponent, TooltipComponent, CanvasRenderer]);

export interface Layers { volume: boolean; zones: boolean; trend: boolean; signals: boolean }
export const RANGES = { "1M": 30, "3M": 91, "6M": 182, Todo: 0 } as const;
export type Range = keyof typeof RANGES;
type Mode = "select" | "pan" | "measure";
export const DAYS = (r: Range) => RANGES[r];
const KIND = { u: "rising", d: "falling", r: "ranging", i: "indeterminate" } as const;
const NONE: Signal[] = [], LEFT = 8, LEAST = 20, SLIDER = 30;

/** Candles that are pointed at from another chart. `closed`: it had closed. `open`: it had not. `from` and `to`: openings of the first and of the last. */
export interface Mark { from: number; to: number; kind: "closed" | "open"; label: string }
const NO_MARKS: Mark[] = [];

/** The reserve: with `on_chart` false, neither its mark nor its levels are drawn. It is told in words, beside the chart. */
export const drawable = (s: Signal) => s.on_chart === true;

const Tool = ({ name, Icon, act, on, off }: { name: string; Icon: typeof Hand; act: () => void; on?: boolean; off?: boolean }) => (
  <button type="button" title={name} aria-label={name} aria-pressed={on} disabled={off} onClick={act} className={clsx("grid size-8 place-items-center rounded-md disabled:opacity-40", on ? "bg-raise text-ink" : "text-soft hover:bg-raise/60")}><Icon className="size-[17px]" aria-hidden /></button>
);

/**
 * Candles, volume with its mean, condition after each close, zones and signals on one time axis. It draws what the backend gives and decides nothing.
 * The prices come from `past`, the contract of prices, as text: they become numbers only to be drawn. Zones, condition and signals, from `series`, if there is one.
 * A candle that is not in the data keeps its place, empty. The present zones begin at the last closed candle: they were not known before.
 *
 * Moving: drag selects a period, or moves, or measures, as the mode says (Shift changes the first two for once). Wheel: zoom; sideways, or with Shift: moves. Pinch: zoom.
 * One finger moves, two zoom. Keyboard: arrows, candle by candle; with Shift, the window; + and -, 0; Inicio and Fin; M measures; F full screen. A click without moving fixes a candle.
 */
export function PriceChart({ past, book: b, series, signals = NONE, layers, range, selected, onSelect, onHover, marks = NO_MARKS, label, priced = true, forming = null, faint = false, study = false, ranked = false, tech = false }: {
  /** With the measures of Build: means over the candles, and RSI or MACD under the volume. */ tech?: boolean;
  /** With the tools of volume: unit, marks, and the ten biggest. */ study?: boolean; /** And the place of a candle in its year before, that is brought for it. */ ranked?: boolean;
  /** The candle in progress of Binance, provisional. It is drawn apart, hollow, and nothing is calculated with it. `faint`: it is more than 30 seconds old. */ forming?: Forming | null; faint?: boolean;
  past: Past; book: CandlePage; series?: Series; /** False: the last close is not a price of now, and is not marked. */ priced?: boolean; signals?: Signal[]; layers: Layers; range: Range; selected?: Signal | null; onSelect?: (key: string) => void; onHover?: (open: number | null) => void; marks?: Mark[]; label: string;
}) {
  const box = React.useRef<HTMLDivElement>(null), band = React.useRef<HTMLDivElement>(null), chart = React.useRef<echarts.ECharts | null>(null);
  const { theme, view } = useShell(), frameBox = React.useRef<HTMLDivElement>(null);
  const [mode, setMode] = React.useState<Mode>("select"), [log, setLog] = React.useState(false), [full, setFull] = React.useState(false), [told, setTold] = React.useState(true), [asking, setAsking] = React.useState(false), [said, setSaid] = React.useState("");
  const [hot, setHot] = React.useState<number | null>(null), [cursor, setCursor] = React.useState<number | null>(null), [pair, setPair] = React.useState<{ a: number | null; b: number | null }>({ a: null, b: null }), [goal, setGoal] = React.useState<{ t: number; say: string } | null>(null);
  const [seenAs, setSeenAs] = React.useState({ a: 0, b: 0, home: true, from: 0, of: "" });
  const pick = React.useRef(onSelect), way = React.useRef(mode), size = React.useRef(0), win = React.useRef({ a: 0, b: 1 }), home = React.useRef({ a: 0, b: 1 }), of = React.useRef(""), shownFor = React.useRef<string | null>(null), right = React.useRef(76), began = React.useRef(0), box_ = React.useRef(told), put = React.useRef<(t: number, how: "click" | "from" | "to") => void>(() => { });
  box_.current = told;
  pick.current = onSelect;
  const faint_ = React.useRef(faint), shape = React.useRef<(x: Forming | null, faint: boolean) => object[]>(() => []), inProgress = React.useRef<Forming | null>(null);
  const times = React.useRef<number[]>([]), [spots, setSpots] = React.useState<Record<string, { x: number; wide: number }>>({}), [wide, setWide] = React.useState(0);
  way.current = mode;
  const [picked] = useUnit(), number = useLeast(), unit = study ? picked : "base", least = study ? number : null;

  const [drawn] = useDrawn(), measures = tech ? b.tech.v : null, means = measures && drawn.means !== "none" ? drawn.means : null, pane = measures && drawn.pane !== "none" ? drawn.pane : null, [tall, setTall] = React.useState(0);

  const grid = React.useMemo(() => {
    const step = STEP[b.timeframe], start = b.t[0], real = Math.round((b.t[b.t.length - 1] - start) / step) + 1, room = 26;
    const at: number[] = Array.from({ length: real + room }, (_, i) => start + i * step), from: number[] = new Array(at.length).fill(-1);
    b.t.forEach((t, i) => { from[Math.round((t - start) / step)] = i; });
    const num = (x: string[]) => x.map(Number), kind = new Map((series?.t ?? []).map((t, i) => [t, series!.k[i]]));
    return { step, start, real, at, from, o: num(b.o), h: num(b.h), l: num(b.l), c: num(b.c), v: num(b.base), k: b.t.map((t) => kind.get(t) ?? "-"), slot: (iso: string) => Math.round((Date.parse(iso) / 1000 - start) / step) };
  }, [b, series]);
  // The place of the candle in progress: after the last one that is held, and inside of what the chart has. If a closed candle already has that place, it is not in progress.
  const live = forming && forming.pair === b.pair && forming.market === b.market && forming.timeframe === b.timeframe && forming.t > b.t[b.t.length - 1] && (forming.t - grid.start) / grid.step < grid.at.length ? forming : null;
  inProgress.current = live; faint_.current = faint;
  size.current = grid.at.length;
  times.current = grid.at.slice(0, grid.real);

  const frame = React.useRef(0);
  const tell = React.useCallback(() => {
    cancelAnimationFrame(frame.current);
    frame.current = requestAnimationFrame(() => { const w = win.current, h = home.current; const start = Math.abs(w.a - h.a) < 0.6 && Math.abs(w.b - h.b) < 0.6; const from = began.current, id = of.current.slice(0, of.current.lastIndexOf("-")); setSeenAs((x) => (x.a === w.a && x.b === w.b && x.home === start && x.from === from && x.of === id ? x : { a: w.a, b: w.b, home: start, from, of: id })); });
  }, []);
  /** The only door to change what is seen. It keeps the width when it meets an end, and never shows fewer than 20 places. */
  const go = React.useCallback((a: number, b: number) => {
    const n = size.current - 1, wide = Math.min(n, Math.max(LEAST, b - a));
    if (b - a < LEAST) a = (a + b) / 2 - wide / 2;
    a = Math.min(Math.max(0, a), n - wide);
    win.current = { a, b: a + wide };
    chart.current?.dispatchAction({ type: "dataZoom", dataZoomIndex: 0, start: (a / n) * 100, end: ((a + wide) / n) * 100 });
    tell();
  }, [tell]);
  const zoom = React.useCallback((k: number, at = 0.5) => { const { a, b } = win.current, w = b - a, wide = Math.min(size.current - 1, Math.max(LEAST, w * k)); go(a + (w - wide) * at, a + (w - wide) * at + wide); }, [go]);
  const move = React.useCallback((n: number) => go(win.current.a + n, win.current.b + n), [go]);
  const reset = React.useCallback(() => go(home.current.a, home.current.b), [go]);

  React.useEffect(() => {
    const el = box.current;
    if (!el) return;
    const c = (chart.current = echarts.init(el, undefined, { renderer: "canvas" }));
    const watch = new ResizeObserver(() => { c.resize(); setWide(el.clientWidth); setTall(el.clientHeight); });
    watch.observe(el);
    c.on("click", (p) => { const k = (p.data as { key?: string } | undefined)?.key; if (k) pick.current?.(k); });
    c.on("mouseover", (p) => { if ((p.data as { key?: string } | undefined)?.key) el.dataset.hot = "1"; });
    let last: number | null = null;
    const hover = (t: number | null) => { if (t !== last) { last = t; setHot(t); } };
    c.on("updateAxisPointer", (e) => { const j = (e as { axesInfo?: { axisDim: string; value: number }[] }).axesInfo?.find((x) => x.axisDim === "x")?.value; const t = j === undefined ? undefined : (times.current[j] ?? ((inProgress.current && Math.round((inProgress.current.t - began.current) / STEP[inProgress.current.timeframe]) === j) ? inProgress.current.t : undefined)); hover(t ?? null); });
    c.getZr().on("globalout", () => hover(null));
    c.on("mouseout", () => { delete el.dataset.hot; });
    c.on("datazoom", (e) => {                                              // the lower bar moves it by itself
      const x = (e as { batch?: { start?: number; end?: number }[]; start?: number; end?: number }), z = x.batch?.[0] ?? x, n = size.current - 1;
      if (z.start === undefined || z.end === undefined) return;
      win.current = { a: (z.start / 100) * n, b: (z.end / 100) * n };
      tell();
    });

    const place = (e: { clientX: number; clientY: number }) => { const r = el.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top, wide: r.width - LEFT - right.current, tall: r.height }; };
    const share = (x: number, wide: number) => Math.min(1, Math.max(0, (x - LEFT) / wide));
    const quiet = (on: boolean) => { c.setOption({ tooltip: { show: !on } }); if (on) c.dispatchAction({ type: "hideTip" }); };

    const wheel = (e: WheelEvent) => {
      const p = place(e), unit = e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? p.tall : 1, dx = (e.shiftKey && !e.deltaX ? e.deltaY : e.deltaX) * unit, dy = (e.shiftKey ? 0 : e.deltaY) * unit, { a, b } = win.current;
      if (Math.abs(dx) > Math.abs(dy)) { e.preventDefault(); move((dx / p.wide) * (b - a)); return; }
      if (!dy) return;
      if (dy > 0 && !e.ctrlKey && b - a >= size.current - 1.5) return;     // everything is seen already: the page scrolls
      e.preventDefault();
      zoom(Math.exp(Math.max(-140, Math.min(140, dy)) * (e.ctrlKey ? 0.012 : 0.0022)), share(p.x, p.wide));
    };

    /** The place of time that is under a point, if there can be a candle there. */
    const slotAt = (x: number) => { const j = c.convertFromPixel({ xAxisIndex: 0 }, x) as number; return times.current[Math.min(times.current.length - 1, Math.max(0, Math.round(j)))] ?? null; };
    let drag: { x: number; y: number; last: number; act: Mode | null; id: number } | null = null;
    const fingers = new Map<number, number>();
    const show = (x0: number, x1: number, p: ReturnType<typeof place>) => {
      const l = Math.max(LEFT, Math.min(x0, x1)), r = Math.min(LEFT + p.wide, Math.max(x0, x1)), s = band.current;
      if (s) { s.style.display = "block"; s.style.left = `${l}px`; s.style.width = `${Math.max(0, r - l)}px`; }
    };
    const stop = () => { if (drag?.act) { quiet(false); setTimeout(() => { if (!c.isDisposed()) c.dispatchAction({ type: "updateAxisPointer", currTrigger: "leave" }); }); } drag = null; delete el.dataset.drag; if (band.current) band.current.style.display = "none"; };
    const down = (e: PointerEvent) => {
      const p = place(e);
      if (e.button !== 0 || p.y > p.tall - SLIDER || p.x > LEFT + p.wide) return;
      if (e.pointerType === "touch") { fingers.set(e.pointerId, p.x); if (fingers.size > 1) { stop(); return; } }
      drag = { x: p.x, y: p.y, last: p.x, act: null, id: e.pointerId };
    };
    const over = (e: PointerEvent) => {
      const p = place(e), touch = e.pointerType === "touch";
      if (touch && fingers.size === 2 && fingers.has(e.pointerId)) {
        const [i, j] = [...fingers.values()], gap = Math.abs(i - j), mid = (i + j) / 2;
        fingers.set(e.pointerId, p.x);
        const [k, l] = [...fingers.values()], now = Math.abs(k - l);
        if (gap > 12 && now > 12) zoom(gap / now, share(mid, p.wide));
        return;
      }
      if (!drag || drag.id !== e.pointerId) return;
      if (!drag.act) {
        if (Math.abs(p.x - drag.x) < 6) return;
        drag.act = way.current === "measure" ? "measure" : touch ? "pan" : e.shiftKey ? (way.current === "select" ? "pan" : "select") : way.current;
        if (drag.act === "measure") { const t = slotAt(drag.x); if (t !== null) put.current(t, "from"); }
        el.dataset.drag = drag.act;
        quiet(true);
      }
      if (drag.act === "pan") { const { a, b } = win.current; move(((drag.last - p.x) / p.wide) * (b - a)); drag.last = p.x; } else if (drag.act === "measure") { const t = slotAt(p.x); if (t !== null) put.current(t, "to"); } else show(drag.x, p.x, p);
    };
    const up = (e: PointerEvent) => {
      fingers.delete(e.pointerId);
      if (!drag || drag.id !== e.pointerId) return;
      const p = place(e), { act, x } = drag, { a, b } = win.current;
      stop();
      if (!act && !el.dataset.hot) { const t = slotAt(p.x); if (t !== null) put.current(t, "click"); }
      if (act === "select" && Math.abs(p.x - x) >= 8) { const [l, r] = [share(Math.min(x, p.x), p.wide), share(Math.max(x, p.x), p.wide)]; go(a + l * (b - a), a + r * (b - a)); }
    };
    const leave = (e: PointerEvent) => { fingers.delete(e.pointerId); stop(); };
    const key = (e: KeyboardEvent) => { if (e.key === "Escape") stop(); };
    el.addEventListener("wheel", wheel, { passive: false, capture: true });
    el.addEventListener("pointerdown", down);
    window.addEventListener("pointermove", over);
    window.addEventListener("pointerup", up);
    window.addEventListener("pointercancel", leave);
    window.addEventListener("keydown", key);
    return () => {
      el.removeEventListener("wheel", wheel, { capture: true });
      el.removeEventListener("pointerdown", down);
      window.removeEventListener("pointermove", over);
      window.removeEventListener("pointerup", up);
      window.removeEventListener("pointercancel", leave);
      window.removeEventListener("keydown", key);
      cancelAnimationFrame(frame.current); watch.disconnect(); c.dispose(); chart.current = null;
    };
  }, [go, move, tell, zoom]);

  // What is seen, in places of the chart of now. When earlier candles have just come, what was told is still in places of the chart of before: it is moved by as many as came.
  const seen = React.useMemo(() => { const k = seenAs.of === `${b.pair}-${b.market}-${b.timeframe}` ? (seenAs.from - grid.start) / grid.step : 0; return k > 0 ? { a: seenAs.a + k, b: seenAs.b + k, home: seenAs.home } : seenAs; }, [seenAs, grid, b.pair, b.market, b.timeframe]);
  const long = (seen.b - seen.a) * grid.step > 400 * 86400;                  // a day without its year would say nothing
  const crowd = seen.b - seen.a > 1500, far = seen.b - seen.a > 260;                                         // from far, the names of zones and levels would be one over another
  React.useEffect(() => {
    const c = chart.current;
    if (!c || !box.current) return;
    const css = getComputedStyle(document.documentElement), v = (n: string) => css.getPropertyValue(`--${n}`).trim();
    const [up, down, side, none, ink, soft, mut, line, rule, raise, warn, panel, bg] = ["up", "down", "side", "none", "ink", "soft", "mut", "line", "grid", "raise", "warn", "panel", "bg"].map(v);
    const small = box.current.clientWidth < 620, { at, from, real, slot } = grid, s = grid, last = real - 1, one = selected && drawable(selected) && slot(selected.candle) >= 0 ? selected : null, Y = log ? Math.log10 : (x: number) => x, back = (x: number) => (log ? 10 ** x : x), coin = base(b.pair);
    const pick_ = <T,>(f: (i: number) => T) => from.map((i) => (i < 0 ? "-" : f(i)));
    const shade = { u: up, d: down, r: side, i: none, "-": "transparent" } as Record<string, string>;
    const holes = b.missing.flatMap((n, i) => { if (!n || !i) return []; const j = Math.round((b.t[i] - grid.start) / grid.step); return [[{ xAxis: j - n, name: far ? "" : n === 1 ? "Falta 1" : `Faltan ${n}` }, { xAxis: j - 1 }]]; });
    const areas: object[] = [], lines: object[] = [];
    const r = series?.row;
    if (layers.zones && r) for (const [name, lo, hi, tone] of [["Soporte", r.support_low, r.support_high, up], ["Resistencia", r.resistance_low, r.resistance_high, down]] as const)
      if (lo !== null && hi !== null) areas.push([{ xAxis: last, yAxis: Y(lo), name, itemStyle: { color: tone, opacity: 0.3 }, label: { show: !(far && one), color: ink, position: ["100%", name === "Soporte" ? "100%" : 0], offset: [0, name === "Soporte" ? 3 : -17], align: "right", verticalAlign: "top", fontSize: 12, fontWeight: 600, backgroundColor: panel, padding: [1, 3] } }, { xAxis: at.length - 1, yAxis: Y(hi) }]);
    const shown = layers.signals ? signals.filter((x) => drawable(x) && slot(x.candle) >= 0 && x.state !== "silenced" && (!series || Date.parse(x.candle) / 1000 >= series.t[0])) : [];
    if (one) {
      const a = slot(one.candle), z = Math.min(a + 432000 / grid.step, at.length - 1), tone = doubtful(one) ? warn : one.side === "bullish" ? up : down;
      areas.push([{ xAxis: Math.max(0, a - 6), yAxis: Y(one.zone_low), name: "", itemStyle: { color: tone, opacity: 0.34 } }, { xAxis: z, yAxis: Y(one.zone_high) }]);
      // Points along the way, so that a level is cut at the edge of what is seen, and not lost, and the scale of prices makes room for it.
      for (const [name, y, tint] of [["Objetivo", one.target, tone], ["Invalidación", one.invalidation, doubtful(one) ? warn : one.side === "bullish" ? down : up]] as const) {
        lines.push({ type: "line", name, silent: true, z: 5, symbol: "none", lineStyle: { color: tint, type: "dashed", width: 1.5 }, data: Array.from({ length: z - a + 1 }, (_, i) => [a + i, Y(y)]), markArea: { silent: true, animation: false, z: 8, data: [[{ xAxis: a, yAxis: Y(y), name, itemStyle: { color: "transparent" }, label: { formatter: name, position: [-14, -8], align: "right", verticalAlign: "top", color: ink, fontSize: 12, fontWeight: 600, backgroundColor: panel, padding: [1, 4] } }, { xAxis: z, yAxis: Y(y) }]] } });
      }
    }
    // With a lower pane the chart is taller, and the candles and the volume keep the size that they had.
    const H = box.current.clientHeight || 1, room = pane ? Math.max(0.5, (H - PANE) / H) : 1;
    const edge = (right.current = small ? 72 : 76), tops = (study ? [59, 67, 21] : layers.volume ? (layers.trend ? [61, 69, 14] : [66, 74, 14]) : layers.trend ? [80, 0, 0] : [84, 0, 0]).map((x) => x * room);
    const strip = layers.volume ? (small ? "86.5%" : "89%") : "88%";
    const axis = (i: number, labels: boolean) => ({ type: "category" as const, gridIndex: i, data: at, axisTick: { show: false }, axisLine: { lineStyle: { color: line } }, splitLine: { show: false }, axisPointer: { label: { show: labels, formatter: (p: { value: unknown }) => `${date(Number(p.value) * 1000)} ${time(Number(p.value) * 1000)}` } }, axisLabel: { show: labels, color: mut, fontSize: 12, hideOverlap: true, alignMinLabel: "left", alignMaxLabel: "right", formatter: (x: string) => (long ? date(Number(x) * 1000).slice(3) : date(Number(x) * 1000, false)) } });
    const grids: object[] = [{ outerBoundsMode: "none", left: LEFT, right: edge, top: 14, height: `${tops[0]}%` }], xs = [axis(0, !layers.volume && !layers.trend)], ys: object[] = [{ scale: true, position: "right", splitNumber: 5, axisLabel: { color: soft, fontSize: 12, formatter: (y: number) => { const x = back(y); return x >= 1000 ? x.toLocaleString("en-US", { maximumFractionDigits: 0 }) : x === 0 ? "0" : x < 1e-4 ? x.toFixed(Math.min(12, 3 - Math.floor(Math.log10(x)))).replace(/0+$/, "") : String(Number(x.toPrecision(4))); } }, axisLine: { show: false }, splitLine: { lineStyle: { color: rule } }, axisPointer: { label: { formatter: (p: { value: unknown }) => price(back(Number(p.value))) } } }];
    const firm = b.state.lastIndexOf("c");                                     // only a confirmed candle is a closed price
    const list: object[] = [{
      type: "candlestick", name: "Precio", largeThreshold: 1500, barMaxWidth: 14, data: pick_((i) => { const value = [Y(s.o[i]), Y(s.c[i]), Y(s.l[i]), Y(s.h[i])]; return b.state[i] === "c" ? value : { value, itemStyle: { color: panel, color0: panel, borderColor: warn, borderColor0: warn } }; }), itemStyle: { color: up, color0: down, borderColor: up, borderColor0: down },
      markArea: { silent: true, animation: false, data: [...holes.map(([a, b]) => [{ ...a, itemStyle: { color: warn, opacity: 0.22 }, label: { color: warn, position: "insideTop", fontSize: 12, fontWeight: 600 } }, b]), ...areas] },
      markLine: { silent: true, symbol: "none", animation: false, data: [...(!priced || firm < 0 || (r && r.close === null) ? [] : [{ yAxis: Y(s.c[firm]), lineStyle: { color: soft, type: "dotted", width: 1 }, label: { position: "end", formatter: price(s.c[firm]), color: bg, backgroundColor: ink, padding: [3, 5], borderRadius: 3, fontWeight: 600, fontSize: 12 } }])] },
    }];
    list.push(...lines);
    // The means of Build, as they came. A candle that has none, or that is missing, cuts the line.
    const [m20, m50] = [v("m20"), v("m50")], M = (k: MeasureId, more: object, f = (x: number) => x) => ({ type: "line", name: WORDS[k], silent: true, showSymbol: false, connectNulls: false, data: pick_((i) => { const x = b.state[i] === "c" ? measures![k][i] : null; return x === null ? "-" : f(x); }), ...more });
    if (means) OF[means].forEach((k, n) => list.push(M(k, { z: 4, itemStyle: { color: n ? m50 : m20 }, lineStyle: { color: n ? m50 : m20, width: 1.5 } }, Y)));
    if (shown.length) list.push({
      type: "scatter", name: "Señales", z: 6, cursor: "pointer",
      data: shown.map((x) => { const j = slot(x.candle), i = from[j], bull = x.side === "bullish", on = x.key === one?.key; return { key: x.key, value: [j, Y(bull ? s.l[i] : s.h[i])], symbol: "triangle", symbolRotate: bull ? 0 : 180, symbolOffset: [0, bull ? 13 : -13], symbolSize: on ? 18 : 12, itemStyle: { color: valid(x) ? (bull ? up : down) : panel, borderColor: doubtful(x) ? warn : on ? ink : valid(x) ? panel : bull ? up : down, borderType: doubtful(x) ? "dashed" : "solid", borderWidth: on ? 2.5 : 1.5 } }; }),
    });
    if (layers.volume) {
      const g = grids.push({ outerBoundsMode: "none", left: LEFT, right: edge, top: `${tops[1]}%`, height: `${tops[2]}%` }) - 1;
      xs.push(axis(g, !layers.trend && !pane)); ys.push({ gridIndex: g, position: "right", splitNumber: 2, min: 0, axisLabel: { color: mut, fontSize: 11.5, showMinLabel: false, formatter: (x: number) => (unit === "times" ? `${Number(x.toFixed(2))}×` : amount(x)) }, axisLine: { show: false }, splitLine: { show: false }, axisPointer: { label: { formatter: (p: { value: unknown }) => (unit === "times" ? ratio(Number(p.value)) : amount(Number(p.value))) } } });
      const V = (i: number) => (unit === "base" ? s.v[i] : unit === "usdt" ? Number(b.usdt[i]) : timesOf(b, i));      // null: Build has no mean for it, or it is not confirmed
      const limit = unit === "times" && least !== null ? { markLine: { silent: true, symbol: "none", animation: false, data: [{ yAxis: least, lineStyle: { color: ink, type: "dashed", width: 1.2 }, label: { position: "end", formatter: `${least.toFixed(2)}×`, color: bg, backgroundColor: ink, padding: [2, 4], borderRadius: 3, fontWeight: 600, fontSize: 11.5 } }] } } : {};
      // Many: the same bars, from zero, drawn as the candles are, that is the quick way that keeps the two colours.
      list.push(real > 3000 ? { type: "candlestick", name: "Volumen", largeThreshold: 1500, xAxisIndex: g, yAxisIndex: g, barMaxWidth: 14, itemStyle: { color: up, color0: down, borderColor: up, borderColor0: down, opacity: 0.35 }, data: pick_((i) => { const x = V(i); return x === null ? "-" : s.c[i] >= s.o[i] ? [0, x, 0, x] : [x, 0, 0, x]; }), ...limit }
        : { type: "bar", name: "Volumen", xAxisIndex: g, yAxisIndex: g, barMaxWidth: 14, data: pick_((i) => ({ value: V(i) ?? "-", itemStyle: { color: s.c[i] >= s.o[i] ? up : down, opacity: 0.55 } })), ...limit });
      if (unit === "base") list.push({ type: "line", name: "Media", xAxisIndex: g, yAxisIndex: g, showSymbol: false, itemStyle: { color: ink }, connectNulls: false, lineStyle: { color: ink, width: 1.4 }, data: pick_((i) => b.mean[i] ?? "-") });
      // A dot over those that reach the number of the document. It compares one candle with its mean, and is not a signal: neither its shape nor its colour are the ones of a signal.
      if (unit !== "usdt" && least !== null) list.push({ type: "scatter", name: "Volumen alto", xAxisIndex: g, yAxisIndex: g, z: 6, silent: true, symbol: "circle", symbolSize: crowd ? 2.5 : far ? 3.5 : 5, symbolOffset: [0, far ? -3 : -6], itemStyle: { color: ink, opacity: crowd ? 0.5 : 1 }, data: from.flatMap((i, j) => (i >= 0 && reaches(b, i, least) ? [[j, V(i)]] : [])) });
    }
    if (pane) {
      const top = 88 * room + (26 / H) * 100, g = grids.push({ outerBoundsMode: "none", left: LEFT, right: edge, top: `${top}%`, height: `${((PANE - 30) / H) * 100}%` }) - 1, rsi = pane === "rsi";
      xs.push(axis(g, true));
      ys.push({ gridIndex: g, position: "right", ...(rsi ? { min: 0, max: 100, interval: 10 } : { scale: true, splitNumber: 2 }), axisLabel: { color: mut, fontSize: 11.5, formatter: (x: number) => (rsi ? (x === 30 || x === 70 ? String(x) : "") : x === 0 ? "0" : signed(x)) }, axisLine: { show: false }, splitLine: { show: false }, axisPointer: { label: { formatter: (p: { value: unknown }) => (rsi ? Number(p.value).toFixed(1) : signed(Number(p.value))) } } });
      const at_ = { xAxisIndex: g, yAxisIndex: g }, still = (y: number) => ({ yAxis: y, lineStyle: { color: mut, type: "dotted", width: 1, opacity: 0.55 }, label: { show: false } });
      if (rsi) list.push(M("rsi", { ...at_, itemStyle: { color: ink }, lineStyle: { color: ink, width: 1.3 }, markLine: { silent: true, symbol: "none", animation: false, data: [still(30), still(70)] } }));
      else {
        list.push({ type: "bar", name: "Diferencia", ...at_, silent: true, barMaxWidth: 14, large: real > 3000, itemStyle: { color: mut, opacity: 0.4 }, data: pick_((i) => { const x = measures!.macd[i], y = measures!.macdMean[i]; return b.state[i] !== "c" || x === null || y === null ? "-" : x - y; }), markLine: { silent: true, symbol: "none", animation: false, data: [still(0)] } });
        list.push(M("macd", { ...at_, z: 4, itemStyle: { color: m20 }, lineStyle: { color: m20, width: 1.4 } }), M("macdMean", { ...at_, z: 4, itemStyle: { color: m50 }, lineStyle: { color: m50, width: 1.4 } }));
      }
    }
    if (layers.trend) {
      const g = grids.push({ outerBoundsMode: "none", left: LEFT, right: edge, top: strip, height: 9 }) - 1;
      xs.push(axis(g, true)); ys.push({ gridIndex: g, max: 1, show: false });
      list.push({ type: "bar", name: "Condición", xAxisIndex: g, yAxisIndex: g, barCategoryGap: 0, barGap: 0, barWidth: "101%", silent: true, data: pick_((i) => ({ value: 1, itemStyle: { color: shade[s.k[i]] } })) });
    }

    // What is seen stays when a layer, the mode or the chosen signal changes. Another series or another range starts again.
    const n = at.length - 1, days = RANGES[range], width = Math.min(n, days ? Math.round((days * 86400) / grid.step) : n), id = `${b.pair}-${b.market}-${b.timeframe}-${range}`, more = (began.current - grid.start) / grid.step;
    const still = Math.abs(win.current.a - home.current.a) < 0.6 && Math.abs(win.current.b - home.current.b) < 0.6;
    if (of.current !== id) { of.current = id; home.current = { a: n - width, b: n }; win.current = { ...home.current }; }
    else if (more) { home.current = { a: n - width, b: n }; win.current = still ? { ...home.current } : { a: win.current.a + more, b: win.current.b + more }; }      // earlier candles came: what is seen does not move
    else if (Math.abs(home.current.b - n) > 0.6) { home.current = { a: n - width, b: n }; if (still) win.current = { ...home.current }; }      // new candles at the end: whoever was at the start sees them, and whoever was looking at another moment stays there
    began.current = grid.start;
    if (one && shownFor.current !== `${id}-${one.key}`) { const a = slot(one.candle), w = win.current.b - win.current.a; if (a < win.current.a || a > win.current.b) { const x = Math.min(Math.max(0, a - w * 0.55), n - w); win.current = { a: x, b: x + w }; } }
    shownFor.current = one ? `${id}-${one.key}` : null;                   // it goes to a signal when it is chosen, and not again
    tell();

    // The candle in progress goes apart, and can change without the rest being drawn again. Hollow and blue: nobody can take it for a closed one.
    const blue = v("accent");
    shape.current = (x, old) => {
      const j = x ? (x.t - grid.start) / grid.step : -1, n_ = (y: string) => Y(Number(y)), look = { color: "transparent", color0: "transparent", borderColor: blue, borderColor0: blue, borderWidth: 1.5, opacity: old ? 0.45 : 1 };
      const one = (id: string, i: number, d: (number | string)[] | null) => ({ type: "candlestick", id, name: "Vela en formación", z: 7, silent: true, xAxisIndex: i, yAxisIndex: i, barMinWidth: 3, barMaxWidth: 14, dimensions: ["x", "open", "close", "lowest", "highest"], encode: { x: 0, y: [1, 2, 3, 4] }, itemStyle: look, data: d ? [d] : [] });
      return [one("live", 0, x ? [j, n_(x.o), n_(x.c), n_(x.l), n_(x.h)] : null), ...(layers.volume ? [one("live-volume", 1, x && unit !== "times" ? [j, 0, Number(unit === "usdt" ? x.usdt : x.base), 0, Number(unit === "usdt" ? x.usdt : x.base)] : null)] : [])];
    };
    list.push(...shape.current(inProgress.current, faint_.current));

    if (tech) box.current.dataset.panes = [tops[0], tops[2], pane ? ((PANE - 30) / H) * 100 : 0].map((x) => Math.round((x / 100) * H)).join(" ");      // how tall each one is: candles, volume and the lower one
    c.setOption({
      animation: false, textStyle: { fontFamily: "Inter Variable, sans-serif" }, grid: grids, xAxis: xs, yAxis: ys, series: list,
      axisPointer: { link: [{ xAxisIndex: "all" }], label: { backgroundColor: raise, color: ink }, lineStyle: { color: mut }, crossStyle: { color: mut } },
      dataZoom: [{ type: "slider", xAxisIndex: xs.map((_, i) => i), start: (win.current.a / n) * 100, end: (win.current.b / n) * 100, minValueSpan: LEAST, bottom: 4, height: 22, left: LEFT, right: edge, borderColor: line, backgroundColor: "transparent", fillerColor: `${v("accent")}26`, handleStyle: { color: panel, borderColor: v("accent") }, moveHandleSize: 0, brushSelect: false, showDetail: false, dataBackground: { lineStyle: { color: mut }, areaStyle: { color: raise } }, selectedDataBackground: { lineStyle: { color: soft }, areaStyle: { color: raise } } }],
      tooltip: {
        show: true, trigger: "axis", axisPointer: { type: "cross" }, confine: true, backgroundColor: panel, borderColor: line, padding: 12, textStyle: { color: ink, fontSize: 13 },
        position: (p: number[], _a: unknown, _b: unknown, _c: unknown, z: { viewSize: number[] }) => (p[0] > z.viewSize[0] / 2 ? [12, 14] : { right: edge + 12, top: 14 }),
        formatter: (p: { axisValue: string | number }[]) => {
          if (!box_.current) return "";
          const j = p.length ? Math.round((Number(p[0].axisValue) - grid.start) / grid.step) : -1, i = from[j] ?? -1;      // by its hour: each series counts its own places
          if (j < 0) return "";
          const head = `<b>${date(at[j] * 1000)}, ${time(at[j] * 1000)}</b><span style="color:${mut}"> · ${time(at[j] * 1000, "UTC")} UTC</span>`;
          const f = inProgress.current;
          if (f && at[j] === f.t) { const line = (a: string, b: string) => `<tr><td style="color:${mut};padding-right:18px">${a}</td><td style="text-align:right">${b}</td></tr>`; return `${head}<br><b style="color:${blue}">Provisional · vela en formación</b><table style="margin-top:6px">${line("Apertura", exact(f.o))}${line("Máximo", exact(f.h))}${line("Mínimo", exact(f.l))}${line("Precio actual", exact(f.c))}${line(`Volumen, ${coin}`, exact(f.base))}${line("Volumen, USDT", exact(f.usdt))}</table>`; }
          if (i < 0) return j >= real ? "" : `${head}<br><span style="color:${warn}">Esta vela no está en los datos</span>`;
          const row = (a: string, b: string) => `<tr><td style="color:${mut};padding-right:18px">${a}</td><td style="text-align:right">${b}</td></tr>`;
          const technical = (i: number) => { const t = tech ? latest(b, i).v : null, one = (k: MeasureId, f: (x: number) => string) => (t![k] === null ? "" : row(WORDS[k], f(t![k]!))); return !t ? "" : `${means ? OF[means].map((k) => one(k, price)).join("") : ""}${pane === "rsi" ? one("rsi", (x) => x.toFixed(1)) : pane === "macd" ? one("macd", signed) + one("macdMean", signed) : ""}${one("atr", (x) => `${price(x)} · ${moves(s.c[i], x)!.toFixed(1)}%`)}`; };
          const kind = KIND[s.k[i] as keyof typeof KIND], here = shown.filter((x) => slot(x.candle) === j);
          return `${head}<table style="margin-top:6px">${row("Apertura", exact(b.o[i]))}${row("Máximo", exact(b.h[i]))}${row("Mínimo", exact(b.l[i]))}${row("Cierre", exact(b.c[i]))}${row(`Volumen, ${coin}`, exact(b.base[i]))}${row("Volumen, USDT", exact(b.usdt[i]))}${row("Operaciones", b.trades[i].toLocaleString("en-US"))}${row("Contra su media", ratio(timesOf(b, i)))}${technical(i)}${kind ? row("Condición", CONDITION[kind]) : ""}${here.map((x) => row(doubtful(x) ? "Registrada, no verificada ahora" : "Señal", SIDE[x.side])).join("")}</table>`;
        },
      },
    } as echarts.EChartsCoreOption, true);
  }, [b, series, signals, layers, range, selected, theme, grid, tell, far, crowd, long, log, priced, unit, least, tech, measures, means, pane, pane ? tall : 0]);

  React.useEffect(() => { chart.current?.setOption({ series: shape.current(live, faint) }); }, [live, faint]);

  // A logarithmic scale has its own round prices. They change with what is seen.
  React.useEffect(() => {
    const c = chart.current;
    if (!c || !log) return;
    let lo = Infinity, hi = 0;
    for (let j = Math.max(0, Math.floor(seen.a)); j <= Math.min(grid.real - 1, Math.ceil(seen.b)); j++) { const i = grid.from[j]; if (i >= 0) { lo = Math.min(lo, grid.l[i]); hi = Math.max(hi, grid.h[i]); } }
    const values = rounds(lo * 0.9, hi * 1.1).map(Math.log10);
    c.setOption({ yAxis: [{ axisLabel: { customValues: values }, axisTick: { show: false, customValues: values } }] });
  }, [log, seen, grid, signals, layers, range, selected, theme, far, priced, series, b]);

  // Earlier candles: those of the period that is chosen, and one page more on coming near the first one.
  const { need } = past, end_ = b.t[b.t.length - 1], first_ = b.t[0];
  React.useEffect(() => need(RANGES[range] ? end_ - RANGES[range] * 86400 : -Infinity), [need, range, end_]);
  React.useEffect(() => { if (b.earlier && past.coming === null && !past.failed && seen.b > 1 && !seen.home && seen.a < (seen.b - seen.a) * 0.25 + 20) need(first_ - 1); }, [seen, b.earlier, past.coming, past.failed, need, first_]);

  // The year before the last candle, or before the one that is fixed, for its place.
  const year = ranked ? Math.min(cursor ?? Infinity, end_) - YEAR * 86400 : null;
  React.useEffect(() => { if (year !== null) need(year); }, [year, need]);

  /** It takes a candle to the middle, without changing how much is seen, and points at it. */
  const show = React.useCallback((t: number) => { const j = (t - grid.start) / grid.step, w = win.current.b - win.current.a; go(j - w / 2, j + w / 2); setCursor(t); }, [grid, go]);
  React.useEffect(() => {                                                   // a date that was asked for, when its page has arrived
    if (!goal || past.coming !== null || (b.earlier && b.t[0] > goal.t && !past.failed)) return;
    const last = b.t[b.t.length - 1], t = Math.min(last, Math.max(b.t[0], goal.t));
    setGoal(null);
    show(t);
    setSaid(past.failed && goal.t < b.t[0] ? "No se pudo traer esa fecha. Lo que ves no ha cambiado." : goal.t < b.t[0] ? `La historia empieza el ${moment(b.t[0])}.` : goal.t > last ? `La última vela es del ${moment(last)}.` : where(b.t, t) < 0 ? `El ${moment(t)} no hay vela en los datos.` : goal.say);
  }, [goal, b, past.coming, past.failed, show]);
  const travel = (t: number, say = "") => { setSaid(""); setGoal({ t, say }); need(t); };

  // One candle that is pointed at: the one under the pointer and, if there is none, the one that is fixed.
  const aim = hot ?? cursor, closed = aim !== null && aim === live?.t ? null : aim, point = React.useRef(onHover);
  point.current = onHover;
  React.useEffect(() => { point.current?.(closed); }, [closed]);
  React.useEffect(() => { setCursor(null); }, [selected?.key]);
  React.useEffect(() => { setPair({ a: null, b: null }); setCursor(null); setSaid(""); setGoal(null); }, [b.pair, b.timeframe]);
  put.current = (t, how) => {
    if (way.current !== "measure") { if (how === "click") setCursor((x) => (x === t ? null : t)); return; }
    if (where(b.t, t) < 0) { if (how === "click") setSaid("Ahí no hay vela, y no se mide desde un hueco."); return; }
    setSaid("");
    setPair((x) => (how === "from" ? { a: t, b: null } : how === "to" ? { ...x, b: t } : x.a === null || x.b !== null ? { a: t, b: null } : { a: x.a, b: t }));
  };
  const other = pair.b ?? (pair.a !== null ? aim : null), measured = React.useMemo(() => (pair.a !== null && other !== null && other !== pair.a ? measure(b, pair.a, other) : null), [b, pair.a, other]);
  const unmeasure = () => { setPair({ a: null, b: null }); setSaid(""); if (mode === "measure") setMode("select"); };

  const overs = React.useMemo(() => [...marks.map((m) => ({ id: m.kind as string, from: m.from, to: m.to })), ...(cursor !== null && hot === null ? [{ id: "cursor", from: cursor, to: cursor }] : []), ...(pair.a !== null ? [{ id: "measure", from: Math.min(pair.a, measured ? other! : pair.a), to: Math.max(pair.a, measured ? other! : pair.a) }] : [])], [marks, cursor, hot, pair.a, other, measured]);
  // The marks go over the chart, so that passing over the other one does not draw this one again.
  React.useEffect(() => {
    const c = chart.current;
    if (!c || !overs.length) { setSpots((x) => (Object.keys(x).length ? {} : x)); return; }
    const px = (i: number) => c.convertToPixel({ xAxisIndex: 0 }, i) as number, step = px(1) - px(0), two = marks.length > 1;   // two marks of days never go one over the other
    setSpots(Object.fromEntries(overs.map((m) => {
      const a = (m.from - grid.start) / grid.step, z = (m.to - grid.start) / grid.step;
      if (m.id === "measure") return [m.id, { x: px(a) - LEFT, wide: Math.max(1, px(z) - px(a)) }];
      const w = Math.max(m.id === "cursor" ? 5 : 9, (z - a + 1) * step), l = px(a) - step / 2, r = px(z) + step / 2;
      return [m.id, { x: (two && m.id === "closed" ? r - w : two && m.id === "open" ? l : (l + r) / 2 - w / 2) - LEFT, wide: w }];
    })));
  }, [overs, marks, seen, wide, grid, layers, range, theme, log, pane]);

  React.useEffect(() => {
    const change = () => setFull(document.fullscreenElement === frameBox.current && frameBox.current !== null);
    document.addEventListener("fullscreenchange", change);
    return () => document.removeEventListener("fullscreenchange", change);
  }, []);
  const screen = () => {
    if (document.fullscreenElement) void document.exitFullscreen();
    else if (full) setFull(false);
    else if (frameBox.current?.requestFullscreen) frameBox.current.requestFullscreen().catch(() => setFull(true));
    else setFull(true);                                                     // where the browser does not have it, the chart takes the whole window
  };

  /** Candle by candle: to the one beside that is in the data. The window follows it. */
  const walk = (d: number) => {
    const t = b.t, from = cursor ?? hot, i = from === null ? -1 : where(t, from);
    let j = i < 0 ? 0 : i + d;
    if (i < 0) { const edge = from ?? grid.at[Math.min(grid.real - 1, Math.floor(win.current.b))]; j = t.length - 1; while (j > 0 && t[j] > edge) j--; }
    j = Math.min(t.length - 1, Math.max(0, j));
    if (j === 0 && d < 0 && b.earlier) need(t[0] - 1);
    const at = (t[j] - grid.start) / grid.step, { a, b: z } = win.current, w = z - a;
    if (at < a + 1) go(at - w * 0.25, at + w * 0.75); else if (at > z - 1) go(at - w * 0.75, at + w * 0.25);
    setHot(null); setCursor(t[j]); setSaid("");
  };
  const first = grid.at[Math.max(0, Math.round(seen.a))], end = grid.at[Math.min(grid.real - 1, Math.round(seen.b))], clear = () => { reset(); setCursor(null); setSaid(""); }, keys = (e: React.KeyboardEvent) => {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    const w = win.current.b - win.current.a, mark = () => { const t = closed; if (t === null) { setSaid("Elige antes una vela, con las flechas."); return; } const was = way.current; way.current = "measure"; put.current(t, "click"); way.current = was; };
    const act = ({ ArrowLeft: () => (e.shiftKey ? move(-w * 0.1) : walk(-1)), ArrowRight: () => (e.shiftKey ? move(w * 0.1) : walk(1)), Home: () => travel(-Infinity), End: () => travel(Infinity), "+": () => zoom(0.7), "=": () => zoom(0.7), "-": () => zoom(1 / 0.7), "0": clear, m: mark, M: mark, f: screen, F: screen, Escape: () => { if (pair.a !== null) unmeasure(); else if (cursor !== null) setCursor(null); else if (full && !document.fullscreenElement) setFull(false); } } as Record<string, () => void>)[e.key];
    if (act) { e.preventDefault(); act(); }
  };
  const days = b.timeframe === "1d", ends = { min: new Date((past.book?.earlier ? 1.48e9 : b.t[0]) * 1000).toISOString().slice(0, 10), max: new Date((b.t[b.t.length - 1] + 86400) * 1000).toISOString().slice(0, 10) };
  const bar = aim ?? b.t[b.t.length - 1], spoken = cursor === null ? "" : (() => { const i = where(b.t, cursor); return i < 0 ? `${moment(cursor)}. Esta vela no está en los datos.` : `${moment(cursor)}. Apertura ${exact(b.o[i])}, máximo ${exact(b.h[i])}, mínimo ${exact(b.l[i])}, cierre ${exact(b.c[i])}.`; })();
  // The year of one candle is on its way: it is said beside its volume, and not in a line more that would move the chart.
  const yearly = ranked && b.earlier && b.t[0] > bar - YEAR * 86400;
  const sight = React.useMemo(() => sightOf(b, first, end, number), [b, first, end, number]);
  return (
    <div ref={frameBox} className={clsx("@container flex h-full flex-col", full && "bg-panel p-3", full && typeof document !== "undefined" && !document.fullscreenElement && "fixed inset-0 z-[60]")} data-full={full || undefined}>
      {full ? <div className="mb-2 flex flex-wrap items-center gap-x-4 px-2"><b className="text-[18px] font-semibold">{base(b.pair)}/USDT</b><span className="text-soft">{days ? "1 día" : "4 horas"}</span>{view === "demo" ? <b className="text-[13px] font-bold text-synth">DATOS SINTÉTICOS</b> : null}</div> : null}
      <div className="relative flex flex-wrap items-center gap-x-1 gap-y-1 px-1 pb-1 @max-2xl:gap-x-0" role="toolbar" aria-label="Moverse por el gráfico">
        <Tool name="Arrastrar para seleccionar un periodo" Icon={SquareDashedMousePointer} on={mode === "select"} act={() => setMode("select")} />
        <Tool name="Arrastrar para moverse" Icon={Hand} on={mode === "pan"} act={() => setMode("pan")} />
        <Tool name="Medir entre dos velas" Icon={Ruler} on={mode === "measure"} act={() => { if (mode === "measure") unmeasure(); else { setMode("measure"); setPair({ a: null, b: null }); setSaid(""); } }} />
        <i className="mx-1 h-5 w-px bg-line" aria-hidden />
        <Tool name="Acercar" Icon={ZoomIn} act={() => zoom(0.7)} off={seen.b - seen.a <= LEAST + 0.1} />
        <Tool name="Alejar" Icon={ZoomOut} act={() => zoom(1 / 0.7)} off={seen.b - seen.a >= grid.at.length - 1.5} />
        <button type="button" disabled={seen.home && cursor === null} onClick={clear} className="ml-1 inline-flex min-h-8 items-center gap-1.5 rounded-md px-2 text-[13.5px] text-accent hover:bg-raise/60 disabled:text-mut disabled:opacity-60 @max-2xl:ml-0"><RotateCcw className="size-4" aria-hidden /><span className="@max-2xl:sr-only">Restablecer</span></button>
        <i className="mx-1 h-5 w-px bg-line" aria-hidden />
        <Tool name="Ir a una fecha" Icon={CalendarSearch} on={asking} act={() => setAsking(!asking)} />
        <button type="button" aria-pressed={log} onClick={() => setLog(!log)} title={log ? "Escala logarítmica: la misma distancia es el mismo porcentaje" : "Escala lineal. Pulsa para la logarítmica"} className={clsx("min-h-8 rounded-md px-2 text-[13.5px]", log ? "bg-raise font-semibold text-ink" : "text-soft hover:bg-raise/60")}>Log</button>
        <Tool name="Recuadro con los valores de la vela" Icon={MessageSquareText} on={told} act={() => setTold(!told)} />
        {tech ? <Choose state={b.tech.state} /> : null}
        <Tool name={full ? "Salir de pantalla completa" : "Pantalla completa"} Icon={full ? Minimize2 : Maximize2} on={full} act={screen} />
        <span className="ml-auto pr-2 text-[13.5px] text-soft" data-period>{seen.b > 1 ? `${date(first * 1000, date(first * 1000).slice(-4) !== date(end * 1000).slice(-4))} a ${date(end * 1000)}` : ""}</span>
      </div>
      {asking ? <form className="mx-1 mb-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-[13.5px]" data-goto onSubmit={(e) => { e.preventDefault(); const t = ofDate(String(new FormData(e.currentTarget).get("day") ?? ""), b.timeframe); if (t === null) setSaid("Escribe una fecha completa."); else travel(t); }}>
        <label className="flex items-center gap-2 text-soft">Fecha<input type="date" name="day" required min={ends.min} max={ends.max} defaultValue={new Date((bar - (days ? 0 : 21600)) * 1000).toISOString().slice(0, 10)} className="min-h-8 rounded-md border border-line bg-panel px-2 text-ink" /></label>
        <button type="submit" className="min-h-8 rounded-md bg-accent px-3 font-semibold text-bg">Ir</button><span className="text-mut">{days ? "Día UTC de la vela" : "Día en Costa Rica"}</span></form> : null}
      {(past.coming !== null && !yearly) || said || past.failed || past.behind ? <p className="mx-1 mb-1 px-1 text-[13.5px]" role="status" data-said>{past.coming !== null && !yearly ? <span className="text-soft">Trayendo la historia anterior. {past.coming.toLocaleString("en-US")} velas…</span> : said ? <span className="text-soft">{said}</span> : null}{past.failed && past.coming === null ? <span className="text-warn"> No se pudo traer la historia anterior. <button type="button" onClick={() => need(first_ - 1)} className="underline underline-offset-4">Reintentar</button></span> : null}{past.behind && !past.lost ? <span className="text-warn"> Hay velas nuevas y no se pudieron traer. Se vuelve a intentar.</span> : null}</p> : null}
      <Ohlcv book={b} t={bar} pointed={aim !== null} forming={live} />
      {study ? <VolumeBar book={b} t={bar} from={first} to={end} least={number} sight={sight} ranked={ranked} busy={past.coming !== null} failed={past.failed} fixed={cursor} pick={(t) => { setHot(null); setCursor((x) => (x === t ? null : t)); }} /> : null}
      {mode === "measure" || pair.a !== null ? <Measured m={measured} from={pair.a} clear={unmeasure} /> : null}
      <p className="sr-only" aria-live="polite">{spoken}</p>
      <div className={clsx("relative min-h-0 flex-1", past.lost && "[&>.chart]:opacity-45")}>
        {past.lost ? <p data-chart-lost className="absolute left-1/2 top-4 z-20 w-max max-w-[90%] -translate-x-1/2 rounded-md border border-line bg-panel px-3 py-1.5 text-center text-[13.5px] font-medium text-warn" role="status">Sin conexión. Este gráfico no se está actualizando.</p> : null}
        <div ref={box} data-mode={mode} role="group" tabIndex={0} aria-label={`${label}. Flechas, vela por vela. Con mayúsculas, mueven el gráfico. Más y menos, zoom. Cero, restablecer. Inicio y Fin, primera y última vela. M, medir. F, pantalla completa.`} onKeyDown={keys} onDoubleClick={clear} className="chart h-full w-full" />
        <div aria-hidden className="pointer-events-none absolute bottom-[52px] top-3.5 overflow-hidden" style={{ left: LEFT, right: right.current }}>{spots.measure && pair.a !== null ? <div data-over="measure" className="absolute inset-y-0 border-x-[1.5px] border-accent bg-[color-mix(in_oklab,var(--accent)_12%,transparent)]" style={{ left: spots.measure.x, width: spots.measure.wide }} /> : null}{spots.cursor && cursor !== null && hot === null ? <div data-over="cursor" data-at={cursor} className="absolute inset-y-0 border-x border-dashed border-ink/70" style={{ left: spots.cursor.x, width: spots.cursor.wide }} /> : null}{marks.map((m) => spots[m.kind] ? (
          <div key={m.kind} data-mark={m.kind} data-from={m.from} data-to={m.to} className={clsx("absolute inset-y-0 rounded-sm", m.kind === "closed" ? "border-[1.5px] border-accent bg-[color-mix(in_oklab,var(--accent)_16%,transparent)]" : "border-[1.5px] border-dashed border-warn")} style={{ left: spots[m.kind].x, width: spots[m.kind].wide }}>
            <span className={clsx("absolute whitespace-nowrap rounded bg-panel px-1.5 text-[12px] font-semibold", m.kind === "closed" ? "top-0 text-accent" : "top-5 text-warn")} style={spots[m.kind].x > 190 ? { right: "calc(100% + 5px)" } : { left: "calc(100% + 5px)" }}>{m.label}</span></div>) : null)}</div>
        {layers.volume ? <span aria-hidden={!study} className="pointer-events-none absolute left-3 flex justify-between gap-4 whitespace-nowrap text-[12px] text-mut" data-volume-name style={{ right: right.current + 8, top: pane ? `calc((100% - ${PANE}px) * 0.67 - 17px)` : study ? "calc(67% - 17px)" : layers.trend ? "calc(69% - 17px)" : "calc(74% - 17px)" }}>{unit === "times" ? "Veces su media" : `Volumen en ${unit === "usdt" ? "USDT" : base(b.pair)}`}{study ? <span className="hidden @min-[36rem]:inline"><Legend unit={unit} least={number} sight={sight} /></span> : null}</span> : null}
        {tech ? <div className="pointer-events-none absolute left-2 top-[5px] z-10 flex flex-wrap gap-x-3 text-[12px]" style={{ right: right.current + 8 }} data-technical={b.tech.state}><MeansLegend book={b} i={where(b.t, bar)} /></div> : null}
        {pane ? <div className="pointer-events-none absolute left-3 text-[12px] text-mut" style={{ right: right.current + 8, top: `calc((100% - ${PANE}px) * 0.88 + 7px)` }}><PaneLegend book={b} i={where(b.t, bar)} /></div> : null}
        <div ref={band} aria-hidden className="pointer-events-none absolute inset-y-2 bottom-8 hidden border-x border-accent bg-[color-mix(in_oklab,var(--accent)_16%,transparent)]" />
      </div>
    </div>
  );
}
