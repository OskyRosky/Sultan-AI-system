"use client";

import { BarChart, CandlestickChart, LineChart, ScatterChart } from "echarts/charts";
import { AxisPointerComponent, DataZoomComponent, GridComponent, MarkAreaComponent, MarkLineComponent, TooltipComponent } from "echarts/components";
import * as echarts from "echarts/core";
import { CanvasRenderer } from "echarts/renderers";
import * as React from "react";
import type { Series, Signal } from "@/lib/contract";
import { amount, CONDITION, date, price, ratio, SIDE, time } from "@/lib/format";
import { useShell } from "./shell";

echarts.use([BarChart, CandlestickChart, LineChart, ScatterChart, AxisPointerComponent, DataZoomComponent, GridComponent, MarkAreaComponent, MarkLineComponent, TooltipComponent, CanvasRenderer]);

export interface Layers { volume: boolean; zones: boolean; trend: boolean; signals: boolean }
export const RANGES = { "1M": 30, "3M": 91, "6M": 182, Todo: 0 } as const;
export type Range = keyof typeof RANGES;
const STEP = { "4h": 14400, "1d": 86400 }, KIND = { u: "rising", d: "falling", r: "ranging", i: "indeterminate" } as const;

/**
 * Candles, volume with its mean, condition after each close, zones and signals on one time axis. It draws what the backend gives and decides nothing.
 * A candle that Binance does not have keeps its place, empty. The present zones begin at the last closed candle: they were not known before.
 */
export function PriceChart({ series, signals = [], layers, range, selected, onSelect, label }: {
  series: Series; signals?: Signal[]; layers: Layers; range: Range; selected?: Signal | null; onSelect?: (key: string) => void; label: string;
}) {
  const box = React.useRef<HTMLDivElement>(null), chart = React.useRef<echarts.ECharts | null>(null);
  const { theme } = useShell();
  const pick = React.useRef(onSelect);
  pick.current = onSelect;

  const grid = React.useMemo(() => {
    const step = STEP[series.timeframe], start = series.t[0], real = Math.round((series.t[series.t.length - 1] - start) / step) + 1, room = 26;
    const at: number[] = Array.from({ length: real + room }, (_, i) => start + i * step), from: number[] = new Array(at.length).fill(-1);
    series.t.forEach((t, i) => { from[Math.round((t - start) / step)] = i; });
    return { step, start, real, at, from, slot: (iso: string) => Math.round((Date.parse(iso) / 1000 - start) / step) };
  }, [series]);

  React.useEffect(() => {
    if (!box.current) return;
    const c = (chart.current = echarts.init(box.current, undefined, { renderer: "canvas" }));
    const size = new ResizeObserver(() => c.resize());
    size.observe(box.current);
    c.on("click", (p) => { const k = (p.data as { key?: string } | undefined)?.key; if (k) pick.current?.(k); });
    return () => { size.disconnect(); c.dispose(); chart.current = null; };
  }, []);

  React.useEffect(() => {
    const c = chart.current;
    if (!c || !box.current) return;
    const css = getComputedStyle(document.documentElement), v = (n: string) => css.getPropertyValue(`--${n}`).trim();
    const [up, down, side, none, ink, soft, mut, line, rule, raise, warn, panel, bg] = ["up", "down", "side", "none", "ink", "soft", "mut", "line", "grid", "raise", "warn", "panel", "bg"].map(v);
    const small = box.current.clientWidth < 620, { at, from, real, slot } = grid, s = series, last = real - 1;
    const pick_ = <T,>(f: (i: number) => T) => from.map((i) => (i < 0 ? "-" : f(i)));
    const shade = { u: up, d: down, r: side, i: none, "-": "transparent" } as Record<string, string>;
    const holes = s.gaps.map((g) => [{ xAxis: slot(g.from), name: `Faltan ${g.missing}` }, { xAxis: slot(g.to) }]);
    const areas: object[] = [], lines: object[] = [];
    const r = s.row;
    if (layers.zones) for (const [name, lo, hi, tone] of [["Soporte", r.support_low, r.support_high, up], ["Resistencia", r.resistance_low, r.resistance_high, down]] as const)
      if (lo !== null && hi !== null) areas.push([{ xAxis: last, yAxis: lo, name, itemStyle: { color: tone, opacity: 0.3 }, label: { color: ink, position: name === "Soporte" ? "insideBottomRight" : "insideTopRight", distance: 4, fontSize: 12, fontWeight: 600 } }, { xAxis: at.length - 1, yAxis: hi }]);
    const shown = layers.signals ? signals.filter((x) => slot(x.candle) >= 0 && x.state !== "silenced") : [];
    if (selected && slot(selected.candle) >= 0) {
      const a = slot(selected.candle), b = Math.min(a + 432000 / grid.step, at.length - 1), tone = selected.side === "bullish" ? up : down;
      areas.push([{ xAxis: Math.max(0, a - 6), yAxis: selected.zone_low, name: "", itemStyle: { color: tone, opacity: 0.34 } }, { xAxis: b, yAxis: selected.zone_high }]);
      for (const [name, y, tint] of [["Objetivo", selected.target, up], ["Invalidación", selected.invalidation, down]] as const)
        lines.push([{ coord: [a, y], name, lineStyle: { color: selected.side === "bullish" ? tint : tint === up ? down : up, type: "dashed", width: 1.5 }, label: { formatter: name, position: "start", distance: 6, color: ink, fontSize: 12, fontWeight: 600, backgroundColor: panel, padding: [2, 4] } }, { coord: [b, y] }]);
    }
    const right = small ? 72 : 76, tops = layers.volume ? (layers.trend ? [61, 69, 14] : [66, 74, 14]) : layers.trend ? [80, 0, 0] : [84, 0, 0];
    const strip = layers.volume ? small ? "86.5%" : "89%" : "88%";
    const axis = (i: number, labels: boolean) => ({ type: "category" as const, gridIndex: i, data: at, axisTick: { show: false }, axisLine: { lineStyle: { color: line } }, splitLine: { show: false }, axisPointer: { label: { show: labels, formatter: (p: { value: unknown }) => `${date(Number(p.value) * 1000)} ${time(Number(p.value) * 1000)}` } }, axisLabel: { show: labels, color: mut, fontSize: 12, hideOverlap: true, formatter: (x: string) => date(Number(x) * 1000, false) } });
    const grids: object[] = [{ left: 8, right, top: 14, height: `${tops[0]}%` }], xs = [axis(0, !layers.volume && !layers.trend)], ys: object[] = [{ scale: true, position: "right", splitNumber: 5, axisLabel: { color: soft, fontSize: 12, formatter: (x: number) => (x >= 1000 ? x.toLocaleString("en-US", { maximumFractionDigits: 0 }) : String(Number(x.toPrecision(4)))) }, axisLine: { show: false }, splitLine: { lineStyle: { color: rule } }, axisPointer: { label: { formatter: (p: { value: unknown }) => price(Number(p.value)) } } }];
    const list: object[] = [{
      type: "candlestick", name: "Precio", data: pick_((i) => [s.o[i], s.c[i], s.l[i], s.h[i]]), barMaxWidth: 14, itemStyle: { color: up, color0: down, borderColor: up, borderColor0: down },
      markArea: { silent: true, animation: false, data: [...holes.map(([a, b]) => [{ ...a, itemStyle: { color: warn, opacity: 0.22 }, label: { color: warn, position: "insideTop", fontSize: 12, fontWeight: 600 } }, b]), ...areas] },
      markLine: { silent: true, symbol: "none", animation: false, data: [...lines, ...(r.close === null ? [] : [{ yAxis: s.c[s.c.length - 1], lineStyle: { color: soft, type: "dotted", width: 1 }, label: { position: "end", formatter: price(s.c[s.c.length - 1]), color: bg, backgroundColor: ink, padding: [3, 5], borderRadius: 3, fontWeight: 600, fontSize: 12 } }])] },
    }];
    if (shown.length) list.push({
      type: "scatter", name: "Señales", z: 6, cursor: "pointer",
      data: shown.map((x) => { const j = slot(x.candle), i = from[j], bull = x.side === "bullish", on = x.key === selected?.key; return { key: x.key, value: [j, bull ? s.l[i] : s.h[i]], symbol: "triangle", symbolRotate: bull ? 0 : 180, symbolOffset: [0, bull ? 13 : -13], symbolSize: on ? 18 : 12, itemStyle: { color: x.state === "issued" ? (bull ? up : down) : panel, borderColor: on ? ink : x.state === "issued" ? panel : bull ? up : down, borderWidth: on ? 2.5 : 1.5 } }; }),
    });
    if (layers.volume) {
      const g = grids.push({ left: 8, right, top: `${tops[1]}%`, height: `${tops[2]}%` }) - 1;
      xs.push(axis(g, !layers.trend)); ys.push({ gridIndex: g, position: "right", splitNumber: 2, axisLabel: { color: mut, fontSize: 11.5, showMinLabel: false, formatter: (x: number) => amount(x) }, axisLine: { show: false }, splitLine: { show: false }, axisPointer: { label: { formatter: (p: { value: unknown }) => amount(Number(p.value)) } } });
      list.push({ type: "bar", name: "Volumen", xAxisIndex: g, yAxisIndex: g, barMaxWidth: 14, data: pick_((i) => ({ value: s.v[i], itemStyle: { color: s.c[i] >= s.o[i] ? up : down, opacity: 0.55 } })) }, { type: "line", name: "Media", xAxisIndex: g, yAxisIndex: g, showSymbol: false, connectNulls: false, lineStyle: { color: ink, width: 1.4 }, data: pick_((i) => s.m[i] ?? "-") });
    }
    if (layers.trend) {
      const g = grids.push({ left: 8, right, top: strip, height: 9 }) - 1;
      xs.push(axis(g, true)); ys.push({ gridIndex: g, max: 1, show: false });
      list.push({ type: "bar", name: "Condición", xAxisIndex: g, yAxisIndex: g, barCategoryGap: 0, barGap: 0, barWidth: "101%", silent: true, data: pick_((i) => ({ value: 1, itemStyle: { color: shade[s.k[i]] } })) });
    }
    const days = RANGES[range], width = days ? (days * 86400) / grid.step : at.length, all = xs.map((_, i) => i);
    let end = at.length - 1, begin = Math.max(0, end - Math.round(small ? width * 0.5 : width));
    if (selected && slot(selected.candle) < begin) { const a = slot(selected.candle), w = end - begin; begin = Math.max(0, a - Math.round(w * 0.55)); end = Math.min(at.length - 1, begin + w); }
    c.setOption({
      animation: false, textStyle: { fontFamily: "Inter Variable, sans-serif" }, grid: grids, xAxis: xs, yAxis: ys, series: list,
      axisPointer: { link: [{ xAxisIndex: "all" }], label: { backgroundColor: raise, color: ink }, lineStyle: { color: mut }, crossStyle: { color: mut } },
      dataZoom: [{ type: "inside", xAxisIndex: all, startValue: begin, endValue: end, minValueSpan: 20 }, { type: "slider", xAxisIndex: all, startValue: begin, endValue: end, minValueSpan: 20, bottom: 4, height: 22, left: 8, right, borderColor: line, backgroundColor: "transparent", fillerColor: `${v("accent")}26`, handleStyle: { color: panel, borderColor: v("accent") }, moveHandleSize: 0, showDetail: false, dataBackground: { lineStyle: { color: mut }, areaStyle: { color: raise } }, selectedDataBackground: { lineStyle: { color: soft }, areaStyle: { color: raise } } }],
      tooltip: {
        trigger: "axis", axisPointer: { type: "cross" }, confine: true, backgroundColor: panel, borderColor: line, padding: 12, textStyle: { color: ink, fontSize: 13 },
        position: (p: number[], _a: unknown, _b: unknown, _c: unknown, z: { viewSize: number[] }) => (p[0] > z.viewSize[0] / 2 ? [12, 14] : { right: right + 12, top: 14 }),
        formatter: (p: { dataIndex: number }[]) => {
          const j = p[0]?.dataIndex ?? -1, i = from[j] ?? -1;
          if (j < 0) return "";
          const head = `<b>${date(at[j] * 1000)}, ${time(at[j] * 1000)}</b><span style="color:${mut}"> · ${time(at[j] * 1000, "UTC")} UTC</span>`;
          if (i < 0) return j >= real ? "" : `${head}<br><span style="color:${warn}">Binance no tiene esta vela</span>`;
          const row = (a: string, b: string) => `<tr><td style="color:${mut};padding-right:18px">${a}</td><td style="text-align:right">${b}</td></tr>`;
          const mean = s.m[i], kind = KIND[s.k[i] as keyof typeof KIND], here = shown.filter((x) => slot(x.candle) === j);
          return `${head}<table style="margin-top:6px">${row("Apertura", price(s.o[i]))}${row("Máximo", price(s.h[i]))}${row("Mínimo", price(s.l[i]))}${row("Cierre", price(s.c[i]))}${row("Volumen", amount(s.v[i]))}${row("Contra su media", ratio(mean ? s.v[i] / mean : null))}${row("Condición", kind ? CONDITION[kind] : "Sin historia suficiente")}${here.map((x) => row("Señal", SIDE[x.side])).join("")}</table>`;
        },
      },
    } as echarts.EChartsCoreOption, true);
  }, [series, signals, layers, range, selected, theme, grid]);

  return <div ref={box} role="img" aria-label={label} className="h-full w-full" />;
}
