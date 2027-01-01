"use client";

import clsx from "clsx";
import { BarChart, CandlestickChart, LineChart, ScatterChart } from "echarts/charts";
import { AxisPointerComponent, DataZoomComponent, GridComponent, MarkAreaComponent, MarkLineComponent, TooltipComponent } from "echarts/components";
import * as echarts from "echarts/core";
import { CanvasRenderer } from "echarts/renderers";
import { Hand, RotateCcw, SquareDashedMousePointer, ZoomIn, ZoomOut } from "lucide-react";
import * as React from "react";
import type { Series, Signal } from "@/lib/contract";
import { amount, CONDITION, date, price, ratio, SIDE, time } from "@/lib/format";
import { doubtful, valid } from "@/lib/market";
import { useShell } from "./shell";

echarts.use([BarChart, CandlestickChart, LineChart, ScatterChart, AxisPointerComponent, DataZoomComponent, GridComponent, MarkAreaComponent, MarkLineComponent, TooltipComponent, CanvasRenderer]);

export interface Layers { volume: boolean; zones: boolean; trend: boolean; signals: boolean }
export const RANGES = { "1M": 30, "3M": 91, "6M": 182, Todo: 0 } as const;
export type Range = keyof typeof RANGES;
type Mode = "select" | "pan";
const STEP = { "4h": 14400, "1d": 86400 }, KIND = { u: "rising", d: "falling", r: "ranging", i: "indeterminate" } as const;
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
 * A candle that Binance does not have keeps its place, empty. The present zones begin at the last closed candle: they were not known before.
 *
 * Moving: drag selects a period, or moves if that mode is on (Shift changes it for once). Wheel: zoom; sideways, or with Shift: moves. Pinch: zoom.
 * One finger moves, two zoom. Keyboard: arrows, + and -, 0. A click without moving is of the signals.
 */
export function PriceChart({ series, signals = NONE, layers, range, selected, onSelect, onHover, marks = NO_MARKS, label }: {
  series: Series; signals?: Signal[]; layers: Layers; range: Range; selected?: Signal | null; onSelect?: (key: string) => void; onHover?: (open: number | null) => void; marks?: Mark[]; label: string;
}) {
  const box = React.useRef<HTMLDivElement>(null), band = React.useRef<HTMLDivElement>(null), chart = React.useRef<echarts.ECharts | null>(null);
  const { theme } = useShell();
  const [mode, setMode] = React.useState<Mode>("select"), [seen, setSeen] = React.useState({ a: 0, b: 0, home: true });
  const pick = React.useRef(onSelect), way = React.useRef(mode), size = React.useRef(0), win = React.useRef({ a: 0, b: 1 }), home = React.useRef({ a: 0, b: 1 }), of = React.useRef(""), shownFor = React.useRef<string | null>(null), right = React.useRef(76);
  pick.current = onSelect;
  const point = React.useRef(onHover), times = React.useRef<number[]>([]), [spots, setSpots] = React.useState<{ x: number; wide: number }[]>([]), [wide, setWide] = React.useState(0);
  point.current = onHover;
  way.current = mode;

  const grid = React.useMemo(() => {
    const step = STEP[series.timeframe], start = series.t[0], real = Math.round((series.t[series.t.length - 1] - start) / step) + 1, room = 26;
    const at: number[] = Array.from({ length: real + room }, (_, i) => start + i * step), from: number[] = new Array(at.length).fill(-1);
    series.t.forEach((t, i) => { from[Math.round((t - start) / step)] = i; });
    return { step, start, real, at, from, slot: (iso: string) => Math.round((Date.parse(iso) / 1000 - start) / step) };
  }, [series]);
  size.current = grid.at.length;
  times.current = grid.at.slice(0, grid.real);

  const frame = React.useRef(0);
  const tell = React.useCallback(() => {
    cancelAnimationFrame(frame.current);
    frame.current = requestAnimationFrame(() => { const w = win.current, h = home.current; const start = Math.abs(w.a - h.a) < 0.6 && Math.abs(w.b - h.b) < 0.6; setSeen((x) => (x.a === w.a && x.b === w.b && x.home === start ? x : { a: w.a, b: w.b, home: start })); });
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
    const watch = new ResizeObserver(() => { c.resize(); setWide(el.clientWidth); });
    watch.observe(el);
    c.on("click", (p) => { const k = (p.data as { key?: string } | undefined)?.key; if (k) pick.current?.(k); });
    c.on("mouseover", (p) => { if ((p.data as { key?: string } | undefined)?.key) el.dataset.hot = "1"; });
    let last: number | null = null;
    const hover = (t: number | null) => { if (t !== last) { last = t; point.current?.(t); } };
    c.on("updateAxisPointer", (e) => { const j = (e as { axesInfo?: { axisDim: string; value: number }[] }).axesInfo?.find((x) => x.axisDim === "x")?.value; hover(j === undefined ? null : (times.current[j] ?? null)); });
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
        drag.act = touch ? "pan" : e.shiftKey ? (way.current === "select" ? "pan" : "select") : way.current;
        el.dataset.drag = drag.act;
        quiet(true);
      }
      if (drag.act === "pan") { const { a, b } = win.current; move(((drag.last - p.x) / p.wide) * (b - a)); drag.last = p.x; } else show(drag.x, p.x, p);
    };
    const up = (e: PointerEvent) => {
      fingers.delete(e.pointerId);
      if (!drag || drag.id !== e.pointerId) return;
      const p = place(e), { act, x } = drag, { a, b } = win.current;
      stop();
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

  const far = seen.b - seen.a > 260;                                         // from far, the names of zones and levels would be one over another
  React.useEffect(() => {
    const c = chart.current;
    if (!c || !box.current) return;
    const css = getComputedStyle(document.documentElement), v = (n: string) => css.getPropertyValue(`--${n}`).trim();
    const [up, down, side, none, ink, soft, mut, line, rule, raise, warn, panel, bg] = ["up", "down", "side", "none", "ink", "soft", "mut", "line", "grid", "raise", "warn", "panel", "bg"].map(v);
    const small = box.current.clientWidth < 620, { at, from, real, slot } = grid, s = series, last = real - 1, one = selected && drawable(selected) && slot(selected.candle) >= 0 ? selected : null;
    const pick_ = <T,>(f: (i: number) => T) => from.map((i) => (i < 0 ? "-" : f(i)));
    const shade = { u: up, d: down, r: side, i: none, "-": "transparent" } as Record<string, string>;
    const holes = s.gaps.map((g) => [{ xAxis: slot(g.from), name: `Faltan ${g.missing}` }, { xAxis: slot(g.to) }]);
    const areas: object[] = [], lines: object[] = [];
    const r = s.row;
    if (layers.zones) for (const [name, lo, hi, tone] of [["Soporte", r.support_low, r.support_high, up], ["Resistencia", r.resistance_low, r.resistance_high, down]] as const)
      if (lo !== null && hi !== null) areas.push([{ xAxis: last, yAxis: lo, name, itemStyle: { color: tone, opacity: 0.3 }, label: { show: !(far && one), color: ink, position: ["100%", name === "Soporte" ? "100%" : 0], offset: [0, name === "Soporte" ? 3 : -17], align: "right", verticalAlign: "top", fontSize: 12, fontWeight: 600, backgroundColor: panel, padding: [1, 3] } }, { xAxis: at.length - 1, yAxis: hi }]);
    const shown = layers.signals ? signals.filter((x) => drawable(x) && slot(x.candle) >= 0 && x.state !== "silenced") : [];
    if (one) {
      const a = slot(one.candle), b = Math.min(a + 432000 / grid.step, at.length - 1), tone = doubtful(one) ? warn : one.side === "bullish" ? up : down;
      areas.push([{ xAxis: Math.max(0, a - 6), yAxis: one.zone_low, name: "", itemStyle: { color: tone, opacity: 0.34 } }, { xAxis: b, yAxis: one.zone_high }]);
      // Points along the way, so that a level is cut at the edge of what is seen, and not lost, and the scale of prices makes room for it.
      for (const [name, y, tint] of [["Objetivo", one.target, tone], ["Invalidación", one.invalidation, doubtful(one) ? warn : one.side === "bullish" ? down : up]] as const) {
        lines.push({ type: "line", name, silent: true, z: 5, symbol: "none", lineStyle: { color: tint, type: "dashed", width: 1.5 }, data: Array.from({ length: b - a + 1 }, (_, i) => [a + i, y]), markArea: { silent: true, animation: false, z: 8, data: [[{ xAxis: a, yAxis: y, name, itemStyle: { color: "transparent" }, label: { formatter: name, position: [-14, -8], align: "right", verticalAlign: "top", color: ink, fontSize: 12, fontWeight: 600, backgroundColor: panel, padding: [1, 4] } }, { xAxis: b, yAxis: y }]] } });
      }
    }
    const edge = (right.current = small ? 72 : 76), tops = layers.volume ? (layers.trend ? [61, 69, 14] : [66, 74, 14]) : layers.trend ? [80, 0, 0] : [84, 0, 0];
    const strip = layers.volume ? (small ? "86.5%" : "89%") : "88%";
    const axis = (i: number, labels: boolean) => ({ type: "category" as const, gridIndex: i, data: at, axisTick: { show: false }, axisLine: { lineStyle: { color: line } }, splitLine: { show: false }, axisPointer: { label: { show: labels, formatter: (p: { value: unknown }) => `${date(Number(p.value) * 1000)} ${time(Number(p.value) * 1000)}` } }, axisLabel: { show: labels, color: mut, fontSize: 12, hideOverlap: true, formatter: (x: string) => date(Number(x) * 1000, false) } });
    const grids: object[] = [{ left: LEFT, right: edge, top: 14, height: `${tops[0]}%` }], xs = [axis(0, !layers.volume && !layers.trend)], ys: object[] = [{ scale: true, position: "right", splitNumber: 5, axisLabel: { color: soft, fontSize: 12, formatter: (x: number) => (x >= 1000 ? x.toLocaleString("en-US", { maximumFractionDigits: 0 }) : String(Number(x.toPrecision(4)))) }, axisLine: { show: false }, splitLine: { lineStyle: { color: rule } }, axisPointer: { label: { formatter: (p: { value: unknown }) => price(Number(p.value)) } } }];
    const list: object[] = [{
      type: "candlestick", name: "Precio", data: pick_((i) => [s.o[i], s.c[i], s.l[i], s.h[i]]), barMaxWidth: 14, itemStyle: { color: up, color0: down, borderColor: up, borderColor0: down },
      markArea: { silent: true, animation: false, data: [...holes.map(([a, b]) => [{ ...a, itemStyle: { color: warn, opacity: 0.22 }, label: { color: warn, position: "insideTop", fontSize: 12, fontWeight: 600 } }, b]), ...areas] },
      markLine: { silent: true, symbol: "none", animation: false, data: [...(r.close === null ? [] : [{ yAxis: s.c[s.c.length - 1], lineStyle: { color: soft, type: "dotted", width: 1 }, label: { position: "end", formatter: price(s.c[s.c.length - 1]), color: bg, backgroundColor: ink, padding: [3, 5], borderRadius: 3, fontWeight: 600, fontSize: 12 } }])] },
    }];
    list.push(...lines);
    if (shown.length) list.push({
      type: "scatter", name: "Señales", z: 6, cursor: "pointer",
      data: shown.map((x) => { const j = slot(x.candle), i = from[j], bull = x.side === "bullish", on = x.key === one?.key; return { key: x.key, value: [j, bull ? s.l[i] : s.h[i]], symbol: "triangle", symbolRotate: bull ? 0 : 180, symbolOffset: [0, bull ? 13 : -13], symbolSize: on ? 18 : 12, itemStyle: { color: valid(x) ? (bull ? up : down) : panel, borderColor: doubtful(x) ? warn : on ? ink : valid(x) ? panel : bull ? up : down, borderType: doubtful(x) ? "dashed" : "solid", borderWidth: on ? 2.5 : 1.5 } }; }),
    });
    if (layers.volume) {
      const g = grids.push({ left: LEFT, right: edge, top: `${tops[1]}%`, height: `${tops[2]}%` }) - 1;
      xs.push(axis(g, !layers.trend)); ys.push({ gridIndex: g, position: "right", splitNumber: 2, axisLabel: { color: mut, fontSize: 11.5, showMinLabel: false, formatter: (x: number) => amount(x) }, axisLine: { show: false }, splitLine: { show: false }, axisPointer: { label: { formatter: (p: { value: unknown }) => amount(Number(p.value)) } } });
      list.push({ type: "bar", name: "Volumen", xAxisIndex: g, yAxisIndex: g, barMaxWidth: 14, data: pick_((i) => ({ value: s.v[i], itemStyle: { color: s.c[i] >= s.o[i] ? up : down, opacity: 0.55 } })) }, { type: "line", name: "Media", xAxisIndex: g, yAxisIndex: g, showSymbol: false, connectNulls: false, lineStyle: { color: ink, width: 1.4 }, data: pick_((i) => s.m[i] ?? "-") });
    }
    if (layers.trend) {
      const g = grids.push({ left: LEFT, right: edge, top: strip, height: 9 }) - 1;
      xs.push(axis(g, true)); ys.push({ gridIndex: g, max: 1, show: false });
      list.push({ type: "bar", name: "Condición", xAxisIndex: g, yAxisIndex: g, barCategoryGap: 0, barGap: 0, barWidth: "101%", silent: true, data: pick_((i) => ({ value: 1, itemStyle: { color: shade[s.k[i]] } })) });
    }

    // What is seen stays when a layer, the mode or the chosen signal changes. Another series or another range starts again.
    const n = at.length - 1, days = RANGES[range], width = Math.min(n, days ? Math.round((days * 86400) / grid.step) : n), id = `${s.pair}-${s.timeframe}-${range}`;
    if (of.current !== id) { of.current = id; home.current = { a: n - width, b: n }; win.current = { ...home.current }; }
    if (one && shownFor.current !== `${id}-${one.key}`) { const a = slot(one.candle), w = win.current.b - win.current.a; if (a < win.current.a || a > win.current.b) { const x = Math.min(Math.max(0, a - w * 0.55), n - w); win.current = { a: x, b: x + w }; } }
    shownFor.current = one ? `${id}-${one.key}` : null;                   // it goes to a signal when it is chosen, and not again
    tell();

    c.setOption({
      animation: false, textStyle: { fontFamily: "Inter Variable, sans-serif" }, grid: grids, xAxis: xs, yAxis: ys, series: list,
      axisPointer: { link: [{ xAxisIndex: "all" }], label: { backgroundColor: raise, color: ink }, lineStyle: { color: mut }, crossStyle: { color: mut } },
      dataZoom: [{ type: "slider", xAxisIndex: xs.map((_, i) => i), start: (win.current.a / n) * 100, end: (win.current.b / n) * 100, minValueSpan: LEAST, bottom: 4, height: 22, left: LEFT, right: edge, borderColor: line, backgroundColor: "transparent", fillerColor: `${v("accent")}26`, handleStyle: { color: panel, borderColor: v("accent") }, moveHandleSize: 0, brushSelect: false, showDetail: false, dataBackground: { lineStyle: { color: mut }, areaStyle: { color: raise } }, selectedDataBackground: { lineStyle: { color: soft }, areaStyle: { color: raise } } }],
      tooltip: {
        show: true, trigger: "axis", axisPointer: { type: "cross" }, confine: true, backgroundColor: panel, borderColor: line, padding: 12, textStyle: { color: ink, fontSize: 13 },
        position: (p: number[], _a: unknown, _b: unknown, _c: unknown, z: { viewSize: number[] }) => (p[0] > z.viewSize[0] / 2 ? [12, 14] : { right: edge + 12, top: 14 }),
        formatter: (p: { dataIndex: number }[]) => {
          const j = p[0]?.dataIndex ?? -1, i = from[j] ?? -1;
          if (j < 0) return "";
          const head = `<b>${date(at[j] * 1000)}, ${time(at[j] * 1000)}</b><span style="color:${mut}"> · ${time(at[j] * 1000, "UTC")} UTC</span>`;
          if (i < 0) return j >= real ? "" : `${head}<br><span style="color:${warn}">Esta vela no está en los datos</span>`;
          const row = (a: string, b: string) => `<tr><td style="color:${mut};padding-right:18px">${a}</td><td style="text-align:right">${b}</td></tr>`;
          const mean = s.m[i], kind = KIND[s.k[i] as keyof typeof KIND], here = shown.filter((x) => slot(x.candle) === j);
          return `${head}<table style="margin-top:6px">${row("Apertura", price(s.o[i]))}${row("Máximo", price(s.h[i]))}${row("Mínimo", price(s.l[i]))}${row("Cierre", price(s.c[i]))}${row("Volumen", amount(s.v[i]))}${row("Contra su media", ratio(mean ? s.v[i] / mean : null))}${row("Condición", kind ? CONDITION[kind] : "Sin historia suficiente")}${here.map((x) => row(doubtful(x) ? "Registrada, no verificada ahora" : "Señal", SIDE[x.side])).join("")}</table>`;
        },
      },
    } as echarts.EChartsCoreOption, true);
  }, [series, signals, layers, range, selected, theme, grid, tell, far]);

  // The marks go over the chart, so that passing over the other one does not draw this one again.
  React.useEffect(() => {
    const c = chart.current;
    if (!c || !marks.length) { setSpots((x) => (x.length ? [] : x)); return; }
    const px = (i: number) => c.convertToPixel({ xAxisIndex: 0 }, i) as number, step = px(1) - px(0);
    setSpots(marks.map((m) => { const a = (m.from - grid.start) / grid.step, b = (m.to - grid.start) / grid.step, w = Math.max(9, (b - a + 1) * step); const l = px(a) - step / 2, r = px(b) + step / 2, two = marks.length > 1; return { x: (two && m.kind === "closed" ? r - w : two ? l : (l + r) / 2 - w / 2) - LEFT, wide: w }; }));   // two of them never one over the other
  }, [marks, seen, wide, grid, layers, range, theme]);

  const first = grid.at[Math.max(0, Math.round(seen.a))], end = grid.at[Math.min(grid.real - 1, Math.round(seen.b))], keys = (e: React.KeyboardEvent) => {
    const w = win.current.b - win.current.a, act = ({ ArrowLeft: () => move(-w * 0.1), ArrowRight: () => move(w * 0.1), "+": () => zoom(0.7), "=": () => zoom(0.7), "-": () => zoom(1 / 0.7), "0": reset } as Record<string, () => void>)[e.key];
    if (act) { e.preventDefault(); act(); }
  };
  return (
    <div className="flex h-full flex-col">
      <div className="flex flex-wrap items-center gap-x-1 gap-y-1 px-1 pb-1" role="toolbar" aria-label="Moverse por el gráfico">
        <Tool name="Arrastrar para seleccionar un periodo" Icon={SquareDashedMousePointer} on={mode === "select"} act={() => setMode("select")} />
        <Tool name="Arrastrar para moverse" Icon={Hand} on={mode === "pan"} act={() => setMode("pan")} />
        <i className="mx-1 h-5 w-px bg-line" aria-hidden />
        <Tool name="Acercar" Icon={ZoomIn} act={() => zoom(0.7)} off={seen.b - seen.a <= LEAST + 0.1} />
        <Tool name="Alejar" Icon={ZoomOut} act={() => zoom(1 / 0.7)} off={seen.b - seen.a >= grid.at.length - 1.5} />
        <button type="button" disabled={seen.home} onClick={reset} className="ml-1 inline-flex min-h-8 items-center gap-1.5 rounded-md px-2 text-[13.5px] text-accent hover:bg-raise/60 disabled:text-mut disabled:opacity-60"><RotateCcw className="size-4" aria-hidden />Restablecer</button>
        <span className="ml-auto pr-2 text-[13.5px] text-soft" data-period>{seen.b > 1 ? `${date(first * 1000)} a ${date(end * 1000)}` : ""}</span>
      </div>
      <div className="relative min-h-0 flex-1">
        <div ref={box} data-mode={mode} role="group" tabIndex={0} aria-label={`${label}. Flechas para moverse, más y menos para el zoom, cero para restablecer.`} onKeyDown={keys} onDoubleClick={reset} className="chart h-full w-full" />
        <div aria-hidden className="pointer-events-none absolute bottom-[52px] top-3.5 overflow-hidden" style={{ left: LEFT, right: right.current }}>{spots.length === marks.length ? marks.map((m, i) => (
          <div key={m.kind} data-mark={m.kind} data-from={m.from} data-to={m.to} className={clsx("absolute inset-y-0 rounded-sm", m.kind === "closed" ? "border-[1.5px] border-accent bg-[color-mix(in_oklab,var(--accent)_16%,transparent)]" : "border-[1.5px] border-dashed border-warn")} style={{ left: spots[i].x, width: spots[i].wide }}>
            <span className={clsx("absolute whitespace-nowrap rounded bg-panel px-1.5 text-[12px] font-semibold", m.kind === "closed" ? "top-0 text-accent" : "top-5 text-warn")} style={spots[i].x > 190 ? { right: "calc(100% + 5px)" } : { left: "calc(100% + 5px)" }}>{m.label}</span></div>)) : null}</div>
        <div ref={band} aria-hidden className="pointer-events-none absolute inset-y-2 bottom-8 hidden border-x border-accent bg-[color-mix(in_oklab,var(--accent)_16%,transparent)]" />
      </div>
    </div>
  );
}
