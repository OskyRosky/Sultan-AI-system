"use client";

import clsx from "clsx";
import { ListOrdered } from "lucide-react";
import * as React from "react";
import { at as where, exact } from "@/lib/candles";
import type { CandlePage } from "@/lib/contract";
import { base, ratio } from "@/lib/format";
import { place, reaches, share, times, top, type Unit } from "@/lib/volume";
import { moment } from "./chart-parts";
import { useAnswer } from "./use-answer";

/** The unit is one for all the charts that are open, and stays on going from one asset to another. It begins in coins, as the owner decided. */
let unit: Unit = "base";
const subs = new Set<() => void>(), follow = (f: () => void) => { subs.add(f); return () => void subs.delete(f); };
export const useUnit = (): [Unit, (u: Unit) => void] => [React.useSyncExternalStore(follow, () => unit, () => "base" as Unit), (u) => { unit = u; for (const f of subs) f(); }];

/** The number of the document of the rule. Null while it has not come, or if it cannot be read: then nothing is marked. */
export function useLeast(): number | null {
  const got = useAnswer<{ minimum: number | null }>("methodology/volume");
  return got.kind === "ok" ? got.data.minimum : null;
}

const many = (n: number) => `${n.toLocaleString("en-US")} ${n === 1 ? "vela" : "velas"}`;
export interface Sight { all: number; high: number; mean: number }
/** How many candles are in sight and confirmed, how many of them have a mean, and how many reach the number of the rule. */
export const sightOf = (b: CandlePage, from: number, to: number, least: number | null): Sight => { const n = { all: 0, high: 0, mean: 0 }; for (let k = 0; k < b.t.length; k++) if (b.t[k] >= from && b.t[k] <= to && b.state[k] === "c") { n.all++; if (times(b, k) !== null) n.mean++; if (reaches(b, k, least)) n.high++; } return n; };
/** What the marks are. It goes beside the name of the volume or, where there is no room, under the buttons. */
export function Legend({ unit, least, sight }: { unit: Unit; least: number | null; sight: Sight }) {
  const coming = useAnswer("methodology/volume").kind === "loading";            // nothing is said to have failed while it is on its way
  return <span data-legend>{unit === "usdt" ? "En USDT no hay línea ni marcas: la media es en monedas" : least === null ? (coming ? "" : "Sin marcas: no se pudo leer el 1.50 de la regla") : <><i className="mr-1.5 inline-block size-[7px] rounded-full bg-ink align-[1px]" aria-hidden />Llega a {least.toFixed(2)} veces su media: {sight.high.toLocaleString("en-US")} de {many(sight.mean)}. No es una señal</>}</span>;
}

/** Everything that is said of the volume, over the chart. It compares, and does not advise: a mark is not a signal. `t`: the candle that is pointed at or, without one, the last one. `from` and `to`: what is in sight. */
export function VolumeBar({ book: b, t, from, to, least, sight, ranked, busy, failed, fixed, pick }: { book: CandlePage; t: number; from: number; to: number; least: number | null; sight: Sight; ranked: boolean; busy: boolean; failed: boolean; fixed: number | null; pick: (t: number) => void }) {
  const [unit, setUnit] = useUnit(), [open, setOpen] = React.useState(false), coin = base(b.pair), i = where(b.t, t), x = i < 0 ? null : times(b, i);
  const first = React.useMemo(() => (open ? top(b, from, to, unit) : []), [open, b, from, to, unit]);
  const own = unit === "usdt" ? "usdt" : "base", rank = React.useMemo(() => (ranked && i >= 0 ? place(b, i, own) : null), [ranked, b, i, own]);
  const against = i < 0 ? null : b.state[i] !== "c" ? "Sin confirmar: no se compara" : x === null ? "Build no tiene media para esta vela" : `${ratio(x).replace("×", "")} veces su media`;
  const where_ = !rank || rank.why === "unconfirmed" ? null : rank.why === "coming" ? (failed ? "No se pudo traer su año anterior" : busy || fixed === t || i === b.t.length - 1 ? "Trayendo su año anterior…" : "Pulsa la vela para compararla con su año anterior") : rank.why === "history" ? "Sin un año de historia antes de ella: no se compara" : rank.why === "coverage" ? `Faltan velas de su año anterior: ${rank.of.toLocaleString("en-US")} de ${rank.expected.toLocaleString("en-US")}. No se compara`
    : `${rank.below === rank.of ? `Más alto que las ${many(rank.of)}` : rank.below === 0 ? `Ninguna de las ${many(rank.of)} fue más baja` : `Más alto que ${share(rank) ? `el ${share(rank)}%` : "menos del 1%"} de las ${many(rank.of)}`} ${rank.below === 0 ? "en su año anterior" : "de su año anterior"}${rank.equal ? `. Igual que ${rank.equal}` : ""}`;
  return (
    <div className="mx-1 mb-1" data-volume-tools data-unit={unit} data-least={least ?? ""} data-high={sight.high} data-in-sight={sight.all} data-from={from} data-to={to}>
      <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-[13.5px]">
        <div className="seg" role="group" aria-label="Unidad del volumen">{([["base", coin, `En ${coin}, con la media de las 20 velas anteriores`], ["usdt", "USDT", "En USDT"], ["times", "Veces su media", "Cuántas veces la media de las 20 velas anteriores"]] as const).map(([k, n, say]) => <button key={k} type="button" aria-pressed={unit === k} title={say} onClick={() => setUnit(k)} className="!min-h-8 !px-2.5">{n}</button>)}</div>
        <button type="button" aria-expanded={open} onClick={() => setOpen(!open)} className={clsx("inline-flex min-h-8 items-center gap-1.5 rounded-md px-2", open ? "bg-raise font-medium text-ink" : "text-soft hover:bg-raise/60")}><ListOrdered className="size-4" aria-hidden />Las 10 mayores</button>
        <span className="flex min-h-8 flex-wrap items-center gap-x-4" data-against>{against ? <b className="font-medium" data-times={x ?? ""}>{against}</b> : <span className="text-mut">{i < 0 ? "Esta vela no se compara" : ""}</span>}{where_ ? <span className={rank!.why ? "text-mut" : "text-soft"} data-place-year title={`Volumen en ${own === "usdt" ? "USDT" : coin}. Cuentan las velas confirmadas de los 365 días anteriores a esta, ${rank!.of.toLocaleString("en-US")} de ${rank!.expected.toLocaleString("en-US")}, y ninguna posterior. Una igual no cuenta como más baja.`}>{where_}</span> : null}</span>
        <span className="ml-auto pr-2 text-mut @min-[36rem]:hidden"><Legend unit={unit} least={least} sight={sight} /></span>
      </div>
      {open ? <ol className="scroll mt-1 flex gap-1.5 overflow-x-auto pb-1 text-[12.5px]" aria-label="Las 10 velas con más volumen del periodo a la vista" tabIndex={0} data-top>{first.length ? first.map((k, n) => { const y = times(b, k); return (
        <li key={b.t[k]} className="shrink-0"><button type="button" aria-pressed={fixed === b.t[k]} onClick={() => pick(b.t[k])} data-candle={b.t[k]} data-volume={unit === "times" ? y! : b[unit][k]} className={clsx("rounded-md border px-2.5 py-1 text-left leading-[18px]", fixed === b.t[k] ? "border-accent bg-raise" : "border-line hover:bg-raise/60")}><span className="block whitespace-nowrap text-mut">{n + 1}. {moment(b.t[k])}</span><span className="block whitespace-nowrap font-medium">{unit === "times" ? ratio(y) : `${exact(b[unit][k])} ${unit === "usdt" ? "USDT" : coin}`}{unit === "base" && y !== null ? <span className="ml-2 font-normal text-mut">{ratio(y)}</span> : null}</span></button></li>); }) : <li className="px-2 py-2 text-mut">Ninguna vela a la vista se puede comparar.</li>}</ol> : null}
    </div>
  );
}
