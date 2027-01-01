"use client";

import clsx from "clsx";
import * as React from "react";
import type { Series, Signal } from "@/lib/contract";
import { CONDITION, price, ratio, when } from "@/lib/format";
import { doubtful, valid } from "@/lib/market";
import { Picker, Seg, useChoice } from "../asset-picker";
import { ConditionMark, DataNote, Missing, Page, SideMark, Tags, Wait } from "../bits";
import { drawable, type Layers, PriceChart, RANGES, type Range } from "../price-chart";
import { None, Why } from "../signal-why";
import { useAnswer } from "../use-answer";
import { useHistory } from "../use-history";

const NAMES: Record<keyof Layers, string> = { signals: "Señales", zones: "Zonas", trend: "Tendencia", volume: "Volumen" };

export function Signals() {
  const choice = useChoice(), [range, setRange] = React.useState<Range>("1M"), [layers, setLayers] = React.useState<Layers>({ signals: true, zones: true, trend: true, volume: true }), [key, setKey] = React.useState<string | null>(null);
  const got = useAnswer<{ series: Series; signals: Signal[]; minimum: number | null }>("series", { pair: choice.pair, timeframe: choice.timeframe }), past = useHistory(choice.pair, choice.timeframe);
  return (
    <Page title="Señales y motores" tools={<Picker {...choice} />}>
      <Wait from={got} className="min-h-[640px]">{({ series: s, signals, minimum }) => {
        const inside = signals.filter((x) => Date.parse(x.candle) / 1000 >= s.t[0]), one = inside.find((x) => x.key === key) ?? inside.find((x) => x.current && valid(x)) ?? inside.find((x) => x.current && doubtful(x)) ?? null, now = inside.some((x) => x.current && valid(x)), waits = inside.filter((x) => x.current && doubtful(x)).length;
        return (
          <div className="grid items-start gap-5 xl:grid-cols-[minmax(0,1fr)_372px]">
            <div className="grid min-w-0 gap-5">
              <section className="panel">
                <div className="flex flex-wrap items-center gap-x-6 gap-y-3 px-5 pt-4">
                  <p className="text-[16px]"><b className="font-semibold"><ConditionMark c={s.row.condition} /></b><span className="ml-3 text-soft">{now ? "Señal vigente" : waits ? `Sin señal vigente. ${waits} ${waits === 1 ? "registrada, no verificada" : "registradas, no verificadas"} ahora` : "Sin señal confirmada nueva"}</span></p>
                  <div className="ml-auto flex flex-wrap gap-2">{(Object.keys(NAMES) as (keyof Layers)[]).map((k) => <button key={k} type="button" className="toggle" aria-pressed={layers[k]} onClick={() => setLayers({ ...layers, [k]: !layers[k] })}>{NAMES[k]}</button>)}<Seg items={Object.keys(RANGES) as Range[]} value={range} set={setRange} label="Rango" /></div>
                </div>
                <div className="h-[clamp(580px,70vh,760px)] px-2 pt-3">{past.kind === "ok" && past.book ? <PriceChart past={past} book={past.book} series={s} signals={inside} layers={layers} range={range} selected={one} onSelect={setKey} label={`Velas, zonas y señales de ${s.pair}`} /> : <p className="grid h-full place-items-center text-mut" role="status">{past.kind === "error" ? "Sin conexión" : "Cargando…"}</p>}</div>
                <div className="flex flex-wrap gap-x-5 gap-y-1 border-t border-line px-5 py-3 text-[13.5px] text-soft">
                  <DataNote r={s.row} />{layers.trend ? <span className="flex flex-wrap items-center gap-x-4">Condición de cada vela:{(["rising", "ranging", "indeterminate", "falling"] as const).map((c) => <span key={c} className="inline-flex items-center gap-1.5"><i className="size-2.5 rounded-sm" style={{ background: `var(--${{ rising: "up", ranging: "side", indeterminate: "none", falling: "down" }[c]})` }} />{CONDITION[c]}</span>)}</span> : null}</div>
              </section>
              <section className="panel"><h2 className="title px-5 pt-4">Señales de este gráfico</h2>
                {inside.length === 0 ? <p className="note px-5 pb-5 pt-2">Sin señal confirmada en este periodo.</p> : (
                  <div className="scroll mt-2 max-h-[330px]"><table className="w-full min-w-[620px] text-left text-[14px]"><thead className="sticky top-0 bg-panel text-[13px] text-mut"><tr>{["Lado", "Publicada (Costa Rica)", "Cierre", "Volumen", "Estado y verificación"].map((h) => <th key={h} className="border-b border-line px-5 py-2 font-medium">{h}</th>)}</tr></thead>
                    <tbody>{inside.map((x) => <tr key={x.key} className={clsx("border-b border-line last:border-0", x.key === one?.key ? "bg-raise" : "hover:bg-raise/50")}><td className="px-5"><button type="button" onClick={() => setKey(x.key)} aria-pressed={x.key === one?.key} className="min-h-10"><SideMark side={x.side} doubt={doubtful(x)} /></button></td><td className="px-5 text-soft">{when(x.published_at)}{x.current && valid(x) ? <b className="ml-2 font-semibold text-ink">vigente</b> : null}{drawable(x) ? null : <span className="ml-2 text-warn">fuera del gráfico</span>}</td><td className="px-5">{price(x.close)}</td><td className="px-5">{ratio(x.volume_ratio)}</td><td className="px-5 py-1"><Tags s={x} /><Missing s={x} /></td></tr>)}</tbody></table></div>)}</section>
            </div>
            {one ? <Why s={one} need={minimum} className="xl:sticky xl:top-[76px] xl:max-h-[calc(100vh-92px)] xl:overflow-auto" /> : <None s={s} any={inside.length > 0} need={minimum} />}
          </div>);
      }}</Wait>
    </Page>
  );
}
