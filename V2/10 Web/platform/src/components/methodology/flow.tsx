"use client";

import clsx from "clsx";
import { ArrowDown, ArrowRight, CornerDownRight } from "lucide-react";
import * as React from "react";
import type { Methodology } from "@/lib/contract";
import { From } from "./from";

const STEPS: { name: string; text: string; off?: [string, string] }[] = [
  { name: "Cierra la vela", text: "Cada 4 horas y cada día, a hora UTC. Antes del cierre no se usa.", off: ["Binance no la tiene", "Queda un hueco. Nunca se rellena"] },
  { name: "Primera lectura", text: "Se descarga después del cierre. Todavía no está confirmada." },
  { name: "Segunda lectura", text: "Se pide otra vez, al menos 60 segundos después, y se compara.", off: ["No coincide", "En disputa: no se usa"] },
  { name: "Definitiva", text: "Las dos lecturas son iguales. Ya sirve para calcular.", off: ["Binance la corrige", "La serie se calcula de nuevo"] },
  { name: "Indicadores", text: "Volumen contra su media, ATR y pivotes." },
  { name: "Estructura y zonas", text: "Condición del mercado, soporte y resistencia, y si hubo reacción.", off: ["Poca historia", "Con menos de 150 velas no dice nada"] },
  { name: "Señal", text: "Una reacción con volumen alto se emite, se explica y se guarda.", off: ["Volumen ordinario", "“Sin señal confirmada”"] },
  { name: "Pantalla", text: "La plataforma la muestra con su estado y su verificación." },
];
const STATES = [["Temprana", "Se pidió antes de que cerrara", "Se guarda, no se usa", "text-mut"], ["Leída tras el cierre", "Una lectura", "Espera confirmación", "text-warn"], ["Definitiva", "Dos lecturas iguales", "Se usa", "text-up"], ["En disputa", "Dos lecturas distintas", "No se usa hasta resolverla", "text-down"]];

export function Flow({ m }: { m: Methodology }) {
  return (
    <>
      <p className="max-w-[74ch] text-[16px] text-soft">El camino de una vela, desde que cierra en Binance hasta que la ves. En cada paso puede detenerse, y entonces la pantalla dice por qué.</p>
      <section className="panel p-5" aria-label="Diagrama del flujo de datos">
        <ol className="grid gap-x-7 gap-y-6 sm:grid-cols-2 lg:grid-cols-4">{STEPS.map((s, i) => (
          <li key={s.name} className="relative flex flex-col">
            <div className={clsx("flex-1 rounded-lg border bg-bg p-3.5", s.name === "Definitiva" ? "border-up" : "border-line")}><div className="flex items-center gap-2.5"><span className="grid size-6 place-items-center rounded-full bg-raise text-[13px] font-semibold">{i + 1}</span><b className="text-[15px] font-semibold">{s.name}</b></div><p className="mt-1.5 text-[14px] text-soft">{s.text}</p></div>
            {i < STEPS.length - 1 ? <span aria-hidden className={clsx("absolute text-mut", "max-sm:-bottom-[22px] max-sm:left-1/2 max-sm:-translate-x-1/2", "sm:-right-6 sm:top-9", i % 2 === 1 && "sm:max-lg:hidden", i === 3 && "lg:hidden")}><ArrowRight className="size-5 max-sm:hidden" /><ArrowDown className="size-5 sm:hidden" /></span> : null}
            <div className="mt-2 min-h-[46px] pl-2 text-[13.5px]">{s.off ? <div className="flex gap-2"><CornerDownRight className="mt-0.5 size-4 shrink-0 text-warn" aria-hidden /><p><b className="font-semibold text-warn">{s.off[0]}.</b> <span className="text-soft">{s.off[1]}.</span></p></div> : null}</div>
          </li>))}</ol>
      </section>
      <div className="grid gap-5 lg:grid-cols-2">
        <section className="panel p-5"><h3 className="title">Los cuatro estados de una vela</h3><table className="mt-2 w-full text-left text-[14px]"><tbody>{STATES.map(([a, b, c, tone]) => <tr key={a} className="border-t border-line first:border-0"><th scope="row" className={clsx("py-2.5 pr-3 font-semibold", tone)}>{a}</th><td className="py-2.5 pr-3 text-soft">{b}</td><td className="py-2.5 text-soft">{c}</td></tr>)}</tbody></table></section>
        <section className="panel p-5"><h3 className="title">Si Binance corrige una vela</h3><ul className="mt-2 space-y-2.5 text-[15px] text-soft">{["La serie se calcula otra vez desde su primera vela.", "Lo que se emitió antes no se borra: cada diferencia se añade como un evento con su fecha.", "Una señal puede quedar retirada, revisada, o volver a ser válida.", "Mientras tanto, lo que no se puede comprobar dice “No verificada ahora”."].map((x) => <li key={x} className="flex gap-2.5"><span aria-hidden className="text-mut">–</span>{x}</li>)}</ul>
          <p className="note mt-4">El trabajo corre cinco veces al día. Si tu Mac está apagada, las velas llegan al encenderla.</p></section>
      </div>
      <From m={m} ids={["final", "steps", "signals", "corrections", "schedule"]} />
    </>
  );
}
