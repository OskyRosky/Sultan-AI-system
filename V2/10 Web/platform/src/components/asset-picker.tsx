"use client";

import clsx from "clsx";
import { ChevronDown, Search } from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import * as React from "react";
import type { MarketRow, PriceBrief, Timeframe } from "@/lib/contract";
import { exact } from "@/lib/candles";
import { base } from "@/lib/format";
import { called, NAME, pageOf } from "@/lib/market";
import { ConditionMark } from "./bits";
import { useAnswer } from "./use-answer";

/** Asset and timeframe live in the address, so that a view can be reopened. */
export function useChoice(): { pair: string; timeframe: Timeframe; choose: (x: { pair?: string; timeframe?: Timeframe }) => void } {
  const q = useSearchParams(), router = useRouter(), path = usePathname() ?? "/";
  const pair = /^[A-Z0-9]{2,12}USDT$/.test(q.get("activo") ?? "") ? q.get("activo")! : "BTCUSDT", timeframe: Timeframe = q.get("marco") === "1d" ? "1d" : "4h";
  return { pair, timeframe, choose: (x) => router.replace(`${path}?activo=${x.pair ?? pair}&marco=${x.timeframe ?? timeframe}${q.get("m") ? `&m=${encodeURIComponent(q.get("m")!)}` : ""}`, { scroll: false }) };
}

export function AssetSelect({ pair, timeframe, take: chosen, say }: { pair: string; timeframe: Timeframe; take: (pair: string) => void; say?: string }) {
  const prices = useAnswer<PriceBrief[]>("prices"), market = useAnswer<MarketRow[]>("market"), [open, setOpen] = React.useState(false), [text, setText] = React.useState("");
  const root = React.useRef<HTMLDivElement>(null), off = prices.kind !== "ok";
  React.useEffect(() => {
    if (!open) return;
    const out = (e: PointerEvent) => { if (!root.current?.contains(e.target as Node)) setOpen(false); };
    addEventListener("pointerdown", out);
    return () => removeEventListener("pointerdown", out);
  }, [open]);
  const rows = prices.kind === "ok" ? prices.data.filter((r) => r.timeframe === timeframe && called(r.pair, text)) : [], kind = market.kind === "ok" ? new Map(market.data.filter((r) => r.timeframe === timeframe).map((r) => [r.pair, r.condition])) : null;
  const take = (p: string) => { chosen(p); setOpen(false); setText(""); };
  return (
      <div ref={root} className="relative" onKeyDown={(e) => e.key === "Escape" && setOpen(false)}>
        <button type="button" disabled={off} onClick={() => setOpen(!open)} aria-expanded={open} aria-haspopup="dialog" className="panel flex min-h-10 items-center gap-3 px-3.5 text-[16px] font-semibold disabled:text-mut">{say ? <><Search className="size-4 text-mut" aria-hidden /><span className="text-[14.5px] font-medium text-soft">{say}</span></> : <>{base(pair)}<span className="text-[14px] font-normal text-mut">/ USDT</span><ChevronDown className="size-4 text-mut" aria-hidden /></>}</button>
        {open ? (
          <div role="dialog" aria-label="Elegir activo" className="panel absolute left-0 top-12 z-40 w-[320px] max-w-[calc(100vw-2rem)] shadow-xl">
            <label className="flex items-center gap-2 border-b border-line px-3"><Search className="size-4 text-mut" aria-hidden /><input autoFocus value={text} onChange={(e) => setText(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter" && rows[0]) take(rows[0].pair); }} placeholder="Buscar entre los activos" aria-label="Buscar activo" className="min-h-11 w-full bg-transparent outline-none placeholder:text-mut" /></label>
            <ul className="scroll max-h-[340px] p-1.5">{rows.map((r) => (
              <li key={r.pair}><button type="button" onClick={() => take(r.pair)} aria-current={r.pair === pair} className={clsx("grid min-h-10 w-full grid-cols-[64px_1fr_auto] items-center gap-2 rounded-md px-2 text-left", r.pair === pair ? "bg-raise" : "hover:bg-raise/60")}><b className="font-semibold" title={NAME[base(r.pair)]}>{base(r.pair)}</b><span className="text-[13.5px] text-soft">{kind ? <ConditionMark c={kind.get(r.pair) ?? null} /> : null}</span><span className="text-[13.5px] text-soft">{r.state === "current" || r.state === "waiting" ? exact(r.close) : "—"}</span></button></li>))}
              {rows.length === 0 ? <li className="note p-3">Ningún activo con ese nombre.</li> : null}</ul>
          </div>) : null}
      </div>
  );
}

/** The way to the page of the asset. It carries how Market was, if one came from there. */
export function ToAsset({ pair }: { pair: string }) {
  const m = useSearchParams().get("m") ?? "";
  return <Link href={pageOf(pair, m)} className="text-[14px] text-accent underline-offset-4 hover:underline">Ver el activo completo</Link>;
}

export function Picker({ pair, timeframe, choose }: ReturnType<typeof useChoice>) {
  return (
    <div className="flex flex-wrap items-center gap-3">
      <AssetSelect pair={pair} timeframe={timeframe} take={(p) => choose({ pair: p })} />
      <div className="seg" role="group" aria-label="Temporalidad">{(["4h", "1d"] as const).map((t) => <button key={t} type="button" aria-pressed={t === timeframe} onClick={() => choose({ timeframe: t })}>{t === "4h" ? "4 horas" : "1 día"}</button>)}</div>
      <ToAsset pair={pair} />
    </div>
  );
}

export const Seg = <T extends string>({ items, value, set, label }: { items: readonly T[]; value: T; set: (x: T) => void; label: string }) => (
  <div className="seg" role="group" aria-label={label}>{items.map((x) => <button key={x} type="button" aria-pressed={x === value} onClick={() => set(x)}>{x}</button>)}</div>
);
