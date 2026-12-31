"use client";

import clsx from "clsx";
import { Check, Lock, Search, X } from "lucide-react";
import * as React from "react";
import type { Methodology } from "@/lib/contract";
import { From, Phase } from "./from";

const Lead = ({ children }: { children: React.ReactNode }) => <p className="max-w-[74ch] text-[16px] text-soft">{children}</p>;
const Card = ({ title, children, className }: { title: string; children: React.ReactNode; className?: string }) => <section className={clsx("panel p-5", className)}><h3 className="title">{title}</h3>{children}</section>;
const Points = ({ items, ok }: { items: string[]; ok?: boolean }) => <ul className="mt-3 space-y-2.5 text-[15px]">{items.map((x) => <li key={x} className="flex gap-2.5">{ok ? <Check className="mt-0.5 size-[18px] shrink-0 text-up" aria-hidden /> : <X className="mt-0.5 size-[18px] shrink-0 text-mut" aria-hidden />}<span className={ok ? "" : "text-soft"}>{x}</span></li>)}</ul>;

export function Purpose({ m }: { m: Methodology }) {
  return (
    <>
      <p className="max-w-[60ch] text-[20px] leading-snug">Construir un sistema de trading donde los datos son limpios y rastreables, las reglas deciden, y el riesgo puede vetar cualquier orden.</p>
      <ol className="panel grid md:grid-cols-3">{[["V1", "Probó la arquitectura", "Contratos, gobierno y velas reales de BTC y ETH, hasta el 4 de diciembre de 2026. Nunca fue una plataforma operativa completa.", false], ["V2", "Hace que funcione de verdad", "Todo verificado, sin comprometer capital.", true], ["V3", "Operará con dinero real", "Solo con tu decisión explícita.", false]].map(([a, b, c, now]) => <li key={a as string} className={clsx("border-line px-5 py-4 max-md:border-b max-md:last:border-0 md:border-r md:last:border-0", now && "bg-raise/50")}><div className="flex items-center gap-3 text-[15px] font-semibold">{a}{now ? <span className="tag ok">Estamos aquí</span> : null}</div><div className="mt-1 text-[17px] font-medium">{b}</div><div className="text-[14px] text-soft">{c}</div></li>)}</ol>
      <div className="grid gap-5 lg:grid-cols-2">
        <Card title="Lo que hace la primera entrega"><Points ok items={["Lee el mercado real de los activos elegidos, en 4 horas y 1 día.", "Dice si va al alza, a la baja, lateral o sin una dirección clara.", "Marca zonas de soporte y resistencia.", "Emite señales alcistas y bajistas, con fecha y explicación.", "Puede decir “sin señal confirmada”."]} /></Card>
        <Card title="Lo que no hace"><Points items={["Comprar, vender o mover dinero.", "Paper trading, cartera o control de riesgo.", "Leer noticias con un LLM.", "Prometer ganancias o dar una probabilidad que nadie ha medido.", "Abrir ventas en corto: una señal bajista es una condición de salida."]} /></Card>
      </div>
      <Card title="Principios que no se rompen"><dl className="mt-3 grid gap-x-8 gap-y-4 md:grid-cols-2 xl:grid-cols-3">{[["Primero el riesgo", "Si el riesgo dice no, no hay operación."], ["Primero los datos", "Sin datos validados no hay señal confiable."], ["Un LLM nunca ejecuta", "Clasifica y explica. La decisión final es de reglas."], ["Nada real sin papel validado", "Antes, un backtest robusto y un periodo en papel."], ["Todo se puede rastrear", "Qué datos, qué regla, qué versión y en qué momento."], ["Por etapas", "Señales, papel, dinero real pequeño y escala."]].map(([a, b]) => <div key={a} className="border-t border-line pt-3"><dt className="text-[15px] font-semibold">{a}</dt><dd className="text-[14px] text-soft">{b}</dd></div>)}</dl></Card>
      <From m={m} ids={["mission", "version", "prototype", "delivery"]} />
    </>
  );
}

const MOTORS: [string, string, string, string, string, string | null][] = [
  ["A", "Fundamental y macro", "Interpreta el régimen del mercado: política monetaria, liquidez, eventos.", "Pesos de contexto", "Sin bloque en V2", null],
  ["B", "Técnico y sistemático", "Aplica estrategias cuantitativas sobre precio y volumen.", "Señales", "V2 tiene una sola regla, la 1.0", "V2.3"],
  ["C", "LLM y eventos", "Clasifica noticias y calendarios. Nunca decide una operación.", "Etiquetas de contexto", "", "V2.5"],
  ["D", "Construcción de cartera", "Decide tamaños y diversificación.", "Tamaños", "", "V2.6"],
  ["E", "Ejecución", "Convierte decisiones en órdenes.", "Órdenes", "", "V2.6"],
];
export function Motors({ m }: { m: Methodology }) {
  return (
    <>
      <Lead>El diseño completo tiene cinco motores separados, y un control de riesgo por encima de todos. Hoy trabaja solo una parte: la técnica.</Lead>
      <section className="panel overflow-hidden"><ul>{MOTORS.map(([id, name, does, gives, now, block]) => (
        <li key={id} className={clsx("grid gap-x-5 gap-y-1 border-b border-line px-5 py-3.5 sm:grid-cols-[40px_minmax(0,1fr)_auto] sm:items-center xl:grid-cols-[40px_minmax(0,1.6fr)_170px_260px]", id === "B" && "bg-raise/50")}><span className={clsx("grid size-9 place-items-center rounded-lg text-[17px] font-semibold", id === "B" ? "bg-ink text-bg" : "bg-raise text-soft")}>{id}</span><div><h3 className="text-[16px] font-semibold">{name}</h3><p className="text-[14px] text-soft">{does}</p></div><div className="text-[14px] max-xl:hidden"><span className="text-mut">Entrega: </span>{gives}</div><div className="grid gap-0.5 text-[14px]">{block ? <Phase m={m} id={block} /> : null}{now ? <span className={block ? "text-mut" : "text-soft"}>{now}</span> : null}</div></li>))}
        <li className="flex flex-wrap items-center gap-x-5 gap-y-1 px-5 py-3.5"><Lock className="mx-2.5 size-5 text-mut" aria-hidden /><div className="flex-1"><h3 className="text-[16px] font-semibold">Risk Engine</h3><p className="text-[14px] text-soft">Independiente, con veto sobre todos los motores.</p></div><Phase m={m} id="V2.6" /></li></ul></section>
      <Card title="La parte que trabaja hoy"><ol className="mt-3 grid gap-4 md:grid-cols-3">{[["Indicadores", "Volumen contra su media, ATR y pivotes de cada vela.", "market/indicators.py", "V2.1"], ["Estructura y zonas", "Condición, soporte, resistencia y reacciones.", "market/structure.py", "V2.2"], ["Señales", "Emite, silencia repeticiones, explica y registra.", "market/signals.py", "V2.3"]].map(([a, b, c, d], i) => <li key={a} className="border-t border-line pt-3"><div className="flex items-center justify-between gap-3"><b className="text-[15px] font-semibold">{i + 1}. {a}</b><Phase m={m} id={d} /></div><p className="mt-1 text-[14px] text-soft">{b}</p><p className="note">{c}</p></li>)}</ol></Card>
      <From m={m} ids={["motors", "steps", "signals"]} />
    </>
  );
}

export function Rules({ m }: { m: Methodology }) {
  return (
    <>
      <Lead>Hay una sola estrategia aprobada: la reacción del precio en una zona conocida, confirmada por volumen alto. Está escrita en la regla 1.0, y es la misma para todos los activos y las dos temporalidades.</Lead>
      <div className="grid gap-5 lg:grid-cols-2">
        <Card title="Cómo se gobierna"><Points ok items={["Está congelada: cambiarla exige una versión nueva, con su propia evaluación.", "Su huella se compara cada vez que abres esta página.", "Solo usa lo que se sabía al cerrar la vela. Nunca una vela posterior.", "Cada activo y temporalidad se procesa por separado."]} /><p className={clsx("mt-4 text-[14px]", m.rule.matches ? "text-soft" : "text-down")}>{m.rule.matches ? "Huella comprobada ahora: coincide con la aprobada." : "La huella no coincide con la aprobada."}</p></Card>
        <Card title="Lo que no usa"><Points items={["RSI, MACD y medias móviles: se calculan como contexto, y la regla no los mira.", "Noticias, sentimiento o Fear & Greed.", "Parámetros ajustados después de ver resultados."]} /></Card>
      </div>
      <Card title="Cómo se tratan las señales"><dl className="mt-3 grid gap-x-8 gap-y-4 md:grid-cols-2">{[["Silencio de cinco días", "Una señal emitida calla las del mismo activo, temporalidad y lado durante 120 horas. Las calladas se guardan."], ["Volumen ordinario", "Hay reacción, pero la pantalla dice “sin señal confirmada”, y no calla a ninguna otra."], ["Contexto de 1 día", "Una señal de 4 horas lleva una etiqueta: de acuerdo, en desacuerdo, sin dirección diaria o no disponible. No la crea ni la bloquea."], ["Niveles", "Invalidación y objetivo salen de la regla. No son un pronóstico."]].map(([a, b]) => <div key={a} className="border-t border-line pt-3"><dt className="text-[15px] font-semibold">{a}</dt><dd className="text-[14px] text-soft">{b}</dd></div>)}</dl></Card>
      <details className="panel group"><summary className="flex min-h-12 items-center justify-between px-5 text-[15px] font-medium text-accent">Texto oficial completo de la regla<span className="text-mut group-open:hidden">Abrir</span></summary><dl lang="en" className="grid gap-x-8 px-5 pb-5 text-[14px] md:grid-cols-[190px_1fr]">{m.rule.elements.map((e) => <React.Fragment key={e.name}><dt className="border-t border-line pt-2.5 font-medium">{e.name}</dt><dd className="border-line pb-2.5 text-soft md:border-t md:pt-2.5">{e.text}</dd></React.Fragment>)}</dl></details>
      <From m={m} ids={["rule", "steps", "signals", "daily"]} />
    </>
  );
}

export function Inventory({ m }: { m: Methodology }) {
  const [text, set] = React.useState(""), t = text.trim().toLowerCase(), rows = m.inventory.filter((a) => `${a.title} ${a.role} ${a.file} ${a.group}`.toLowerCase().includes(t)), groups = [...new Set(rows.map((a) => a.group))], lost = m.inventory.filter((a) => !a.fingerprint).length;
  return (
    <>
      <Lead>Los documentos y programas que gobiernan el sistema. La huella identifica el contenido exacto de cada archivo, y se calcula ahora mismo.</Lead>
      <section className="panel"><div className="flex flex-wrap items-center gap-4 border-b border-line px-5 py-2"><label className="flex min-w-[240px] flex-1 items-center gap-2.5"><Search className="size-4 text-mut" aria-hidden /><input value={text} onChange={(e) => set(e.target.value)} placeholder="Buscar un documento o programa" aria-label="Buscar en el inventario" className="min-h-10 w-full bg-transparent outline-none placeholder:text-mut" /></label><span className="note">{rows.length} de {m.inventory.length}{lost ? `. No se encontraron ${lost}` : ""}</span></div>
        <div className="scroll"><table className="w-full min-w-[760px] text-left text-[14px]"><thead className="text-[13px] text-mut"><tr>{["Artefacto", "Para qué sirve", "Archivo", "Huella"].map((h) => <th key={h} className="px-5 py-2 font-medium">{h}</th>)}</tr></thead>
          {groups.map((g) => <tbody key={g}><tr><th colSpan={4} scope="colgroup" className="bg-raise/50 px-5 py-1.5 text-[13.5px] font-semibold">{g}</th></tr>{rows.filter((a) => a.group === g).map((a) => <tr key={a.file} className="border-b border-line last:border-0"><td className="px-5 py-2.5 align-top"><b className="font-medium">{a.title}</b><div className="note">{a.kind}</div></td><td className="px-5 py-2.5 align-top text-soft">{a.role}</td><td className="break-all px-5 py-2.5 align-top text-soft">{a.file.split("/").pop()}<div className="note">{a.file.split("/").slice(0, -1).join("/")}</div></td><td className="px-5 py-2.5 align-top">{a.fingerprint ? <code className="text-[13px] text-soft" title={a.fingerprint}>{a.fingerprint.slice(0, 12)}</code> : <span className="text-warn">No se encontró</span>}</td></tr>)}</tbody>)}</table>
          {rows.length ? null : <p className="note p-5">Nada con ese nombre.</p>}</div></section>
    </>
  );
}

const WORK: Record<string, string> = { "V2.0": "Arquitectura y decisiones", "V2.1": "Datos e indicadores de los activos", "V2.2": "Estructura, zonas y volumen", "V2.3": "Reglas de señales alcistas y bajistas", "V2.4": "Evaluación histórica de las señales", "V2.5": "Motor C, noticias con LLM", "V2.6": "Riesgo y paper trading", "V2.7": "Plataforma web" };
export function State({ m }: { m: Methodology }) {
  const inside = m.blocks.filter((b) => b.delivery !== "Outside"), outside = m.blocks.filter((b) => b.delivery === "Outside"), Row = (b: Methodology["blocks"][number]) => <li key={b.id} className="grid grid-cols-[48px_1fr_auto] items-center gap-3 py-2.5"><span className="text-[14px] text-mut">{b.id}</span><span className="text-[15px]">{WORK[b.id] ?? b.work}</span><Phase m={m} id={b.id} /></li>;
  return (
    <>
      <Lead>El sistema avanza en bloques. Cada uno se entrega, se audita y solo entonces lo aceptas tú. Estas fases se leen del estado maestro en este momento.</Lead>
      <div className="grid gap-5 lg:grid-cols-2">
        <Card title="Primera entrega"><ul className="mt-2 divide-y divide-line">{inside.map(Row)}</ul></Card>
        <div className="grid content-start gap-5">
          <Card title="Diseñado, sin comprometer"><ul className="mt-2 divide-y divide-line">{outside.map(Row)}</ul></Card>
          <Card title="En esta plataforma"><ul className="mt-2 divide-y divide-line text-[15px]">{[["Mercado, precios, señales y salud, con datos sintéticos", "Construido", "bg-up"], ["Lectura de la base real", "Sin conectar", "bg-warn"], ["Resultados de la evaluación", "Aún no evaluado", "bg-[var(--none)]"], ["Posiciones, Profit & Loss y Fear & Greed", "No disponible", "bg-[var(--none)]"]].map(([a, b, tone]) => <li key={a} className="flex items-center justify-between gap-4 py-2.5"><span>{a}</span><span className="inline-flex items-center gap-2 whitespace-nowrap text-[14px] text-soft"><i className={`size-2.5 rounded-full ${tone}`} />{b}</span></li>)}</ul></Card>
        </div>
      </div>
      <Card title="Permisos para operar"><p className="mt-1.5 text-[15px] text-soft">Todos siguen cerrados. Solo cambian con evidencia real y tu decisión.</p><dl className="mt-3 grid gap-x-8 gap-y-3 sm:grid-cols-2 xl:grid-cols-4">{["Paper trading", "Dinero real", "Asignación de capital", "Aprobación de riesgo"].map((x) => <div key={x} className="flex items-center justify-between gap-3 border-t border-line pt-3 text-[15px]"><dt>{x}</dt><dd className="inline-flex items-center gap-1.5 text-soft"><Lock className="size-4" aria-hidden />No</dd></div>)}</dl></Card>
      <From m={m} ids={["delivery", "flags"]} />
      <p className="note -mt-3">Fases: MASTER_STATUS.md, sección 9.</p>
    </>
  );
}

const READ: Record<string, [string, string]> = { Favorable: ["Favorable", "text-up"], Unfavorable: ["Desfavorable", "text-down"], Inconclusive: ["No concluyente", "text-mut"] };
export function Evaluations({ m }: { m: Methodology }) {
  return (
    <>
      <p className="max-w-[64ch] text-[20px] leading-snug">¿Las reacciones con volumen alto llegan a su objetivo más veces que las mismas reacciones con volumen ordinario?</p>
      <Lead>Es la única pregunta con veredicto. Se hace cuatro veces, y la respuesta puede ser que no, o que falta evidencia. No dice si las señales ganan dinero.</Lead>
      <section className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">{["4 horas, alcista", "4 horas, bajista", "1 día, alcista", "1 día, bajista"].map((x) => <div key={x} className="panel p-5"><h3 className="text-[15px] font-semibold">{x}</h3><p className="mt-2"><span className="tag off">Aún no evaluado</span></p></div>)}</section>
      <div className="grid gap-5 lg:grid-cols-2">
        <Card title="Qué puede pasarle a una señal en cinco días"><dl className="mt-2 divide-y divide-line text-[15px]">{[["Acierto", "Un cierre llega al objetivo antes de invalidarse.", "text-up"], ["Fallo", "Un cierre pasa la invalidación primero.", "text-down"], ["Sin resolver", "Terminó el plazo y no pasó ninguna de las dos. Cuenta como caso.", "text-mut"]].map(([a, b, tone]) => <div key={a} className="grid grid-cols-[110px_1fr] gap-3 py-2.5"><dt className={`font-semibold ${tone}`}>{a}</dt><dd className="text-soft">{b}</dd></div>)}</dl></Card>
        <Card title="Cómo se leerá cada respuesta"><dl lang="en" className="mt-2 divide-y divide-line text-[14px]">{m.rule.results.map((r) => { const [name, tone] = READ[r.name] ?? [r.name, ""]; return <div key={r.name} className="grid grid-cols-[130px_1fr] gap-3 py-2.5"><dt lang="es" className={`text-[15px] font-semibold ${tone}`}>{name}</dt><dd className="text-soft">{r.text}</dd></div>; })}</dl><p className="note mt-2">Texto oficial de la regla, sección 5.</p></Card>
      </div>
      <Card title="Límites que acompañan a todo resultado"><dl className="mt-3 grid gap-x-8 gap-y-4 md:grid-cols-2 xl:grid-cols-3">{[["Los activos se eligieron en 2026", "Solo están los que sobrevivieron. Eso favorece cualquier resultado del pasado."], ["2026 está reservado", "Sus señales pasadas no se muestran hasta abrirlo una sola vez. Los precios sí se ven."], ["No es una probabilidad", "Lo que pasó con señales parecidas no es la probabilidad de la próxima. Aún no está estimada."], ["Sin costos ni ganancias", "No hay comisiones, tamaños, órdenes ni rendimiento en la medición."], ["Nada publicado, nada mostrado", "Un resultado solo llega aquí cuando tú lo publicas, siempre con sus casos y su intervalo."], ["La página no calcula", "Veredictos y porcentajes llegan terminados. Aquí solo se dibujan."]].map(([a, b]) => <div key={a} className="border-t border-line pt-3"><dt className="text-[15px] font-semibold">{a}</dt><dd className="text-[14px] text-soft">{b}</dd></div>)}</dl></Card>
      <From m={m} ids={["question", "reading", "assets", "reserve", "principles"]} />
    </>
  );
}
