import type { AssetHealth, AssetSide, Breadth, CoverageRow, Evidence, Health, Job, MarketRow, Overview, Run, Series, Signal, Stage, Tile, Timeframe } from "@/lib/contract";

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

/** The problems of one series, in the words of the screen. */
function troubles(s: Series): Health["incidents"] {
  const r = s.row, where = `${s.pair.replace("USDT", "")} ${s.timeframe === "4h" ? "4 horas" : "1 día"}`, out: Health["incidents"] = [];
  if (r.data_state.startsWith("old")) out.push({ level: "bad", where, what: `Datos atrasados: faltan ${r.behind ?? "varias"} velas por leer`, at: r.closed_at });
  else if (r.data_state === "waiting") out.push({ level: "warn", where, what: "Cerró una vela y todavía no se lee", at: r.closed_at });
  else if (r.data_state === "no definitive reading") out.push({ level: "warn", where, what: WHY[r.unread_reason ?? ""] ?? "Sin lectura definitiva", at: r.closed_at });
  for (const g of s.gaps) out.push({ level: "warn", where, what: `Hueco de ${g.missing} velas que Binance no tiene`, at: g.from });
  return out;
}
const worst = (a: Health["incidents"][number], b: Health["incidents"][number]) => (a.level === b.level ? (b.at ?? "").localeCompare(a.at ?? "") : a.level === "bad" ? -1 : 1);

/**
 * One asset, stage by stage. Four different questions that must not be mixed: did it arrive, is it whole, was it read twice, was it worked on.
 * Each one is answered only with what its own producer wrote. Without it the state is `none`, "Sin evidencia", and no other stage answers for it.
 */
export function assetHealth(pair: string, of: Record<Timeframe, { series: Series; evidence: Evidence | null }>, jobs: { download: Job | null; signals: Job | null }): AssetHealth {
  const side = (tf: Timeframe): AssetSide => {
    const { series: s, evidence: e } = of[tf], step = STEP[tf] * 1000, r = s.row, missing = s.expected - s.total;
    const close = (open: string | null) => (open === null ? null : new Date(Date.parse(open) + step).toISOString());
    const less = (open: string | null, until: string | null) => (open === null || until === null ? null : Math.round((Date.parse(until) - Date.parse(open)) / step));
    const candles = (n: number) => `${n} ${n === 1 ? "vela" : "velas"}`;
    const nothing = (id: Stage["id"], producer: string): Stage => ({ id, state: "none", word: "Sin evidencia", detail: "Su productor no dejó registro de esta serie.", producer });
    const saved = e?.last_saved ?? null, late = r.last_closed_at === null || saved === null ? null : less(close(saved), r.last_closed_at);

    const work = (id: "indicators" | "structure", through: string | null, valid: boolean): Stage => {
      const producer = "market.calculations y market.valid_results", left = less(through, saved);
      if (through === null || left === null) return nothing(id, producer);
      if (!valid) return { id, state: "warn", word: "Calculado, hoy no válido", detail: "Una de sus velas no tiene segunda lectura, o se corrigió después del cálculo.", producer };
      return left > 0 ? { id, state: "warn", word: `Pendiente de ${candles(left)}`, detail: "Hay velas descargadas que todavía no se han calculado.", producer } : { id, state: "ok", word: "Calculado", detail: "Hasta la última vela descargada.", producer };
    };
    const stages: Stage[] = [
      late === null ? nothing("download", "market.candles") : { id: "download", state: late <= 0 ? "ok" : late === 1 ? "warn" : "bad", word: late <= 0 ? "Al día" : `Faltan ${candles(late)}`.replace("Faltan 1", "Falta 1"), detail: late <= 0 ? "Llegó la última vela que cerró." : "No han llegado. El motivo no está registrado.", producer: "market.candles" },
      e === null ? nothing("availability", "market.candles") : { id: "availability", state: missing ? "warn" : "ok", word: missing ? `Incompleta: ${candles(missing)} menos` : "Completa", detail: `Entre su primera vela y la última descargada.`, producer: "market.candles" },
      e === null || saved === null ? nothing("verification", "market.candles, segunda lectura") : e.disputed ? { id: "verification", state: "bad", word: `${candles(e.disputed)} en disputa`, detail: "Las dos lecturas no coinciden.", producer: "market.candles, segunda lectura" } : e.waiting ? { id: "verification", state: "warn", word: `${candles(e.waiting)} sin confirmar`, detail: "Falta la segunda lectura que la hace definitiva.", producer: "market.candles, segunda lectura" } : { id: "verification", state: "ok", word: "Confirmadas", detail: "Todas las velas descargadas tienen dos lecturas iguales.", producer: "market.candles, segunda lectura" },
      work("indicators", e?.indicators_through ?? null, e?.indicators_valid ?? false),
      work("structure", e?.structure_through ?? null, e?.structure_valid ?? false),
      (() => {
        const producer = "market.signal_work y market.signal_inputs", left = less(e?.signals_through ?? null, saved);
        if (!e || e.signals_read === null) return nothing("signals", producer);
        if (!e.signals_read) return { id: "signals", state: "warn", word: "No la procesó", detail: "La corrida no encontró una lectura definitiva.", producer };
        if (left === null) return nothing("signals", producer);
        if (r.data_state === "no definitive reading") return { id: "signals", state: "warn", word: "Procesada, hoy no verificable", detail: "La corrida la leyó. Hoy una de sus velas no es definitiva.", producer };
        return left > 0 ? { id: "signals", state: "warn", word: `Pendiente de ${candles(left)}`, detail: "Hay velas descargadas que el motor aún no ha leído.", producer } : { id: "signals", state: "ok", word: "Procesada", detail: "Hasta la última vela descargada.", producer };
      })(),
    ];
    return { timeframe: tf, overall: r.data_state, reason: r.unread_reason, behind: r.behind, lastDownloaded: close(saved), lastConfirmed: close(e?.last_final ?? null), first: s.first, present: s.total, expected: s.expected, missing, stages, gaps: s.gaps.map((g) => ({ ...g, why: null })) };
  };
  return { pair, jobs, sides: { "4h": side("4h"), "1d": side("1d") }, incidents: [...troubles(of["4h"].series), ...troubles(of["1d"].series)].sort(worst) };
}

export function health(rows: MarketRow[], series: Series[], runs: Run[]): Health {
  const coverage: CoverageRow[] = rows.map((r, i) => {
    const s = series[i], missing = s.expected - s.total;
    return { pair: r.pair, timeframe: r.timeframe, state: r.data_state, reason: r.unread_reason, first: s.first, last: s.row.closed_at, present: s.total, missing, coverage: (s.total / s.expected) * 100, behind: r.behind };
  });
  const incidents: Health["incidents"] = series.flatMap(troubles);
  for (const r of runs) if (r.status === "failed") incidents.push({ level: "bad", where: "Corrida programada", what: "Terminó con error", at: r.at });
  incidents.sort(worst);
  const last = runs.at(-1), bad = coverage.filter((c) => c.state !== "current").length;
  const feeds: Health["feeds"] = [
    { name: "Velas de Binance", detail: `${coverage.length} series, 4 horas y 1 día`, state: bad ? "warn" : "ok", at: last?.at ?? null },
    { name: "Indicadores y estructura", detail: "Volumen, condición y zonas", state: coverage.some((c) => c.state === "no definitive reading") ? "warn" : "ok", at: last?.at ?? null },
    { name: "Motor de señales", detail: "Regla 1.0", state: last?.status === "ok" ? "ok" : "bad", at: last?.at ?? null },
  ];
  return { runs, coverage, incidents, feeds };
}
