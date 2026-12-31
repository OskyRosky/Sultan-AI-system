"use client";

import clsx from "clsx";
import { ShieldCheck, TriangleAlert } from "lucide-react";
import * as React from "react";
import type { Methodology } from "@/lib/contract";
import { FOUND, PATH } from "@/lib/drawing";
import { date } from "@/lib/format";
import { From } from "./from";

/** The Spanish, step by step, beside the official text from which it was written. `From` says if that text changes. */
const STEPS = [
  { name: "Pivotes", ask: "¿Dónde giró el precio?", bull: "Un pivote mínimo es una vela cuyo mínimo no está por encima de los mínimos de las tres velas anteriores ni de las tres siguientes. El pivote máximo es su espejo.", bear: "Un pivote máximo es una vela cuyo máximo no está por debajo de los máximos de las tres velas anteriores ni de las tres siguientes. El pivote mínimo es su espejo.", more: "Solo se conoce cuando cierran esas tres velas siguientes. Por eso la última vela nunca puede ser un pivote.", official: ["Pivot low"] },
  { name: "Condición", ask: "¿Hacia dónde va?", bull: "Compara los dos últimos pivotes máximos y los dos últimos mínimos. Si ambos pares suben, va al alza. Una señal alcista solo cabe al alza o en lateral.", bear: "Compara los dos últimos pivotes máximos y los dos últimos mínimos. Si ambos pares bajan, va a la baja. Una señal bajista solo cabe a la baja o en lateral.", more: "Es lateral si cada par difiere como mucho en 1 ATR, el movimiento medio de las 14 velas anteriores. En cualquier otro caso es indeterminada, y no hay señal.", official: ["Condition", "Allowed", "ATR"] },
  { name: "Zona", ask: "¿Dónde ha reaccionado antes?", bull: "Agrupa los pivotes mínimos de las últimas 120 velas que quedaron casi a la misma altura. Con dos o más, esa franja es un soporte.", bear: "Agrupa los pivotes máximos de las últimas 120 velas que quedaron casi a la misma altura. Con dos o más, esa franja es una resistencia.", more: "Entre un pivote y el siguiente, el precio tuvo que alejarse de la zona al menos 1 ATR. Se usa la zona más cercana al cierre anterior.", official: ["Group", "Zone", "Two touches", "Zone used"] },
  { name: "Reacción", ask: "¿Reaccionó ahora?", bull: "La vela anterior no cerró por debajo de la zona. Esta baja hasta tocarla y cierra por encima de su borde superior.", bear: "La vela anterior no cerró por encima de la zona. Esta sube hasta tocarla y cierra por debajo de su borde inferior.", more: "Si no cierra fuera de la zona, no hay reacción.", official: ["Reaction"] },
  { name: "Volumen", ask: "¿Lo confirma el volumen?", bull: "El volumen de esa vela es al menos 1.5 veces la media de las 20 velas anteriores. Entonces hay señal alcista confirmada.", bear: "El volumen de esa vela es al menos 1.5 veces la media de las 20 velas anteriores. Entonces hay señal bajista confirmada.", more: "Con menos, el volumen es ordinario y la pantalla dice “sin señal confirmada”.", official: ["High volume"] },
  { name: "Niveles", ask: "¿Qué la invalidaría?", bull: "La invalidación es el borde inferior de la zona. El objetivo queda a la misma distancia del cierre, hacia arriba.", bear: "La invalidación es el borde superior de la zona. El objetivo queda a la misma distancia del cierre, hacia abajo.", more: "Son niveles de la regla, no un pronóstico.", official: ["Invalidation, target"] },
];

export function Birth({ m }: { m: Methodology }) {
  const [at, setAt] = React.useState(0), [bull, setBull] = React.useState(true), s = STEPS[at];
  return (
    <>
      <p className="max-w-[74ch] text-[16px] text-soft">Sultan busca un solo patrón: que el precio reaccione en una zona conocida, con volumen alto. Seis pasos, en orden. Si uno falla, no hay señal.</p>
      <section className="panel overflow-hidden">
        <div className="flex flex-wrap items-center gap-x-4 border-b border-line pr-5"><div role="tablist" aria-label="Pasos" className="scroll flex px-3">{STEPS.map((x, i) => <button key={x.name} type="button" role="tab" aria-selected={i === at} onClick={() => setAt(i)} onKeyDown={(e) => { if (e.key === "ArrowRight") setAt((at + 1) % STEPS.length); if (e.key === "ArrowLeft") setAt((at + STEPS.length - 1) % STEPS.length); }} className={clsx("min-h-12 whitespace-nowrap border-b-2 px-3.5 text-[15px] font-medium", i === at ? "border-accent text-ink" : "border-transparent text-mut hover:text-ink")}><span className="mr-2 text-mut">{i + 1}</span>{x.name}</button>)}</div>
          <div className="seg my-2 ml-auto max-sm:ml-4" role="group" aria-label="Lado de la señal"><button type="button" aria-pressed={bull} onClick={() => setBull(true)}>Alcista</button><button type="button" aria-pressed={!bull} onClick={() => setBull(false)}>Bajista</button></div></div>
        <div className="grid grid-cols-[minmax(0,1fr)] lg:grid-cols-[minmax(0,1.45fr)_minmax(0,1fr)]" role="tabpanel">
          <figure className="border-line p-5 max-lg:border-b lg:border-r"><div className="scroll"><Drawing step={at} bull={bull} /></div><figcaption className="note mt-2">Dibujo inventado para explicar. El motor de Build lo reconoce como una señal {bull ? "alcista" : "bajista"} de la regla 1.0.</figcaption></figure>
          <div className="p-6"><h3 className="text-[22px] font-semibold">{s.ask}</h3><p className="mt-2 text-[16px]">{bull ? s.bull : s.bear}</p><p className="mt-2 text-[15px] text-soft">{s.more}</p>
            <div className="mt-5 border-t border-line pt-4"><div className="text-[14px] font-semibold">Texto oficial de la regla{bull ? "" : ", escrito para soporte; en resistencia es su espejo"}</div>
              <dl lang="en" className="mt-2 space-y-3 text-[14px]">{s.official.map((n) => { const x = m.rule.elements.find((e) => e.name === n); return x ? <div key={n}><dt className="font-medium">{n}</dt><dd className="text-soft">{x.text}</dd></div> : null; })}</dl></div></div>
        </div>
        <details className="border-t border-line px-5 py-3"><summary className="min-h-8 text-[15px] font-medium text-accent">Cuándo se rompe una tendencia y cómo se recupera</summary><ol lang="en" className="mb-2 mt-2 max-w-[90ch] list-decimal space-y-2 pl-5 text-[14px] text-soft">{m.rule.broken.map((x) => <li key={x}>{x}</li>)}</ol></details>
        <p className="flex flex-wrap items-center gap-2 border-t border-line px-5 py-3 text-[14px] text-soft">{m.rule.matches ? <ShieldCheck className="size-[18px] text-up" aria-hidden /> : <TriangleAlert className="size-[18px] text-down" aria-hidden />}{m.rule.matches ? "Regla 1.0, congelada. Su huella coincide con la aprobada" : "La huella de la regla no coincide con la aprobada"} el {date(`${m.rule.approved}T12:00:00Z`)}: <code className="text-[13px]">{m.rule.fingerprint.slice(0, 16)}</code></p>
      </section>
      <From m={m} ids={["rule"]} />
    </>
  );
}

/** One path for the six steps, checked with the engine of Build by scripts/check_drawing.py. The bearish side is its mirror, as the rule says. */
function Drawing({ step, bull }: { step: number; bull: boolean }) {
  const W = 720, X = (i: number) => 22 + i * 27, K = 5.1, y = (p: number) => (bull ? 246 - (p - 34) * K : 22 + (p - 34) * K), end = FOUND.reaction, { lows, highs, zone } = FOUND, away = bull ? -1 : 1;
  const top = Math.min(y(zone[0]), y(zone[1])), tall = Math.abs(y(zone[1]) - y(zone[0])), tone = bull ? "var(--up)" : "var(--down)", other = bull ? "var(--down)" : "var(--up)", known = lows[1] + 3, base = 366;
  const near = (i: number) => Math.abs(i - lows[1]) <= 3, lit = (i: number) => (step === 0 ? near(i) : step === 1 ? true : step === 2 ? lows.includes(i) : i === end);
  const T = ({ x, at, children, anchor = "middle", color = "var(--ink)" }: { x: number; at: number; children: React.ReactNode; anchor?: "start" | "middle" | "end"; color?: string }) => <text x={x} y={at} fill={color} fontSize="18" fontWeight="600" textAnchor={anchor}>{children}</text>;
  const ring = (i: number, p: number) => <circle key={`${i}-${p}`} cx={X(i)} cy={y(p)} r="8.5" fill="none" stroke="var(--ink)" strokeWidth="2" />;
  const low = (i: number) => PATH[i][2], high = (i: number) => PATH[i][3];
  return (
    <svg viewBox={`0 0 ${W} 380`} className="mx-auto w-full min-w-[30rem] max-w-[780px]" role="img" aria-label={`Paso ${step + 1}: ${STEPS[step].name}, lado ${bull ? "alcista" : "bajista"}`}>
      {step >= 2 && step !== 4 ? <><rect x={X(known)} y={top} width={W - 8 - X(known)} height={tall} fill={tone} opacity="0.28" />{step < 5 ? <T x={W - 14} at={top + tall / 2 + 5} anchor="end">{bull ? "Soporte" : "Resistencia"}</T> : null}</> : null}
      {step === 2 ? <path d={`M${X(lows[0])} ${y(zone[0])}H${X(known)}M${X(lows[0])} ${y(zone[1])}H${X(known)}`} stroke={tone} strokeDasharray="4 5" strokeWidth="1.5" /> : null}
      {PATH.map(([o, c, l, h, v], i) => { const col = c > o === bull ? "var(--up)" : "var(--down)"; return <g key={i} opacity={lit(i) ? 1 : 0.3} stroke={col} fill={col}><line x1={X(i)} x2={X(i)} y1={y(l)} y2={y(h)} strokeWidth="2" /><rect x={X(i) - 8.5} y={Math.min(y(o), y(c))} width="17" height={Math.max(3, Math.abs(y(o) - y(c)))} rx="1.5" /><rect x={X(i) - 8.5} y={base - v * 6.4} width="17" height={v * 6.4} stroke="none" opacity={step === 4 ? 1 : 0.35} /></g>; })}
      <line x1="10" x2={X(end) + 16} y1={base} y2={base} stroke="var(--line)" />
      {step === 0 ? <>
        {ring(lows[1], low(lows[1]))}<path d={`M${X(lows[1]) - 12} ${y(low(lows[1]))}H${X(lows[1] - 3) - 12}M${X(lows[1]) + 12} ${y(low(lows[1]))}H${X(lows[1] + 3) + 12}`} stroke="var(--ink)" strokeWidth="1.6" strokeDasharray="4 4" />
        <T x={X(lows[1] - 2)} at={y(low(lows[1])) - away * 22 + 5}>3 antes</T><T x={X(lows[1] + 2)} at={y(low(lows[1])) - away * 22 + 5}>3 después</T>
        <T x={X(known) + 18} at={y(low(lows[1])) + 5} anchor="start">Se conoce al cerrar esta</T></> : null}
      {step === 1 ? <>{lows.map((i) => ring(i, low(i)))}{highs.map((i) => ring(i, high(i)))}
        <g fill="none" stroke="var(--ink)" strokeWidth="2" strokeDasharray="5 5"><path d={`M${X(highs[0]) + 10} ${y(high(highs[0]))}L${X(highs[1]) - 10} ${y(high(highs[1]))}`} /><path d={`M${X(lows[0]) + 10} ${y(low(lows[0]))}L${X(lows[1]) - 10} ${y(low(lows[1]))}`} /></g>
        <T x={X(highs[1]) + 16} at={y(high(highs[1])) + 5} anchor="start">{bull ? "Máximo más alto" : "Mínimo más bajo"}</T><T x={(X(lows[0]) + X(lows[1])) / 2} at={y(low(lows[0])) - away * 20 + 5}>{bull ? "Mínimo más alto" : "Máximo más bajo"}</T></> : null}
      {step === 2 ? <>{lows.map((i) => ring(i, low(i)))}<path d={`M${X(highs[0])} ${y(zone[1]) + away * 6}V${y(58)}`} stroke="var(--ink)" strokeWidth="2" strokeDasharray="5 5" /><T x={X(highs[0])} at={y(high(highs[0])) + away * 12 + 5}>Se alejó y volvió</T></> : null}
      {step === 3 ? <><path d={`M${X(end) + 16} ${y(low(end))}V${y(56)}`} stroke="var(--ink)" strokeWidth="2" /><circle cx={X(end) + 16} cy={y(56)} r="4" fill="var(--ink)" /><T x={X(end) + 28} at={y(56) + 5} anchor="start">{bull ? "Cierra encima" : "Cierra debajo"}</T><T x={X(end) + 28} at={y(47) + 5} anchor="start">Toca la zona</T></> : null}
      {step === 4 ? <><path d={`M10 ${base - 4 * 6.4}H${X(end) - 14}`} stroke="var(--ink)" strokeWidth="2" strokeDasharray="5 5" /><T x={10} at={base - 48} anchor="start">Media de las 20 anteriores</T><T x={X(end) + 16} at={base - 52} anchor="start">Volumen alto</T></> : null}
      {step === 5 ? <g strokeWidth="2" strokeDasharray="6 5">{([["Objetivo", 56 + (56 - zone[0]), tone], ["Cierre", 56, "var(--ink)"], ["Invalidación", zone[0], other]] as const).map(([n, p, c]) => <g key={n}><path d={`M${X(end) - 40} ${y(p)}H${W - 134}`} stroke={c} /><g stroke="none"><T x={W - 126} at={y(p) + 5} anchor="start">{n}</T></g></g>)}</g> : null}
    </svg>
  );
}
