import type { AssetHealth, AssetSide, Breadth, CoverageRow, Evidence, Health, Job, MarketAsset, MarketRow, MarketSide, Move, Overview, Run, Series, Signal, Stage, Timeframe, Zone } from "@/lib/contract";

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

const HOLD = { value: null, from: null, why: null } as const;
/** From one closed candle to another of the same series, at the exact hour. A candle nearby does not serve, and nothing is filled in. */
function moved(s: Series, end: number, days: number): Move {
  const n = s.t.indexOf(end), at = end - days * 86400, i = s.t.indexOf(at), from = new Date((at + STEP[s.timeframe]) * 1000).toISOString();
  if (n < 0) return HOLD;
  return i >= 0 ? { value: (s.c[n] / s.c[i] - 1) * 100, from, why: null } : { value: null, from, why: at < Date.parse(s.first) / 1000 ? "history" : "gap" };
}
const zone = (close: number | null, low: number | null, high: number | null): Zone | null =>
  close === null || low === null || high === null ? null : { low, high, away: close > high ? (high / close - 1) * 100 : close < low ? (low / close - 1) * 100 : 0 };

/** Market, one asset in one timeframe. The states and what each one allows are of V2_7_CONTRACT.md: old, only its date, gives its date; not definitive, its reason. */
export function side(r: MarketRow, s: Series, signals: Signal[], minimum: number | null): MarketSide {
  const shown = r.data_state === "current" || r.data_state === "waiting" || r.data_state === "old", dated = r.data_state === "old, only its date", end = r.candle ? Date.parse(r.candle) / 1000 : NaN, step = STEP[r.timeframe];
  const slots = r.timeframe === "4h" ? 42 : 30, at = new Map(s.t.map((t, i) => [t, i])), close = shown ? r.close : null;
  return {
    timeframe: r.timeframe, state: r.data_state, reason: r.data_state === "no definitive reading" ? r.unread_reason : null, behind: dated ? null : r.behind, closedAt: r.closed_at, nextAt: r.data_state === "waiting" ? r.last_closed_at : null,
    close, moves: shown ? { d1: moved(s, end, 1), d7: moved(s, end, 7), d30: moved(s, end, 30) } : { d1: HOLD, d7: HOLD, d30: HOLD },
    condition: shown ? r.condition : null, enoughHistory: shown ? r.enough_history : null,
    volumeRatio: shown ? r.volume_ratio : null, volumeHigh: !shown || r.volume_ratio === null || minimum === null ? null : r.volume_ratio >= minimum,
    support: zone(close, r.support_low, r.support_high), resistance: zone(close, r.resistance_low, r.resistance_high),
    signals: dated ? [] : signals.filter((x) => x.current && x.state !== "silenced").sort((a, b) => b.published_at.localeCompare(a.published_at) || a.side.localeCompare(b.side)).map((x) => ({ key: x.key, side: x.side, state: x.state, verification: x.verification, doubt: x.doubt, published: x.published_at })),
    spark: shown ? Array.from({ length: slots }, (_, k) => { const i = at.get(end - (slots - 1 - k) * step); return i === undefined ? null : s.c[i]; }) : [],
  };
}

export function overview(rows: MarketRow[], market: MarketAsset[], minimum: number | null, signals: Signal[], runs: Run[]): Overview {
  const now = signals.filter((s) => s.current);
  return {
    assets: new Set(rows.map((r) => r.pair)).size, seriesCurrent: rows.filter((r) => r.data_state === "current").length, seriesTotal: rows.length,
    market, minimum, breadth: [breadth(rows, "4h"), breadth(rows, "1d")],
    signals: now.sort((a, b) => b.published_at.localeCompare(a.published_at) || a.pair.localeCompare(b.pair)),
    signalsCurrent: now.filter((s) => s.state === "issued").length, signalsUnverified: now.filter((s) => s.state === "not verified now").length,
    lastRun: runs.at(-1) ?? null, failedRuns: runs.slice(-35).filter((r) => r.status === "failed").length,
  };
}

const WHY: Record<string, string> = { "second read": "Hay velas sin confirmar", structure: "Falta calcular la estructura", signals: "Faltan calcular las señales", clock: "El reloj no coincide con la última corrida" };

/** The problems of one series, in the words of the screen. */
function troubles(s: Series): Health["incidents"] {
  const r = s.row, where = `${s.pair.replace("USDT", "")} ${s.timeframe === "4h" ? "4 horas" : "1 día"}`, out: Health["incidents"] = [];
  if (r.data_state.startsWith("old")) out.push({ level: "bad", where, what: `Datos atrasados: faltan ${r.behind ?? "varias"} velas por leer`, at: r.closed_at });
  else if (r.data_state === "waiting") out.push({ level: "warn", where, what: "Cerró una vela y todavía no se lee", at: r.closed_at });
  else if (r.data_state === "no definitive reading") out.push({ level: "warn", where, what: WHY[r.unread_reason ?? ""] ?? "Sin lectura definitiva", at: r.closed_at });
  // A gap of years ago is history, and it is in the history of the asset. It is a trouble of now only if it is of the last 30 days.
  const end = s.t[s.t.length - 1] * 1000;
  for (const g of s.gaps) if (end - Date.parse(g.from) < 30 * 86400000) out.push({ level: "warn", where, what: `Hueco de ${g.missing} ${g.missing === 1 ? "vela" : "velas"} en los datos guardados`, at: g.from });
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
      if (!valid) return { id, state: "warn", word: "Calculado, hoy no válido", detail: "El productor ya no lo da por válido. La causa no está registrada.", producer };
      return left > 0 ? { id, state: "warn", word: `Pendiente de ${candles(left)}`, detail: "Hay velas descargadas que todavía no se han calculado.", producer } : { id, state: "ok", word: "Calculado", detail: "Hasta la última vela descargada.", producer };
    };
    const stages: Stage[] = [
      late === null ? nothing("download", "market.candles") : { id: "download", state: late <= 0 ? "ok" : late === 1 ? "warn" : "bad", word: late <= 0 ? "Al día" : `Faltan ${candles(late)}`.replace("Faltan 1", "Falta 1"), detail: late <= 0 ? "Llegó la última vela que cerró." : "No han llegado. El motivo no está registrado.", producer: "market.candles" },
      e === null ? nothing("availability", "market.candles") : { id: "availability", state: missing ? "warn" : "ok", word: missing ? `Incompleta: ${candles(missing)} menos` : "Completa", detail: `Entre su primera vela y la última descargada.`, producer: "market.candles" },
      e === null || saved === null ? nothing("verification", "market.candles, confirmación") : e.disputed ? { id: "verification", state: "bad", word: `${candles(e.disputed)} en disputa`, detail: "Constan lecturas distintas de la misma vela.", producer: "market.candles, confirmación" } : e.waiting ? { id: "verification", state: "warn", word: `${candles(e.waiting)} sin confirmar`, detail: `Todavía no ${e.waiting === 1 ? "consta como definitiva" : "constan como definitivas"}. La causa no está registrada.`, producer: "market.candles, confirmación" } : { id: "verification", state: "ok", word: "Confirmadas", detail: "Todas las velas descargadas constan como definitivas.", producer: "market.candles, confirmación" },
      work("indicators", e?.indicators_through ?? null, e?.indicators_valid ?? false),
      work("structure", e?.structure_through ?? null, e?.structure_valid ?? false),
      (() => {
        const producer = "market.signal_work y market.signal_inputs", left = less(e?.signals_through ?? null, saved);
        if (!e || e.signals_read === null) return nothing("signals", producer);
        if (!e.signals_read) return { id: "signals", state: "warn", word: "No la procesó", detail: "La corrida registró que no la leyó. La causa no está registrada.", producer };
        if (left === null) return nothing("signals", producer);
        if (r.data_state === "no definitive reading") return { id: "signals", state: "warn", word: "Procesada, hoy no verificable", detail: "La corrida la leyó. Hoy la serie no consta como definitiva.", producer };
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
    { name: "Descarga de velas", detail: `${coverage.length} series, 4 horas y 1 día`, state: bad ? "warn" : "ok", at: last?.at ?? null },
    { name: "Indicadores y estructura", detail: "Volumen, condición y zonas", state: coverage.some((c) => c.state === "no definitive reading") ? "warn" : "ok", at: last?.at ?? null },
    { name: "Motor de señales", detail: "Regla 1.0", state: last?.status === "ok" ? "ok" : "bad", at: last?.at ?? null },
  ];
  return { runs, coverage, incidents, feeds };
}
