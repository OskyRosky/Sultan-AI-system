"use client";

import clsx from "clsx";
import Link from "next/link";
import * as React from "react";
import type { Breadth, Overview, Signal } from "@/lib/contract";
import { base, when } from "@/lib/format";
import { doubtful, valid } from "@/lib/market";
import { Blank, Missing, Off, Page, SideMark, Tags } from "../bits";
import type { Query } from "@/lib/market";
import { Market, useQuery } from "../market/market";
import { RealGeneral } from "../real/general";
import { useShell } from "../shell";
import { useAnswer } from "../use-answer";

const FIELDS = [["rising", "Al alza", "up"], ["ranging", "Lateral", "side"], ["indeterminate", "Indeterminada", "mut"], ["falling", "A la baja", "down"], ["unread", "Sin lectura", "raise"]] as const;

/** Real prices in the operational view, and the whole design with invented data in the demonstration. The two never share an answer. */
export const General = () => (useShell().view === "operational" ? <RealGeneral /> : <DemoGeneral />);

function DemoGeneral() {
  const got = useAnswer<Overview>("overview"), o = got.kind === "ok" ? got.data : null, { setView } = useShell(), [x, set] = useQuery(), table = x.vista === "tabla" && got.kind === "ok";
  const none = got.kind === "loading" ? "Cargando…" : got.kind === "off" ? got.reason : "El servidor no respondió.";
  const ups = o?.signals.filter((s) => valid(s) && s.side === "bullish").length ?? 0;
  const health = o?.lastRun?.status !== "ok" ? "Con error" : o.seriesCurrent < o.seriesTotal ? "Con avisos" : "En orden";
  const kpi: [string, React.ReactNode, React.ReactNode][] = [
    ["Series al día", o ? <>{o.seriesCurrent}<small className="text-[17px] font-medium text-mut"> de {o.seriesTotal}</small></> : null, o ? `${o.assets} activos en 4 horas y 1 día` : null],
    ["Señales vigentes", o ? o.signalsCurrent : null, o ? <>{ups} alcistas, {o.signalsCurrent - ups} bajistas{o.signalsUnverified ? <span className="block" data-unverified>Aparte, {o.signalsUnverified} {o.signalsUnverified === 1 ? "registrada, no verificada" : "registradas, no verificadas"} ahora</span> : null}</> : null],
    ["Estado del sistema", o ? <Link href="/salud" className={clsx("underline-offset-4 hover:underline", health === "En orden" ? "text-up" : health === "Con avisos" ? "text-warn" : "text-down")}>{health}</Link> : null, o ? `Última corrida: ${when(o.lastRun?.at ?? null)}` : null],
    ["Posiciones abiertas", null, "No hay gestión de posiciones"],
    ["Profit & Loss", null, "No hay operaciones que medir"],
  ];
  return (
    <Page title="General">
      {got.kind === "off" ? <p className="mb-5 flex flex-wrap items-center gap-x-4 gap-y-2 text-soft">{got.reason}<button type="button" onClick={() => setView("demo")} className="text-accent underline underline-offset-4">Ver la demostración</button></p> : null}
      <dl className="panel grid grid-cols-2 md:grid-cols-3 xl:grid-cols-5">{kpi.map(([name, value, more], i) => (
        <div key={name} className={clsx("border-line px-5 py-4", i < 4 ? "max-xl:border-b xl:border-r" : "max-md:col-span-2")}><dt className="text-[14px] text-soft">{name}</dt><dd className="mt-1 text-[28px] font-semibold leading-9">{value ?? <span className="align-middle text-[15px] font-normal"><Off /></span>}</dd><dd className="note">{more ?? (i < 3 ? "Sin fuente conectada" : null)}</dd></div>))}</dl>

      <div className={clsx("mt-5 grid gap-5", !table && "xl:grid-cols-[minmax(0,1fr)_360px]")}>
        {o ? <Market all={o.market} minimum={o.minimum} x={x} set={set} /> : <section className="panel p-5"><h2 className="title">Mercado</h2><Blank axes className="mt-4 min-h-[380px]" why={none} /></section>}
        <div className={clsx("grid content-start gap-5 max-xl:grid-cols-2 max-md:grid-cols-1", table && "xl:grid-cols-3")}>
          <section className="panel p-5"><h2 className="title">Condición del mercado</h2>
            {o ? <div className="mt-4 space-y-5">{o.breadth.map((b) => <Bar key={b.timeframe} b={b} on={b.timeframe === x.marco ? x.condicion : ""} take={(c) => set({ marco: b.timeframe, condicion: b.timeframe === x.marco && x.condicion === c ? "" : c })} />)}<ul className="grid grid-cols-2 gap-x-4 gap-y-1 text-[13.5px] text-soft">{FIELDS.map(([k, name, tone]) => <li key={k} className="flex items-center gap-2"><i className="size-2.5 rounded-sm border border-line" style={{ background: `var(--${tone})` }} />{name}</li>)}</ul></div> : <Blank className="min-h-[150px]" why={none} />}</section>
          <section className="panel p-5"><h2 className="title">Fear &amp; Greed</h2>
            <div className="mt-2 flex items-center gap-5"><svg viewBox="0 0 120 66" className="w-[120px] shrink-0" aria-hidden>{[0, 1, 2, 3, 4].map((i) => { const a = Math.PI * (1 - i / 5 - 0.012), b = Math.PI * (1 - (i + 1) / 5 + 0.012), p = (x: number) => `${60 + 50 * Math.cos(x)} ${60 - 50 * Math.sin(x)}`; return <path key={i} d={`M${p(a)}A50 50 0 0 1 ${p(b)}`} fill="none" stroke="var(--raise)" strokeWidth="11" />; })}</svg><div><Off /><p className="note mt-1.5">Falta una fuente validada y autorizada.</p></div></div></section>
          <section className="panel p-5"><h2 className="title">Posiciones</h2><dl className="mt-3 grid grid-cols-2 gap-x-6">{["Abiertas", "Cerradas"].map((x) => <div key={x}><dt className="text-[14px] text-soft">{x}</dt><dd className="mt-1.5"><Off /></dd></div>)}</dl><p className="note mt-3">La gestión de posiciones está fuera del alcance actual.</p></section>
        </div>
      </div>

      <div className="mt-5 grid gap-5 xl:grid-cols-2">
        <section className="panel"><div className="flex items-baseline justify-between px-5 pt-4"><h2 className="title">Señales vigentes</h2><Link href="/senales" className="text-[14px] text-accent underline-offset-4 hover:underline">Ver en el gráfico</Link></div>
          {o ? (o.signals.some((s) => valid(s) || doubtful(s)) ? <><Signals list={o.signals.filter(valid).slice(0, 8)} />{o.signalsUnverified ? <div data-doubtful><h3 className="border-t border-line bg-raise/50 px-5 py-1.5 text-[13.5px] font-semibold text-soft">Registradas, no verificadas ahora. No cuentan como vigentes</h3><Signals list={o.signals.filter(doubtful)} /></div> : null}</> : <p className="note p-5">Sin señal confirmada en los últimos cinco días.</p>) : <Blank className="min-h-[220px]" why={none} />}</section>
        <section className="panel p-5"><h2 className="title">Profit &amp; Loss</h2>
          <Blank axes className="mt-4 h-[300px]" why="Aparecerá cuando exista paper trading autorizado. Hoy está fuera del alcance." /></section>
      </div>
    </Page>
  );
}

const Signals = ({ list }: { list: Signal[] }) => (
  <ul className="mt-2 divide-y divide-line">{list.map((s) => (
    <li key={s.key}><Link href={`/senales?activo=${s.pair}&marco=${s.timeframe}`} className="grid grid-cols-[52px_92px_1fr] items-center gap-x-3 px-5 py-2.5 hover:bg-raise/50 sm:grid-cols-[52px_92px_112px_1fr]"><b className="font-semibold">{base(s.pair)}</b><SideMark side={s.side} doubt={doubtful(s)} /><span className="text-[13.5px] text-soft max-sm:hidden">{when(s.published_at)}</span><span className="justify-self-end text-right"><Tags s={s} /><Missing s={s} className="mt-0.5" /></span></Link></li>))}</ul>
);

const PART = { rising: "alza", ranging: "lateral", indeterminate: "indeterminada", falling: "baja", unread: "sin" } as const;
/** How many assets are in each condition. A part filters the market. */
function Bar({ b, on, take }: { b: Breadth; on: string; take: (c: Query["condicion"]) => void }) {
  const all = FIELDS.reduce((n, [k]) => n + b[k], 0), tf = b.timeframe === "4h" ? "4 horas" : "1 día";
  return (
    <div><div className="mb-1.5 text-[14px] text-soft">{tf}</div>
      <div className="flex h-9 gap-0.5 overflow-hidden rounded-md">{FIELDS.map(([k, name, tone]) => b[k] ? <button key={k} type="button" aria-pressed={on === PART[k]} aria-label={`${name} en ${tf}: ${b[k]}. Filtrar el mercado`} title={`${name}: ${b[k]}. Filtrar el mercado`} onClick={() => take(PART[k])} className={clsx("grid min-w-6 place-items-center text-[14px] font-semibold hover:brightness-110", k === "unread" ? "text-ink" : "text-bg", on && on !== PART[k] && "opacity-45")} style={{ flexGrow: b[k], flexBasis: `${(b[k] / all) * 100}%`, background: `var(--${tone})` }}>{b[k]}</button> : null)}</div></div>
  );
}
