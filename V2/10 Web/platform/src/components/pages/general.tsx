"use client";

import clsx from "clsx";
import Link from "next/link";
import * as React from "react";
import type { Breadth, Overview, Tile, Timeframe } from "@/lib/contract";
import { base, percent, price, when } from "@/lib/format";
import { Blank, ConditionMark, Off, Page, SideMark, Tags } from "../bits";
import { useShell } from "../shell";
import { useAnswer } from "../use-answer";

const FIELDS = [["rising", "Al alza", "up"], ["ranging", "Lateral", "side"], ["indeterminate", "Indeterminada", "mut"], ["falling", "A la baja", "down"], ["unread", "Sin lectura", "raise"]] as const;

export function General() {
  const got = useAnswer<Overview>("overview"), o = got.kind === "ok" ? got.data : null, { setView } = useShell(), [tf, setTf] = React.useState<Timeframe>("4h");
  const none = got.kind === "loading" ? "Cargando…" : got.kind === "off" ? got.reason : "El servidor no respondió.";
  const ups = o?.signals.filter((s) => s.state === "issued" && s.side === "bullish").length ?? 0;
  const health = o?.lastRun?.status !== "ok" ? "Con error" : o.seriesCurrent < o.seriesTotal ? "Con avisos" : "En orden";
  const kpi: [string, React.ReactNode, React.ReactNode][] = [
    ["Series al día", o ? <>{o.seriesCurrent}<small className="text-[17px] font-medium text-mut"> de {o.seriesTotal}</small></> : null, o ? `${o.assets} activos en 4 horas y 1 día` : null],
    ["Señales vigentes", o ? o.signalsCurrent : null, o ? `${ups} alcistas, ${o.signalsCurrent - ups} bajistas` : null],
    ["Estado del sistema", o ? <Link href="/salud" className={clsx("underline-offset-4 hover:underline", health === "En orden" ? "text-up" : health === "Con avisos" ? "text-warn" : "text-down")}>{health}</Link> : null, o ? `Última corrida: ${when(o.lastRun?.at ?? null)}` : null],
    ["Posiciones abiertas", null, "No hay gestión de posiciones"],
    ["Profit & Loss", null, "No hay operaciones que medir"],
  ];
  return (
    <Page title="General">
      {got.kind === "off" ? <p className="mb-5 flex flex-wrap items-center gap-x-4 gap-y-2 text-soft">{got.reason}<button type="button" onClick={() => setView("demo")} className="text-accent underline underline-offset-4">Ver la demostración</button></p> : null}
      <dl className="panel grid grid-cols-2 md:grid-cols-3 xl:grid-cols-5">{kpi.map(([name, value, more], i) => (
        <div key={name} className={clsx("border-line px-5 py-4", i < 4 ? "max-xl:border-b xl:border-r" : "max-md:col-span-2")}><dt className="text-[14px] text-soft">{name}</dt><dd className="mt-1 text-[28px] font-semibold leading-9">{value ?? <span className="align-middle text-[15px] font-normal"><Off /></span>}</dd><dd className="note">{more ?? (i < 3 ? "Sin fuente conectada" : null)}</dd></div>))}</dl>

      <div className="mt-5 grid gap-5 xl:grid-cols-[minmax(0,1fr)_360px]">
        <section className="panel flex flex-col p-5">
          <div className="flex flex-wrap items-center gap-x-4 gap-y-2"><h2 className="title">Mercado, últimas 24 horas</h2><span className="note">Color: cambio del precio. Símbolo: condición.</span>
            <div className="seg ml-auto" role="group" aria-label="Condición en">{(["4h", "1d"] as const).map((t) => <button key={t} type="button" aria-pressed={t === tf} onClick={() => setTf(t)}>{t === "4h" ? "4 horas" : "1 día"}</button>)}</div></div>
          {o ? <ul className="mt-4 grid flex-1 auto-rows-fr grid-cols-2 gap-2 sm:grid-cols-4 lg:grid-cols-5 xl:grid-cols-6 min-[112rem]:grid-cols-8">{[...o.tiles[tf]].sort((a, b) => (b.change ?? -1e9) - (a.change ?? -1e9)).map((t) => <li key={t.pair}><MarketTile t={t} tf={tf} /></li>)}</ul> : <Blank axes className="mt-4 min-h-[380px] flex-1" why={none} />}
        </section>
        <div className="grid content-start gap-5 max-xl:grid-cols-2 max-md:grid-cols-1">
          <section className="panel p-5"><h2 className="title">Condición del mercado</h2>
            {o ? <div className="mt-4 space-y-5">{o.breadth.map((b) => <Bar key={b.timeframe} b={b} />)}<ul className="grid grid-cols-2 gap-x-4 gap-y-1 text-[13.5px] text-soft">{FIELDS.map(([k, name, tone]) => <li key={k} className="flex items-center gap-2"><i className="size-2.5 rounded-sm border border-line" style={{ background: `var(--${tone})` }} />{name}</li>)}</ul></div> : <Blank className="min-h-[150px]" why={none} />}</section>
          <section className="panel p-5"><h2 className="title">Fear &amp; Greed</h2>
            <div className="mt-2 flex items-center gap-5"><svg viewBox="0 0 120 66" className="w-[120px] shrink-0" aria-hidden>{[0, 1, 2, 3, 4].map((i) => { const a = Math.PI * (1 - i / 5 - 0.012), b = Math.PI * (1 - (i + 1) / 5 + 0.012), p = (x: number) => `${60 + 50 * Math.cos(x)} ${60 - 50 * Math.sin(x)}`; return <path key={i} d={`M${p(a)}A50 50 0 0 1 ${p(b)}`} fill="none" stroke="var(--raise)" strokeWidth="11" />; })}</svg><div><Off /><p className="note mt-1.5">Falta una fuente validada y autorizada.</p></div></div></section>
          <section className="panel p-5"><h2 className="title">Posiciones</h2><dl className="mt-3 grid grid-cols-2 gap-x-6">{["Abiertas", "Cerradas"].map((x) => <div key={x}><dt className="text-[14px] text-soft">{x}</dt><dd className="mt-1.5"><Off /></dd></div>)}</dl><p className="note mt-3">La gestión de posiciones está fuera del alcance actual.</p></section>
        </div>
      </div>

      <div className="mt-5 grid gap-5 xl:grid-cols-2">
        <section className="panel"><div className="flex items-baseline justify-between px-5 pt-4"><h2 className="title">Señales de los últimos cinco días</h2><Link href="/senales" className="text-[14px] text-accent underline-offset-4 hover:underline">Ver en el gráfico</Link></div>
          {o ? (o.signals.length ? <ul className="mt-2 divide-y divide-line">{o.signals.filter((s) => s.state !== "silenced").slice(0, 8).map((s) => (
            <li key={s.key}><Link href={`/senales?activo=${s.pair}&marco=${s.timeframe}`} className="grid grid-cols-[52px_92px_1fr] items-center gap-x-3 px-5 py-2.5 hover:bg-raise/50 sm:grid-cols-[52px_92px_112px_1fr]"><b className="font-semibold">{base(s.pair)}</b><SideMark side={s.side} /><span className="text-[13.5px] text-soft max-sm:hidden">{when(s.published_at)}</span><span className="justify-self-end text-right"><Tags s={s} /></span></Link></li>))}</ul> : <p className="note p-5">Sin señal confirmada en los últimos cinco días.</p>) : <Blank className="min-h-[220px]" why={none} />}</section>
        <section className="panel p-5"><h2 className="title">Profit &amp; Loss</h2>
          <Blank axes className="mt-4 h-[300px]" why="Aparecerá cuando exista paper trading autorizado. Hoy está fuera del alcance." /></section>
      </div>
    </Page>
  );
}

function MarketTile({ t, tf }: { t: Tile; tf: Timeframe }) {
  const tone = t.change === null ? "var(--raise)" : t.change >= 0 ? "var(--up)" : "var(--down)", deep = t.change === null ? 100 : Math.min(46, 9 + Math.abs(t.change) * 7);
  const lo = Math.min(...t.spark), hi = Math.max(...t.spark), line = t.spark.map((x, i) => `${(i / (t.spark.length - 1)) * 100},${20 - ((x - lo) / (hi - lo || 1)) * 18}`).join(" ");
  return (
    <Link href={`/precios?activo=${t.pair}&marco=${tf}`} className="flex h-full min-h-[104px] flex-col rounded-lg px-3 py-2.5 hover:outline hover:outline-2 hover:outline-[var(--soft)]" style={{ background: `color-mix(in oklab, ${tone} ${deep}%, var(--panel))` }}>
      <span className="flex items-center justify-between"><b className="text-[15px] font-semibold">{base(t.pair)}</b><ConditionMark c={t.state === "current" ? t.condition : null} label={false} /></span>
      {t.change === null ? <span className="mt-1 block text-[13px] text-soft">{t.close === null ? "Sin lectura al día" : "Dato atrasado"}</span> : <span className="block text-[17px] font-semibold leading-6">{percent(t.change)}</span>}
      {t.spark.length > 1 && t.change !== null ? <svg viewBox="0 0 100 22" preserveAspectRatio="none" className="my-1 min-h-5 w-full flex-1" aria-hidden><polyline points={line} fill="none" stroke="var(--ink)" strokeOpacity="0.75" strokeWidth="1.4" vectorEffect="non-scaling-stroke" /></svg> : null}
      <span className="mt-auto block truncate text-[13px] text-soft">{price(t.close)}</span>
    </Link>
  );
}

function Bar({ b }: { b: Breadth }) {
  const all = FIELDS.reduce((n, [k]) => n + b[k], 0);
  return (
    <div><div className="mb-1.5 text-[14px] text-soft">{b.timeframe === "4h" ? "4 horas" : "1 día"}</div>
      <div className="flex h-9 gap-0.5 overflow-hidden rounded-md" role="img" aria-label={FIELDS.map(([k, n]) => `${n}: ${b[k]}`).join(", ")}>{FIELDS.map(([k, name, tone]) => b[k] ? <div key={k} title={`${name}: ${b[k]}`} className={clsx("grid min-w-5 place-items-center text-[14px] font-semibold", k === "unread" ? "text-ink" : "text-bg")} style={{ flexGrow: b[k], flexBasis: `${(b[k] / all) * 100}%`, background: `var(--${tone})` }}>{b[k]}</div> : null)}</div></div>
  );
}
