"use client";

import clsx from "clsx";
import { ArrowDown, ArrowUp } from "lucide-react";
import Link from "next/link";
import * as React from "react";
import type { MarketAsset, MarketSide, Move, Zone } from "@/lib/contract";
import { base, DATA, percent, price, ratio, signOf, UNREAD, when } from "@/lib/format";
import { doubtful, fresh, NAME, pageOf, type Query, type Sort, write } from "@/lib/market";
import { ConditionMark, Missing, SideMark, Tags } from "../bits";

const HEAD: { group: string; cols: [Sort, string, string?][] }[] = [
  { group: "", cols: [["activo", "Activo"]] },
  { group: "Movimiento del precio", cols: [["precio", "Cierre"], ["cambio24", "24 h"], ["cambio7", "7 días"], ["cambio30", "30 días"]] },
  { group: "Condición técnica", cols: [["condicion4h", "4 horas"], ["condicion1d", "1 día"]] },
  { group: "", cols: [["volumen", "Volumen", "Contra la media de las 20 velas anteriores"]] },
  { group: "Zonas más cercanas", cols: [["soporte", "Soporte", "Ordena por distancia al cierre"], ["resistencia", "Resistencia", "Ordena por distancia al cierre"]] },
  { group: "", cols: [["senal", "Señal", "Ordena por la fecha de la señal vigente. Una no verificada ahora no cuenta como vigente"]] },
  { group: "", cols: [["datos", "Datos", "Ordena de al día a más atrasado"]] },
];
const EDGE = "border-l border-line";

export function MarketTable({ list, x, set }: { list: MarketAsset[]; x: Query; set: (c: Partial<Query>) => void }) {
  const by = (k: Sort) => set(x.orden === k ? { dir: x.dir === "asc" ? "desc" : "asc" } : { orden: k, dir: k === "activo" || k === "soporte" || k === "resistencia" || k === "datos" ? "asc" : "desc" });
  return (
    <div className="scroll mt-4 max-h-[max(460px,calc(100vh-190px))] border-t border-line" tabIndex={0} role="region" aria-label="Tabla del mercado">
      <table className="w-full min-w-[1180px] border-separate border-spacing-0 text-left text-[13.5px] min-[112rem]:text-[14px]">
        <thead className="sticky top-0 z-20 bg-panel text-[13px]">
          <tr>{HEAD.map((h, i) => <th key={i} colSpan={h.cols.length} scope="colgroup" className={clsx("px-2.5 pt-2.5 font-medium text-mut", i === 0 ? "sticky left-0 z-10 bg-panel" : EDGE)}>{h.group}</th>)}</tr>
          <tr>{HEAD.flatMap((h, i) => h.cols.map(([k, name, note], j) => { const on = x.orden === k, Icon = x.dir === "asc" ? ArrowUp : ArrowDown; return (
            <th key={k} scope="col" aria-sort={on ? (x.dir === "asc" ? "ascending" : "descending") : "none"} className={clsx("border-b border-line px-1 pb-1.5 font-medium", i === 0 ? "sticky left-0 z-10 bg-panel" : j === 0 && EDGE)}>
              <button type="button" onClick={() => by(k)} title={note} className={clsx("inline-flex min-h-8 items-center gap-1 whitespace-nowrap rounded-md px-1.5 hover:bg-raise", on ? "text-ink" : "text-soft")}>{name}{on ? <Icon className="size-3.5" aria-hidden /> : null}</button></th>); }))}</tr>
        </thead>
        <tbody>{list.map((a) => <Row key={a.pair} a={a} x={x} />)}</tbody>
      </table>
    </div>
  );
}

function Row({ a, x }: { a: MarketAsset; x: Query }) {
  const s = a.sides[x.marco], on = fresh(s), name = base(a.pair), here = `activo=${a.pair}&marco=${x.marco}`, old = on ? undefined : `De la vela que cerró el ${when(s.closedAt)}`;
  const Cell = ({ children, edge, wide }: { children: React.ReactNode; edge?: boolean; wide?: boolean }) => <td className={clsx("border-b border-line px-2.5 py-2", edge && EDGE, !wide && "whitespace-nowrap", !on && "text-mut")} title={old}>{children}</td>;
  return (
    <tr data-row={a.pair} data-state={s.state} className="group">
      <th scope="row" className="sticky left-0 z-10 border-b border-line bg-panel px-2.5 py-2 text-left font-normal group-hover:bg-raise"><Link href={pageOf(a.pair, write(x))} title={`Abrir ${name}`} className="block whitespace-nowrap rounded underline-offset-4 hover:underline"><b className="text-[15px] font-semibold">{name}</b><span className="text-mut">/USDT</span><span className="block text-[12.5px] text-mut">{NAME[name] ?? ""}{a.contract === "perpetual" ? ", perpetuo" : ""}</span></Link></th>
      <Cell edge><span className={clsx(on && "font-medium")}>{price(s.close)}</span></Cell>
      {([s.moves.d1, s.moves.d7, s.moves.d30] as const).map((m, i) => <Cell key={i}><Change m={m} on={on} /></Cell>)}
      {(["4h", "1d"] as const).map((t, i) => <Kind key={t} s={a.sides[t]} edge={i === 0} />)}
      <Cell edge>{s.volumeRatio === null ? "—" : <><span className={clsx(on && s.volumeHigh && "font-semibold")}>{ratio(s.volumeRatio)}</span>{on && s.volumeHigh ? <span className="block text-[12.5px] text-soft">Alto</span> : null}</>}</Cell>
      <Cell edge><Place z={s.support} s={s} /></Cell><Cell><Place z={s.resistance} s={s} /></Cell>
      <td className={clsx("min-w-[316px] border-b border-line px-2.5 py-2", EDGE)}><Link href={`/senales?${here}`} title={`Ver señales y motores de ${name}`} className="block rounded hover:underline">{s.signals.length ? <span className="grid gap-1.5">{s.signals.map((g) => <span key={g.key} className="flex flex-wrap items-center gap-x-2.5 gap-y-1"><SideMark side={g.side} doubt={doubtful(g)} /><span className="whitespace-nowrap"><Tags s={g} /></span><Missing s={g} className="basis-full" /></span>)}</span> : <span className="text-[13.5px] text-mut">{s.state === "old, only its date" ? "—" : "Sin señal confirmada en 5 días"}</span>}</Link></td>
      <td className={clsx("border-b border-line px-2.5 py-2", EDGE)}><Fresh s={s} /></td>
    </tr>
  );
}

export function Change({ m, on }: { m: Move; on: boolean }) {
  if (m.value === null) return m.why ? <span className="text-[13px] text-mut" title={m.why === "gap" ? `No está la vela que cerró el ${when(m.from)}` : "La serie empieza después"}>{m.why === "gap" ? "Sin referencia" : "Sin historia"}</span> : <>—</>;
  return <span title={`Contra el cierre del ${when(m.from, true)}`} className={clsx(on && ["text-down", "", "text-up"][signOf(m.value) + 1], on && "font-medium")}>{percent(m.value)}</span>;
}
/** The condition of each timeframe, with the state of its own data and not of the other. */
function Kind({ s, edge }: { s: MarketSide; edge: boolean }) {
  const on = fresh(s);
  return <td data-kind={s.timeframe} className={clsx("whitespace-nowrap border-b border-line px-2.5 py-2", edge && EDGE)} title={on ? undefined : `${DATA[s.state]}. Vela del ${when(s.closedAt)}`}>{s.condition ? <span className={clsx(!on && "text-mut")}><ConditionMark c={s.condition} dim={!on} /></span> : <span className="text-[13px] text-mut">{s.enoughHistory === false ? "Menos de 150 velas" : "—"}</span>}</td>;
}
export function Place({ z, s }: { z: Zone | null; s: MarketSide }) {
  if (!z) return <span className="text-[13px] text-mut">{s.close === null ? "—" : "Sin zona cerca"}</span>;
  const long = `${price(z.low)}${price(z.high)}`.length > 19;
  return <><span>{price(z.low)} –{long ? <br /> : " "}{price(z.high)}</span><span className="block text-[12.5px] text-mut">{z.away === 0 ? "El cierre está dentro" : `${Math.abs(z.away).toFixed(1)}% ${z.away < 0 ? "abajo" : "arriba"}`}</span></>;
}
function Fresh({ s }: { s: MarketSide }) {
  const on = fresh(s), tone = on ? "text-up" : s.state.startsWith("old") ? "text-down" : "text-warn";
  const more = s.state === "waiting" ? `Falta la del ${when(s.nextAt)}` : s.state === "old" ? `Faltan ${s.behind} velas` : s.reason ? UNREAD[s.reason] : null;
  return <span className="block min-w-[118px]"><b className={clsx("text-[13.5px] font-semibold", tone)}>{DATA[s.state]}</b><span className="block text-[12.5px] leading-[1.35] text-mut">{when(s.closedAt)}{more ? `. ${more[0].toUpperCase()}${more.slice(1)}` : ""}</span></span>;
}
