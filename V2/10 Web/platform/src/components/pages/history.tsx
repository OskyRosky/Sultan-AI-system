"use client";

import clsx from "clsx";
import * as React from "react";
import { exact } from "@/lib/candles";
import type { PriceNow } from "@/lib/contract";
import { base, date, percent, time, when } from "@/lib/format";
import { Picker, Seg, useChoice } from "../asset-picker";
import { Off, Page, Wait } from "../bits";
import { PriceChart, RANGES, type Range } from "../price-chart";
import { useShell } from "../shell";
import { useAnswer } from "../use-answer";
import { useHistory } from "../use-history";

const LAYERS = { volume: true, zones: false, trend: false, signals: false };
const many = (n: number) => `${n.toLocaleString("en-US")} ${n === 1 ? "vela" : "velas"}`;

/** Whether the price is of now, by the clock and the candles, and by nothing else. */
export function Freshness({ p }: { p: PriceNow }) {
  const { view } = useShell(), ok = p.state === "current";
  const say = p.state === "current" ? "Al día" : p.state === "waiting" ? `Falta confirmar la vela que cerró el ${when(p.lastClosed)}` : p.state === "old" ? `Atrasado: faltan ${many(p.behind ?? 0)}. No es el precio de ahora` : p.state === "clock" ? "El reloj va por detrás de la última descarga. No se sabe si es de ahora" : "Ninguna vela confirmada";
  return (
    <p className="text-[14px]" data-price-state={p.state}><b className={clsx("font-semibold", ok ? "text-up" : "text-warn")}>{say}.</b>{p.closeTime ? <span className="text-mut"> Última vela confirmada: cerró el {when(p.closeTime, true)}.</span> : null}
      {p.disputed ? <span className="text-warn"> {many(p.disputed)} en disputa.</span> : null}
      {!ok && view === "demo" ? <span className="text-synth"> Es un estado inventado para la demostración: no dice nada de {base(p.pair)}.</span> : null}</p>
  );
}

export function History() {
  const choice = useChoice(), [range, setRange] = React.useState<Range>("3M"), ask = { pair: choice.pair, timeframe: choice.timeframe };
  const got = useAnswer<PriceNow>("price", ask), past = useHistory(choice.pair, choice.timeframe);
  return (
    <Page title="Precios históricos" tools={<Picker {...choice} />}>
      <Wait from={got} className="min-h-[640px]">{(p) => {
        const c = p.coverage, shown = p.state === "current" || p.state === "waiting", share = c ? (c.candles / (c.candles + c.missing)) * 100 : 0;
        return (
          <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_300px]">
            <section className="panel flex min-w-0 flex-col">
              <div className="flex flex-wrap items-end gap-x-8 gap-y-3 px-5 pt-4">
                <div><div className={clsx("text-[30px] font-semibold leading-none", !shown && "text-mut")} title={p.close ?? undefined} data-last-close>{p.state === "clock" ? "—" : exact(p.close)}</div><div className="note mt-1.5">Último cierre confirmado, en USDT. {p.market === "perpetual" ? "Perpetuo" : "Spot"}</div></div>
                <div className="ml-auto"><Seg items={Object.keys(RANGES) as Range[]} value={range} set={setRange} label="Rango" /></div>
              </div>
              <div className="px-5 pt-2"><Freshness p={p} /></div>
              <div className="h-[clamp(530px,67vh,780px)] max-sm:h-[660px] px-2 pb-2 pt-3">{past.kind === "ok" && past.book ? <PriceChart past={past} book={past.book} layers={LAYERS} range={range} priced={shown} label={`Velas y volumen de ${p.pair}`} /> : <p className="grid h-full place-items-center text-mut" role="status">{past.kind === "loading" ? "Cargando…" : <Off>{past.kind === "off" ? "No disponible" : "Sin conexión"}</Off>}</p>}</div>
              <p className="border-t border-line px-5 py-3 text-[14px] text-mut" data-brought>{p.brought.lastSuccess ? `Datos actualizados el ${when(p.brought.lastSuccess, true)}.` : "No consta ninguna descarga que terminara bien."}{p.brought.lastStatus === "failed" ? <span className="text-warn"> La última descarga falló.</span> : null}</p>
            </section>
            <aside className="flex flex-col gap-5 max-xl:grid max-xl:grid-cols-2 max-md:grid-cols-1">
              <section className="panel p-5"><h2 className="title">Cobertura</h2>{c ? <>
                <div className="mt-3 text-[28px] font-semibold leading-none">{percent(Math.floor(share * 100) / 100, 2).replace("+", "")}</div>
                <div className="mt-3 h-2 overflow-hidden rounded-full bg-raise" aria-hidden><div className="h-full bg-up" style={{ width: `${share}%` }} /></div>
                <dl className="mt-4 space-y-2 text-[14px]">{[["Desde", date(c.first)], ["Velas presentes", c.candles.toLocaleString("en-US")], ["Velas esperadas", (c.candles + c.missing).toLocaleString("en-US")], ["Faltantes", c.missing.toLocaleString("en-US")]].map(([a, b]) => <div key={a} className="flex justify-between gap-3"><dt className="text-mut">{a}</dt><dd>{b}</dd></div>)}</dl>
                {past.book ? <p className="note mt-3" data-held>{past.book.earlier ? `En el gráfico, las últimas ${many(past.book.t.length)}. Las anteriores vienen al retroceder.` : `En el gráfico, la historia completa: ${many(past.book.t.length)}.`}</p> : null}</> : <p className="note mt-2">No consta.</p>}</section>
              <section className="panel p-5"><h2 className="title">Huecos</h2>
                {!c || c.gaps.length === 0 ? <p className="note mt-2">Ninguno en toda la historia.</p> : <ul className="scroll mt-2 max-h-[300px] divide-y divide-line text-[14px]" tabIndex={0} aria-label="Huecos de la historia">{c.gaps.toReversed().map((g) => <li key={g.from} className="py-2"><b className="font-semibold text-warn">{many(g.candles)}</b><div className="text-soft">{date(g.from)}, {time(g.from)}{g.candles > 1 ? ` a ${date(g.until)}, ${time(g.until)}` : ""}</div></li>)}</ul>}
                <p className="note mt-3">Un hueco se muestra vacío. Nunca se rellena.</p></section>
            </aside>
          </div>);
      }}</Wait>
    </Page>
  );
}
