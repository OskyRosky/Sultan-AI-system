"use client";

import clsx from "clsx";
import { Activity, X } from "lucide-react";
import * as React from "react";
import type { CandlePage, Latest, MeasureId, PriceNow, Timeframe } from "@/lib/contract";
import { at as where, exact } from "@/lib/candles";
import { price, when } from "@/lib/format";
import { usable } from "@/lib/quotes";
import { apart, below, FROM, latest, MEASURES, moves } from "@/lib/technical";
import { EXPLAIN, TOPIC, type Topic, WORDS } from "@/lib/technical-words";
import { Off, useKept } from "./bits";
import { type Loaded, useAnswer } from "./use-answer";

/** What is drawn of the measures. One choice for all the charts that are open, and it stays on going to another asset. It begins as the owner decided: simple means, and the RSI. */
export interface Drawn { means: "sma" | "ema" | "none"; pane: "rsi" | "macd" | "none" }
const START: Drawn = { means: "sma", pane: "rsi" }, subs = new Set<() => void>(), follow = (f: () => void) => { subs.add(f); return () => void subs.delete(f); };
let drawn = START;
export const useDrawn = (): [Drawn, (x: Partial<Drawn>) => void] => [React.useSyncExternalStore(follow, () => drawn, () => START), (x) => { drawn = { ...drawn, ...x }; for (const f of subs) f(); }];
/** How much taller a chart is with its lower pane, so that the candles and the volume keep their size. */
export const PANE = 120;
export const usePane = (b: CandlePage | null | undefined) => { const [d] = useDrawn(); return b?.tech.v && d.pane !== "none" ? PANE : 0; };
export const OF: Record<"sma" | "ema", readonly [MeasureId, MeasureId]> = { sma: ["sma20", "sma50"], ema: ["ema20", "ema50"] };

const why = (s: Latest["state"]) => (s === "failed" ? "No disponible ahora: la base no respondió. Se vuelve a intentar." : "No disponible. Build ya las calcula; falta instalar y verificar la función que las lee.");
export const NoMeasures = ({ state, className }: { state: Latest["state"]; className?: string }) => <div className={className} data-measures={state}><Off>No disponible</Off><p className="note mt-2">{state === "failed" ? "La base no respondió. Se vuelve a intentar cada minuto." : "Build ya calcula estas medidas. Falta instalar y verificar la función que permite leerlas. Mientras tanto, nada ocupa su lugar."}</p></div>;

/** What each measure is, in a window over the page. */
let opened: Topic | "all" | null = null;
const views = new Set<() => void>(), look = (f: () => void) => { views.add(f); return () => void views.delete(f); };
export const explain = (x: Topic | "all" | null) => { opened = x; for (const f of views) f(); };
export function Explained() {
  const x = React.useSyncExternalStore(look, () => opened, () => null), box = React.useRef<HTMLDialogElement>(null), src = useAnswer<{ file: string; same: boolean | null; rule: boolean | null }>("methodology/measures");
  React.useEffect(() => { const d = box.current; if (!d) return; if (x && !d.open) { d.showModal(); d.querySelector(`[data-topic-of="${x}"]`)?.scrollIntoView({ block: "start" }); } else if (!x && d.open) d.close(); }, [x]);
  React.useEffect(() => () => { opened = null; }, []);
  return (
    <dialog ref={box} onClose={() => explain(null)} onClick={(e) => { if (e.target === box.current) explain(null); }} aria-labelledby="measures-title" className="m-auto w-[min(760px,calc(100vw-24px))] rounded-xl border border-line bg-panel p-0 text-ink backdrop:bg-black/60" data-explained>
      {x ? <div className="scroll max-h-[min(86vh,900px)]">
        <div className="sticky top-0 flex items-center justify-between gap-4 border-b border-line bg-panel px-6 py-4"><h2 id="measures-title" className="text-[19px] font-semibold">Qué mide cada una</h2><button type="button" onClick={() => explain(null)} aria-label="Cerrar" className="grid size-9 place-items-center rounded-md hover:bg-raise"><X className="size-5" aria-hidden /></button></div>
        <div className="divide-y divide-line px-6">{(Object.keys(EXPLAIN) as Topic[]).map((k) => { const e = EXPLAIN[k]; return (
          <section key={k} data-topic-of={k} className={clsx("scroll-mt-20 py-5", x === k && "-mx-6 bg-raise/40 px-6")}><h3 className="text-[16px] font-semibold">{e.title}</h3><p className="mt-1 text-[15px]">{e.what}</p>
            <dl className="mt-3 grid gap-x-4 gap-y-1.5 text-[14px] sm:grid-cols-[92px_minmax(0,1fr)]">{([["Fórmula", e.formula], ["Empieza", e.starts], ["Límite", e.limit]] as const).map(([a, b]) => <React.Fragment key={a}><dt className="text-mut">{a}</dt><dd className="text-soft">{b}</dd></React.Fragment>)}</dl></section>); })}</div>
        <div className="border-t border-line px-6 py-4 text-[14px] text-soft"><p>Las calcula Build, con velas confirmadas y nada posterior. Esta página no calcula ninguna.</p><p className="mt-1" data-rule><RuleNote ok={src.kind === "ok" ? src.data.rule : null} /></p>
          <p className={clsx("mt-2 text-[13px]", src.kind === "ok" && src.data.same === false ? "text-warn" : "text-mut")} data-source={src.kind === "ok" ? String(src.data.same) : "loading"}>{src.kind !== "ok" ? "Comprobando la fuente…" : src.data.same === null ? `No se pudo leer ${src.data.file}.` : src.data.same ? `Comprobado con ${src.data.file}, versión 1 de sus fórmulas.` : `${src.data.file} cambió después de escribir esto. Hay que volver a revisarlo.`}</p></div>
      </div> : null}
    </dialog>
  );
}
/** What the rule uses of this. Only if the rule is still the approved one. */
export const RuleNote = ({ ok = true }: { ok?: boolean | null }) => <>{ok === false ? "La regla de señales cambió: no consta cuáles usa." : "La regla 1.0 no usa SMA, EMA, RSI, MACD ni el máximo de 52 semanas. Usa su propio ATR: el que había al cerrar la vela anterior."}</>;

/** Out of the button, so that choosing with the keyboard keeps its place. */
const Group = <T extends string,>({ name, value, items, take }: { name: string; value: T; items: readonly (readonly [T, string])[]; take: (x: T) => void }) => <div className="mt-3 first:mt-0"><div className="mb-1.5 text-[13px] text-mut">{name}</div><div className="seg" role="group" aria-label={name}>{items.map(([k, n]) => <button key={k} type="button" aria-pressed={value === k} onClick={() => take(k)} className="!px-2.5">{n}</button>)}</div></div>;

/** The button of the chart, with what can be drawn. */
export function Choose({ state }: { state: Latest["state"] }) {
  const [d, set] = useDrawn(), [open, setOpen] = React.useState(false), box = React.useRef<HTMLDivElement>(null), on = state === "ok";
  React.useEffect(() => {
    if (!open) return;
    const out = (e: PointerEvent) => { if (!box.current?.contains(e.target as Node)) setOpen(false); }, key = (e: KeyboardEvent) => { if (e.key === "Escape") { setOpen(false); box.current?.querySelector("button")?.focus(); } };
    document.addEventListener("pointerdown", out); document.addEventListener("keydown", key);
    return () => { document.removeEventListener("pointerdown", out); document.removeEventListener("keydown", key); };
  }, [open]);
  return (
    <div ref={box} className="sm:relative" data-choose>
      <button type="button" title="Medias, RSI y MACD" aria-label="Medidas técnicas" aria-expanded={open} onClick={() => setOpen(!open)} className={clsx("grid size-8 place-items-center rounded-md", open || (on && (d.means !== "none" || d.pane !== "none")) ? "bg-raise text-ink" : "text-soft hover:bg-raise/60")}><Activity className="size-[17px]" aria-hidden /></button>
      {open ? <div className="absolute z-30 w-[288px] max-sm:left-1 max-sm:top-full sm:right-0 sm:top-9 rounded-lg border border-line bg-panel p-4 shadow-xl" role="dialog" aria-label="Medidas técnicas">
        {on ? <>
          <Group name="Medias sobre el precio, de 20 y 50" value={d.means} items={[["sma", "Simples"], ["ema", "Exponenciales"], ["none", "No"]]} take={(means) => set({ means })} />
          <Group name="Debajo del volumen" value={d.pane} items={[["rsi", "RSI"], ["macd", "MACD"], ["none", "Nada"]]} take={(pane) => set({ pane })} /></> : <p className="text-[14px] text-soft">{why(state)}</p>}
        <button type="button" onClick={() => { setOpen(false); explain("all"); }} className="mt-3.5 text-[14px] text-accent underline-offset-4 hover:underline">Qué mide cada una</button></div> : null}
    </div>
  );
}

const Line = ({ of }: { of: "m20" | "m50" }) => <i className="mr-1.5 inline-block h-0.5 w-3.5 rounded align-middle" style={{ background: `var(--${of})` }} aria-hidden />;
/** Over the candles: which lines they are, and how much they are worth in the candle that is pointed at. */
export function MeansLegend({ book: b, i }: { book: CandlePage; i: number }) {
  const [d] = useDrawn(), t = latest(b, i);
  if (t.state !== "ok") return <span className="rounded-sm bg-panel px-1 text-mut" data-means={t.state}>Medias, RSI y MACD: {t.state === "failed" ? "no disponibles ahora" : "No disponible"}</span>;
  if (d.means === "none") return null;
  return <>{OF[d.means].map((k, n) => <span key={k} className="whitespace-nowrap rounded-sm bg-panel px-1" data-mean={k} data-value={t.v?.[k] ?? ""}><Line of={n ? "m50" : "m20"} /><span className="text-mut">{WORDS[k]}</span> <b className="font-medium text-ink">{t.v ? (t.v[k] === null ? "faltan velas" : price(t.v[k])) : "—"}</b></span>)}</>;
}
/** Over the lower pane: what it is and its figures. */
export function PaneLegend({ book: b, i }: { book: CandlePage; i: number }) {
  const [d] = useDrawn(), t = latest(b, i), say = (x: number | null | undefined, f: (x: number) => string) => (!t.v ? "—" : x === null || x === undefined ? "faltan velas" : f(x));
  if (d.pane === "rsi") return <span data-pane="rsi" data-value={t.v?.rsi ?? ""}>RSI 14 <b className="ml-1 font-medium text-ink">{say(t.v?.rsi, (x) => x.toFixed(1))}</b></span>;
  return <span className="flex flex-wrap gap-x-4" data-pane="macd" data-value={t.v?.macd ?? ""} data-mean-value={t.v?.macdMean ?? ""}><span><Line of="m20" />MACD <b className="ml-1 font-medium text-ink">{say(t.v?.macd, signed)}</b></span><span><Line of="m50" />Su media de 9 <b className="ml-1 font-medium text-ink">{say(t.v?.macdMean, signed)}</b></span></span>;
}
/** A figure in USDT that can be below zero. */
export const signed = (x: number) => (x < 0 ? "−" : "") + price(Math.abs(x));

/** A distance, in words: above or below. It says where the close is, and not what it means. */
const side = (x: number | null) => (x === null ? "" : Number(x.toFixed(1)) === 0 ? "El cierre, igual" : `El cierre, ${Math.abs(x).toFixed(1)}% por ${x > 0 ? "encima" : "debajo"}`);
/** The measures of the last confirmed candle, in 4h and in 1D. Facts, one beside another, and no verdict. */
export function Reading({ sides }: { sides: Record<Timeframe, { p: Loaded<PriceNow>; book: CandlePage | null }> }) {
  const kept = useKept(), TF = ["4h", "1d"] as const, of = TF.map((tf) => { const { p, book } = sides[tf], now = p.kind === "ok" ? p.data : null, i = book && now?.openTime ? where(book.t, Date.parse(now.openTime) / 1000) : -1; return { tf, now, on: !!now && usable(now) && !kept.lost && p.kind === "ok" && !p.lost, close: i < 0 ? null : book!.c[i], l: book ? latest(book, i) : null, have: now?.coverage?.candles ?? null }; });
  const state = of.find((x) => x.l && x.l.state !== "ok")?.l?.state ?? null, wait = of.some((x) => !x.l);
  const cell = (k: MeasureId, x: (typeof of)[number]): [string, string] => {
    const v = x.l?.v?.[k] ?? null, c = x.close === null ? null : Number(x.close);
    if (x.now?.state === "clock" || !x.l) return ["—", ""];
    if (v === null) return [x.l.v && x.have !== null && x.have < FROM[k][x.tf] ? `Faltan ${(FROM[k][x.tf] - x.have).toLocaleString("en-US")} velas` : "No disponible", ""];
    if (k === "rsi") return [v.toFixed(1), "De 0 a 100"];
    if (k === "atr") return [price(v), `${moves(c, v)!.toFixed(1)}% del cierre, por vela`];
    if (k === "high52") return [Number(below(v)!.toFixed(1)) === 0 ? "En ese máximo" : `${Math.abs(below(v)!).toFixed(1)}%`, Number(below(v)!.toFixed(1)) === 0 ? "" : "El cierre, por debajo"];
    if (k === "macd") return [signed(v), "USDT"];
    if (k === "macdMean") return [signed(v), x.l.v!.macd === null ? "USDT" : x.l.v!.macd === v ? "El MACD, igual" : `El MACD, por ${x.l.v!.macd > v ? "encima" : "debajo"}`];
    return [price(v), side(apart(c, v))];
  };
  return (
    <section className="panel" aria-label="Lectura técnica" data-reading={state ?? (wait ? "loading" : "ok")}>
      <div className="flex flex-wrap items-baseline justify-between gap-x-5 gap-y-1 px-5 pt-4"><h2 className="title">Lectura técnica</h2><button type="button" onClick={() => explain("all")} className="text-[14px] text-accent underline-offset-4 hover:underline">Qué mide cada una</button></div>
      {state ? <NoMeasures state={state} className="px-5 pb-5 pt-3" /> : wait ? <p className="note px-5 pb-5 pt-3" role="status">Cargando…</p> : <>
        <div className="scroll mt-3"><table className="w-full min-w-[520px] border-collapse text-left text-[14px]">
          <thead><tr className="text-[13px] text-mut"><th scope="col" className="w-[30%] border-b border-line px-5 pb-2 font-medium">De la última vela confirmada</th>{of.map((x) => <th key={x.tf} scope="col" className="border-b border-line px-3 pb-2 font-medium"><span className="text-[14px] font-semibold text-ink">{x.tf === "4h" ? "4 horas" : "1 día"}</span><span className="block">Cierre {exact(x.close)}, {when(x.now?.closeTime ?? null)}</span></th>)}</tr></thead>
          <tbody>{MEASURES.map((k) => <tr key={k} data-measure={k} className="border-b border-line/60 last:border-0"><th scope="row" className="px-5 py-2 font-normal"><button type="button" onClick={() => explain(TOPIC[k])} title="Qué mide" className="text-left text-soft underline decoration-line decoration-dotted underline-offset-4 hover:text-ink">{WORDS[k]}</button></th>
            {of.map((x) => { const [a, b] = cell(k, x); return <td key={x.tf} className={clsx("px-3 py-2", !x.on && "text-mut")} data-side-of={x.tf} data-value={x.l?.v?.[k] ?? ""}><span className={clsx(x.on && "font-medium")}>{a}</span>{b ? <span className="ml-2.5 text-[13px] text-mut">{b}</span> : null}</td>; })}</tr>)}</tbody></table></div>
        <p className="note border-t border-line px-5 py-3">Describe lo que ya pasó. No recomienda nada. <RuleNote /></p></>}
    </section>
  );
}
