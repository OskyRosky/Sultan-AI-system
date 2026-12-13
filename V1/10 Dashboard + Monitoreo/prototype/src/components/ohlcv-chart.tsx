"use client";

import * as React from "react";
import { CircleSlash, Loader2 } from "lucide-react";
import { Badge } from "@/components/ui/badge";

/**
 * Candlestick + volume on one shared UTC time axis (Apache ECharts).
 * The axis is a regular grid of candle open times: a timestamp with no
 * candle in the source is kept as an empty slot (no value), so gaps stay
 * visible and no candle is invented.
 */
type Row = [number, number, number, number, number, number]; // t, o, h, l, c, v

interface Props {
  src: string;
  symbol: string;
  timeframe: string;
  intervalMs: number;
  expectedCount: number;
}

type State =
  | { kind: "loading" }
  | { kind: "error"; reason: string }
  | { kind: "ready"; rows: Row[] };

const UP = "#4fb39a";
const DOWN = "#e5636a";
const AXIS = "#343a44";
const GRID = "#21262d";
const MUTED = "#8a929d";

function utc(ms: number, withTime: boolean): string {
  const s = new Date(ms).toISOString();
  return withTime ? `${s.slice(0, 10)} ${s.slice(11, 16)} UTC` : `${s.slice(0, 10)} UTC`;
}

function fmt(n: number): string {
  return n.toLocaleString("en-US", { maximumFractionDigits: 8 });
}

export function OhlcvChart({ src, symbol, timeframe, intervalMs, expectedCount }: Props) {
  const ref = React.useRef<HTMLDivElement>(null);
  const [state, setState] = React.useState<State>({ kind: "loading" });

  React.useEffect(() => {
    let cancelled = false;
    setState({ kind: "loading" });
    fetch(src, { cache: "no-store" })
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status} al leer ${src}`);
        return r.json();
      })
      .then((j: { symbol?: string; timeframe?: string; candles?: Row[] }) => {
        if (cancelled) return;
        if (j.symbol !== symbol || j.timeframe !== timeframe || !Array.isArray(j.candles) || j.candles.length === 0) {
          setState({ kind: "error", reason: "El archivo exportado no corresponde a la serie seleccionada o está vacío." });
          return;
        }
        if (j.candles.length !== expectedCount) {
          setState({
            kind: "error",
            reason: `El archivo tiene ${j.candles.length} velas y el manifiesto declara ${expectedCount}. Vuelve a ejecutar el export.`,
          });
          return;
        }
        setState({ kind: "ready", rows: j.candles });
      })
      .catch((e: unknown) => {
        if (!cancelled) setState({ kind: "error", reason: e instanceof Error ? e.message : "No se pudo leer la serie local." });
      });
    return () => {
      cancelled = true;
    };
  }, [src, symbol, timeframe, expectedCount]);

  React.useEffect(() => {
    if (state.kind !== "ready" || !ref.current) return;
    let disposed = false;
    let chart: import("echarts").ECharts | undefined;
    let ro: ResizeObserver | undefined;
    import("echarts").then((echarts) => {
      if (disposed || !ref.current) return;
      const rows = state.rows;
      const start = rows[0][0];
      const end = rows[rows.length - 1][0];
      const slots = Math.round((end - start) / intervalMs) + 1;
      const times: number[] = new Array(slots);
      const candles: (number[] | "-")[] = new Array(slots).fill("-");
      const volumes: ({ value: number; itemStyle: { color: string } } | "-")[] = new Array(slots).fill("-");
      for (let i = 0; i < slots; i++) times[i] = start + i * intervalMs;
      const gapAreas: [{ xAxis: number }, { xAxis: number }][] = [];
      let prevIdx = -1;
      for (const [t, o, h, l, c, v] of rows) {
        const idx = Math.round((t - start) / intervalMs);
        candles[idx] = [o, c, l, h];
        volumes[idx] = { value: v, itemStyle: { color: c >= o ? `${UP}99` : `${DOWN}99` } };
        if (prevIdx >= 0 && idx - prevIdx > 1) gapAreas.push([{ xAxis: prevIdx + 1 }, { xAxis: idx - 1 }]);
        prevIdx = idx;
      }
      const withTime = intervalMs < 86_400_000;
      const labels = times.map((t) => utc(t, withTime));
      const visible = Math.min(slots, withTime ? 360 : 240);
      const startPct = 100 - (visible / slots) * 100;

      const c = echarts.init(ref.current, undefined, { renderer: "canvas" });
      chart = c;
      c.setOption({
        animation: false,
        backgroundColor: "transparent",
        textStyle: { color: MUTED, fontFamily: "inherit" },
        axisPointer: { link: [{ xAxisIndex: "all" }], label: { backgroundColor: "#2a2f37" } },
        tooltip: {
          trigger: "axis",
          axisPointer: { type: "cross" },
          backgroundColor: "#15181d",
          borderColor: AXIS,
          textStyle: { color: "#e7e9ec", fontSize: 12 },
          formatter: (params: { dataIndex: number }[]) => {
            const i = params[0]?.dataIndex ?? 0;
            const k = candles[i];
            const vol = volumes[i];
            const head = `<b>${labels[i]}</b>`;
            if (k === "-") return `${head}<br/><span style="color:${MUTED}">Sin vela en la fuente (hueco)</span>`;
            const [o, cl, l, h] = k;
            const v = vol === "-" ? null : vol.value;
            return [
              head,
              `Apertura: ${fmt(o)}`,
              `Máximo: ${fmt(h)}`,
              `Mínimo: ${fmt(l)}`,
              `Cierre: ${fmt(cl)}`,
              `Volumen: ${v === null ? "—" : fmt(v)}`,
            ].join("<br/>");
          },
        },
        grid: [
          { left: 64, right: 24, top: 16, height: "58%" },
          { left: 64, right: 24, top: "72%", height: "14%" },
        ],
        xAxis: [
          { type: "category", data: labels, boundaryGap: true, axisLine: { lineStyle: { color: AXIS } }, axisLabel: { show: false }, axisTick: { show: false }, splitLine: { show: false } },
          { type: "category", gridIndex: 1, data: labels, boundaryGap: true, axisLine: { lineStyle: { color: AXIS } }, axisLabel: { color: MUTED, fontSize: 11, formatter: (v: string) => v.replace(" UTC", "") }, axisTick: { show: false } },
        ],
        yAxis: [
          { scale: true, splitLine: { lineStyle: { color: GRID } }, axisLabel: { color: MUTED, fontSize: 11 } },
          { scale: true, gridIndex: 1, splitNumber: 2, splitLine: { show: false }, axisLabel: { color: MUTED, fontSize: 10, formatter: (v: number) => (v >= 1e6 ? `${(v / 1e6).toFixed(1)}M` : v >= 1e3 ? `${(v / 1e3).toFixed(0)}k` : `${v}`) } },
        ],
        dataZoom: [
          { type: "inside", xAxisIndex: [0, 1], start: startPct, end: 100 },
          { type: "slider", xAxisIndex: [0, 1], start: startPct, end: 100, bottom: 8, height: 22, borderColor: AXIS, textStyle: { color: MUTED, fontSize: 10 }, fillerColor: "rgba(106,169,233,0.15)", dataBackground: { lineStyle: { color: AXIS }, areaStyle: { color: "#1b1f25" } } },
        ],
        series: [
          {
            name: `${symbol} ${timeframe}`,
            type: "candlestick",
            data: candles,
            large: true,
            largeThreshold: 4000,
            itemStyle: { color: UP, color0: DOWN, borderColor: UP, borderColor0: DOWN },
            markArea: gapAreas.length
              ? { silent: true, itemStyle: { color: "rgba(217,164,65,0.12)" }, label: { show: false }, data: gapAreas }
              : undefined,
          },
          { name: "Volumen", type: "bar", xAxisIndex: 1, yAxisIndex: 1, data: volumes, large: true, largeThreshold: 4000, itemStyle: { color: "#5d6570" } },
        ],
      });
      ro = new ResizeObserver(() => c.resize());
      ro.observe(ref.current);
    });
    return () => {
      disposed = true;
      ro?.disconnect();
      chart?.dispose();
    };
  }, [state, symbol, timeframe, intervalMs]);

  if (state.kind === "error") {
    return (
      <div className="rounded-md border border-line bg-bg/50 p-4" data-chart="ohlcv-unavailable">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div className="text-[13px] font-medium text-ink-2">
            {symbol} · {timeframe}
          </div>
          <Badge variant="unavailable">
            <CircleSlash className="size-3.5" aria-hidden />
            Serie no disponible
          </Badge>
        </div>
        <div className="chart-empty relative flex h-72 items-center justify-center rounded border-b border-l border-line-strong px-6 text-center text-[13px] text-muted">
          {state.reason}
        </div>
      </div>
    );
  }

  return (
    <div className="relative" data-chart={state.kind === "ready" ? "ohlcv" : "ohlcv-loading"} data-series={`${symbol}_${timeframe}`}>
      {state.kind === "loading" ? (
        <div className="absolute inset-0 z-10 flex items-center justify-center gap-2 text-[13px] text-muted">
          <Loader2 className="size-4 animate-spin" aria-hidden /> Leyendo la serie local…
        </div>
      ) : null}
      <div ref={ref} className="h-[440px] w-full sm:h-[520px]" />
    </div>
  );
}
