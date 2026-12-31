"use client";

import * as React from "react";
import type { Series, Signal } from "@/lib/contract";
import { amount, date, percent, price, ratio, when } from "@/lib/format";
import { Picker, Seg, useChoice } from "../asset-picker";
import { DataNote, Page, Wait } from "../bits";
import { PriceChart, RANGES, type Range } from "../price-chart";
import { useAnswer } from "../use-answer";

const LAYERS = { volume: true, zones: false, trend: false, signals: false };

export function History() {
  const choice = useChoice(), [range, setRange] = React.useState<Range>("3M");
  const got = useAnswer<{ series: Series; signals: Signal[] }>("series", { pair: choice.pair, timeframe: choice.timeframe });
  return (
    <Page title="Precios históricos" tools={<Picker {...choice} />}>
      <Wait from={got} className="min-h-[640px]">{({ series: s }) => {
        const n = s.t.length - 1, r = s.row, missing = s.expected - s.total, drawn = s.total - s.t.length;
        return (
          <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_300px]">
            <section className="panel flex flex-col">
              <div className="flex flex-wrap items-end gap-x-8 gap-y-3 px-5 pt-4">
                <div><div className="text-[30px] font-semibold leading-none">{price(s.c[n])}</div><div className="note mt-1.5">Cierre de la última vela</div></div>
                <dl className="flex flex-wrap gap-x-6 gap-y-1 text-[14px]">{[["Apertura", price(s.o[n])], ["Máximo", price(s.h[n])], ["Mínimo", price(s.l[n])], ["Volumen", amount(s.v[n])], ["Contra su media", ratio(r.volume_ratio)]].map(([a, b]) => <div key={a}><dt className="text-[13px] text-mut">{a}</dt><dd className="font-medium">{b}</dd></div>)}</dl>
                <div className="ml-auto"><Seg items={Object.keys(RANGES) as Range[]} value={range} set={setRange} label="Rango" /></div>
              </div>
              <div className="h-[clamp(460px,66vh,720px)] px-2 pb-2 pt-3"><PriceChart series={s} layers={LAYERS} range={range} label={`Velas y volumen de ${s.pair}`} /></div>
              <p className="border-t border-line px-5 py-3 text-[14px]"><DataNote r={r} /></p>
            </section>
            <aside className="flex flex-col gap-5 max-xl:grid max-xl:grid-cols-2 max-md:grid-cols-1">
              <section className="panel p-5"><h2 className="title">Cobertura</h2>
                <div className="mt-3 text-[28px] font-semibold leading-none">{percent((s.total / s.expected) * 100, 2).replace("+", "")}</div>
                <div className="mt-3 h-2 overflow-hidden rounded-full bg-raise" aria-hidden><div className="h-full bg-up" style={{ width: `${(s.total / s.expected) * 100}%` }} /></div>
                <dl className="mt-4 space-y-2 text-[14px]">{[["Desde", date(s.first)], ["Velas presentes", s.total.toLocaleString("en-US")], ["Velas esperadas", s.expected.toLocaleString("en-US")], ["Faltantes", missing.toLocaleString("en-US")]].map(([a, b]) => <div key={a} className="flex justify-between gap-3"><dt className="text-mut">{a}</dt><dd>{b}</dd></div>)}</dl>
                {drawn > 0 ? <p className="note mt-3">El gráfico muestra las últimas {s.t.length.toLocaleString("en-US")} velas.</p> : null}</section>
              <section className="panel p-5"><h2 className="title">Huecos</h2>
                {s.gaps.length === 0 ? <p className="note mt-2">Ninguno en el periodo del gráfico.</p> : <ul className="mt-2 divide-y divide-line text-[14px]">{s.gaps.map((g) => <li key={g.from} className="py-2"><b className="font-semibold text-warn">{g.missing} velas</b><div className="text-soft">{when(g.from)} a {when(g.to)}</div></li>)}</ul>}
                <p className="note mt-3">Un hueco se muestra vacío. Nunca se rellena.</p></section>
            </aside>
          </div>);
      }}</Wait>
    </Page>
  );
}
