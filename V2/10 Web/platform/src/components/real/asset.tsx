"use client";

import clsx from "clsx";
import { ArrowLeft, ChevronLeft, ChevronRight } from "lucide-react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import * as React from "react";
import { at as where, exact } from "@/lib/candles";
import type { CandlePage, PriceNow, Quote, Timeframe } from "@/lib/contract";
import { closeOf, daysOf } from "@/lib/days";
import { base, date, time, when } from "@/lib/format";
import { called, NAME, pageOf, read, write } from "@/lib/market";
import { COLORS, figures, ordered, type Color, SORTS, type Sort, usable, type View } from "@/lib/quotes";
import { AssetSelect, Seg } from "../asset-picker";
import { Off, useKept, Wait } from "../bits";
import { LiveBox, type Now, useLive } from "../live";
import { Freshness } from "../pages/history";
import { type Layers, type Mark, PriceChart, RANGES, type Range } from "../price-chart";
import { Explained, Reading, usePane } from "../technical";
import { type Loaded, useAnswer } from "../use-answer";
import { type Past, useHistory } from "../use-history";
import { Moved } from "./market";
import { useQuotes } from "./use-quotes";

const LAYERS: Layers = { volume: true, zones: false, trend: false, signals: false }, TF: Timeframe[] = ["4h", "1d"], CALLED = { "4h": "4 horas", "1d": "1 día" } as const;
const iso = (t: number) => new Date(t * 1000).toISOString(), many = (n: number) => `${n.toLocaleString("en-US")} ${n === 1 ? "vela" : "velas"}`;
type Price = Loaded<PriceNow>;

/** One asset with real prices. It asks the same routes as Precios and Market, so it cannot say another thing. Neither condition, zones nor signals. */
export function RealAsset() {
  const q = useSearchParams(), router = useRouter(), pair = (q.get("activo") ?? "BTCUSDT").slice(0, 20), known = /^[A-Z0-9]{2,12}USDT$/.test(pair), b = read(new URLSearchParams(q.get("m") ?? "")), m = write(b);
  const x: View = { vista: b.vista, marco: b.marco, color: (COLORS as readonly string[]).includes(b.color) ? (b.color as Color) : "cambio24", orden: (SORTS as readonly string[]).includes(b.orden) ? (b.orden as Sort) : "activo", dir: b.dir, buscar: b.buscar, datos: b.datos };
  const got = useQuotes(x.marco), all = got.kind === "ok" ? got.data.quotes : [], asset = all.find((a) => a.pair === pair) ?? null, name = known ? base(pair) : "Activo";
  const some = ordered(all, x, called), inside = some.some((a) => a.pair === pair), list = inside ? some : ordered(all, { ...x, buscar: "", datos: "" }, called), at = list.findIndex((a) => a.pair === pair), settled = got.kind === "ok" && got.data.ready >= got.data.due;
  const Next = ({ to, back }: { to: Quote | undefined; back?: boolean }) => { const Icon = back ? ChevronLeft : ChevronRight, say = back ? "Activo anterior" : "Activo siguiente", look = "inline-flex min-h-10 min-w-[84px] items-center gap-1 px-2.5 text-[14px]"; return to
    ? <Link href={pageOf(to.pair, m)} replace scroll={false} aria-label={`${say}: ${base(to.pair)}`} title={`${say}: ${base(to.pair)}`} className={clsx(look, "font-medium hover:bg-raise", !back && "justify-end")}>{back ? <Icon className="size-4" aria-hidden /> : null}{base(to.pair)}{back ? null : <Icon className="size-4" aria-hidden />}</Link>
    : <span className={clsx(look, "text-mut", !back && "justify-end")}>{back ? "Primero" : "Último"}</span>; };
  return (
    <>
      <div className="mb-3 flex flex-wrap items-center justify-between gap-x-6 gap-y-2">
        <Link href={m ? `/?${m}` : "/"} className="inline-flex min-h-9 items-center gap-2 rounded-md text-[14.5px] text-accent underline-offset-4 hover:underline" data-back><ArrowLeft className="size-4" aria-hidden />Volver al mercado</Link>
        {at >= 0 && settled ? <nav aria-label="Otros activos" className="flex flex-wrap items-center gap-3"><span className="text-[14px] text-soft" data-place>{at + 1} de {list.length}{inside && list.length < all.length ? " con tus filtros" : !inside ? ". Fuera de tus filtros" : ""}</span><div className="panel flex items-center overflow-hidden"><Next to={list[at - 1]} back /><i className="h-5 w-px bg-line" aria-hidden /><Next to={list[at + 1]} /></div></nav> : null}
      </div>
      <header className="mb-5 flex flex-wrap items-center gap-x-5 gap-y-3"><h1 className="text-[26px] font-semibold leading-tight">{name}{known ? <span className="font-normal text-mut">/USDT</span> : null}</h1>
        {asset ? <span className="text-[15px] text-soft">{NAME[name] ? `${NAME[name]}, ` : ""}{asset.market === "perpetual" ? "contrato perpetuo" : "Spot"}</span> : null}
        <AssetSelect pair={known ? pair : "BTCUSDT"} timeframe="4h" take={(p) => router.replace(pageOf(p, m), { scroll: false })} say="Buscar activo" />{asset ? <Box key={pair} a={asset} /> : null}</header>
      <Wait from={got} className="min-h-[640px]">{() => asset ? <Body key={pair} pair={pair} market={asset.market} m={m} /> : <section className="panel grid min-h-[300px] place-items-center p-6 text-center"><div><p className="text-soft">Ese activo no está entre los {all.length} de Sultan.</p><Link href={m ? `/?${m}` : "/"} className="mt-3 inline-block text-accent underline underline-offset-4">Ver el mercado</Link></div></section>}</Wait>
    </>
  );
}
const without = (n: Now, off: boolean): Now => (off ? { ...n, price: null, candle: null, waiting: false } : n);
const Box = ({ a }: { a: Quote }) => <LiveBox now={without(useLive(a.pair, "4h"), a.state === "clock")} market={a.market} className="sm:ml-auto sm:border-l sm:border-line sm:pl-6" />;

function Body({ pair, market, m }: { pair: string; market: string; m: string }) {
  const four = useAnswer<PriceNow>("price", { pair, timeframe: "4h" }), day = useAnswer<PriceNow>("price", { pair, timeframe: "1d" }), pastFour = useHistory(pair, "4h"), pastDay = useHistory(pair, "1d"), liveFour = useLive(pair, "4h"), liveDay = useLive(pair, "1d");
  const of: Record<Timeframe, { p: Price; past: Past; live: Now }> = { "4h": { p: four, past: pastFour, live: liveFour }, "1d": { p: day, past: pastDay, live: liveDay } };
  const [over, setOver] = React.useState<{ tf: Timeframe; t: number } | null>(null), hover = React.useMemo(() => ({ "4h": (t: number | null) => setOver(t === null ? null : { tf: "4h", t }), "1d": (t: number | null) => setOver(t === null ? null : { tf: "1d", t }) }), []);
  const told = relate(over, pastFour.book, pastDay.book), marks = React.useMemo(() => ({ "4h": told.marks.filter((x) => x.on === "4h"), "1d": told.marks.filter((x) => x.on === "1d") }), [JSON.stringify(told.marks)]);
  return (
    <div className="grid gap-5" data-real-asset>
      <div>
        <div className="grid gap-5 xl:grid-cols-2">{TF.map((tf) => <Side key={tf} pair={pair} tf={tf} {...of[tf]} m={m} hover={hover[tf]} marks={marks[tf]} />)}</div>
        <div className="panel mt-3 flex min-h-[78px] flex-wrap content-center items-center gap-x-8 gap-y-1.5 px-5 py-3 text-[14px]" data-days>{told.said}</div>
      </div>
      <Reading sides={{ "4h": { p: four, book: pastFour.book }, "1d": { p: day, book: pastDay.book } }} />
      <Explained />
      <div className="grid items-start gap-5 xl:grid-cols-[minmax(0,7fr)_minmax(0,5fr)]">
        <section className="panel p-5" aria-label="Datos de sus precios"><h2 className="title">Datos de sus precios</h2>
          <div className="mt-3 grid gap-x-10 gap-y-6 md:grid-cols-2">{TF.map((tf) => <Data key={tf} tf={tf} p={of[tf].p} />)}</div>
          <p className="note mt-4">Binance, {market === "perpetual" ? "contrato perpetuo" : "Spot"}. Un hueco es una vela que Binance no tiene: se muestra vacía y nunca se rellena. La línea sobre el volumen es la media de las 20 velas anteriores: un cálculo, no un dato de Binance.</p></section>
        <section className="panel p-5" data-not><h2 className="title">Señales, condición y zonas</h2><div className="mt-3"><Off>Sin conectar</Off><p className="note mt-2">Las calcula el motor, y se mostrarán cuando se autoricen. Mientras tanto, nada ocupa su lugar.</p></div></section>
      </div>
    </div>
  );
}

function Side({ pair, tf, p: got, past, live, m, hover, marks }: { pair: string; tf: Timeframe; p: Price; past: Past; live: Now; m: string; hover: (t: number | null) => void; marks: Mark[] }) {
  const extra = usePane(past.book), [range, setRange] = React.useState<Range>(tf === "4h" ? "1M" : "6M"), p = got.kind === "ok" ? got.data : null, sure = got.kind === "ok" && !got.lost && !got.checking, on = !!p && usable(p) && sure, now = without(live, p?.state === "clock"), b = past.book;
  const f = React.useMemo(() => (b && p?.openTime ? figures(b, Date.parse(p.openTime) / 1000) : null), [b, p?.openTime]), hide = !p || p.state === "clock" || (got.kind === "ok" && got.lost);
  return (
    <section className="panel flex min-w-0 flex-col" aria-label={`${base(pair)} en ${CALLED[tf]}`} data-side={tf} data-state={p?.state}>
      <div className="flex flex-wrap items-center gap-x-4 gap-y-1 px-5 pt-4"><h2 className="text-[17px] font-semibold">{CALLED[tf]}</h2><span className="ml-auto"><Seg items={Object.keys(RANGES) as Range[]} value={range} set={setRange} label={`Rango del gráfico de ${CALLED[tf]}`} /></span></div>
      <div className="min-h-[21px] px-5 pt-0.5">{p ? <State got={got} p={p} /> : <p className="text-[14px] text-mut">{got.kind === "loading" ? "Cargando…" : "Sin conexión"}</p>}</div>
      <div className="flex flex-wrap items-end gap-x-6 gap-y-2 px-5 pt-3"><div><div className={clsx("text-[28px] font-semibold leading-none", !on && "text-mut")} data-close title={p?.close ?? undefined}>{hide ? "—" : exact(p.close)}</div><div className="note mt-1">Último cierre confirmado</div></div>
        <dl className={clsx("flex gap-x-5 text-[15px]", !on && "text-mut")}>{([["24 h", f?.d1], ["7 días", f?.d7], ["30 días", f?.d30]] as const).map(([n, x]) => <div key={n} data-move={n}><dd className="leading-tight">{hide ? "—" : <Moved m={x ?? null} on={on} />}</dd><dt className="note mt-1">{n}</dt></div>)}</dl>
        <Link href={`/precios?activo=${pair}&marco=${tf}${m ? `&m=${encodeURIComponent(m)}` : ""}`} className="ml-auto pb-0.5 text-[14px] text-accent underline-offset-4 hover:underline" aria-label={`Precios históricos de ${base(pair)} en ${CALLED[tf]}`}>Precios</Link></div>
      <div className="h-[calc(clamp(560px,66vh,740px)+var(--pane))] max-sm:h-[calc(760px+var(--pane))] px-2 pt-2" style={{ "--pane": `${extra}px` } as React.CSSProperties}>{past.kind === "ok" && b ? <PriceChart past={past} book={b} layers={LAYERS} range={range} study ranked tech onHover={hover} marks={marks} priced={on} forming={now.candle} faint={now.dim} label={`Velas de ${CALLED[tf]} de ${base(pair)}`} /> : <p className="grid h-full place-items-center text-mut" role="status">{past.kind === "loading" ? "Cargando…" : <Off>Sin conexión</Off>}</p>}</div>
      <dl className="grid grid-cols-2 border-t border-line text-[14px]">{([["Volumen 24 h hasta ese cierre, USDT", f?.day?.usdt], [`Volumen 24 h hasta ese cierre, ${base(pair)}`, f?.day?.base]] as const).map(([n, v]) => <div key={n} data-fact={n} className={clsx("border-line px-5 py-3 first:border-r", !on && "text-mut")}><dt className="text-[13px] text-mut">{n}</dt><dd className="mt-0.5 break-words">{hide ? "—" : v ? exact(v) : f ? "Falta una vela" : "—"}</dd></div>)}</dl>
    </section>
  );
}
/** The words of Precios, with the state of its own question. */
function State({ got, p }: { got: Price; p: PriceNow }) {
  const kept = useKept(), lost = kept.lost || (got.kind === "ok" && got.lost);
  return lost ? <p className="text-[14px] font-semibold text-warn" data-price-state="lost">Sin conexión. No se sabe si es el precio de ahora.</p> : <Freshness p={p} />;
}

function Data({ tf, p: got }: { tf: Timeframe; p: Price }) {
  if (got.kind !== "ok") return <div><h3 className="font-semibold">{CALLED[tf]}</h3><p className="note mt-2">{got.kind === "loading" ? "Cargando…" : "Sin conexión"}</p></div>;
  const p = got.data, c = p.coverage;
  return (
    <div data-data={tf}><h3 className="font-semibold">{CALLED[tf]}</h3>{c ? <>
      <dl className="mt-2 space-y-1.5 text-[14px]">{([["Cobertura", `${(Math.floor((c.candles / (c.candles + c.missing)) * 10000) / 100).toFixed(2)}%`], ["Desde", date(c.first)], ["Velas presentes", c.candles.toLocaleString("en-US")], ["Faltantes", c.missing.toLocaleString("en-US")], ["Sin confirmar", String(p.pending)], ["En disputa", String(p.disputed)], ["Última descarga", when(p.brought.lastSuccess)]] as const).map(([a, b]) => <div key={a} className="flex justify-between gap-3"><dt className="text-mut">{a}</dt><dd>{b}</dd></div>)}</dl>
      {c.gaps.length ? <details className="mt-3 text-[14px]"><summary className="cursor-pointer text-accent">Huecos: {c.gaps.length}</summary><ul className="scroll mt-2 max-h-[220px] space-y-1.5 text-soft" tabIndex={0}>{c.gaps.toReversed().map((g) => <li key={g.from}><b className="font-medium text-warn">{many(g.candles)}</b>, {date(g.from)}, {time(g.from)}{g.candles > 1 ? ` a ${date(g.until)}, ${time(g.until)}` : ""}</li>)}</ul></details> : null}</> : <p className="note mt-2">No consta.</p>}</div>
  );
}

const Swatch = ({ open }: { open?: boolean }) => <i className={clsx("mr-2 inline-block h-3.5 w-2.5 rounded-sm align-[-2px]", open ? "border-[1.5px] border-dashed border-warn" : "border-2 border-accent")} aria-hidden />;
/** How the two charts match, by the clock and by nothing else. Here there are no signals, so nothing is said of the context of one. */
function relate(over: { tf: Timeframe; t: number } | null, four: CandlePage | null, day: CandlePage | null): { said: React.ReactNode; marks: (Mark & { on: Timeframe })[] } {
  if (!four || !day) return { said: <span className="text-mut">Cargando…</span>, marks: [] };
  const has = (d: number) => where(day.t, d) >= 0, mark = (d: number, kind: Mark["kind"], label: string) => (has(d) ? [{ on: "1d" as const, from: d, to: d, kind, label }] : []), missing = day.earlier ? <span className="text-mut"> Es anterior a lo que hay ahora en el gráfico de 1 día.</span> : <span className="text-warn"> Esa vela no está en los datos, y ninguna otra ocupa su lugar.</span>;
  if (over?.tf === "1d") {
    const mine = four.t.filter((t) => t >= over.t && t < closeOf(over.t)).length;
    return { said: <><span><b className="font-semibold">Vela de 1 día que cerró el {when(iso(closeOf(over.t)), true)}.</b> Hasta ese momento estaba abierta.</span><span className="text-soft"><Swatch open />{mine === 6 ? "Sus 6 velas de 4 horas." : mine ? `Hay ${mine} de sus 6 velas de 4 horas.` : "Sus velas de 4 horas no están ahora en ese gráfico."}</span></>, marks: mine ? [{ on: "4h", from: over.t, to: over.t + 72000, kind: "open", label: "Velas de ese día" }] : [] };
  }
  const d = daysOf(over?.t ?? four.t[four.t.length - 1]), same = d.own === d.closed;
  return {
    said: <><b className="font-semibold">{over ? "Vela" : "Última vela"} de 4 horas: cerró el {when(iso(d.at), true)}.</b><span data-closed><Swatch />Vela diaria cerrada en ese momento: {same ? "la de su propio día." : `la que cerró el ${when(iso(closeOf(d.closed)))}.`}{has(d.closed) ? null : missing}</span>{same ? null : <span className="text-soft" data-open><Swatch open />Su propio día cierra el {when(iso(closeOf(d.own)))}: aún estaba abierto.</span>}</>,
    marks: [...mark(d.closed, "closed", "Vela diaria cerrada"), ...(same ? [] : mark(d.own, "open", "Su día, aún abierto"))],
  };
}
