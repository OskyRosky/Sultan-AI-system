"use client";

import clsx from "clsx";
import * as React from "react";
import type { Series, Signal } from "@/lib/contract";
import { amount, base, CONDITION, CONTEXT, dailyReason, price, ratio, unverified, when } from "@/lib/format";
import { doubtful } from "@/lib/market";
import { ConditionMark, SideMark, Tags } from "./bits";
import { drawable } from "./price-chart";

/** No signal is a state, and not an empty place. It says how the market is, and never why there is none. */
export function None({ s, any, need }: { s: Series; any: boolean; need: number | null }) {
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
export function Why({ s, need, className, head = "", wide: broad }: { wide?: boolean; s: Signal; need: number | null; className?: string; head?: string }) {
  const bull = s.side === "bullish", wide = Math.max(4, s.volume_ratio), silent = s.state === "silenced", lack = unverified(s);
  return (
    <section className={clsx("panel p-5", className)} aria-live="polite">
      <div className="flex flex-wrap items-center justify-between gap-2"><h2 className="text-[20px]"><SideMark side={s.side} doubt={doubtful(s)} /></h2><Tags s={s} /></div>
      <p className="note mt-1.5">{head}Publicada el {when(s.published_at, true)}. Describe el mercado; no abre ninguna orden.</p>
      {doubtful(s) ? <p className="mt-2 border-l-2 border-warn pl-3 text-[14px] text-soft" data-notice><b className="font-semibold text-warn">Registrada, y no verificada ahora.</b> No es una señal vigente. {lack?.why}</p> : lack ? <p className="mt-2 border-l-2 border-warn pl-3 text-[14px] text-soft" data-notice><b className="font-semibold text-warn">Sin verificar: {lack.parts}.</b> {lack.why} La señal sigue emitida.</p> : null}
      {silent ? <p className="mt-2 text-[14px] text-warn">Otra señal del mismo lado, de los cinco días anteriores, la silencia.</p> : null}
      {drawable(s) ? null : <p className="mt-2 border-l-2 border-warn pl-3 text-[14px] text-soft"><b className="font-semibold text-warn">No se dibuja en el gráfico.</b> Pertenece al periodo reservado: ni su marca ni sus niveles aparecen ahí. Aquí se cuenta en palabras.</p>}
      {s.late || s.corrected ? <p className="mt-2 text-[14px] text-warn">{[s.late && "Emitida tarde.", s.corrected && "Sus velas se corrigieron después."].filter(Boolean).join(" ")}</p> : null}
      <div className={clsx(broad && "min-[90rem]:grid min-[90rem]:grid-cols-[minmax(0,1fr)_minmax(0,300px)] min-[90rem]:gap-x-10")}><ol className="mt-5">
        <Step n={1} title={`Condición: ${CONDITION[s.condition].toLowerCase()}`}>La estructura del mercado permitía una señal {bull ? "alcista" : "bajista"}.</Step>
        <Step n={2} title={bull ? "Reacción en soporte" : "Reacción en resistencia"}>El precio llegó a la zona de {price(s.zone_low)} a {price(s.zone_high)} y cerró {bull ? "encima" : "debajo"}, en {price(s.close)}. La zona tiene {s.zone_pivots} pivotes y {s.zone_touches} toques.</Step>
        <Step n={3} title={`Volumen: ${ratio(s.volume_ratio)} su media`}>
          <div className="relative my-2.5 h-2.5 rounded-full bg-raise" role="img" aria-label={`${ratio(s.volume_ratio)}${need ? `; la regla pide ${need.toFixed(2)}×` : ""}`}><div className={clsx("h-full rounded-full", doubtful(s) ? "bg-warn" : bull ? "bg-up" : "bg-down")} style={{ width: `${(s.volume_ratio / wide) * 100}%` }} />{need ? <i className="absolute -inset-y-1 w-0.5 bg-ink" style={{ left: `${(need / wide) * 100}%` }} /> : null}</div>
          {amount(s.volume)} {base(s.pair)} contra {amount(s.volume_mean)} de media.{need ? ` La marca es el mínimo de la regla, ${need.toFixed(2)}×.` : null}</Step>
        <Step n={4} title="Niveles" last><dl className="mt-1 space-y-1">{[["Objetivo de la regla", s.target], ["Cierre", s.close], ["Invalidación", s.invalidation]].map(([a, b]) => <div key={a} className="flex justify-between"><dt>{a}</dt><dd className="font-semibold text-ink">{price(b as number)}</dd></div>)}</dl></Step>
      </ol>
      <dl className={clsx("space-y-2 border-t border-line pt-4 text-[14px]", broad && "min-[90rem]:mt-5 min-[90rem]:self-start min-[90rem]:border-0 min-[90rem]:pt-0")}>
        {s.timeframe === "4h" ? <div className="flex justify-between gap-4"><dt className="text-mut">Contexto de 1 día</dt><dd className="text-right">{CONTEXT[s.daily_context ?? ""] ?? "No disponible"}{s.daily_candle ? <span className="block text-[13px] text-mut" data-daily>{dailyReason(s.daily_reason) ? `${dailyReason(s.daily_reason)}. ` : ""}Vela diaria que cerró el {when(new Date(Date.parse(s.daily_candle) + 86400000).toISOString())}</span> : null}</dd></div> : null}
        <div className="flex justify-between gap-4"><dt className="text-mut">Motor</dt><dd className="text-right">Técnico, Build V2.3</dd></div>
        <div className="flex justify-between gap-4"><dt className="text-mut">Regla</dt><dd className="text-right"><a href="/metodologia?tema=reglas" className="underline underline-offset-4">Versión {s.rule}</a></dd></div>
        <div className="flex justify-between gap-4"><dt className="text-mut">Origen</dt><dd className="text-right">{s.origin === "live" ? "En vivo" : "Calculada con velas pasadas"}</dd></div>
        <div className="flex justify-between gap-4"><dt className="text-mut">Probabilidad</dt><dd className="text-right">Aún no estimada</dd></div></dl></div>
    </section>
  );
}
