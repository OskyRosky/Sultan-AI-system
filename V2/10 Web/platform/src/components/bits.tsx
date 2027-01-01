"use client";

import clsx from "clsx";
import { CircleOff } from "lucide-react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import * as React from "react";
import type { Condition, MarketRow, Side, Signal } from "@/lib/contract";
import { CONDITION, DATA, SIDE, STATE, time, UNREAD, unverified, VERIFICATION, when } from "@/lib/format";
import { useShell } from "./shell";
import type { Loaded } from "./use-answer";

export const Page = ({ title, children, tools }: { title: string; children: React.ReactNode; tools?: React.ReactNode }) => (
  <><header className="mb-5 flex flex-wrap items-center gap-x-6 gap-y-3"><h1 className="text-[26px] font-semibold leading-tight">{title}</h1>{tools}</header>{children}</>
);

const LINES: Record<Condition, string> = { rising: "M2 12 12 3", falling: "M2 3 12 12", ranging: "M2 5.5h10M2 9.5h10", indeterminate: "M2 7.5h2M6 7.5h2M10 7.5h2" };
const TONE: Record<Condition, string> = { rising: "text-up", falling: "text-down", ranging: "text-side", indeterminate: "text-mut" };
export const ConditionMark = ({ c, label = true, dim }: { c: Condition | null; label?: boolean; dim?: boolean }) =>
  c ? <span className="inline-flex items-center gap-1.5 whitespace-nowrap"><svg viewBox="0 0 14 15" className={clsx("size-3.5", dim ? "text-mut" : TONE[c])} aria-hidden><path d={LINES[c]} stroke="currentColor" strokeWidth="2" strokeLinecap="round" fill="none" /></svg>{label ? CONDITION[c] : <span className="sr-only">{CONDITION[c]}</span>}</span> : <span className="text-mut">—</span>;

/** Bullish: a full triangle that points up. Bearish: an empty one that points down. Recorded and not verified now: the same direction, cut and in the colour of the notices. */
export const Shape = ({ side, doubt, className }: { side: Side; doubt?: boolean; className?: string }) => {
  const d = side === "bullish" ? "M6 1.2 11 10.4H1Z" : "M6 10.8 1 1.6h10Z";
  return <svg viewBox="0 0 12 12" className={clsx(doubt ? "text-warn" : side === "bullish" ? "text-up" : "text-down", className)} data-shape={doubt ? "doubt" : side} aria-hidden>{doubt ? <path d={d} fill="none" stroke="currentColor" strokeWidth="1.3" strokeDasharray="2.1 1.4" /> : side === "bullish" ? <path d={d} fill="currentColor" /> : <path d={d} fill="var(--panel)" stroke="currentColor" strokeWidth="1.8" />}</svg>;
};
export const SideMark = ({ side, doubt, className }: { side: Side; doubt?: boolean; className?: string }) => (
  <span className={clsx("inline-flex items-center gap-1.5 whitespace-nowrap font-semibold", doubt ? "text-soft" : side === "bullish" ? "text-up" : "text-down", className)}><Shape side={side} doubt={doubt} className="size-[0.8em]" />{SIDE[side]}</span>
);

/** State and verification: always two labels, in words. "Verificada" only when the engine says `verified`. */
export const Tags = ({ s }: { s: Pick<Signal, "state" | "verification"> }) => (
  <span className="inline-flex flex-wrap gap-1.5"><span className="tag">{STATE[s.state] ?? "Desconocido"}</span>
    <span className={clsx("tag", s.verification === "verified" ? "ok" : "part")}>{VERIFICATION[s.verification] ?? "Desconocida"}</span></span>
);
/** Which part is not verified, by the producer. Nothing, if everything is. */
export function Missing({ s, className }: { s: Pick<Signal, "verification" | "doubt">; className?: string }) {
  const m = unverified(s);
  return m ? <span title={m.why} data-doubt className={clsx("block text-[12.5px] text-warn", className)}>Sin verificar: {m.parts}</span> : null;
}

export function DataNote({ r }: { r: MarketRow }) {
  const kept = unsure(useKept());
  if (kept) return <span className="font-medium text-warn">{kept}. Última vela que llegó: {when(r.closed_at, true)}</span>;
  if (r.data_state === "current") return <span className="text-mut">Al día. Última vela: {when(r.closed_at, true)}</span>;
  const more = r.data_state === "no definitive reading" ? `${UNREAD[r.unread_reason ?? ""] ? `: ${UNREAD[r.unread_reason ?? ""]}` : ""}` : r.behind ? `: faltan ${r.behind} ${r.behind === 1 ? "vela" : "velas"}` : "";
  return <span className="font-medium text-warn">{DATA[r.data_state]}{more}. Última leída: {when(r.closed_at, true)}</span>;
}

export const Off = ({ children = "No disponible" }: { children?: React.ReactNode }) => <span className="tag off"><CircleOff className="size-3.5" aria-hidden />{children}</span>;

/** A place that is designed and has nothing yet. Never a zero, never an invented figure. */
export const Blank = ({ title, why, className, axes = false }: { title?: string; why: string; className?: string; axes?: boolean }) => (
  <div className={clsx("grid place-items-center rounded-lg p-5 text-center", axes && "empty-axes border-b border-l border-line", className)}>
    <div className={clsx("max-w-[38ch]", axes && "bg-panel px-3 py-1")}><Off>{title}</Off><p className="note mt-2">{why}</p></div></div>
);

/** Whether what is in sight is still being kept up to date. Without a connection, nothing in it can be called current. */
const Kept = React.createContext<{ lost: boolean; checking: boolean }>({ lost: false, checking: false });
export const useKept = () => React.useContext(Kept);
export const unsure = (x: { lost: boolean; checking: boolean }) => (x.lost ? "Sin conexión" : x.checking ? "Comprobando" : null);

/** What every page shows while there is no answer. If there was one and the connection is lost, what there was stays, dimmed, and it is said. `own`: the page says it by itself. */
export function Wait<T>({ from, className, own, children }: { from: Loaded<T>; className?: string; own?: boolean; children: (data: T, asOf: string) => React.ReactNode }) {
  const { setView } = useShell(), q = useSearchParams().get("activo") ?? "", asset = /^[A-Z0-9]{2,12}USDT$/.test(q) ? q : null;
  const lost = from.kind === "ok" && from.lost, checking = from.kind === "ok" && from.checking, kept = React.useMemo(() => ({ lost, checking }), [lost, checking]);
  if (from.kind === "ok") return (
    <Kept.Provider value={kept}>
      {lost && !own ? <p className="panel mb-4 px-5 py-3 text-[14.5px]" role="status" data-lost><b className="font-semibold text-warn">Sin conexión desde las {time(new Date(from.at))}.</b> <span className="text-soft">Lo que ves es lo último que llegó. No se está actualizando y no se puede dar por actual.</span></p> : null}
      <div className={clsx("fade min-w-0", lost && !own && "opacity-55")}>{children(from.data, from.asOf)}</div>
    </Kept.Provider>);
  if (from.kind === "loading") return <div className={clsx("panel grid place-items-center text-mut", className ?? "min-h-[420px]")} role="status">Cargando…</div>;
  return (
    <div className={clsx("panel grid place-items-center p-6 text-center", className ?? "min-h-[420px]")}>
      <div className="max-w-[46ch]"><Off>{from.kind === "off" ? "No disponible" : "Sin conexión"}</Off>
        <p className="mt-3 text-soft">{from.kind === "off" ? from.reason : "El servidor de la plataforma no respondió. Vuelve a abrir START_V2."}</p>
        {from.kind === "off" && !own ? <Link href={`/precios${asset ? `?activo=${asset}` : ""}`} className="mr-4 mt-4 inline-flex min-h-10 items-center rounded-lg border border-line px-4 font-medium">Ir a Precios históricos</Link> : null}
        {from.kind === "off" ? <button type="button" onClick={() => setView("demo")} className="mt-4 min-h-10 rounded-lg bg-ink px-4 font-medium text-bg">Ver la demostración</button> : null}</div></div>
  );
}
