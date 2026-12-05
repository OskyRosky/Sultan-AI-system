"use client";

import * as React from "react";

/**
 * Target chart binding (Apache ECharts). Rendered ONLY for a measured series
 * with a timestamp. No V1 fixture qualifies, so this component is never
 * mounted in the prototype; ChartPanel shows the designed unavailable state.
 */
export interface MeasuredSeries {
  name: string;
  origin: "measured";
  asOf: string;
  points: [string, number][];
}

export function EChart({ series, height = 180 }: { series: MeasuredSeries; height?: number }) {
  const ref = React.useRef<HTMLDivElement>(null);
  React.useEffect(() => {
    let disposed = false;
    let chart: { dispose: () => void } | undefined;
    import("echarts").then((echarts) => {
      if (disposed || !ref.current) return;
      const c = echarts.init(ref.current, undefined, { renderer: "svg" });
      c.setOption({
        backgroundColor: "transparent",
        grid: { left: 40, right: 12, top: 12, bottom: 24 },
        xAxis: { type: "category", data: series.points.map((p) => p[0]), axisLine: { lineStyle: { color: "#343a44" } } },
        yAxis: { type: "value", splitLine: { lineStyle: { color: "#262b33" } } },
        series: [{ name: series.name, type: "line", data: series.points.map((p) => p[1]), showSymbol: false }],
      });
      chart = c;
    });
    return () => {
      disposed = true;
      chart?.dispose();
    };
  }, [series]);
  return <div ref={ref} style={{ height }} />;
}
