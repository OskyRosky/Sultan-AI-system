"use client";

import clsx from "clsx";
import { Activity, ArrowDown, ArrowUp, Grid2x2, Search, SlidersHorizontal, Table2, X } from "lucide-react";
import Link from "next/link";
import * as React from "react";
import { exact } from "@/lib/candles";
import type { Quote, Quotes, Shift } from "@/lib/contract";
import { amount, base, percent, seconds, signOf, when } from "@/lib/format";
import { called, NAME, pageOf, write } from "@/lib/market";
import { type Color, COLORS, ordered, shiftOf, type Sort, SORTS, STATES, usable, type View } from "@/lib/quotes";
import { unsure, useKept } from "../bits";
import { mix, Spark, TOP } from "../market/map";
import { useQuery } from "../market/market";
import { TechnicalTable } from "../technical-table";
import { type Lives, useLives } from "./use-quotes";

/** Market with real prices: the map and the table that were approved, only with what the prices say, and a third view with the measures of Build. Neither condition, zones, signals nor volume against its mean. */
const COLOR: Record<Color, string> = { cambio24: "Cambio 24 h", cambio7: "Cambio 7 días", cambio30: "Cambio 30 días" }, CUT = "repeating-linear-gradient(135deg, var(--raise) 0 7px, var(--panel) 7px 14px)";
const place = (m: string) => (m === "perpetual" ? "Perpetuo" : "Spot");
const SAY = { current: "Al día", waiting: "Falta confirmar", old: "Atrasado", "no data": "Sin vela confirmada", clock: "Reloj atrasado" } as const;

/** The address is the one of Market. What belongs to the demonstration is not used, and it is kept. */
export function useView(): [View, (c: Partial<View>) => void, string] {
  const [x, set] = useQuery();
  const view: View = { vista: x.vista, marco: x.marco, color: (COLORS as readonly string[]).includes(x.color) ? (x.color as Color) : "cambio24", orden: (SORTS as readonly string[]).includes(x.orden) ? (x.orden as Sort) : "activo", dir: x.dir, buscar: x.buscar, datos: x.datos };
  return [view, set, write(x)];
}

export function RealMarket({ d }: { d: Quotes }) {
  const [x, set, back] = useView(), map = x.vista === "mapa", n = Number(!!x.buscar) + Number(!!x.datos), [open, setOpen] = React.useState(n > 0), show = open || !map || n > 0, lives = useLives(!d.clock), list = ordered(d.quotes, x, called), clear = () => set({ buscar: "", datos: "" });
  const Pick = ({ name, value, options, take }: { name: string; value: string; options: Record<string, string>; take: (v: string) => void }) => <label className={clsx("inline-flex min-h-9 items-center gap-2 rounded-lg border pl-3 text-[14px]", value && name !== "Color" ? "border-accent" : "border-line")}><span className="text-mut">{name}</span><select value={value} onChange={(e) => take(e.target.value)} className="min-h-9 cursor-pointer rounded-lg bg-panel pr-2 font-medium">{Object.entries(options).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>;
  return (
    <section className="panel flex min-w-0 flex-col py-5" aria-label="Mercado" data-real>
      <div className="flex flex-wrap items-center gap-x-3 gap-y-2.5 px-5">
        <h2 className="title mr-1">Mercado</h2>
        <div className="seg" role="group" aria-label="Vista">{([["mapa", "Mapa", Grid2x2], ["tabla", "Tabla", Table2], ["tecnica", "Técnica", Activity]] as const).map(([k, name, Icon]) => <button key={k} type="button" aria-pressed={x.vista === k} onClick={() => set({ vista: k })} className="inline-flex items-center gap-2"><Icon className="size-4" aria-hidden />{name}</button>)}</div>
        <div className="seg" role="group" aria-label="Temporalidad">{(["4h", "1d"] as const).map((t) => <button key={t} type="button" aria-pressed={t === x.marco} onClick={() => set({ marco: t })}>{t === "4h" ? "4 horas" : "1 día"}</button>)}</div>
        {map ? Pick({ name: "Color", value: x.color, options: COLOR, take: (v) => set({ color: v as Color }) }) : null}
        <span className="ml-auto flex items-center gap-3"><span className="text-[14px] text-soft" role="status" data-count>{list.length} de {d.quotes.length}</span>
          {map ? <button type="button" className="toggle min-h-9" aria-expanded={show} aria-pressed={show} onClick={() => { if (n) clear(); setOpen(!show); }}><SlidersHorizontal className="size-4" aria-hidden />Filtros</button> : null}</span>
      </div>
      {show ? (
        <div className="mt-3 flex flex-wrap items-center gap-2.5 px-5">
          <label className={clsx("flex min-h-9 items-center gap-2 rounded-lg border px-3", x.buscar ? "border-accent" : "border-line")}><Search className="size-4 text-mut" aria-hidden /><input value={x.buscar} onChange={(e) => set({ buscar: e.target.value.slice(0, 40) })} placeholder="Buscar: BTC o Bitcoin" aria-label="Buscar activo por nombre o símbolo" className="w-[168px] bg-transparent text-[14px] outline-none placeholder:text-mut" /></label>
          {Pick({ name: "Datos", value: x.datos, options: STATES, take: (v) => set({ datos: v as View["datos"] }) })}
          {n ? <button type="button" onClick={clear} className="inline-flex min-h-9 items-center gap-1.5 rounded-lg px-2 text-[14px] text-accent hover:bg-raise"><X className="size-4" aria-hidden />Quitar filtros</button> : null}
        </div>) : null}
      {list.length === 0 ? <div className="grid min-h-[260px] flex-1 place-items-center px-5 text-center"><div><p className="text-soft">Ningún activo cumple esos filtros.</p><button type="button" onClick={clear} className="mt-3 min-h-9 rounded-lg bg-ink px-4 font-medium text-bg">Ver los {d.quotes.length}</button></div></div>
        : map ? <div className="flex flex-1 flex-col px-5"><ul className={clsx("mt-4 grid flex-1 grid-cols-2 content-start gap-2 sm:grid-cols-4 lg:grid-cols-5 xl:grid-cols-6 min-[112rem]:grid-cols-8", list.length === d.quotes.length ? "auto-rows-fr" : "auto-rows-[128px]")}>{list.map((q) => <li key={q.pair} data-tile={q.pair}><Tile q={q} color={x.color} back={back} lives={lives} /></li>)}</ul><Key color={x.color} tf={x.marco} lives={lives} /></div>
        : x.vista === "tecnica" ? <TechnicalTable d={d} x={x} set={set} back={back} />
        : <><Table list={list} x={x} set={set} back={back} lives={lives} /><p className="note px-5 pt-3.5">Cierres, cambios y volumen: solo velas confirmadas de {x.marco === "4h" ? "4 horas" : "1 día"}. Cada cambio va de un cierre a otro, a la hora exacta. El volumen suma las 24 horas, los 7 o los 30 días que terminan en ese cierre, y solo si están todas sus velas. El precio actual va aparte y no entra en ninguna cuenta. El orden solo ordena: no recomienda nada.</p></>}
    </section>
  );
}

const none = (m: Shift) => (m.why === "history" ? "Sin historia" : m.why === "unconfirmed" ? "Sin confirmar" : "Sin referencia");
export function Moved({ m, on }: { m: Shift | null; on: boolean }) {
  if (!m) return <span className="text-mut" data-none>—</span>;
  if (m.value === null) return <span className="text-[13px] text-mut" title={m.why === "history" ? "La serie empieza después" : m.why === "unconfirmed" ? `La vela que cerró el ${when(m.from)} no está confirmada` : `No está la vela que cerró el ${when(m.from)}`}>{none(m)}</span>;
  return <span title={`Contra ${exact(m.against)}, el cierre del ${when(m.from, true)}`} className={clsx(on && ["text-down", "", "text-up"][signOf(m.value) + 1], on && "font-medium")}>{percent(m.value)}</span>;
}

function Tile({ q, color, back, lives }: { q: Quote; color: Color; back: string; lives: Lives }) {
  const kept = useKept(), on = usable(q) && !kept.lost, m = shiftOf(q, color), v = m?.value ?? null, name = base(q.pair), now = lives.of(q.pair);
  const paint = !on ? CUT : v === null ? "var(--raise)" : mix(v >= 0 ? "var(--up)" : "var(--down)", 9 + Math.min(1, Math.abs(v) / TOP[color]!) * 37);
  return (
    <Link href={pageOf(q.pair, back)} title={`Abrir ${name}. ${place(q.market)}. ${SAY[q.state]}. Última vela confirmada: ${when(q.closeTime, true)}`} className="flex h-full min-h-[122px] flex-col rounded-lg px-3 py-2.5 hover:outline hover:outline-2 hover:outline-[var(--soft)]" style={{ background: paint }}>
      <span className="flex items-baseline justify-between gap-2"><b className="text-[15px] font-semibold">{name}</b>{q.market === "perpetual" ? <span className="text-[12px] text-soft">Perpetuo</span> : null}</span>
      {!usable(q) ? <span className="mt-1 block text-[13px] text-soft">{SAY[q.state]}{q.state === "old" && q.behind ? `: faltan ${q.behind}` : ""}<span className="block text-[12.5px] text-mut" data-last>Última vela: {when(q.closeTime)}</span></span>
        : kept.lost ? <span className="mt-1 block text-[13px] text-soft">Sin conexión</span>
        : !m ? <span className="mt-1 block text-[13px] text-soft" data-none>Calculando…</span> : v === null ? <span className="mt-1 block text-[13px] text-soft">{none(m)}</span> : <span className="block text-[17px] font-semibold leading-6" data-change>{percent(v)}</span>}
      {on && q.figures ? <Spark of={q.figures.spark} /> : <span className="flex-1" />}
      <span className={clsx("mt-auto block break-words text-[13px]", on ? "text-ink" : "text-mut")} data-close={q.close ?? ""}>{kept.lost || q.state === "clock" ? "—" : exact(q.close)}</span>
      <span className={clsx("block break-words text-[12px] tracking-[-0.01em]", now && !now.dim ? "text-accent" : "text-mut")} data-now={now?.c ?? ""} title={now ? `Provisional · vela en formación. ${place(q.market)}. Binance, ${seconds(now.at)}` : "Precio actual no disponible"}>{now ? <>Ahora {exact(now.c)}</> : lives.waiting ? "…" : "Ahora: no disponible"}</span>
    </Link>
  );
}

function Key({ color, tf, lives }: { color: Color; tf: "4h" | "1d"; lives: Lives }) {
  const Box = ({ bg, children }: { bg: string; children: React.ReactNode }) => <span className="inline-flex items-center gap-2"><i className="size-3 rounded-sm border border-line" style={{ background: bg }} />{children}</span>;
  return (
    <p className="mt-3.5 flex flex-wrap gap-x-5 gap-y-1 text-[13.5px] text-soft">
      <Box bg={mix("var(--up)", 40)}>Sube</Box><Box bg={mix("var(--down)", 40)}>Baja</Box><span className="text-mut">Más fuerte cuanto más cambió, hasta {TOP[color]}%</span><Box bg="repeating-linear-gradient(135deg, var(--raise) 0 3px, var(--panel) 3px 6px)">Atrasado o sin dato</Box><span className="text-mut">Línea: cierres de los últimos {tf === "4h" ? "7" : "30"} días</span>
      <Provisional lives={lives} /></p>
  );
}
/** The words of the contract, once for all of them: what it is, whose, and when it was answered. */
function Provisional({ lives }: { lives: Lives }) {
  const { first, last } = lives;
  return <span data-live={lives.some ? "on" : lives.waiting ? "waiting" : "off"}><b className="font-medium text-accent">Ahora</b>: {lives.some ? <>precio provisional · vela en formación. Binance, {seconds(first!)}{seconds(last!) === seconds(first!) ? "" : ` a ${seconds(last!)}`}</> : lives.waiting ? "pidiendo el precio actual…" : "precio actual no disponible"}</span>;
}

const HEAD: { group: string; cols: [Sort | null, string, string?][] }[] = [
  { group: "", cols: [["activo", "Activo"]] },
  { group: "Último cierre confirmado", cols: [["precio", "Cierre"], ["cambio24", "24 h"], ["cambio7", "7 días"], ["cambio30", "30 días"]] },
  { group: "Volumen en USDT, hasta ese cierre", cols: [["volumen", "Vol. 24 h", "De las 24 horas anteriores al último cierre confirmado"], ["volumen7", "Vol. 7 días", "De los 7 días anteriores al último cierre confirmado"], ["volumen30", "Vol. 30 días", "De los 30 días anteriores al último cierre confirmado"]] },
  { group: "Provisional · vela en formación", cols: [[null, "Precio actual"]] },
  { group: "", cols: [["datos", "Datos", "Ordena de al día a más atrasado"]] },
];
const EDGE = "border-l border-line";
function Table({ list, x, set, back, lives }: { list: Quote[]; x: View; set: (c: Partial<View>) => void; back: string; lives: Lives }) {
  const by = (k: Sort) => set(x.orden === k ? { dir: x.dir === "asc" ? "desc" : "asc" } : { orden: k, dir: k === "activo" || k === "datos" ? "asc" : "desc" }), kept = useKept(), doubt = unsure(kept);
  return (
    <div className="scroll mt-4 max-h-[max(460px,calc(100vh-190px))] border-t border-line" tabIndex={0} role="region" aria-label="Tabla del mercado">
      <table className="w-full min-w-[1120px] border-separate border-spacing-0 text-left text-[14px]">
        <thead className="sticky top-0 z-20 bg-panel text-[13px]">
          <tr>{HEAD.map((h, i) => <th key={i} colSpan={h.cols.length} scope="colgroup" className={clsx("px-2.5 pt-2.5 font-medium", h.cols[0][0] === null ? "text-accent" : "text-mut", i === 0 ? "sticky left-0 z-10 bg-panel" : EDGE)}>{h.group}</th>)}</tr>
          <tr>{HEAD.flatMap((h, i) => h.cols.map(([k, name, note], j) => { const on = k !== null && x.orden === k, Icon = x.dir === "asc" ? ArrowUp : ArrowDown; return (
            <th key={name} scope="col" aria-sort={k === null ? undefined : on ? (x.dir === "asc" ? "ascending" : "descending") : "none"} className={clsx("border-b border-line px-1 pb-1.5 font-medium", i === 0 ? "sticky left-0 z-10 bg-panel" : j === 0 && EDGE)}>
              {k === null ? <span className="px-1.5 text-soft">{name}</span> : <button type="button" onClick={() => by(k)} title={note} className={clsx("inline-flex min-h-8 items-center gap-1 whitespace-nowrap rounded-md px-1.5 hover:bg-raise", on ? "text-ink" : "text-soft")}>{name}{on ? <Icon className="size-3.5" aria-hidden /> : null}</button>}</th>); }))}</tr>
        </thead>
        <tbody>{list.map((q) => { const on = usable(q) && !kept.lost, name = base(q.pair), now = lives.of(q.pair), cell = clsx("whitespace-nowrap border-b border-line px-2.5 py-2", !on && "text-mut"); return (
          <tr key={q.pair} data-row={q.pair} data-state={q.state} className="group">
            <th scope="row" className="sticky left-0 z-10 border-b border-line bg-panel px-2.5 py-2 text-left font-normal group-hover:bg-raise"><Link href={pageOf(q.pair, back)} title={`Abrir ${name}`} className="block whitespace-nowrap rounded underline-offset-4 hover:underline"><b className="text-[15px] font-semibold">{name}</b><span className="text-mut">/USDT</span><span className="block text-[12.5px] text-mut">{NAME[name] ? `${NAME[name]}, ` : ""}{place(q.market)}</span></Link></th>
            <td className={clsx(cell, EDGE)} title={q.closeTime ? `Cerró el ${when(q.closeTime, true)}` : undefined} data-close={q.close ?? ""}><span className={clsx(on && "font-medium")}>{kept.lost || q.state === "clock" ? "—" : exact(q.close)}</span></td>
            {COLORS.map((c) => <td key={c} className={cell}>{kept.lost ? "—" : q.figures || !usable(q) ? <Moved m={shiftOf(q, c)} on={on} /> : <span className="text-[13px] text-mut" data-none>Calculando…</span>}</td>)}
            <td className={clsx(cell, EDGE)} title={q.figures?.day ? `${exact(q.figures.day.usdt)} USDT. ${exact(q.figures.day.base)} ${name}` : undefined} data-volume={q.figures?.day?.usdt ?? ""}>{kept.lost ? "—" : q.figures ? (q.figures.day ? amount(Number(q.figures.day.usdt)) : <span className="text-[13px] text-mut">Faltan velas</span>) : "—"}</td>
            {(["week", "month"] as const).map((k) => { const v = q.figures?.[k]; return <td key={k} className={cell} title={v?.usdt ? `${exact(v.usdt)} USDT. ${exact(v.base)} ${name}` : undefined} data-traded={k} data-sum={v?.usdt ?? ""}>{kept.lost || !v ? "—" : v.usdt ? amount(Number(v.usdt)) : <span className="text-[13px] text-mut">{v.missing === 1 ? "Falta 1 vela" : `Faltan ${v.missing} velas`}</span>}</td>; })}
            <td className={clsx(cell, EDGE)} data-now={now?.c ?? ""}>{now ? <><span className={clsx("font-medium", now.dim ? "text-mut" : "text-accent")}>{exact(now.c)}</span><span className="block text-[12.5px] text-mut">{place(q.market)}, {seconds(now.at)}</span></> : <span className="text-[13px] text-mut">{lives.waiting ? "…" : "No disponible"}</span>}</td>
            <td className={clsx("border-b border-line px-2.5 py-2", EDGE)}><b className={clsx("text-[13.5px] font-semibold", doubt ? "text-warn" : q.state === "current" ? "text-up" : q.state === "waiting" ? "text-warn" : "text-down")}>{doubt ?? SAY[q.state]}</b><span className="block text-[12.5px] leading-[1.35] text-mut">{when(q.closeTime)}{q.state === "waiting" ? `. Falta la del ${when(q.lastClosed)}` : q.state === "old" && q.behind ? `. Faltan ${q.behind} velas` : ""}{q.disputed ? `. ${q.disputed} en disputa` : ""}</span></td>
          </tr>); })}</tbody>
      </table>
    </div>
  );
}
