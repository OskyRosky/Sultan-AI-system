"use client";

import clsx from "clsx";
import { CircleOff } from "lucide-react";
import * as React from "react";
import type { Condition, MarketRow, Side, Signal } from "@/lib/contract";
import { CONDITION, DATA, SIDE, STATE, UNREAD, VERIFICATION, when } from "@/lib/format";
import { useShell } from "./shell";
import type { Loaded } from "./use-answer";

export const Page = ({ title, children, tools }: { title: string; children: React.ReactNode; tools?: React.ReactNode }) => (
  <><header className="mb-5 flex flex-wrap items-center gap-x-6 gap-y-3"><h1 className="text-[26px] font-semibold leading-tight">{title}</h1>{tools}</header>{children}</>
);

const LINES: Record<Condition, string> = { rising: "M2 12 12 3", falling: "M2 3 12 12", ranging: "M2 5.5h10M2 9.5h10", indeterminate: "M2 7.5h2M6 7.5h2M10 7.5h2" };
const TONE: Record<Condition, string> = { rising: "text-up", falling: "text-down", ranging: "text-side", indeterminate: "text-mut" };
export const ConditionMark = ({ c, label = true, dim }: { c: Condition | null; label?: boolean; dim?: boolean }) =>
  c ? <span className="inline-flex items-center gap-1.5 whitespace-nowrap"><svg viewBox="0 0 14 15" className={clsx("size-3.5", dim ? "text-mut" : TONE[c])} aria-hidden><path d={LINES[c]} stroke="currentColor" strokeWidth="2" strokeLinecap="round" fill="none" /></svg>{label ? CONDITION[c] : <span className="sr-only">{CONDITION[c]}</span>}</span> : <span className="text-mut">—</span>;

export const SideMark = ({ side, className }: { side: Side; className?: string }) => (
  <span className={clsx("inline-flex items-center gap-1.5 whitespace-nowrap font-semibold", side === "bullish" ? "text-up" : "text-down", className)}>
    <svg viewBox="0 0 12 12" className="size-[0.8em]" aria-hidden>{side === "bullish" ? <path d="M6 1 11 10.5H1Z" fill="currentColor" /> : <path d="M6 11 1 1.5h10Z" fill="none" stroke="currentColor" strokeWidth="1.8" />}</svg>{SIDE[side]}</span>
);

/** State and verification: always two labels, in words. "Verificada" only when the engine says `verified`. */
export const Tags = ({ s }: { s: Pick<Signal, "state" | "verification"> }) => (
  <span className="inline-flex flex-wrap gap-1.5"><span className="tag">{STATE[s.state] ?? "Desconocido"}</span>
    <span className={clsx("tag", s.verification === "verified" ? "ok" : "part")}>{VERIFICATION[s.verification] ?? "Desconocida"}</span></span>
);

export function DataNote({ r }: { r: MarketRow }) {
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

/** What every page shows while there is no answer. */
export function Wait<T>({ from, className, children }: { from: Loaded<T>; className?: string; children: (data: T, asOf: string) => React.ReactNode }) {
  const { setView } = useShell();
  if (from.kind === "ok") return <div className="fade min-w-0">{children(from.data, from.asOf)}</div>;
  if (from.kind === "loading") return <div className={clsx("panel grid place-items-center text-mut", className ?? "min-h-[420px]")} role="status">Cargando…</div>;
  return (
    <div className={clsx("panel grid place-items-center p-6 text-center", className ?? "min-h-[420px]")}>
      <div className="max-w-[46ch]"><Off>{from.kind === "off" ? "No disponible" : "Sin conexión"}</Off>
        <p className="mt-3 text-soft">{from.kind === "off" ? from.reason : "El servidor de la plataforma no respondió. Vuelve a abrir START_V2."}</p>
        {from.kind === "off" ? <button type="button" onClick={() => setView("demo")} className="mt-4 min-h-10 rounded-lg bg-ink px-4 font-medium text-bg">Ver la demostración</button> : null}</div></div>
  );
}
