"use client";

import clsx from "clsx";
import { Activity, Grid2x2, Search, SlidersHorizontal, Table2, X } from "lucide-react";
import { useSearchParams } from "next/navigation";
import * as React from "react";
import type { MarketAsset } from "@/lib/contract";
import { called, FILTER, filtered, listed, type Query, read, write } from "@/lib/market";
import { type Sort, SORTS } from "@/lib/quotes";
import { DemoTechnical } from "../technical-table";
import { Legend, MarketMap } from "./map";
import { MarketTable } from "./table";

/** View, timeframe, filters and order live in the address: it can be reopened, and the way back from an asset finds everything as it was. */
export function useQuery(): [Query, (c: Partial<Query>) => void] {
  const q = useSearchParams(), x = React.useMemo(() => read(q), [q]);
  const set = React.useCallback((c: Partial<Query>) => { const now = write({ ...read(new URLSearchParams(location.search)), ...c }); history.replaceState(null, "", now ? `?${now}` : location.pathname); }, []);
  return [x, set];
}

const COLOR = { cambio24: "Cambio 24 h", cambio7: "Cambio 7 días", cambio30: "Cambio 30 días", condicion: "Condición", volumen: "Volumen" } as const;
const LABEL = { condicion: "Condición", senal: "Señal", volumen: "Volumen", datos: "Datos" } as const;

const Pick = ({ name, value, options, set }: { name: string; value: string; options: Record<string, string>; set: (v: string) => void }) => (
  <label className={clsx("inline-flex min-h-9 items-center gap-2 rounded-lg border pl-3 text-[14px]", value && name !== "Color" ? "border-accent" : "border-line")}><span className="text-mut">{name}</span>
    <select value={value} onChange={(e) => set(e.target.value)} className="min-h-9 cursor-pointer rounded-lg bg-panel pr-2 font-medium">{Object.entries(options).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
);

export function Market({ all, minimum, x, set }: { all: MarketAsset[]; minimum: number | null; x: Query; set: (c: Partial<Query>) => void }) {
  const map = x.vista === "mapa", n = filtered(x), [open, setOpen] = React.useState(n > 0), show = open || !map || n > 0;
  const tech = x.vista === "tecnica", list = React.useMemo(() => (tech ? all.filter((a) => called(a.pair, x.buscar)) : listed(all, x)), [all, x, tech]), back = write(x);
  const clear = () => set({ buscar: "", condicion: "", senal: "", volumen: "", datos: "" });
  return (
    <section className="panel flex min-w-0 flex-col py-5" aria-label="Mercado">
      <div className="flex flex-wrap items-center gap-x-3 gap-y-2.5 px-5">
        <h2 className="title mr-1">Mercado</h2>
        <div className="seg" role="group" aria-label="Vista">{([["mapa", "Mapa", Grid2x2], ["tabla", "Tabla", Table2], ["tecnica", "Técnica", Activity]] as const).map(([k, name, Icon]) => <button key={k} type="button" aria-pressed={x.vista === k} onClick={() => set({ vista: k })} className="inline-flex items-center gap-2"><Icon className="size-4" aria-hidden />{name}</button>)}</div>
        <div className="seg" role="group" aria-label="Temporalidad">{(["4h", "1d"] as const).map((t) => <button key={t} type="button" aria-pressed={t === x.marco} onClick={() => set({ marco: t })}>{t === "4h" ? "4 horas" : "1 día"}</button>)}</div>
        {map ? <Pick name="Color" value={x.color} options={COLOR} set={(v) => set({ color: v as Query["color"] })} /> : null}
        <span className="ml-auto flex items-center gap-3"><span className="text-[14px] text-soft" role="status" data-count>{list.length} de {all.length}</span>
          {map ? <button type="button" className="toggle min-h-9" aria-expanded={show} aria-pressed={show} onClick={() => { if (n) clear(); setOpen(!show); }}><SlidersHorizontal className="size-4" aria-hidden />Filtros</button> : null}</span>
      </div>
      {show ? (
        <div className="mt-3 flex flex-wrap items-center gap-2.5 px-5">
          <label className={clsx("flex min-h-9 items-center gap-2 rounded-lg border px-3", x.buscar ? "border-accent" : "border-line")}><Search className="size-4 text-mut" aria-hidden /><input value={x.buscar} onChange={(e) => set({ buscar: e.target.value.slice(0, 40) })} placeholder="Buscar: BTC o Bitcoin" aria-label="Buscar activo por nombre o símbolo" className="w-[168px] bg-transparent text-[14px] outline-none placeholder:text-mut" /></label>
          {tech ? null : (Object.keys(LABEL) as (keyof typeof LABEL)[]).filter((k) => k !== "volumen" || minimum !== null).map((k) => <Pick key={k} name={LABEL[k]} value={x[k]} options={FILTER[k]} set={(v) => set({ [k]: v } as Partial<Query>)} />)}
          {n ? <button type="button" onClick={clear} className="inline-flex min-h-9 items-center gap-1.5 rounded-lg px-2 text-[14px] text-accent hover:bg-raise"><X className="size-4" aria-hidden />Quitar filtros</button> : null}
        </div>) : null}
      {list.length === 0 ? <div className="grid min-h-[260px] flex-1 place-items-center px-5 text-center"><div><p className="text-soft">Ningún activo cumple esos filtros.</p><button type="button" onClick={clear} className="mt-3 min-h-9 rounded-lg bg-ink px-4 font-medium text-bg">Ver los {all.length}</button></div></div>
        : map ? <div className="flex flex-1 flex-col px-5"><MarketMap whole={list.length === all.length} list={list} tf={x.marco} color={x.color} back={back} /><Legend color={x.color} tf={x.marco} minimum={minimum} /></div>
        : tech ? <DemoTechnical x={{ vista: "tecnica", marco: x.marco, color: "cambio24", orden: (SORTS as readonly string[]).includes(x.orden) ? (x.orden as Sort) : "activo", dir: x.dir, buscar: x.buscar, datos: "" }} set={set} back={back} />
        : <><MarketTable list={list} x={x} set={set} /><p className="note px-5 pt-3.5">Cierre, cambios, volumen, zonas, señal y datos son de la serie de {x.marco === "4h" ? "4 horas" : "1 día"}. El <b className="font-medium text-soft">cambio</b> dice cuánto se movió el precio, entre cierres exactos. La <b className="font-medium text-soft">condición</b> es la de la regla 1.0, y puede no coincidir. El orden solo ordena: no recomienda nada.</p></>}
    </section>
  );
}
