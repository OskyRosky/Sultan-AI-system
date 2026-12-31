"use client";

import clsx from "clsx";
import { ArrowLeft, ArrowRight } from "lucide-react";
import { useRouter, useSearchParams } from "next/navigation";
import * as React from "react";
import type { Methodology as Data } from "@/lib/contract";
import { Page, Wait } from "../bits";
import { Architecture } from "../methodology/architecture";
import { Flow } from "../methodology/flow";
import { Birth } from "../methodology/signal";
import { Evaluations, Inventory, Motors, Purpose, Rules, State } from "../methodology/topics";
import { useAnswer } from "../use-answer";

const TOPICS: [string, string, (p: { m: Data }) => React.ReactNode][] = [
  ["proposito", "Propósito", Purpose],
  ["arquitectura", "Arquitectura general", Architecture],
  ["flujo", "Flujo de datos", Flow],
  ["motores", "Motores de análisis", Motors],
  ["reglas", "Estrategias y reglas", Rules],
  ["inventario", "Documentos y artefactos", Inventory],
  ["componentes", "Construido y pendiente", State],
  ["evaluaciones", "Evaluaciones y límites", Evaluations],
  ["senal", "Cómo nace una señal", Birth],
];

/** One topic at a time, with its own address: the whole system can be read in order, or entered by any side. */
export function Methodology() {
  const got = useAnswer<Data>("methodology"), router = useRouter(), q = useSearchParams(), at = Math.max(0, TOPICS.findIndex(([id]) => id === q.get("tema"))), top = React.useRef<HTMLDivElement>(null);
  const row = React.useRef<HTMLOListElement>(null);
  React.useEffect(() => { const o = row.current, b = o?.children[at] as HTMLElement | undefined; if (o && b && o.parentElement) o.parentElement.scrollLeft = b.offsetLeft - o.offsetLeft - 16; }, [at]);
  const go = (i: number) => { router.replace(`/metodologia?tema=${TOPICS[i][0]}`, { scroll: false }); top.current?.scrollIntoView({ block: "start" }); };
  const Topic = TOPICS[at][2];
  return (
    <Page title="Metodología">
      <div ref={top} className="grid scroll-mt-20 items-start gap-5 xl:grid-cols-[236px_minmax(0,1fr)]">
        <nav aria-label="Temas de la metodología" className="scroll xl:sticky xl:top-[76px]"><ol ref={row} className="flex gap-1 xl:flex-col">{TOPICS.map(([id, name], i) => (
          <li key={id} className="shrink-0"><button type="button" aria-current={i === at ? "page" : undefined} onClick={() => go(i)} className={clsx("flex min-h-10 w-full items-center gap-3 whitespace-nowrap rounded-lg px-3 text-left text-[15px]", i === at ? "bg-raise font-medium text-ink" : "text-soft hover:bg-raise/60")}><span className="w-4 text-[13px] text-mut">{i + 1}</span>{name}</button></li>))}</ol></nav>
        <div className="min-w-0"><Wait from={got}>{(m) => (
          <article key={TOPICS[at][0]} className="fade grid gap-5" data-topic={TOPICS[at][0]}><h2 className="text-[22px] font-semibold leading-tight">{TOPICS[at][1]}</h2><Topic m={m} />
            <div className="flex justify-between gap-3">{at > 0 ? <button type="button" onClick={() => go(at - 1)} className="toggle min-h-10"><ArrowLeft className="size-4" aria-hidden />{TOPICS[at - 1][1]}</button> : <span />}{at < TOPICS.length - 1 ? <button type="button" onClick={() => go(at + 1)} className="toggle min-h-10">{TOPICS[at + 1][1]}<ArrowRight className="size-4" aria-hidden /></button> : null}</div></article>)}</Wait></div>
      </div>
    </Page>
  );
}
