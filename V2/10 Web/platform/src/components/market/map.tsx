"use client";

import clsx from "clsx";
import { Waypoints } from "lucide-react";
import Link from "next/link";
import * as React from "react";
import type { Condition, MarketAsset, MarketSide, MarketSignal } from "@/lib/contract";
import { base, CONDITION, DATA, percent, price, ratio, SIDE, time, unverified, when } from "@/lib/format";
import { doubtful, fresh, move, pageOf, type Color, valid } from "@/lib/market";
import { ConditionMark, Shape } from "../bits";

const TONE: Record<Condition, string> = { rising: "var(--up)", falling: "var(--down)", ranging: "var(--side)", indeterminate: "var(--none)" };
/** From which change the colour does not get stronger. */
export const TOP: Partial<Record<Color, number>> = { cambio24: 5, cambio7: 12, cambio30: 25 };
export const mix = (tone: string, deep: number) => `color-mix(in oklab, ${tone} ${deep}%, var(--panel))`;

function paint(s: MarketSide, c: Color): string {
  if (!fresh(s)) return "repeating-linear-gradient(135deg, var(--raise) 0 7px, var(--panel) 7px 14px)";
  if (c === "condicion") return s.condition ? mix(TONE[s.condition], 34) : "var(--raise)";
  if (c === "volumen") return s.volumeRatio === null ? "var(--raise)" : mix("var(--accent)", s.volumeHigh ? 46 : 6 + Math.min(1.5, s.volumeRatio) * 11);
  const v = move(s, c)?.value ?? null;
  return v === null ? "var(--raise)" : mix(v >= 0 ? "var(--up)" : "var(--down)", 9 + Math.min(1, Math.abs(v) / TOP[c]!) * 37);
}

export function MarketMap({ list, tf, color, whole, back }: { back: string; whole: boolean; list: MarketAsset[]; tf: "4h" | "1d"; color: Color }) {
  return <ul className={clsx("mt-4 grid flex-1 grid-cols-2 content-start", whole ? "auto-rows-fr" : "auto-rows-[118px]", "gap-2 sm:grid-cols-4 lg:grid-cols-5 xl:grid-cols-6 min-[112rem]:grid-cols-8")}>{list.map((a) => <li key={a.pair} data-tile={a.pair}><Tile a={a} s={a.sides[tf]} color={color} back={back} /></li>)}</ul>;
}

function Tile({ a, s, color, back }: { back: string; a: MarketAsset; s: MarketSide; color: Color }) {
  const on = fresh(s), name = base(a.pair), here = `activo=${a.pair}&marco=${s.timeframe}`, m = move(s, color);
  const said = s.signals.map((x) => `${valid(x) ? "señal vigente" : doubtful(x) ? "registrada, no verificada ahora:" : "señal retirada"} ${SIDE[x.side].toLowerCase()}${valid(x) && unverified(x) ? `, sin verificar ${unverified(x)!.parts}` : ""}`).join("; ");
  return (
    <div className="relative h-full min-h-[108px] rounded-lg hover:outline hover:outline-2 hover:outline-[var(--soft)]" style={{ background: paint(s, color) }}>
      <Link href={pageOf(a.pair, back)} title={`Abrir ${name}`} className="flex h-full flex-col rounded-lg px-3 py-2.5">
        <b className="pr-9 text-[15px] font-semibold">{name}</b>
        {!on ? <span className="mt-1 block text-[13px] text-soft">{DATA[s.state]}{s.state === "old" ? `: faltan ${s.behind}` : ""}<span className="block text-[12.5px] text-mut" data-last>Última vela: {when(s.closedAt)}{s.state === "waiting" && s.nextAt ? `. Falta la de ${time(s.nextAt)}` : ""}</span></span>
          : color === "condicion" ? <span className="block text-[14px] font-semibold leading-6">{s.condition ? CONDITION[s.condition] : "Poca historia"}</span>
          : color === "volumen" ? <span className="block text-[17px] font-semibold leading-6">{ratio(s.volumeRatio)}</span>
          : m?.value != null ? <span className="block text-[17px] font-semibold leading-6">{percent(m.value)}</span> : <span className="mt-1 block text-[13px] text-soft">{m?.why === "history" ? "Sin historia suficiente" : "Sin vela de referencia"}</span>}
        {on ? <Spark of={s.spark} /> : null}
        <span className={clsx("mt-auto flex items-center justify-between gap-2 text-[13px]", on ? "text-ink" : "text-mut")}><span className="truncate">{price(s.close)}</span>{on ? <ConditionMark c={s.condition} label={false} /> : null}</span>
      </Link>
      <Link href={`/senales?${here}`} aria-label={`Ver señales y motores de ${name}${said ? `: ${said}` : ""}`} title={said || "Ver señales y motores"} className="absolute right-1 top-1 grid min-h-8 min-w-8 place-items-center rounded-md text-soft hover:bg-panel/60 hover:text-ink">
        {s.signals.length ? <span className="flex gap-1">{s.signals.map((x) => <Mark key={x.key} x={x} className="size-3.5" />)}</span> : <Waypoints className="size-3.5 opacity-60" aria-hidden />}</Link>
    </div>
  );
}

/** Its shape, and a point if the producer verifies it only in part. Which part is told by the title, the table and Señales. */
const Mark = ({ x, className }: { x: Pick<MarketSignal, "side" | "state" | "verification" | "doubt">; className: string }) => <span className="relative inline-flex"><Shape side={x.side} doubt={doubtful(x)} className={className} />{valid(x) && unverified(x) ? <i data-part className="absolute -bottom-1 -right-1 size-[7px] rounded-full border border-panel bg-warn" /> : null}</span>;

/** The closes of its own series. Where a candle is missing the line is cut, and never joined. */
export function Spark({ of }: { of: (number | null)[] }) {
  const seen = of.filter((x): x is number => x !== null);
  if (seen.length < 2) return <span className="flex-1" />;
  const lo = Math.min(...seen), hi = Math.max(...seen);
  let pen = false;
  const d = of.map((x, i) => { if (x === null) { pen = false; return ""; } const p = `${pen ? "L" : "M"}${((i / (of.length - 1)) * 100).toFixed(2)} ${(20 - ((x - lo) / (hi - lo || 1)) * 18).toFixed(2)}`; pen = true; return p; }).join("");
  return <svg viewBox="0 0 100 22" preserveAspectRatio="none" className="my-1 min-h-5 w-full flex-1" aria-hidden><path d={d} fill="none" stroke="var(--ink)" strokeOpacity="0.75" strokeWidth="1.4" vectorEffect="non-scaling-stroke" /></svg>;
}

export function Legend({ color, tf, minimum }: { color: Color; tf: "4h" | "1d"; minimum: number | null }) {
  const Box = ({ bg, children }: { bg: string; children: React.ReactNode }) => <span className="inline-flex items-center gap-2"><i className="size-3 rounded-sm border border-line" style={{ background: bg }} />{children}</span>, top = TOP[color];
  return (
    <p className="mt-3.5 flex flex-wrap gap-x-5 gap-y-1 text-[13.5px] text-soft">
      {top ? <><Box bg={mix("var(--up)", 40)}>Sube</Box><Box bg={mix("var(--down)", 40)}>Baja</Box><span className="text-mut">Más fuerte cuanto más cambió, hasta {top}%</span></>
        : color === "condicion" ? (Object.keys(TONE) as Condition[]).map((c) => <Box key={c} bg={mix(TONE[c], 34)}>{CONDITION[c]}</Box>)
        : <><Box bg={mix("var(--accent)", 46)}>Alto{minimum ? `, desde ${minimum.toFixed(2)}×` : ""}</Box><Box bg={mix("var(--accent)", 15)}>Ordinario</Box></>}
      <Box bg="repeating-linear-gradient(135deg, var(--raise) 0 3px, var(--panel) 3px 6px)">Sin dato al día</Box><span className="inline-flex items-center gap-1.5"><Shape side="bullish" className="size-3" /><Shape side="bearish" className="size-3" />Señal vigente</span><span className="inline-flex items-center gap-2"><Mark x={{ side: "bearish", state: "issued", verification: "verified in part", doubt: null }} className="size-3" />Vigente, verificada en parte</span><span className="inline-flex items-center gap-1.5"><Shape side="bullish" doubt className="size-3" /><Shape side="bearish" doubt className="size-3" />Registrada, no verificada ahora</span><span className="text-mut">Línea: cierres de los últimos {tf === "4h" ? "7" : "30"} días</span></p>
  );
}
