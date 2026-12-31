"use client";

import clsx from "clsx";
import { CircleAlert, CircleCheck, CircleX } from "lucide-react";
import * as React from "react";
import type { CoverageRow, Health, Run } from "@/lib/contract";
import { base, DATA, date, time, UNREAD, when } from "@/lib/format";
import { AssetPanel } from "../asset-health";
import { useChoice } from "../asset-picker";
import { Page, Wait } from "../bits";
import { useAnswer } from "../use-answer";

const TONE = { ok: "text-up", warn: "text-warn", bad: "text-down" }, WORD = { ok: "En orden", warn: "Con avisos", bad: "Con error" }, ICON = { ok: CircleCheck, warn: CircleAlert, bad: CircleX };
const level = (c: CoverageRow) => (c.state === "current" ? "ok" : c.state.startsWith("old") ? "bad" : "warn") as keyof typeof TONE;

export function HealthPage() {
  const got = useAnswer<Health>("health"), { pair, choose } = useChoice();
  return (
    <Page title="Salud del sistema">
      <Wait from={got}>{(h) => {
        const ok = h.coverage.filter((c) => c.state === "current").length, pairs = [...new Set(h.coverage.map((c) => c.pair))].sort(), good = h.runs.filter((r) => r.status === "ok").length;
        return (
          <div className="grid gap-5">
            <ol className="panel grid md:grid-cols-3">{h.feeds.map((f, i) => { const Icon = ICON[f.state]; return (
              <li key={f.name} className="relative flex gap-3.5 border-line px-5 py-4 max-md:border-b max-md:last:border-0 md:border-r md:last:border-0"><Icon className={clsx("mt-0.5 size-6 shrink-0", TONE[f.state])} aria-hidden /><div><div className="title">{f.name}</div><div className="note">{f.detail}</div><div className="mt-1.5 text-[14px]"><b className={clsx("font-semibold", TONE[f.state])}>{WORD[f.state]}</b><span className="text-soft"> · {when(f.at)}</span></div></div>{i < 2 ? <span aria-hidden className="absolute -right-[7px] top-1/2 z-10 size-3 -translate-y-1/2 rotate-45 border-r border-t border-line bg-panel max-md:hidden" /> : null}</li>); })}</ol>

            <section className="panel p-5">
              <div className="flex flex-wrap items-baseline gap-x-5 gap-y-1"><h2 className="title">Actualización de los activos</h2><span className="text-[14px] text-soft">{ok} de {h.coverage.length} series al día</span><span className="note">Elige un activo para ver su detalle.</span></div>
              <div className="scroll mt-4"><div className="grid min-w-[900px] gap-1" style={{ gridTemplateColumns: `64px repeat(${pairs.length}, minmax(0, 1fr))` }}>
                <span />{pairs.map((p) => <span key={p} aria-hidden className={clsx("rotate-180 justify-self-center pb-1 text-center text-[12px] [writing-mode:vertical-rl]", p === pair ? "font-semibold text-ink" : "text-soft")}>{base(p)}</span>)}
                {(["4h", "1d"] as const).map((tf) => <React.Fragment key={tf}><span className="self-center text-[14px] text-soft">{tf === "4h" ? "4 horas" : "1 día"}</span>{pairs.map((p) => { const c = h.coverage.find((x) => x.pair === p && x.timeframe === tf)!, l = level(c), say = `${base(p)}, ${tf === "4h" ? "4 horas" : "1 día"}: ${DATA[c.state]}${c.reason ? `, ${UNREAD[c.reason] ?? ""}` : ""}`; return <button key={p} type="button" aria-label={say} title={say} aria-pressed={p === pair} onClick={() => choose({ pair: p })} className={clsx("grid h-10 place-items-center rounded hover:brightness-125", p === pair && "outline outline-2 -outline-offset-2 outline-[var(--ink)]")} style={{ background: l === "ok" ? "color-mix(in oklab, var(--up) 34%, var(--panel))" : l === "warn" ? "var(--warn)" : "var(--down)" }}>{l === "ok" ? null : <b className="text-[15px] text-bg">{l === "warn" ? "!" : "×"}</b>}</button>; })}</React.Fragment>)}
              </div></div>
              <p className="mt-3 flex flex-wrap gap-x-5 text-[13.5px] text-soft">{[["color-mix(in oklab, var(--up) 34%, var(--panel))", "Al día"], ["var(--warn)", "Por leer o por confirmar"], ["var(--down)", "Atrasada"]].map(([c, n]) => <span key={n} className="inline-flex items-center gap-2"><i className="size-3 rounded-sm" style={{ background: c }} />{n}</span>)}</p>
            </section>

            <AssetPanel pair={pair} take={(p) => choose({ pair: p })} />

            <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_420px]">
              <section className="panel p-5"><div className="flex flex-wrap items-baseline gap-x-5"><h2 className="title">Corridas programadas, 14 días</h2><span className="text-[14px] text-soft">{good} de {h.runs.length} terminaron bien</span></div><Runs runs={h.runs} /></section>
              <section className="panel flex flex-col p-5"><h2 className="title">Incidencias</h2><ul className="scroll mt-2 max-h-[320px] divide-y divide-line">{h.incidents.map((x, i) => { const Icon = ICON[x.level]; return <li key={i} className="flex gap-3 py-2.5 text-[14px]"><Icon className={clsx("mt-0.5 size-[18px] shrink-0", TONE[x.level])} aria-hidden /><div><b className="font-semibold">{x.where}</b><div className="text-soft">{x.what}</div><div className="note">{when(x.at)}</div></div></li>; })}</ul></section>
            </div>

            <section className="panel p-5"><h2 className="title">Cobertura histórica</h2>
              <div className="scroll mt-2 max-h-[420px]"><table className="w-full min-w-[720px] text-left text-[14px]"><thead className="sticky top-0 bg-panel text-[13px] text-mut"><tr>{["Activo", "Marco", "Desde", "Última vela", "Velas", "Faltan", "Cobertura"].map((x) => <th key={x} className="border-b border-line py-2 pr-4 font-medium">{x}</th>)}</tr></thead>
                <tbody>{h.coverage.map((c) => <tr key={c.pair + c.timeframe} className="border-b border-line last:border-0"><td className="py-2 pr-4 font-semibold">{base(c.pair)}</td><td className="pr-4 text-soft">{c.timeframe === "4h" ? "4 horas" : "1 día"}</td><td className="pr-4 text-soft">{date(c.first)}</td><td className="pr-4 text-soft">{when(c.last)}</td><td className="pr-4">{c.present.toLocaleString("en-US")}</td><td className={clsx("pr-4", c.missing > 0 && "font-semibold text-warn")}>{c.missing}</td><td className="w-[170px]"><span className="flex items-center gap-2.5"><span className="h-1.5 flex-1 overflow-hidden rounded-full bg-raise"><span className="block h-full bg-up" style={{ width: `${c.coverage}%` }} /></span>{(Math.floor(c.coverage * 100) / 100).toFixed(2)}%</span></td></tr>)}</tbody></table></div></section>
          </div>);
      }}</Wait>
    </Page>
  );
}

/** One bar for each run: its height is how long it took. A failed one is told also by its mark and its word. */
function Runs({ runs }: { runs: Run[] }) {
  const top = Math.max(...runs.map((r) => r.seconds)), days = [...new Set(runs.map((r) => date(r.at, false)))];
  return (
    <div className="scroll mt-4"><div className="flex min-w-[620px] items-end gap-2">{days.map((d) => (
      <div key={d} className="flex-1"><div className="flex h-[210px] items-end gap-[3px] border-b border-line">{runs.filter((r) => date(r.at, false) === d).map((r) => { const bad = r.status === "failed", say = `${d}, ${time(r.at)}: ${bad ? "terminó con error" : "bien"}, ${r.seconds} segundos`; return (
        <div key={r.at} role="img" aria-label={say} title={say} className="flex h-full flex-1 flex-col items-center justify-end">{bad ? <b className="text-[13px] leading-4 text-down">×</b> : null}<span className="w-full rounded-t-sm" style={{ height: `${Math.max(6, (r.seconds / top) * 88)}%`, background: bad ? "var(--down)" : "color-mix(in oklab, var(--up) 62%, var(--panel))" }} /></div>); })}</div>
        <div className="mt-1.5 whitespace-nowrap text-center text-[12px] text-mut">{d}</div></div>))}</div>
      <p className="note mt-3">Alto de la barra: segundos que tardó. La más larga, {top}. Cinco corridas al día, hora de Costa Rica.</p></div>
  );
}
