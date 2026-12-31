import type { Breadth, CoverageRow, Health, MarketRow, Overview, Run, Series, Signal, Tile, Timeframe } from "@/lib/contract";

/** Counts and sums over what a source gives. No rule of trading lives here: conditions, zones and signals arrive already decided by the engine. */
export const STEP: Record<Timeframe, number> = { "4h": 14400, "1d": 86400 };

export function gaps(t: number[], tf: Timeframe) {
  const out: { from: string; to: string; missing: number }[] = [];
  for (let i = 1; i < t.length; i++) {
    const n = Math.round((t[i] - t[i - 1]) / STEP[tf]) - 1;
    if (n > 0) out.push({ from: new Date((t[i - 1] + STEP[tf]) * 1000).toISOString(), to: new Date((t[i] - STEP[tf]) * 1000).toISOString(), missing: n });
  }
  return out;
}

export function breadth(rows: MarketRow[], timeframe: Timeframe): Breadth {
  const b: Breadth = { timeframe, rising: 0, ranging: 0, indeterminate: 0, falling: 0, unread: 0 };
  for (const r of rows) if (r.timeframe === timeframe) b[r.data_state === "current" && r.condition ? r.condition : "unread"]++;
  return b;
}

/** The change of 24 hours: the last close against the one 24 hours before. Null if either candle is missing or the series is not up to date. */
export function tile(row: MarketRow, s: Series): Tile {
  const n = s.t.length - 1;
  const before = s.t.lastIndexOf(s.t[n] - 86400);
  const ok = row.data_state === "current" && before >= 0;
  return { pair: row.pair, close: row.close, change: ok ? (s.c[n] / s.c[before] - 1) * 100 : null, condition: row.condition, state: row.data_state, spark: row.close === null ? [] : s.c.slice(-42) };
}

export function overview(rows: MarketRow[], tiles: Record<Timeframe, Tile[]>, signals: Signal[], runs: Run[]): Overview {
  const now = signals.filter((s) => s.current);
  return {
    assets: new Set(rows.map((r) => r.pair)).size, seriesCurrent: rows.filter((r) => r.data_state === "current").length, seriesTotal: rows.length,
    tiles, breadth: [breadth(rows, "4h"), breadth(rows, "1d")],
    signals: now.sort((a, b) => b.published_at.localeCompare(a.published_at) || a.pair.localeCompare(b.pair)),
    signalsCurrent: now.filter((s) => s.state === "issued").length, signalsUnconfirmed: now.filter((s) => s.state === "not verified now").length,
    lastRun: runs.at(-1) ?? null, failedRuns: runs.slice(-35).filter((r) => r.status === "failed").length,
  };
}

const WHY: Record<string, string> = { "second read": "Una vela espera su segunda lectura", structure: "Falta calcular la estructura", signals: "Faltan calcular las señales", clock: "El reloj no coincide con la última corrida" };

export function health(rows: MarketRow[], series: Series[], runs: Run[]): Health {
  const coverage: CoverageRow[] = rows.map((r, i) => {
    const s = series[i], missing = s.expected - s.total;
    return { pair: r.pair, timeframe: r.timeframe, state: r.data_state, reason: r.unread_reason, first: s.first, last: s.row.closed_at, present: s.total, missing, coverage: (s.total / s.expected) * 100, behind: r.behind };
  });
  const incidents: Health["incidents"] = [];
  for (const c of coverage) {
    const where = `${c.pair.replace("USDT", "")} ${c.timeframe === "4h" ? "4 horas" : "1 día"}`;
    if (c.state.startsWith("old")) incidents.push({ level: "bad", where, what: `Datos atrasados: faltan ${c.behind ?? "varias"} velas por leer`, at: c.last });
    else if (c.state === "waiting") incidents.push({ level: "warn", where, what: "Cerró una vela y todavía no se lee", at: c.last });
    else if (c.state === "no definitive reading") incidents.push({ level: "warn", where, what: WHY[c.reason ?? ""] ?? "Sin lectura definitiva", at: c.last });
  }
  for (const s of series) for (const g of s.gaps) incidents.push({ level: "warn", where: `${s.pair.replace("USDT", "")} ${s.timeframe === "4h" ? "4 horas" : "1 día"}`, what: `Hueco de ${g.missing} velas que Binance no tiene`, at: g.from });
  for (const r of runs) if (r.status === "failed") incidents.push({ level: "bad", where: "Corrida programada", what: "Terminó con error", at: r.at });
  incidents.sort((a, b) => (a.level === b.level ? (b.at ?? "").localeCompare(a.at ?? "") : a.level === "bad" ? -1 : 1));
  const last = runs.at(-1), bad = coverage.filter((c) => c.state !== "current").length;
  const feeds: Health["feeds"] = [
    { name: "Velas de Binance", detail: `${coverage.length} series, 4 horas y 1 día`, state: bad ? "warn" : "ok", at: last?.at ?? null },
    { name: "Indicadores y estructura", detail: "Volumen, condición y zonas", state: coverage.some((c) => c.state === "no definitive reading") ? "warn" : "ok", at: last?.at ?? null },
    { name: "Motor de señales", detail: "Regla 1.0", state: last?.status === "ok" ? "ok" : "bad", at: last?.at ?? null },
  ];
  return { runs, coverage, incidents, feeds };
}
