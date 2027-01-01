"use client";

import clsx from "clsx";
import { CircleAlert, CircleCheck, CircleHelp, CircleX } from "lucide-react";
import * as React from "react";
import type { AssetHealth, AssetSide, Stage, StageId, Timeframe } from "@/lib/contract";
import { base, DATA, date, time, UNREAD, when } from "@/lib/format";
import { AssetSelect, ToAsset } from "./asset-picker";
import { Off } from "./bits";
import { useAnswer } from "./use-answer";

const LOOK = { ok: ["text-up", CircleCheck], warn: ["text-warn", CircleAlert], bad: ["text-down", CircleX], none: ["text-mut", CircleHelp] } as const;
/** Four questions, apart. */
const ASKS: { name: string; ask: string; ids: [StageId, string][] }[] = [
  { name: "Descarga", ask: "¿Llegó la última vela?", ids: [["download", ""]] },
  { name: "Disponibilidad", ask: "¿Está completa?", ids: [["availability", ""]] },
  { name: "Verificación", ask: "¿Está confirmada?", ids: [["verification", ""]] },
  { name: "Procesamiento", ask: "¿Ya se trabajó con ella?", ids: [["indicators", "Indicadores"], ["structure", "Estructura y zonas"], ["signals", "Motor de señales"]] },
];
const n = (x: number) => x.toLocaleString("en-US");

export function AssetPanel({ pair, take }: { pair: string; take: (pair: string) => void }) {
  const got = useAnswer<AssetHealth>("asset", { pair });
  return (
    <section className="panel" aria-label="Detalle del activo">
      <div className="flex flex-wrap items-center gap-x-5 gap-y-3 px-5 pt-4"><h2 className="title">Detalle de</h2><AssetSelect pair={pair} timeframe="4h" take={take} /><ToAsset pair={pair} />
        {got.kind === "ok" ? <p className="note">{(["download", "signals"] as const).map((k) => { const j = got.data.jobs[k], name = k === "download" ? "Corrida de descarga" : "Corrida de señales"; return <span key={k} className="mr-5">{name}: {j ? `${j.status === "ok" ? "terminó bien" : j.status === "failed" ? "terminó con error" : "en curso"}, ${when(j.at)}` : "sin evidencia"}</span>; })}Son de todos los activos a la vez.</p> : null}</div>
      {got.kind === "ok" ? <AssetDetail h={got.data} /> : got.kind === "loading" ? <p className="grid min-h-[420px] place-items-center text-mut" role="status">Cargando…</p> : <div className="grid min-h-[200px] place-items-center"><Off>{got.kind === "off" ? "No disponible" : "Sin conexión"}</Off></div>}
    </section>
  );
}

export function AssetDetail({ h }: { h: AssetHealth }) {
  const two = (["4h", "1d"] as Timeframe[]).map((t) => h.sides[t]), holes = two.flatMap((s) => s.gaps.map((g) => ({ ...g, tf: s.timeframe }))).sort((a, b) => b.from.localeCompare(a.from)), rest = two.reduce((k, s) => k + s.missing, 0) - holes.reduce((k, g) => k + g.missing, 0);
  return (
    <div className="fade mt-4 grid border-t border-line xl:grid-cols-[minmax(0,1fr)_380px]">
      <div className="scroll min-w-0 border-line xl:border-r"><table className="w-full min-w-[640px] table-fixed text-left align-top" data-asset={h.pair}>
        <colgroup><col className="w-[25%]" /><col /><col /></colgroup>
        <thead><tr className="border-b border-line"><th className="px-5 py-3 text-[13px] font-medium text-mut">{base(h.pair)}</th>{two.map((s) => <th key={s.timeframe} className="px-4 py-3 font-normal"><span className="text-[15px] font-semibold">{s.timeframe === "4h" ? "4 horas" : "1 día"}</span><span className={clsx("ml-3 text-[14px] font-semibold", s.overall === "current" ? "text-up" : s.overall.startsWith("old") ? "text-down" : "text-warn")}>{DATA[s.overall]}</span><Late s={s} /></th>)}</tr></thead>
        {ASKS.map(({ name, ask, ids }) => <tbody key={name} className="border-b border-line last:border-0">
          {ids.length > 1 ? <tr><th colSpan={3} scope="colgroup" className="px-5 pt-3 font-normal"><span className="text-[15px] font-semibold">{name}</span><span className="note ml-3">{ask}</span></th></tr> : null}
          {ids.map(([id, sub]) => (
          <tr key={id}>
            <th scope="row" className="px-5 py-3 align-top font-normal">{sub ? <div className="text-[14px] text-soft">{sub}</div> : <><div className="text-[15px] font-semibold">{name}</div><div className="note">{ask}</div></>}</th>
            {two.map((s) => <td key={s.timeframe} className="px-4 py-3 align-top"><Told s={s} g={s.stages.find((x) => x.id === id)!} /></td>)}
          </tr>))}</tbody>)}</table></div>
      <div className="grid content-start gap-6 p-5">
        <div><h3 className="title">Incidencias de {base(h.pair)}</h3>
          {h.incidents.length ? <ul className="mt-2 divide-y divide-line text-[14px]">{h.incidents.map((x, i) => { const [tone, Icon] = LOOK[x.level]; return <li key={i} className="flex gap-3 py-2.5"><Icon className={clsx("mt-0.5 size-[18px] shrink-0", tone)} aria-hidden /><div><b className="font-semibold">{x.where}</b><div className="text-soft">{x.what}</div><div className="note">{when(x.at)}</div></div></li>; })}</ul> : <p className="note mt-2">Ninguna.</p>}</div>
        <div><h3 className="title">Huecos históricos</h3>
          {holes.length ? <><ul className="scroll mt-2 max-h-[420px] divide-y divide-line text-[14px]" tabIndex={0} aria-label="Huecos históricos">{holes.map((g) => <li key={g.tf + g.from} className="py-2.5"><b className="font-semibold text-warn">{g.missing} {g.missing === 1 ? "vela" : "velas"} de {g.tf === "4h" ? "4 horas" : "1 día"}</b><div className="text-soft">{date(g.from)}, {time(g.from)}{g.missing > 1 ? ` a ${date(g.to)}, ${time(g.to)}` : ""}</div>{g.why ? <div className="mt-1">Motivo: {g.why.text}<span className="note block">Fuente: {g.why.source}</span></div> : null}</li>)}</ul>
            {holes.some((g) => !g.why) ? <p className="note mt-3">{holes.some((g) => g.why) ? "De los demás, motivo sin documentar. " : "Motivo: sin documentar. "}Solo consta que no están en los datos guardados.</p> : null}</> : rest ? null : <p className="note mt-2">Ninguno. Están todas las velas desde la primera.</p>}
          {rest > 0 ? <p className="mt-2 text-[14px] text-soft">{n(rest)} velas más faltan antes del periodo del gráfico. Aquí no llega su fecha.</p> : null}</div>
      </div>
    </div>
  );
}

const Late = ({ s }: { s: AssetSide }) => s.overall === "current" ? null : <div className="note mt-0.5">{s.reason ? (UNREAD[s.reason] ? `Según el productor: ${UNREAD[s.reason]}.` : "El productor no dice el motivo.") : s.behind ? `${s.behind === 1 ? "Falta 1 vela" : `Faltan ${s.behind} velas`} por leer.` : ""}</div>;

function Told({ s, g }: { s: AssetSide; g: Stage }) {
  const [tone, Icon] = LOOK[g.state];
  const facts: [string, string][] = g.id === "download" ? [["Última descargada", when(s.lastDownloaded, true)]] : g.id === "verification" ? [["Última confirmada", when(s.lastConfirmed, true)]] : g.id === "availability" && g.state !== "none" ? [["Presentes", n(s.present)], ["Faltantes", n(s.missing)], ["Desde", date(s.first)]] : [];
  return (
    <div className="flex gap-2.5" data-stage={`${s.timeframe}-${g.id}`} title={`Lo dice: ${g.producer}`}><Icon className={clsx("mt-0.5 size-[18px] shrink-0", tone)} aria-hidden />
      <div className="min-w-0 text-[14px]"><b className={clsx("font-semibold", tone)}>{g.word}</b><div className="text-soft">{g.detail}</div>
        {facts.length ? <dl className="mt-1 flex flex-wrap gap-x-5">{facts.map(([a, b]) => <div key={a} className={clsx(facts.length > 1 && "flex gap-1.5")}><dt className="text-[13px] text-mut">{a}</dt><dd>{b}</dd></div>)}</dl> : null}</div></div>
  );
}
