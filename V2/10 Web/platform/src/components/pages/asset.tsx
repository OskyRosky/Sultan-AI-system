"use client";

import clsx from "clsx";
import { ArrowLeft, ChevronLeft, ChevronRight } from "lucide-react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import * as React from "react";
import { at as where } from "@/lib/candles";
import type { AssetHealth, CandlePage, MarketAsset, MarketSide, Overview, Series, Signal, Timeframe, PriceNow } from "@/lib/contract";
import { closeOf, daysOf } from "@/lib/days";
import { amount, base, contextOf, DATA, price, ratio, SIDE, UNREAD, when } from "@/lib/format";
import { doubtful, fresh, listed, NAME, pageOf, read, valid, write } from "@/lib/market";
import { AssetDetail } from "../asset-health";
import { AssetSelect, Seg } from "../asset-picker";
import { ConditionMark, Missing, Off, SideMark, Tags, unsure, useKept, Wait } from "../bits";
import { LiveBox, type Now, useLive } from "../live";
import { Change, Place } from "../market/table";
import { drawable, type Layers, type Mark, PriceChart, RANGES, type Range } from "../price-chart";
import { RealAsset } from "../real/asset";
import { useShell } from "../shell";
import { Why } from "../signal-why";
import { Explained, Reading } from "../technical";
import { type Loaded, useAnswer } from "../use-answer";
import { type Past, useHistory } from "../use-history";

type Got = Loaded<{ series: Series; signals: Signal[]; minimum: number | null }>;
const LAYERS: Layers = { volume: true, zones: true, trend: true, signals: true }, TF: Timeframe[] = ["4h", "1d"], CALLED = { "4h": "4 horas", "1d": "1 día" } as const;
const iso = (t: number) => new Date(t * 1000).toISOString(), sec = (x: string) => Date.parse(x) / 1000;

/** One asset, everything together. It asks the same routes as Mercado, Precios, Señales and Salud, so it cannot say another thing. */
export const AssetPage = () => (useShell().view === "operational" ? <RealAsset /> : <DemoAsset />);

function DemoAsset() {
  const q = useSearchParams(), router = useRouter(), pair = (q.get("activo") ?? "BTCUSDT").slice(0, 20), known = /^[A-Z0-9]{2,12}USDT$/.test(pair);
  const back = read(new URLSearchParams(q.get("m") ?? "")), m = write(back), got = useAnswer<Overview>("overview"), all = got.kind === "ok" ? got.data.market : [], asset = all.find((a) => a.pair === pair) ?? null;
  const order = React.useMemo(() => { const some = listed(all, read(new URLSearchParams(m))), inside = some.some((a) => a.pair === pair); return { inside, list: inside ? some : listed(all, { ...read(new URLSearchParams(m)), buscar: "", condicion: "", senal: "", volumen: "", datos: "" }) }; }, [all, m, pair]);
  const at = order.list.findIndex((a) => a.pair === pair), narrow = order.inside && order.list.length < all.length;
  const go = (p: string) => router.replace(pageOf(p, m), { scroll: false }), name = known ? base(pair) : "Activo";
  const Next = ({ to, back: prev }: { to: MarketAsset | undefined; back?: boolean }) => { const Icon = prev ? ChevronLeft : ChevronRight, say = prev ? "Activo anterior" : "Activo siguiente", look = "inline-flex min-h-10 min-w-[84px] items-center gap-1 px-2.5 text-[14px]"; return to
    ? <Link href={pageOf(to.pair, m)} replace scroll={false} aria-label={`${say}: ${base(to.pair)}`} title={`${say}: ${base(to.pair)}`} className={clsx(look, "font-medium hover:bg-raise", !prev && "justify-end")}>{prev ? <Icon className="size-4" aria-hidden /> : null}{base(to.pair)}{prev ? null : <Icon className="size-4" aria-hidden />}</Link>
    : <span className={clsx(look, "text-mut", !prev && "justify-end")}>{prev ? "Primero" : "Último"}</span>; };
  return (
    <>
      <div className="mb-3 flex flex-wrap items-center justify-between gap-x-6 gap-y-2">
        <Link href={m ? `/?${m}` : "/"} className="inline-flex min-h-9 items-center gap-2 rounded-md text-[14.5px] text-accent underline-offset-4 hover:underline" data-back><ArrowLeft className="size-4" aria-hidden />Volver al mercado</Link>
        {at >= 0 ? <nav aria-label="Otros activos" className="flex flex-wrap items-center gap-3"><span className="text-[14px] text-soft" data-place>{at + 1} de {order.list.length}{narrow ? " con tus filtros" : !order.inside ? ". Fuera de tus filtros" : ""}</span>
          <div className="panel flex items-center overflow-hidden"><Next to={order.list[at - 1]} back /><i className="h-5 w-px bg-line" aria-hidden /><Next to={order.list[at + 1]} /></div></nav> : null}
      </div>
      <header className="mb-5 flex flex-wrap items-center gap-x-5 gap-y-3"><h1 className="text-[26px] font-semibold leading-tight">{name}{known ? <span className="font-normal text-mut">/USDT</span> : null}</h1>
        {asset ? <span className="text-[15px] text-soft">{NAME[name] ?? ""}{asset.contract === "perpetual" ? ", contrato perpetuo" : ""}</span> : null}
        <AssetSelect pair={known ? pair : "BTCUSDT"} timeframe="4h" take={go} say="Buscar activo" />{asset ? <PriceOfNow key={pair} a={asset} /> : null}</header>
      <Wait from={got} className="min-h-[640px]">{() => asset ? <Body key={pair} a={asset} m={m} /> : <section className="panel grid min-h-[300px] place-items-center p-6 text-center"><div><p className="text-soft">Ese activo no está entre los {all.length} de Sultan.</p><Link href={m ? `/?${m}` : "/"} className="mt-3 inline-block text-accent underline underline-offset-4">Ver el mercado</Link></div></section>}</Wait>
    </>
  );
}

/** One for the asset, and not one for each timeframe. */
const PriceOfNow = ({ a }: { a: MarketAsset }) => <LiveBox now={useLive(a.pair, "4h")} market={a.contract} className="sm:ml-auto sm:border-l sm:border-line sm:pl-6" />;

function Body({ a, m }: { a: MarketAsset; m: string }) {
  const four = useAnswer<{ series: Series; signals: Signal[]; minimum: number | null }>("series", { pair: a.pair, timeframe: "4h" }), day = useAnswer<{ series: Series; signals: Signal[]; minimum: number | null }>("series", { pair: a.pair, timeframe: "1d" }), health = useAnswer<AssetHealth>("asset", { pair: a.pair });
  const pastFour = useHistory(a.pair, "4h"), pastDay = useHistory(a.pair, "1d"), before: Record<Timeframe, Past> = { "4h": pastFour, "1d": pastDay };
  const got: Record<Timeframe, Got> = { "4h": four, "1d": day };
  const liveFour = useLive(a.pair, "4h"), liveDay = useLive(a.pair, "1d"), live: Record<Timeframe, Now> = { "4h": liveFour, "1d": liveDay };
  const priceFour = useAnswer<PriceNow>("price", { pair: a.pair, timeframe: "4h" }), priceDay = useAnswer<PriceNow>("price", { pair: a.pair, timeframe: "1d" });
  const [over, setOver] = React.useState<{ tf: Timeframe; t: number } | null>(null), [key, setKey] = React.useState<string | null>(null);
  const hover = React.useMemo(() => ({ "4h": (t: number | null) => setOver(t === null ? null : { tf: "4h", t }), "1d": (t: number | null) => setOver(t === null ? null : { tf: "1d", t }) }), []);
  // The same signals that Señales lists: those inside of what the chart has.
  const signals = React.useMemo(() => TF.flatMap((tf) => { const x = got[tf]; return x.kind === "ok" ? x.data.signals.filter((s) => sec(s.candle) >= x.data.series.t[0]) : []; }), [four, day]);
  const now = signals.filter((s) => s.current && valid(s)), waits = signals.filter((s) => s.current && doubtful(s)), past = signals.filter((s) => !now.includes(s) && !waits.includes(s)).sort((x, y) => y.published_at.localeCompare(x.published_at));
  const one = signals.find((s) => s.key === key) ?? now[0] ?? waits[0] ?? null, told = relate(over, one, four, day, pastFour.book, pastDay.book), ready = four.kind === "ok" && day.kind === "ok", minimum = four.kind === "ok" ? four.data.minimum : null;
  const marks = React.useMemo(() => ({ "4h": told.marks.filter((x) => x.on === "4h"), "1d": told.marks.filter((x) => x.on === "1d") }), [JSON.stringify(told.marks)]);
  return (
    <div className="grid gap-5">
      <div>
        <div className="grid gap-5 xl:grid-cols-2 xl:gap-y-0">{TF.map((tf) => <Side key={tf} a={a} s={a.sides[tf]} got={got[tf]} past={before[tf]} live={live[tf]} m={m} selected={one?.timeframe === tf ? one : null} take={setKey} hover={hover[tf]} marks={marks[tf]} />)}</div>
        <div className="panel mt-3 flex min-h-[78px] flex-wrap content-center items-center gap-x-8 gap-y-1.5 px-5 py-3 text-[14px]" data-days>{told.said}</div>
      </div>

      <Reading sides={{ "4h": { p: priceFour, book: pastFour.book }, "1d": { p: priceDay, book: pastDay.book } }} />
      <Explained />
      <div className="grid items-start gap-5 xl:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
        <section className="panel"><h2 className="title px-5 pt-4">Señales de {base(a.pair)}</h2>
          {!ready ? <p className="note px-5 pb-5 pt-2" role="status">{four.kind === "error" || day.kind === "error" ? "El servidor no respondió." : "Cargando…"}</p> : <>
            <Group title="Vigentes" none="Sin señal confirmada nueva, ni en 4 horas ni en 1 día." list={now} one={one} take={setKey} />
            {waits.length ? <Group title="Registradas, no verificadas ahora. No cuentan como vigentes" list={waits} one={one} take={setKey} /> : null}
            <Group title="Anteriores" none="Ninguna en el periodo de los gráficos." list={past} one={one} take={setKey} tall />
            <p className="note border-t border-line px-5 py-3">Las anteriores se listan sin decir cómo terminaron: no son un resultado.</p></>}</section>
        {one ? <Why wide s={one} need={minimum} head={`En ${CALLED[one.timeframe]}. `} /> : <section className="panel p-5"><h2 className="title">Sin señal vigente</h2><p className="note mt-2">{ready ? (past.length ? "Elige una anterior para ver por qué se emitió." : "No hay ninguna que explicar.") : "Cargando…"}</p></section>}
      </div>

      <section className="panel" aria-label="Datos y verificación"><div className="flex flex-wrap items-baseline justify-between gap-x-5 gap-y-1 px-5 pt-4"><h2 className="title">Datos y verificación de {base(a.pair)}</h2><Link href={`/salud?activo=${a.pair}${m ? `&m=${encodeURIComponent(m)}` : ""}`} className="text-[14px] text-accent underline-offset-4 hover:underline">Abrir Salud del sistema</Link></div>
        {health.kind === "ok" ? <AssetDetail h={health.data} /> : <p className="grid min-h-[300px] place-items-center text-mut" role="status">{health.kind === "loading" ? "Cargando…" : <Off>Sin conexión</Off>}</p>}</section>
    </div>
  );
}

/** One timeframe. Everything in it is of its own series: nothing passes from one to the other. */
function Side({ a, s, got, past, live, m, selected, take, hover, marks }: { a: MarketAsset; s: MarketSide; got: Got; past: Past; live: Now; m: string; selected: Signal | null; take: (k: string) => void; hover: (t: number | null) => void; marks: Mark[] }) {
  const tf = s.timeframe, [range, setRange] = React.useState<Range>(tf === "4h" ? "1M" : "6M"), doubt = unsure(useKept()), on = fresh(s) && !doubt, shut = s.state === "old, only its date", r = got.kind === "ok" ? got.data.series.row : null, here = `activo=${a.pair}&marco=${tf}${m ? `&m=${encodeURIComponent(m)}` : ""}`;
  const more = s.state === "waiting" ? `. Falta la del ${when(s.nextAt)}` : s.state === "old" ? `. Faltan ${s.behind} velas` : s.reason && UNREAD[s.reason] ? `: ${UNREAD[s.reason]}` : "";
  const go = "text-[14px] text-accent underline-offset-4 hover:underline", { view } = useShell();
  return (
    <section className="panel flex min-w-0 flex-col xl:row-span-5 xl:grid xl:grid-cols-[minmax(0,1fr)] xl:grid-rows-subgrid" aria-label={`${base(a.pair)} en ${CALLED[tf]}`} data-side={tf} data-state={s.state}>
      <div className="flex flex-wrap items-center gap-x-4 gap-y-1 px-5 pt-4"><h2 className="text-[17px] font-semibold">{CALLED[tf]}</h2>
        <span className={clsx("text-[15px]", !on && "text-mut")} data-condition>{s.condition ? <ConditionMark c={s.condition} dim={!on} /> : s.enoughHistory === false ? "Menos de 150 velas" : null}</span>
        <span className="ml-auto"><Seg items={Object.keys(RANGES) as Range[]} value={range} set={setRange} label={`Rango del gráfico de ${CALLED[tf]}`} /></span></div>
      <p className="px-5 pt-0.5 text-[13.5px]" data-fresh><b className={clsx("font-semibold", on ? "text-up" : s.state.startsWith("old") ? "text-down" : "text-warn")}>{doubt ?? DATA[s.state]}</b><span className="text-mut">{more}. Última vela: {when(s.closedAt, true)}</span>{shut ? <span className="text-mut">. Su historia se conserva; no hay cifras de ahora.</span> : null}{!on && !doubt && view === "demo" ? <span className="text-synth"> Estado inventado para la demostración.</span> : null}</p>
        <div className="flex flex-wrap items-end gap-x-6 gap-y-2 px-5 pt-3"><div><div className={clsx("text-[28px] font-semibold leading-none", !on && "text-mut")} data-close>{price(s.close)}</div><div className="note mt-1">Cierre</div></div>
          <dl className={clsx("flex gap-x-5 text-[15px]", !on && "text-mut")}>{([["24 h", s.moves.d1], ["7 días", s.moves.d7], ["30 días", s.moves.d30]] as const).map(([n, x]) => <div key={n} data-move={n}><dd className="leading-tight"><Change m={x} on={on} /></dd><dt className="note mt-1">{n}</dt></div>)}</dl>
          <span className="ml-auto flex gap-4 pb-0.5"><Link href={`/precios?${here}`} className={go} aria-label={`Precios históricos de ${base(a.pair)} en ${CALLED[tf]}`}>Precios</Link><Link href={`/senales?${here}`} className={go} aria-label={`Señales y motores de ${base(a.pair)} en ${CALLED[tf]}`}>Señales</Link></span></div>
        <div className="h-[clamp(480px,58vh,640px)] max-sm:h-[600px] px-2 pt-2">{got.kind === "ok" && past.kind === "ok" && past.book ? <PriceChart past={past} book={past.book} series={got.data.series} signals={got.data.signals} layers={LAYERS} range={range} selected={selected} onSelect={take} onHover={hover} marks={marks} priced={!doubt} forming={live.candle} faint={live.dim} label={`Velas de ${CALLED[tf]} de ${base(a.pair)}`} /> : <p className="grid h-full place-items-center text-mut" role="status">{got.kind === "error" || past.kind === "error" ? <Off>Sin conexión</Off> : "Cargando…"}</p>}</div>
        <dl className="grid flex-1 grid-cols-3 border-t border-line text-[14px] max-sm:grid-cols-1">{([["Soporte", <Place key="s" z={s.support} s={s} />], ["Resistencia", <Place key="r" z={s.resistance} s={s} />], ["Volumen", s.volumeRatio === null ? "—" : <><span>{ratio(s.volumeRatio)} su media{on && s.volumeHigh ? ", alto" : ""}</span><span className="block text-[12.5px] text-mut">{r ? `${amount(r.volume)} ${base(a.pair)} contra ${amount(r.volume_mean)}` : ""}</span></>]] as [string, React.ReactNode][]).map(([n, v]) => <div key={n} data-fact={n} className={clsx("border-line px-5 py-3 max-sm:border-b max-sm:last:border-0 sm:border-r sm:last:border-0", !on && "text-mut")}><dt className="text-[13px] text-mut">{n}</dt><dd className="mt-0.5">{v}</dd></div>)}</dl>
    </section>
  );
}

function Group({ title, list, none, one, take, tall }: { title: string; list: Signal[]; none?: string; one: Signal | null; take: (k: string) => void; tall?: boolean }) {
  return (
    <div className="mt-3" data-group={title.split(",")[0]}><h3 className="border-y border-line bg-raise/50 px-5 py-1.5 text-[13.5px] font-semibold text-soft">{title}{tall && list.length ? <span className="ml-2 font-normal text-mut">{list.length}</span> : null}</h3>
      {list.length === 0 ? <p className="note px-5 py-3">{none}</p> : <ul className={clsx("divide-y divide-line", tall && "scroll max-h-[336px]")} tabIndex={tall ? 0 : undefined} aria-label={tall ? title : undefined}>{list.map((x) => (
        <li key={x.key}><button type="button" onClick={() => take(x.key)} aria-pressed={x.key === one?.key} className={clsx("grid min-h-11 w-full grid-cols-[58px_84px_1fr] items-center gap-x-3 gap-y-1 px-5 py-2 text-left text-[14px] sm:grid-cols-[54px_80px_minmax(0,1fr)_auto] sm:gap-x-2", x.key === one?.key ? "bg-raise" : "hover:bg-raise/50")}>
          <span className="text-soft">{CALLED[x.timeframe]}</span><SideMark side={x.side} doubt={doubtful(x)} /><span className="whitespace-nowrap text-soft">{when(x.published_at)}{drawable(x) ? null : <span className="block text-[12.5px] text-warn">fuera del gráfico</span>}</span><span className="max-sm:col-span-3 sm:text-right"><Tags s={x} /><Missing s={x} /></span></button></li>))}</ul>}</div>
  );
}

const Swatch = ({ open }: { open?: boolean }) => <i className={clsx("mr-2 inline-block h-3.5 w-2.5 rounded-sm align-[-2px]", open ? "border-[1.5px] border-dashed border-warn" : "border-2 border-accent")} aria-hidden />;

/**
 * Between the two charts. A 4h candle belongs to a day that, almost always, had not closed yet: it is marked apart from the last day that had closed then,
 * which is the one that the engine looks at. Closed is said by the clock; available or verified, only by the producer. A day that is not in the data is told, and no other one takes its place.
 * What rules: the candle that is under the cursor; if there is none, the 4h signal that is chosen, with the day that the engine recorded; if not, the last 4h candle.
 */
function relate(over: { tf: Timeframe; t: number } | null, one: Signal | null, four: Got, day: Got, mine4: CandlePage | null, mine1: CandlePage | null): { said: React.ReactNode; marks: (Mark & { on: Timeframe })[] } {
  if (four.kind !== "ok" || day.kind !== "ok" || !mine4 || !mine1) return { said: <span className="text-mut">{four.kind === "error" || day.kind === "error" ? "Sin conexión" : "Cargando…"}</span>, marks: [] };
  const state = day.data.series.row.data_state, has = (d: number) => where(mine1.t, d) >= 0, at = (d: number, kind: Mark["kind"], label: string) => (has(d) ? [{ on: "1d" as const, from: d, to: d, kind, label }] : []), missing = mine1.earlier ? <span className="text-mut"> Es anterior a lo que hay ahora en el gráfico de 1 día.</span> : <span className="text-warn"> Esa vela no está en los datos, y ninguna otra ocupa su lugar.</span>;
  if (over?.tf === "1d") {
    const mine = mine4.t.filter((t) => t >= over.t && t < closeOf(over.t)).length;
    return { said: <><span><b className="font-semibold">Vela de 1 día que cerró el {when(iso(closeOf(over.t)), true)}.</b> Hasta ese momento estaba abierta.</span><span className="text-soft"><Swatch open />{mine === 6 ? "Sus 6 velas de 4 horas" : mine ? `Hay ${mine} de sus 6 velas de 4 horas` : "Sus velas de 4 horas no están en ese gráfico"}{mine === 6 ? ": las cinco primeras cerraron antes que el día." : "."}</span></>, marks: mine ? [{ on: "4h", from: over.t, to: over.t + 72000, kind: "open", label: "Velas de ese día" }] : [] };
  }
  const signal = !over && one?.timeframe === "4h" && drawable(one) && one.daily_candle ? one : null, open = over?.t ?? (signal ? sec(signal.candle) : four.data.series.t[four.data.series.t.length - 1]), d = daysOf(open), closed = signal ? sec(signal.daily_candle!) : d.closed, same = d.own === closed;
  const head = signal ? `${doubtful(signal) ? "Señal registrada" : "Señal"} ${SIDE[signal.side].toLowerCase()} de 4 horas, publicada el ${when(signal.published_at, true)}.` : `${over ? "Vela" : "Última vela"} de 4 horas: cerró el ${when(iso(d.at), true)}.`;
  return {
    said: <><b className="font-semibold">{head}</b>
      <span data-closed><Swatch />Vela diaria cerrada en ese momento: {!signal && same ? "la de su propio día." : `la que cerró el ${when(iso(closeOf(closed)))}.`}{has(closed) ? null : missing}
        {signal ? <span data-context className={contextOf(signal).verified ? undefined : "text-warn"}> {contextOf(signal).said}</span> : null}{state !== "current" ? <span className="text-warn"> Hoy la serie de 1 día está así: {DATA[state].toLowerCase()}.</span> : signal ? null : <span className="text-mut"> Cerrada no quiere decir verificada.</span>}</span>
      {same ? null : <span className="text-soft" data-open><Swatch open />Su propio día cierra el {when(iso(closeOf(d.own)))}: aún estaba abierto.</span>}</>,
    marks: [...at(closed, "closed", signal && contextOf(signal).available ? "Vela diaria de su contexto" : "Vela diaria cerrada"), ...(same ? [] : at(d.own, "open", "Su día, aún abierto"))],
  };
}
