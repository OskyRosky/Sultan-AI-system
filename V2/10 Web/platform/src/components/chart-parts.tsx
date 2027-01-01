"use client";

import clsx from "clsx";
import { X } from "lucide-react";
import * as React from "react";
import { at as where, change, exact, type Measure } from "@/lib/candles";
import type { CandlePage, Forming } from "@/lib/contract";
import { base, date, percent, signOf, time } from "@/lib/format";

export const moment = (t: number) => `${date(t * 1000)}, ${time(t * 1000)}`;
const Fact = ({ name, raw, children, unit, tone, bare, short }: { name: string; bare?: boolean; short?: string; raw?: string; children: React.ReactNode; unit?: string; tone?: string }) => (
  <span className="whitespace-nowrap" title={raw}>{bare ? null : <span className="mr-1.5 text-mut">{short ? <><span className="@min-[40rem]:hidden">{short}</span><span className="@max-[40rem]:hidden">{name}</span></> : name}</span>}<b className={clsx("font-medium", tone)} data-value={name}>{children}</b>{unit ? <span className="ml-1 text-mut">{unit}</span> : null}</span>
);

const Trades = ({ n }: { n: number }) => <Fact name="Operaciones" short="Oper." raw={`Número de operaciones: ${n}`}>{n.toLocaleString("en-US")}</Fact>;

/** The line over the chart. The figures are those of the source, digit by digit: in the title, as they are stored. Its height does not change, so that nothing jumps. */
export function Ohlcv({ book, t, pointed, forming }: { book: CandlePage; t: number; pointed: boolean; forming?: Forming | null }) {
  const i = where(book.t, t), look = "flex min-h-[66px] flex-wrap content-start gap-x-6 px-2 text-[13.5px] leading-[22px] @min-[76rem]:min-h-[44px] @min-[104rem]:min-h-[22px]", part = "flex flex-wrap gap-x-4";
  const head = <span className="whitespace-nowrap"><b className="font-semibold" data-when>{moment(t)}</b><span className="text-mut"> · {time(t * 1000, "UTC")} UTC{pointed || (i >= 0 && book.state[i] !== "c") ? "" : " · Última vela"}</span></span>;
  if (i < 0 && forming && forming.t === t) return (
    <div className={look} data-ohlcv data-forming={t}><span className={clsx(part, "@max-[76rem]:basis-full")}>{head}<span className="font-medium text-accent">Provisional · vela en formación</span><Trades n={forming.trades} /></span>
      <span className={clsx(part, "@max-[76rem]:basis-full")}>{([["A", "Apertura", forming.o], ["Máx", "Máximo", forming.h], ["Mín", "Mínimo", forming.l], ["Ahora", "Precio actual", forming.c]] as const).map(([n, long, x]) => <Fact key={n} name={n} raw={`${long}: ${x}`}>{exact(x)}</Fact>)}</span>
      <span className={part}><Fact name="Volumen" raw={`En ${base(book.pair)}: ${forming.base}`} unit={base(book.pair)}>{exact(forming.base)}</Fact><Fact bare name="Volumen" raw={`En USDT: ${forming.usdt}`} unit="USDT">{exact(forming.usdt)}</Fact></span></div>);
  if (i < 0) return <div className={look} data-ohlcv>{head}<span className="text-warn">Esta vela no está en los datos. No se rellena.</span></div>;
  const c = change(book, i), coin = base(book.pair), s = book.state[i], up = c === null ? 0 : signOf(c, 2);
  return (
    <div className={look} data-ohlcv data-open={book.t[i]}>
      <span className={clsx(part, "@max-[76rem]:basis-full")}>{head}<Fact name="Cambio" raw="Desde el cierre de la vela anterior" tone={up > 0 ? "text-up" : up < 0 ? "text-down" : undefined}>{c === null ? (i === 0 ? "Primera vela" : "Falta la anterior") : percent(c, 2)}</Fact><Trades n={book.trades[i]} />
        {s === "c" ? null : <span className="font-medium text-warn">{s === "p" ? "Sin confirmar" : "En disputa: su segunda lectura dio otros valores"}</span>}</span>
      <span className={clsx(part, "@max-[76rem]:basis-full")}>{([["A", "Apertura", book.o[i]], ["Máx", "Máximo", book.h[i]], ["Mín", "Mínimo", book.l[i]], ["C", "Cierre", book.c[i]]] as const).map(([n, long, x]) => <Fact key={n} name={n} raw={`${long}: ${x}`}>{exact(x)}</Fact>)}</span>
      <span className={part}><Fact name="Volumen" raw={`En ${coin}: ${book.base[i]}`} unit={coin}>{exact(book.base[i])}</Fact><Fact bare name="Volumen" raw={`En USDT: ${book.usdt[i]}`} unit="USDT">{exact(book.usdt[i])}</Fact></span>
    </div>
  );
}

const span = (s: number) => { const d = Math.floor(s / 86400), h = Math.round((s % 86400) / 3600); return [d ? `${d.toLocaleString("en-US")} ${d === 1 ? "día" : "días"}` : "", h ? `${h} horas` : ""].filter(Boolean).join(" y "); };
/** What there is between two candles. It describes the past, and nothing else. */
export function Measured({ m, from, clear }: { m: Measure | null; from: number | null; clear: () => void }) {
  const up = m ? signOf(m.percent, 2) : 0;
  return (
    <div className="mx-1 mb-1 flex items-start gap-3 rounded-md border border-line bg-raise/50 py-1 pl-3 pr-1 text-[13.5px]" data-measure role="status">
      <div className="flex flex-wrap items-center gap-x-5 py-1.5">{m ? <><span className="whitespace-nowrap text-soft">{moment(m.from)} a {moment(m.to)}</span><b className={clsx("font-semibold", up > 0 ? "text-up" : up < 0 ? "text-down" : undefined)}>{percent(m.percent, 2)}</b><span title={`${m.b} menos ${m.a}`}>{m.difference.startsWith("-") ? "" : "+"}{exact(m.difference)} USDT</span>
        <span className="text-soft">{m.candles.toLocaleString("en-US")} {m.candles === 1 ? "vela" : "velas"}, {span(m.seconds)}</span>{m.missing ? <span className="text-warn">Faltan {m.missing} velas en medio</span> : null}<span className="text-mut">De cierre a cierre</span></>
        : <span className="text-soft">{from === null ? "Elige la primera vela." : `Desde ${moment(from)}. Elige la segunda vela.`}</span>}</div>
      <button type="button" onClick={clear} aria-label="Quitar la medida" title="Quitar la medida" className="ml-auto grid size-8 shrink-0 place-items-center rounded-md text-soft hover:bg-raise"><X className="size-4" aria-hidden /></button>
    </div>
  );
}
