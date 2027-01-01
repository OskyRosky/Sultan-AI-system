"use client";

import clsx from "clsx";
import { ArrowDown, ArrowUp } from "lucide-react";
import Link from "next/link";
import * as React from "react";
import { exact } from "@/lib/candles";
import type { MeasureId, Quote, Quotes, Timeframe } from "@/lib/contract";
import { base, percent, price, when } from "@/lib/format";
import { called, NAME, pageOf } from "@/lib/market";
import { ordered, type Sort, type Tech, techOf, usable, type View } from "@/lib/quotes";
import { FROM } from "@/lib/technical";
import { unsure, useKept } from "./bits";
import { useQuotes } from "./real/use-quotes";
import { Explained, explain, NoMeasures, RuleNote } from "./technical";

const HEAD: readonly { k: Sort; of?: MeasureId; name: string; note: string }[] = [
  { k: "activo", name: "Activo", note: "" }, { k: "precio", name: "Cierre", note: "Último cierre confirmado, en USDT" },
  { k: "rsi", of: "rsi", name: "RSI 14", note: "De 0 a 100" }, { k: "sma20", of: "sma20", name: "Frente a SMA 20", note: "A cuánto está el cierre de su media simple de 20 velas" }, { k: "sma50", of: "sma50", name: "Frente a SMA 50", note: "A cuánto está el cierre de su media simple de 50 velas" },
  { k: "atr", of: "atr", name: "ATR 14", note: "Cuánto se mueve de media en una vela, en % del cierre" }, { k: "max52", of: "high52", name: "Máximo 52 sem.", note: "A cuánto está el cierre de su máximo de 52 semanas" }, { k: "datos", name: "Datos", note: "Ordena de al día a más atrasado" },
];
const SAY = { current: "Al día", waiting: "Falta confirmar", old: "Atrasado", "no data": "Sin vela confirmada", clock: "Reloj atrasado" } as const;

/** The 29, one beside another, by what they measure. It is an order, and recommends nothing: no colour says that one is better. */
export function TechnicalTable({ d, x, set, back }: { d: Quotes; x: View; set: (c: { orden?: Sort; dir?: "asc" | "desc" }) => void; back: string }) {
  const kept = useKept(), doubt = unsure(kept), list = ordered(d.quotes, x, called), off = d.quotes.find((q) => q.figures && q.figures.tech.state !== "ok")?.figures?.tech.state;
  if (off) return <><NoMeasures state={off} className="mt-4 border-t border-line px-5 pt-5" /><Explained /></>;
  const by = (k: Sort) => set(x.orden === k ? { dir: x.dir === "asc" ? "desc" : "asc" } : { orden: k, dir: k === "activo" || k === "datos" ? "asc" : "desc" });
  return (
    <>
      <div className="scroll mt-4 max-h-[max(460px,calc(100vh-190px))] border-t border-line" tabIndex={0} role="region" aria-label="Tabla técnica del mercado" data-technical-table>
        <table className="w-full min-w-[900px] border-separate border-spacing-0 text-left text-[14px]">
          <thead className="sticky top-0 z-20 bg-panel text-[13px]"><tr>{HEAD.map(({ k, name, note }, i) => { const on = x.orden === k, Icon = x.dir === "asc" ? ArrowUp : ArrowDown; return (
            <th key={k} scope="col" aria-sort={on ? (x.dir === "asc" ? "ascending" : "descending") : "none"} className={clsx("border-b border-line px-1 py-1.5 font-medium", i === 0 && "sticky left-0 z-10 bg-panel")}><button type="button" onClick={() => by(k)} title={note || undefined} className={clsx("inline-flex min-h-8 items-center gap-1 whitespace-nowrap rounded-md px-1.5 hover:bg-raise", on ? "text-ink" : "text-soft")}>{name}{on ? <Icon className="size-3.5" aria-hidden /> : null}</button></th>); })}</tr></thead>
          <tbody>{list.map((q) => <Row key={q.pair} q={q} tf={d.timeframe} on={usable(q) && !kept.lost} lost={kept.lost} doubt={doubt} back={back} />)}</tbody>
        </table>
      </div>
      <p className="note px-5 pt-3.5">De la última vela confirmada de {d.timeframe === "4h" ? "4 horas" : "1 día"}. Las calcula Build; los porcentajes dicen a qué distancia está el cierre. El orden solo ordena: no recomienda nada. <RuleNote /> <button type="button" onClick={() => explain("all")} className="text-accent underline-offset-4 hover:underline">Qué mide cada una</button></p>
      <Explained />
    </>
  );
}
function Row({ q, tf, on, lost, doubt, back }: { q: Quote; tf: Timeframe; on: boolean; lost: boolean; doubt: string | null; back: string }) {
  const name = base(q.pair), cell = clsx("whitespace-nowrap border-b border-line px-2.5 py-2", !on && "text-mut");
  return (
    <tr data-row={q.pair} data-state={q.state} className="group">
      <th scope="row" className="sticky left-0 z-10 border-b border-line bg-panel px-2.5 py-2 text-left font-normal group-hover:bg-raise"><Link href={pageOf(q.pair, back)} title={`Abrir ${name}`} className="block whitespace-nowrap rounded underline-offset-4 hover:underline"><b className="text-[15px] font-semibold">{name}</b><span className="text-mut">/USDT</span><span className="block text-[12.5px] text-mut">{NAME[name] ? `${NAME[name]}, ` : ""}{q.market === "perpetual" ? "Perpetuo" : "Spot"}</span></Link></th>
      <td className={cell} data-close={q.close ?? ""}><span className={clsx(on && "font-medium")}>{lost || q.state === "clock" ? "—" : exact(q.close)}</span></td>
      {HEAD.filter((h) => h.of).map(({ k, of }) => { const v = techOf(q, k as Tech), raw = q.figures?.tech.v?.[of!] ?? null; return (
        <td key={k} className={cell} data-tech={k} data-value={raw ?? ""} title={raw === null ? undefined : k === "rsi" ? undefined : k === "max52" ? `El cierre es el ${(raw * 100).toFixed(1)}% de ese máximo` : `${price(raw)} USDT`}>{lost ? "—" : !q.figures ? <span className="text-[13px] text-mut" data-none>{usable(q) ? "Cargando…" : "—"}</span> : v === null ? <span className="text-[13px] text-mut" title={`Empieza en la vela ${FROM[of!][tf].toLocaleString("en-US")} de la serie`}>No disponible</span> : k === "rsi" ? v.toFixed(1) : k === "atr" ? `${v.toFixed(1)}%` : percent(v)}</td>); })}
      <td className="border-b border-line px-2.5 py-2"><b className={clsx("text-[13.5px] font-semibold", doubt ? "text-warn" : q.state === "current" ? "text-up" : q.state === "waiting" ? "text-warn" : "text-down")}>{doubt ?? SAY[q.state]}</b><span className="block text-[12.5px] leading-[1.35] text-mut">{when(q.closeTime)}{q.state === "waiting" ? `. Falta la del ${when(q.lastClosed)}` : q.state === "old" && q.behind ? `. Faltan ${q.behind} velas` : ""}</span></td>
    </tr>
  );
}
/** The same table, in the demonstration: its invented candles, measured by the code of Build. */
export function DemoTechnical({ x, set, back }: { x: View; set: (c: { orden?: Sort; dir?: "asc" | "desc" }) => void; back: string }) {
  const got = useQuotes(x.marco);
  return got.kind === "ok" ? <TechnicalTable d={got.data} x={x} set={set} back={back} /> : <p className="grid min-h-[300px] place-items-center text-mut" role="status">{got.kind === "loading" ? "Cargando…" : "Sin conexión"}</p>;
}
