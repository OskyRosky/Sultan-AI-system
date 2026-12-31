"use client";

import clsx from "clsx";
import { FileText, ShieldCheck, TriangleAlert } from "lucide-react";
import * as React from "react";
import type { Methodology as Data } from "@/lib/contract";
import { date } from "@/lib/format";
import { Page, Wait } from "../bits";
import { useAnswer } from "../use-answer";

/** The Spanish explains and gives no number: the numbers are in the official text beside it, read from the frozen document. */
const STEPS = [
  { name: "Condición", ask: "¿Hacia dónde va?", bull: "Compara los últimos máximos y mínimos. Si suben, el mercado va al alza; si no se alejan entre sí, va lateral. Solo ahí puede haber una señal alcista.", bear: "Compara los últimos máximos y mínimos. Si bajan, el mercado va a la baja; si no se alejan entre sí, va lateral. Solo ahí puede haber una señal bajista.", official: ["Condition", "Allowed", "Pivot low"] },
  { name: "Zona", ask: "¿Dónde ha reaccionado antes?", bull: "Agrupa mínimos cercanos entre sí. Si el precio se alejó y volvió, esa franja cuenta como soporte.", bear: "Agrupa máximos cercanos entre sí. Si el precio se alejó y volvió, esa franja cuenta como resistencia.", official: ["Group", "Zone", "Two touches", "Zone used"] },
  { name: "Reacción", ask: "¿Reaccionó ahora?", bull: "La vela baja hasta el soporte y cierra por encima. Si no cierra encima, no hay reacción.", bear: "La vela sube hasta la resistencia y cierra por debajo. Si no cierra debajo, no hay reacción.", official: ["Reaction"] },
  { name: "Volumen", ask: "¿Lo confirma el volumen?", bull: "Compara el volumen de esa vela con la media de las anteriores. Con volumen ordinario no hay señal confirmada.", bear: "Compara el volumen de esa vela con la media de las anteriores. Con volumen ordinario no hay señal confirmada.", official: ["High volume"] },
  { name: "Niveles", ask: "¿Qué la invalidaría?", bull: "Un cierre por debajo del soporte la invalida. El objetivo queda a la misma distancia, hacia arriba.", bear: "Un cierre por encima de la resistencia la invalida. El objetivo queda a la misma distancia, hacia abajo.", official: ["Invalidation, target", "ATR"] },
];
const PHASE: Record<string, [string, string]> = { Accepted: ["Aceptado", "bg-up"], "In progress": ["En curso", "bg-accent"], Returned: ["En corrección", "bg-warn"], "Not started": ["No iniciado", "bg-[var(--none)]"] };
const WORK: Record<string, string> = { "V2.0": "Arquitectura y decisiones", "V2.1": "Datos e indicadores de los activos", "V2.2": "Estructura, zonas y volumen", "V2.3": "Reglas de señales alcistas y bajistas", "V2.4": "Evaluación histórica de las señales", "V2.5": "Motor C, noticias con LLM", "V2.6": "Riesgo y paper trading", "V2.7": "Plataforma web" };
/** An invented path, only to explain. [open, close, low, high, volume] */
const PATH: number[][] = [[60, 66, 58, 68, 3], [66, 74, 64, 76, 4], [74, 68, 66, 76, 3], [68, 58, 56, 70, 4], [58, 47, 41, 60, 5], [47, 56, 45, 58, 4], [56, 68, 54, 70, 5], [68, 80, 66, 83, 4], [80, 86, 78, 91, 4], [86, 76, 74, 88, 3], [76, 64, 62, 78, 4], [64, 54, 51, 66, 4], [54, 62, 43, 65, 11]];

export function Methodology() {
  const got = useAnswer<Data>("methodology"), [at, setAt] = React.useState(0), [bull, setBull] = React.useState(true);
  return (
    <Page title="Metodología">
      <Wait from={got}>{(m) => { const s = STEPS[at]; return (
        <div className="grid gap-5">
          <p className="max-w-[74ch] text-[17px] text-soft">Sultan lee las velas cerradas de cada activo, en 4 horas y 1 día, y busca un solo patrón: que el precio reaccione en una zona conocida, con volumen alto. Lo describe; no compra ni vende.</p>

          <section className="panel overflow-hidden">
            <div className="flex flex-wrap items-center gap-4 px-5 pt-5"><h2 className="text-[20px] font-semibold">Cómo nace una señal</h2>
              <div className="seg ml-auto" role="group" aria-label="Lado de la señal"><button type="button" aria-pressed={bull} onClick={() => setBull(true)}>Alcista</button><button type="button" aria-pressed={!bull} onClick={() => setBull(false)}>Bajista</button></div></div>
            <div role="tablist" aria-label="Pasos" className="scroll mt-4 flex border-b border-line px-3">{STEPS.map((x, i) => <button key={x.name} type="button" role="tab" aria-selected={i === at} onClick={() => setAt(i)} onKeyDown={(e) => { if (e.key === "ArrowRight") setAt((at + 1) % 5); if (e.key === "ArrowLeft") setAt((at + 4) % 5); }} className={clsx("min-h-12 whitespace-nowrap border-b-2 px-4 text-[15px] font-medium", i === at ? "border-accent text-ink" : "border-transparent text-mut hover:text-ink")}><span className="mr-2 text-mut">{i + 1}</span>{x.name}</button>)}</div>
            <div className="grid lg:grid-cols-[minmax(0,1.15fr)_minmax(0,1fr)]" role="tabpanel">
              <figure className="border-line p-5 max-lg:border-b lg:border-r"><Drawing step={at} bull={bull} /><figcaption className="note mt-2">Dibujo explicativo, sin datos del mercado.</figcaption></figure>
              <div className="p-6"><h3 className="text-[22px] font-semibold">{s.ask}</h3><p className="mt-2 text-[16px] text-soft">{bull ? s.bull : s.bear}</p>
                <div className="mt-5 border-t border-line pt-4"><div className="text-[14px] font-semibold">Texto oficial de la regla{bull ? "" : ", escrito para soporte; en resistencia es su espejo"}</div>
                  <dl lang="en" className="mt-2 space-y-3 text-[14px]">{s.official.map((n) => { const x = m.rule.elements.find((e) => e.name === n); return x ? <div key={n}><dt className="font-medium">{n}</dt><dd className="text-soft">{x.text}</dd></div> : null; })}</dl></div></div>
            </div>
            <details className="border-t border-line px-5 py-3"><summary className="min-h-8 text-[15px] font-medium text-accent">Cuándo se rompe una tendencia y cómo se recupera</summary><ol lang="en" className="mb-2 mt-2 max-w-[90ch] list-decimal space-y-2 pl-5 text-[14px] text-soft">{m.rule.broken.map((x) => <li key={x}>{x}</li>)}</ol></details>
            <p className="flex flex-wrap items-center gap-2 border-t border-line px-5 py-3 text-[14px] text-soft">{m.rule.matches ? <ShieldCheck className="size-[18px] text-up" aria-hidden /> : <TriangleAlert className="size-[18px] text-down" aria-hidden />}{m.rule.matches ? "Regla 1.0, congelada. Su huella coincide con la aprobada" : "La huella de la regla no coincide con la aprobada"} el {date(`${m.rule.approved}T12:00:00Z`)}: <code className="text-[13px]">{m.rule.fingerprint.slice(0, 16)}</code></p>
          </section>

          <div className="grid gap-5 xl:grid-cols-2">
            <section className="panel p-5"><h2 className="title">Qué está construido</h2>
              <ul className="mt-2 divide-y divide-line">{m.blocks.map((b) => { const [word, tone] = PHASE[b.phase] ?? [b.phase, "bg-[var(--none)]"], out = b.delivery === "Outside"; return <li key={b.id} className="grid grid-cols-[48px_1fr_auto] items-center gap-3 py-2.5"><span className="text-[14px] text-mut">{b.id}</span><span className="text-[15px]">{WORK[b.id] ?? b.work}</span><span className="inline-flex items-center gap-2 text-[14px] text-soft"><i className={clsx("size-2.5 rounded-full", tone)} />{out ? "Fuera del alcance" : word}</span></li>; })}</ul>
              <p className="note mt-3">Leído de MASTER_STATUS.md, sección 9.</p></section>
            <div className="grid content-start gap-5">
              <section className="panel p-5"><h2 className="title">Resultados de la evaluación</h2><p className="mt-2 text-soft">Todavía no publicados. Llegarán aquí con sus casos, su intervalo y sus límites.</p>
                <dl lang="en" className="mt-4 space-y-2 text-[14px]">{m.rule.results.map((r) => <div key={r.name} className="grid grid-cols-[104px_1fr] gap-3"><dt className="font-medium">{r.name}</dt><dd className="text-soft">{r.text}</dd></div>)}</dl><p className="note mt-3">Así se leerá cada resultado, según la regla.</p></section>
              <section className="panel p-5"><h2 className="title">Fuera del alcance actual</h2><ul className="mt-2 space-y-1.5 text-[15px] text-soft">{["Paper trading y gestión de posiciones", "Órdenes, cartera y riesgo", "Fear & Greed y noticias con LLM", "Probabilidad de la próxima señal: aún no estimada"].map((x) => <li key={x} className="flex gap-2.5"><span aria-hidden className="text-mut">–</span>{x}</li>)}</ul></section>
            </div>
          </div>

          <section className="panel p-5"><h2 className="title">Documentos que gobiernan el sistema</h2>
            <ul className="mt-3 grid gap-x-8 md:grid-cols-2 xl:grid-cols-3">{m.documents.map((d) => <li key={d.file} className="flex gap-3 border-t border-line py-3"><FileText className="mt-0.5 size-[18px] shrink-0 text-mut" aria-hidden /><div className="min-w-0"><div className="text-[15px] font-medium">{d.title}</div><div className="text-[14px] text-soft">{d.role}</div><div className="note truncate" title={d.fingerprint}>{d.file}</div></div></li>)}</ul></section>
        </div>); }}</Wait>
    </Page>
  );
}

/** The same invented path in the five steps. The bearish side is its mirror image, as the rule says. */
function Drawing({ step, bull }: { step: number; bull: boolean }) {
  const X = (i: number) => 34 + i * 40, y = (p: number) => (bull ? 250 - (p - 30) * 3.6 : 22 + (p - 30) * 3.6), last = PATH.length - 1, lit = (on: boolean) => (on ? 1 : 0.28);
  const zone = [41, 48], [zTop, zLow] = [Math.min(y(zone[0]), y(zone[1])), Math.abs(y(zone[1]) - y(zone[0]))], tone = bull ? "var(--up)" : "var(--down)", other = bull ? "var(--down)" : "var(--up)";
  const T = ({ x, at, children, color = "var(--ink)", end }: { x: number; at: number; children: React.ReactNode; color?: string; end?: boolean }) => <text x={x} y={at} fill={color} fontSize="14" fontWeight="600" textAnchor={end ? "end" : "start"}>{children}</text>;
  return (
    <svg viewBox="0 0 620 372" className="w-full" role="img" aria-label={`Paso ${step + 1}: ${STEPS[step].name}, lado ${bull ? "alcista" : "bajista"}`}>
      {step >= 1 && step !== 3 ? <><rect x="150" y={zTop} width="462" height={zLow} fill={tone} opacity="0.26" />{step < 4 ? <T x={608} at={zTop + zLow / 2 + 5} end>{bull ? "Soporte" : "Resistencia"}</T> : null}</> : null}
      {PATH.map(([o, c, l, h, v], i) => { const grow = c > o === bull, col = grow ? "var(--up)" : "var(--down)", on = step === 0 ? true : step === 1 ? i === 4 || i === last : step === 4 ? i === last : i === last; return <g key={i} opacity={lit(on || step === 0)} stroke={col} fill={col}><line x1={X(i)} x2={X(i)} y1={y(l)} y2={y(h)} strokeWidth="2" /><rect x={X(i) - 11} y={Math.min(y(o), y(c))} width="22" height={Math.max(3, Math.abs(y(o) - y(c)))} rx="1.5" /><rect x={X(i) - 11} y={352 - v * 6} width="22" height={v * 6} stroke="none" opacity={step === 3 ? 1 : 0.35} /></g>; })}
      <line x1="16" x2="560" y1="352" y2="352" stroke="var(--line)" />
      {step === 0 ? <g fill="none" stroke="var(--ink)" strokeWidth="2" strokeDasharray="5 5"><path d={`M${X(1)} ${y(79)}L${X(8)} ${y(94)}`} /><path d={`M${X(4)} ${y(38)}L${X(last)} ${y(40)}`} /></g> : null}
      {step === 0 ? <><T x={X(9)} at={y(94) + 5}>{bull ? "Máximos más altos" : "Mínimos más bajos"}</T><T x={X(5)} at={y(33) + (bull ? 8 : 2)}>{bull ? "Mínimos más altos" : "Máximos más bajos"}</T></> : null}
      {step === 1 ? <g fill="none" stroke="var(--ink)" strokeWidth="2">{[4, last].map((i) => <circle key={i} cx={X(i)} cy={y(PATH[i][2])} r="9" />)}</g> : null}
      {step === 2 ? <><path d={`M${X(last) + 26} ${y(44)}V${y(62)}`} stroke="var(--ink)" strokeWidth="2" fill="none" /><circle cx={X(last) + 26} cy={y(62)} r="4" fill="var(--ink)" /><T x={608} at={y(66) + 5} end>{bull ? "Cierra encima" : "Cierra debajo"}</T></> : null}
      {step === 3 ? <><path d={`M16 ${352 - 4.1 * 6}H560`} stroke="var(--ink)" strokeWidth="2" strokeDasharray="5 5" /><T x={16} at={318}>Media de las velas anteriores</T><T x={X(last) + 20} at={300}>Alto</T></> : null}
      {step === 4 ? <g strokeWidth="2" strokeDasharray="6 5">{([["Objetivo", 83, tone], ["Cierre", 62, "var(--ink)"], ["Invalidación", 41, other]] as const).map(([n, p, c]) => <g key={n}><path d={`M${X(last) - 60} ${y(p)}H512`} stroke={c} /><g stroke="none"><T x={608} at={y(p) + 5} end>{n}</T></g></g>)}</g> : null}
    </svg>
  );
}
