"use client";

import clsx from "clsx";
import { ArrowDown, ArrowRight, Calculator, Database, DownloadCloud, FlaskConical, Globe, Landmark, Layers, type LucideIcon, MonitorCheck, Server, Waypoints } from "lucide-react";
import * as React from "react";
import type { Methodology } from "@/lib/contract";
import { From, Phase } from "./from";

interface Node { id: string; name: string; short: string; Icon: LucideIcon; text: string; where: string; block?: string }
const NODES: Record<string, Node> = Object.fromEntries(([
  { id: "binance", name: "Binance", short: "Velas públicas", Icon: Landmark, text: "La única fuente de precios y volumen. Se piden velas cerradas de 4 horas y 1 día. 28 activos vienen del mercado spot; Monero, de su contrato perpetuo.", where: "Fuera de tu Mac" },
  { id: "descarga", name: "Descarga", short: "Trabajo programado", Icon: DownloadCloud, text: "Un trabajo de tu Mac pide las velas nuevas varias veces al día y las lee dos veces antes de darlas por definitivas.", where: "market/update_market.py, market/confirm.py", block: "V2.1" },
  { id: "base", name: "PostgreSQL", short: "Esquema market", Icon: Database, text: "Guarda las velas, los resultados de cada cálculo y el registro de señales. Los motores leen de aquí y escriben aquí.", where: "market/schema.sql, market/signals.sql", block: "V2.1" },
  { id: "indicadores", name: "Indicadores", short: "Volumen, ATR, pivotes", Icon: Calculator, text: "Calcula, para cada vela, lo que la regla necesita. Solo usa esa vela y las anteriores.", where: "market/indicators.py", block: "V2.1" },
  { id: "estructura", name: "Estructura", short: "Condición y zonas", Icon: Layers, text: "Aplica la regla 1.0 a cada vela: cómo está el mercado, dónde están soporte y resistencia, y si el precio reaccionó.", where: "market/structure.py", block: "V2.2" },
  { id: "senales", name: "Señales", short: "Emite y registra", Icon: Waypoints, text: "Convierte una reacción con volumen alto en una señal, la explica y la guarda. El registro solo crece: nada se edita ni se borra.", where: "market/signals.py", block: "V2.3" },
  { id: "evaluacion", name: "Evaluación", short: "Mide aparte", Icon: FlaskConical, text: "Mide si las reacciones con volumen alto llegan más a su objetivo que las de volumen ordinario. Trabaja sobre una copia fija de las velas, no sobre lo que se mueve.", where: "V2/06 Evaluation", block: "V2.4" },
  { id: "servidor", name: "Servidor web", short: "Solo lectura", Icon: Server, text: "El único que podrá preguntar a la base, con un usuario que solo ejecuta funciones de lectura. El filtro del año reservado vive dentro de esas funciones. Hoy responde con datos sintéticos: la base real no está conectada.", where: "V2/10 Web/platform/src/server", block: "V2.7" },
  { id: "chrome", name: "Esta plataforma", short: "Chrome, en tu Mac", Icon: MonitorCheck, text: "Recibe respuestas terminadas y las dibuja. No calcula señales, veredictos ni probabilidades. Solo se abre desde tu Mac.", where: "http://127.0.0.1:3001", block: "V2.7" },
] as Node[]).map((n) => [n.id, n]));

export function Architecture({ m }: { m: Methodology }) {
  const [on, setOn] = React.useState("base"), n = NODES[on];
  const Box = (id: string, wide = false) => { const { name, short, Icon } = NODES[id]; return (
    <button key={id} type="button" aria-pressed={on === id} onClick={() => setOn(id)} className={clsx("flex w-full items-center gap-3 rounded-lg border bg-panel px-3 py-2.5 text-left md:max-2xl:flex-col md:max-2xl:items-start md:max-2xl:gap-1.5", on === id ? "border-accent outline outline-1 outline-[var(--accent)]" : "border-line hover:border-[var(--mut)]", wide && "min-h-[72px]")}><Icon className={clsx("size-5 shrink-0", on === id ? "text-accent" : "text-mut")} aria-hidden /><span className="min-w-0"><b className="block text-[15px] font-semibold leading-tight">{name}</b><span className="block text-[13px] text-soft">{short}</span></span></button>); };
  const To = ({ off }: { off?: boolean }) => <div className="grid place-items-center text-mut" aria-hidden>{off ? <span className="flex flex-col items-center gap-1 text-[12px] text-warn"><span className="hidden w-full border-t-2 border-dashed border-warn lg:block" /><span className="whitespace-nowrap">sin conectar</span></span> : <><ArrowRight className="hidden size-5 lg:block" /><ArrowDown className="size-5 lg:hidden" /></>}</div>;
  const Zone = ({ name, children, className }: { name: string; children: React.ReactNode; className?: string }) => <div className={clsx("rounded-xl border border-line bg-bg p-3", className)}><div className="mb-2.5 flex items-center gap-2 text-[13.5px] text-mut">{name}</div>{children}</div>;
  return (
    <>
      <p className="max-w-[74ch] text-[16px] text-soft">Cada parte hace una sola cosa y deja escrito su resultado. Elige una para ver qué hace.</p>
      <section className="panel p-5" aria-label="Diagrama de arquitectura">
        <div className="grid items-stretch gap-3 lg:grid-cols-[minmax(0,0.85fr)_20px_minmax(0,3.6fr)_70px_minmax(0,1.15fr)]">
          <Zone name="Mercado" className="grid content-start">{Box("binance", true)}</Zone>
          <To />
          <Zone name="Build, en tu Mac">
            <div className="grid items-center gap-3 md:grid-cols-[minmax(0,1fr)_18px_minmax(0,1.05fr)_18px_minmax(0,1.15fr)]">
              <div>{Box("descarga", true)}</div><To /><div className="self-stretch md:[&>button]:h-full">{Box("base", true)}</div>
              <div className="grid place-items-center text-mut" aria-hidden><span className="text-[18px] leading-none max-md:rotate-90">⇄</span></div>
              <div className="grid gap-2">{["indicadores", "estructura", "senales"].map((id) => Box(id))}</div>
            </div>
            <div className="mt-3 flex items-center justify-between gap-4 border-t border-dashed border-line pt-3"><span className="text-[13.5px] text-soft">Aparte, sobre una copia fija de las velas:</span><div className="w-[46%] max-w-[230px]">{Box("evaluacion")}</div></div>
          </Zone>
          <To off />
          <Zone name="Web, en tu Mac" className="grid content-start"><div className="grid gap-1.5">{Box("servidor", true)}<ArrowDown className="mx-auto size-5 text-mut" aria-hidden />{Box("chrome", true)}</div></Zone>
        </div>
        <div className="mt-3 rounded-xl border border-dashed border-line px-4 py-3 text-[14px] text-soft"><b className="font-semibold">Diseñado y fuera del alcance actual:</b> noticias con LLM, control de riesgo, paper trading, cartera y órdenes. Ninguno toca este flujo.</div>
        <div className="mt-4 grid gap-x-8 gap-y-3 border-t border-line pt-4 md:grid-cols-[1fr_auto]" aria-live="polite"><div><h3 className="flex items-center gap-2 text-[17px] font-semibold"><n.Icon className="size-5 text-accent" aria-hidden />{n.name}</h3><p className="mt-1.5 max-w-[80ch] text-soft">{n.text}</p></div>
          <dl className="grid content-start gap-2 text-[14px]"><div><dt className="text-mut">Dónde vive</dt><dd className="break-words">{n.where}</dd></div>{n.block ? <div><dt className="text-mut">Bloque {n.block}</dt><dd><Phase m={m} id={n.block} /></dd></div> : null}</dl></div>
      </section>
      <section className="grid gap-x-8 gap-y-4 md:grid-cols-3">{([[Globe, "Nada se publica en internet", "La base y la plataforma viven en tu Mac."], [Server, "La página no consulta la base", "Pregunta al servidor, y el servidor solo puede leer."], [Database, "Los motores no se hablan entre sí", "Cada uno lee lo que el anterior dejó escrito."]] as const).map(([Icon, a, b]) => <div key={a} className="flex gap-3 border-t border-line pt-3"><Icon className="mt-0.5 size-5 shrink-0 text-mut" aria-hidden /><div><h3 className="text-[15px] font-semibold">{a}</h3><p className="text-[14px] text-soft">{b}</p></div></div>)}</section>
      <From m={m} ids={["assets", "final", "steps", "signals", "access", "question"]} />
    </>
  );
}
