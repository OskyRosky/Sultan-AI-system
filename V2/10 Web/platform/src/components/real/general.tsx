"use client";

import clsx from "clsx";
import * as React from "react";
import type { Quotes } from "@/lib/contract";
import { when } from "@/lib/format";
import { Blank, Off, Page, unsure, useKept, Wait } from "../bits";
import { RealMarket, useView } from "./market";
import { useQuotes } from "./use-quotes";

const NOT = "Sin conectar. Se mostrará cuando se autorice.";

/** General in the operational view. Real prices, and what is not connected says so: no figure takes its place. */
export function RealGeneral() {
  const [x] = useView(), got = useQuotes(x.marco);
  return <Page title="General"><Wait from={got} className="min-h-[640px]">{(d) => <Body d={d} table={x.vista === "tabla"} />}</Wait></Page>;
}

function Body({ d, table }: { d: Quotes; table: boolean }) {
  const doubt = unsure(useKept()), sum = (k: "total" | "current" | "waiting" | "old" | "none") => d.series.reduce((n, s) => n + s[k], 0), waits = sum("waiting"), late = sum("old") + sum("none");
  const upTo = d.quotes.flatMap((q) => (q.closeTime ? [q.closeTime] : [])).sort().at(-1) ?? null, later = d.quotes.filter((q) => q.state === "waiting"), next = later[0]?.lastClosed ?? null;
  const kpi: [string, React.ReactNode, React.ReactNode][] = [
    ["Series al día", doubt ? <span className="text-[17px] text-warn">{doubt}</span> : <>{sum("current")}<small className="text-[17px] font-medium text-mut"> de {sum("total")}</small></>, doubt ? "No se sabe si siguen al día" : <>{waits ? <span className="block">{waits} {waits === 1 ? "espera" : "esperan"} la próxima descarga</span> : null}{late ? <span className="block text-warn">{late} {late === 1 ? "atrasada" : "atrasadas"}</span> : null}{!waits && !late ? `${d.quotes.length} activos en 4 horas y 1 día` : null}</>],
    ["Última descarga", d.brought.lastSuccess ? <span className={clsx("text-[21px]", d.brought.lastStatus === "failed" && "text-warn")}>{when(d.brought.lastSuccess)}</span> : null, !d.clock ? <span className="text-warn">El reloj va por detrás de ella</span> : d.brought.lastStatus === "failed" ? <span className="text-warn">Hubo otra después, y falló</span> : d.brought.lastSuccess ? "Terminó bien" : "No consta ninguna"],
    ["Señales vigentes", null, NOT], ["Posiciones abiertas", null, "No hay gestión de posiciones"], ["Profit & Loss", null, "No hay operaciones que medir"],
  ];
  return (
    <div data-real-general>
      <dl className="panel grid grid-cols-2 md:grid-cols-3 xl:grid-cols-5">{kpi.map(([name, value, more], i) => (
        <div key={name} data-kpi={name} className={clsx("border-line px-5 py-4", i < 4 ? "max-xl:border-b xl:border-r" : "max-md:col-span-2")}><dt className="text-[14px] text-soft">{name}</dt><dd className="mt-1 text-[28px] font-semibold leading-9">{value ?? <span className="align-middle text-[15px] font-normal"><Off /></span>}</dd><dd className="note">{more}</dd></div>))}</dl>
      <p className="mt-4 text-[14px] text-soft" data-upto>Cierres confirmados de {d.timeframe === "4h" ? "4 horas" : "1 día"} hasta el <b className="font-medium text-ink">{when(upTo, true)}</b>.{next && !doubt ? <span className="text-warn"> {later.length === d.quotes.length ? "Falta" : `En ${later.length} ${later.length === 1 ? "activo" : "activos"} falta`} confirmar la vela que cerró el {when(next)}.</span> : null} {d.ready < d.due ? <span className="text-mut" role="status">Calculando cambios: {d.ready} de {d.due}.</span> : null}</p>
      <div className={clsx("mt-4 grid gap-5", !table && "xl:grid-cols-[minmax(0,1fr)_320px]")}>
        <RealMarket d={d} />
        <div className={clsx("grid content-start gap-5 max-xl:grid-cols-2 max-md:grid-cols-1", table && "xl:grid-cols-3")}>
          <section className="panel p-5"><h2 className="title">Condición del mercado</h2><Blank className="min-h-[120px]" title="Sin conectar" why="Condición y zonas las calcula el motor. Aquí solo hay precios." /></section>
          <section className="panel p-5"><h2 className="title">Señales</h2><Blank className="min-h-[120px]" title="Sin conectar" why="Se mostrarán cuando se autoricen." /></section>
          <section className="panel p-5"><h2 className="title">Fear &amp; Greed</h2><div className="mt-3"><Off /><p className="note mt-1.5">Falta una fuente validada y autorizada.</p></div></section>
        </div>
      </div>
    </div>
  );
}
