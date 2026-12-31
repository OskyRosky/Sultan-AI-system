"use client";

import clsx from "clsx";
import * as React from "react";
import type { Series, Signal } from "@/lib/contract";
import { amount, CONDITION, CONTEXT, price, ratio, when } from "@/lib/format";
import { Picker, Seg, useChoice } from "../asset-picker";
import { ConditionMark, DataNote, Page, SideMark, Tags, Wait } from "../bits";
import { drawable, type Layers, PriceChart, RANGES, type Range } from "../price-chart";
import { useAnswer } from "../use-answer";

const NAMES: Record<keyof Layers, string> = { signals: "Señales", zones: "Zonas", trend: "Tendencia", volume: "Volumen" };

export function Signals() {
  const choice = useChoice(), [range, setRange] = React.useState<Range>("1M"), [layers, setLayers] = React.useState<Layers>({ signals: true, zones: true, trend: true, volume: true }), [key, setKey] = React.useState<string | null>(null);
  const got = useAnswer<{ series: Series; signals: Signal[]; minimum: number | null }>("series", { pair: choice.pair, timeframe: choice.timeframe });
  return (
    <Page title="Señales y motores" tools={<Picker {...choice} />}>
      <Wait from={got} className="min-h-[640px]">{({ series: s, signals, minimum }) => {
        const inside = signals.filter((x) => Date.parse(x.candle) / 1000 >= s.t[0]), one = inside.find((x) => x.key === key) ?? inside.find((x) => x.current && x.state !== "silenced") ?? null, now = inside.some((x) => x.current && x.state === "issued");
        return (
          <div className="grid items-start gap-5 xl:grid-cols-[minmax(0,1fr)_372px]">
            <div className="grid min-w-0 gap-5">
              <section className="panel">
                <div className="flex flex-wrap items-center gap-x-6 gap-y-3 px-5 pt-4">
                  <p className="text-[16px]"><b className="font-semibold"><ConditionMark c={s.row.condition} /></b><span className="ml-3 text-soft">{now ? "Señal vigente" : "Sin señal confirmada nueva"}</span></p>
                  <div className="ml-auto flex flex-wrap gap-2">{(Object.keys(NAMES) as (keyof Layers)[]).map((k) => <button key={k} type="button" className="toggle" aria-pressed={layers[k]} onClick={() => setLayers({ ...layers, [k]: !layers[k] })}>{NAMES[k]}</button>)}<Seg items={Object.keys(RANGES) as Range[]} value={range} set={setRange} label="Rango" /></div>
                </div>
                <div className="h-[clamp(510px,64vh,680px)] px-2 pt-3"><PriceChart series={s} signals={inside} layers={layers} range={range} selected={one} onSelect={setKey} label={`Velas, zonas y señales de ${s.pair}`} /></div>
                <div className="flex flex-wrap gap-x-5 gap-y-1 border-t border-line px-5 py-3 text-[13.5px] text-soft">
                  <DataNote r={s.row} />{layers.trend ? <span className="flex flex-wrap items-center gap-x-4">Condición de cada vela:{(["rising", "ranging", "indeterminate", "falling"] as const).map((c) => <span key={c} className="inline-flex items-center gap-1.5"><i className="size-2.5 rounded-sm" style={{ background: `var(--${{ rising: "up", ranging: "side", indeterminate: "none", falling: "down" }[c]})` }} />{CONDITION[c]}</span>)}</span> : null}</div>
              </section>
              <section className="panel"><h2 className="title px-5 pt-4">Señales de este gráfico</h2>
                {inside.length === 0 ? <p className="note px-5 pb-5 pt-2">Sin señal confirmada en este periodo.</p> : (
                  <div className="scroll mt-2 max-h-[330px]"><table className="w-full min-w-[620px] text-left text-[14px]"><thead className="sticky top-0 bg-panel text-[13px] text-mut"><tr>{["Lado", "Publicada (Costa Rica)", "Cierre", "Volumen", "Estado y verificación"].map((h) => <th key={h} className="border-b border-line px-5 py-2 font-medium">{h}</th>)}</tr></thead>
                    <tbody>{inside.map((x) => <tr key={x.key} className={clsx("border-b border-line last:border-0", x.key === one?.key ? "bg-raise" : "hover:bg-raise/50")}><td className="px-5"><button type="button" onClick={() => setKey(x.key)} aria-pressed={x.key === one?.key} className="min-h-10"><SideMark side={x.side} /></button></td><td className="px-5 text-soft">{when(x.published_at)}{x.current ? <b className="ml-2 font-semibold text-ink">vigente</b> : null}{drawable(x) ? null : <span className="ml-2 text-warn">fuera del gráfico</span>}</td><td className="px-5">{price(x.close)}</td><td className="px-5">{ratio(x.volume_ratio)}</td><td className="px-5 py-1"><Tags s={x} /></td></tr>)}</tbody></table></div>)}</section>
            </div>
            {one ? <Why s={one} need={minimum} /> : <None s={s} any={inside.length > 0} need={minimum} />}
          </div>);
      }}</Wait>
    </Page>
  );
}

/** No signal is a state, and not an empty place. It says how the market is, and never why there is none. */
function None({ s, any, need }: { s: Series; any: boolean; need: number | null }) {
  const r = s.row, zone = (a: number | null, b: number | null) => (a === null || b === null ? "Sin zona cerca" : `${price(a)} a ${price(b)}`);
  return (
    <section className="panel p-5"><h2 className="text-[20px] font-semibold">Sin señal confirmada nueva</h2><p className="note mt-1.5">Así está el mercado en la última vela leída.</p>
      <dl className="mt-4 space-y-3 text-[14px]">{[["Condición", <ConditionMark key="c" c={r.condition} />], ["Resistencia", zone(r.resistance_low, r.resistance_high)], ["Cierre", price(r.close)], ["Soporte", zone(r.support_low, r.support_high)], ["Volumen contra su media", ratio(r.volume_ratio)], ["Mínimo que pide la regla", need ? `${need.toFixed(2)}×` : "—"]].map(([a, b]) => <div key={a as string} className="flex justify-between gap-4 border-t border-line pt-3"><dt className="text-mut">{a}</dt><dd className="text-right font-medium">{b}</dd></div>)}</dl>
      {any ? <p className="mt-5 text-[14px] text-soft">Elige una señal pasada, en la tabla o en el gráfico, para ver por qué se emitió.</p> : null}</section>
  );
}

const Step = ({ n, title, children, last }: { n: number; title: string; children: React.ReactNode; last?: boolean }) => (
  <li className="relative pb-5 pl-10"><span className="absolute left-0 top-0 grid size-7 place-items-center rounded-full bg-raise text-[13px] font-semibold" aria-hidden>{n}</span>{last ? null : <i className="absolute bottom-0 left-[13.5px] top-8 w-px bg-line" aria-hidden />}
    <h3 className="pt-0.5 text-[15px] font-semibold">{title}</h3><div className="mt-1 text-[14px] text-soft">{children}</div></li>
);

/** What originated it, with the figures of its first issuance. */
function Why({ s, need }: { s: Signal; need: number | null }) {
  const bull = s.side === "bullish", wide = Math.max(4, s.volume_ratio), silent = s.state === "silenced";
  return (
    <section className="panel p-5 xl:sticky xl:top-[76px] xl:max-h-[calc(100vh-92px)] xl:overflow-auto" aria-live="polite">
      <div className="flex flex-wrap items-center justify-between gap-2"><h2 className="text-[20px]"><SideMark side={s.side} /></h2><Tags s={s} /></div>
      <p className="note mt-1.5">Publicada el {when(s.published_at, true)}. Describe el mercado; no abre ninguna orden.</p>
      {silent ? <p className="mt-2 text-[14px] text-warn">Otra señal del mismo lado, de los cinco días anteriores, la silencia.</p> : null}
      {drawable(s) ? null : <p className="mt-2 border-l-2 border-warn pl-3 text-[14px] text-soft"><b className="font-semibold text-warn">No se dibuja en el gráfico.</b> Pertenece al periodo reservado: ni su marca ni sus niveles aparecen ahí. Aquí se cuenta en palabras.</p>}
      {s.late || s.corrected ? <p className="mt-2 text-[14px] text-warn">{[s.late && "Emitida tarde.", s.corrected && "Sus velas se corrigieron después."].filter(Boolean).join(" ")}</p> : null}
      <ol className="mt-5">
        <Step n={1} title={`Condición: ${CONDITION[s.condition].toLowerCase()}`}>La estructura del mercado permitía una señal {bull ? "alcista" : "bajista"}.</Step>
        <Step n={2} title={bull ? "Reacción en soporte" : "Reacción en resistencia"}>El precio llegó a la zona de {price(s.zone_low)} a {price(s.zone_high)} y cerró {bull ? "encima" : "debajo"}, en {price(s.close)}. La zona tiene {s.zone_pivots} pivotes y {s.zone_touches} toques.</Step>
        <Step n={3} title={`Volumen: ${ratio(s.volume_ratio)} su media`}>
          <div className="relative my-2.5 h-2.5 rounded-full bg-raise" role="img" aria-label={`${ratio(s.volume_ratio)}${need ? `; la regla pide ${need.toFixed(2)}×` : ""}`}><div className={clsx("h-full rounded-full", bull ? "bg-up" : "bg-down")} style={{ width: `${(s.volume_ratio / wide) * 100}%` }} />{need ? <i className="absolute -inset-y-1 w-0.5 bg-ink" style={{ left: `${(need / wide) * 100}%` }} /> : null}</div>
          {amount(s.volume)} contra {amount(s.volume_mean)} de media.{need ? ` La marca es el mínimo de la regla, ${need.toFixed(2)}×.` : null}</Step>
        <Step n={4} title="Niveles" last><dl className="mt-1 space-y-1">{[["Objetivo de la regla", s.target], ["Cierre", s.close], ["Invalidación", s.invalidation]].map(([a, b]) => <div key={a} className="flex justify-between"><dt>{a}</dt><dd className="font-semibold text-ink">{price(b as number)}</dd></div>)}</dl></Step>
      </ol>
      <dl className="space-y-2 border-t border-line pt-4 text-[14px]">
        {s.timeframe === "4h" ? <div className="flex justify-between gap-4"><dt className="text-mut">Contexto de 1 día</dt><dd className="text-right">{CONTEXT[s.daily_context ?? ""] ?? "No disponible"}</dd></div> : null}
        <div className="flex justify-between gap-4"><dt className="text-mut">Motor</dt><dd className="text-right">Técnico, Build V2.3</dd></div>
        <div className="flex justify-between gap-4"><dt className="text-mut">Regla</dt><dd className="text-right"><a href="/metodologia?tema=reglas" className="underline underline-offset-4">Versión {s.rule}</a></dd></div>
        <div className="flex justify-between gap-4"><dt className="text-mut">Origen</dt><dd className="text-right">{s.origin === "live" ? "En vivo" : "Calculada con velas pasadas"}</dd></div>
        <div className="flex justify-between gap-4"><dt className="text-mut">Probabilidad</dt><dd className="text-right">Aún no estimada</dd></div></dl>
    </section>
  );
}
