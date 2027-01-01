import "server-only";
import { createHash } from "node:crypto";
import { promises as fs } from "node:fs";
import path from "node:path";
import type { Artifact, Methodology, Origin, OriginId } from "@/lib/contract";
import { ORIGINS } from "./origins";

/** Reads the official documents of the repository each time. Nothing of the rule is copied into the application, and no folder is listed: only the files named here. */
const ROOT = process.env.SULTAN_REPO ?? path.resolve(/* turbopackIgnore: true */ process.cwd(), "../../..");
const H = "V2/99 History/", M = "V2/02 Data Platform/market/", RULE = `${H}V2_D2_RULE_1_0.md`, STATUS = `${H}MASTER_STATUS.md`;
const INVENTORY: [string, string, string, string][] = [
  ["Gobierno", "V1/01 Blueprint + Memo/Blueprint_Maestro_Trading.docx", "Blueprint maestro", "Misión, principios y arquitectura completa"],
  ["Gobierno", "V1/01 Blueprint + Memo/Investment_Memo_Trading.docx", "Investment Memo", "Mandato, límites y paso a dinero real"],
  ["Gobierno", STATUS, "Estado maestro de V2", "Bloques, fases y criterios"],
  ["Gobierno", `${H}V2_DECISION_LOG.md`, "Registro de decisiones", "Qué decidió el dueño y cuándo"],
  ["Gobierno", `${H}V2_0_PLANNING_AND_DECISIONS.md`, "Planificación", "Bloque V2.0"],
  ["Regla", RULE, "Regla 1.0", "La regla de señales, congelada"],
  ["Datos", `${H}V2_1_ASSET_LIST.md`, "Lista de activos", "Los 29 y por qué están"],
  ["Datos", `${H}V2_1_DATA_AND_FEATURES.md`, "Datos e indicadores", "Bloque V2.1: velas, lecturas y calidad"],
  ["Datos", "V2/02 Data Platform/candles/COVERAGE.md", "Cobertura", "Velas presentes y faltantes de cada activo"],
  ["Datos", `${H}V2_OPERATIONS_PLAN.md`, "Plan de operación", "Horario del trabajo y evidencia"],
  ["Datos", "V2/02 Data Platform/candles/collect_candles.py", "Recolector", "Pide las velas cerradas a Binance"],
  ["Datos", `${M}update_market.py`, "Trabajo programado", "Descarga, confirma, calcula y emite"],
  ["Datos", `${M}confirm.py`, "Segunda lectura", "Hace definitiva cada vela"],
  ["Datos", `${M}schema.sql`, "Base de datos", "Tablas y vistas del esquema market"],
  ["Motor", `${H}V2_2_STRUCTURE_ZONES_VOLUME.md`, "Estructura, zonas y volumen", "Bloque V2.2"],
  ["Motor", `${H}V2_3_SIGNALS.md`, "Señales", "Bloque V2.3: emisión, registro y verificación"],
  ["Motor", `${M}indicators.py`, "Indicadores", "Volumen contra su media, ATR y pivotes"],
  ["Motor", `${M}structure.py`, "Estructura y zonas", "La regla 1.0 sobre cada vela"],
  ["Motor", `${M}signals.py`, "Motor de señales", "Emite, silencia y registra"],
  ["Motor", `${M}signals.sql`, "Registro de señales", "Solo crece: nada se edita ni se borra"],
  ["Evaluación", `${H}V2_4_EVALUATION.md`, "Evaluación histórica", "Bloque V2.4: qué se mide y cómo se lee"],
  ["Evaluación", `${H}V2_4_WEB_CONTRACT.md`, "Contrato de resultados", "Qué podrá recibir esta plataforma"],
  ["Evaluación", "V2/06 Evaluation/evaluate.py", "Medición", "La comparación que fija la regla"],
  ["Web", `${H}V2_7_WEB.md`, "Plataforma web", "Bloque V2.7: alcance, reserva y criterios"],
  ["Web", `${H}V2_7_CONTRACT.md`, "Contrato de Mercado y Activo", "Campos, fuentes y redondeos"],
  ["Web", "V2/10 Web/database/web.sql", "Funciones de lectura", "Lo único que la web podrá preguntar. Sin instalar"],
];
const bytes = (f: string) => fs.readFile(path.join(/* turbopackIgnore: true */ ROOT, f));
const text = async (f: string) => (await bytes(f)).toString("utf-8");
const sha = (s: string | Buffer) => createHash("sha256").update(s).digest("hex");
const plain = (s: string) => s.replace(/\[([^\]]+)\]\([^)]*\)/g, "$1").replace(/[`*]/g, "").trim();
const cells = (l: string) => l.trim().replace(/^\||\|$/g, "").split("|").map(plain);
const table = (block: string) => block.split("\n").filter((l) => /^\|/.test(l.trim()) && !/^\|[\s:|-]+\|$/.test(l.trim())).slice(1).map(cells);
export const section = (doc: string, from: string, until?: string) => {
  const i = doc.indexOf(`${from}\n`);
  if (i < 0) return "";
  const level = /^#+/.exec(from)![0].length, rest = doc.slice(i + from.length), end = until ? rest.indexOf(until) : rest.search(new RegExp(`\\n#{1,${level}} `));
  return end < 0 ? rest : rest.slice(0, end);
};

/** Is each part of a document the same one from which the Spanish was written? If it changed, the page says so instead of staying quiet. */
async function origins(): Promise<Record<OriginId, Origin>> {
  const out = {} as Record<OriginId, Origin>;
  await Promise.all((Object.keys(ORIGINS) as OriginId[]).map(async (id) => {
    const o = ORIGINS[id];
    let same: boolean | null = null;
    try { same = (await printOf(o)) === o.print; } catch { /* it cannot be read: null */ }
    out[id] = { file: o.file, place: o.place, same };
  }));
  return out;
}
export async function printOf(o: { file: string; from?: string; until?: string }) {
  if (!o.from) return sha(await bytes(o.file));
  const part = section(await text(o.file), o.from, o.until);
  if (!part) throw new Error("That part is not in the document");
  return sha(part);
}

export async function methodology(): Promise<Methodology> {
  const [rule, status] = await Promise.all([text(RULE), text(STATUS)]);
  const declared = /`([0-9a-f]{64})`/.exec(rule)?.[1] ?? "", copy = rule.slice(rule.indexOf("\n---\n") + 5).replace(/^\n+/, "");
  const elements = table(section(rule, "### 1. Signal rule")).filter((r) => r.length === 2).map(([name, t]) => ({ name, text: t }));
  const broken = section(rule, "#### Broken trend and recovery").split(/\n(?=\d+\. )/).slice(1).map((x) => plain(x.split("\n\n")[0].replace(/^\d+\. /, "").replace(/\s+/g, " ")));
  const results = table(section(rule, "### 5. Reading the result")).filter((r) => r.length === 2).map(([name, t]) => ({ name, text: t }));
  const blocks = table(section(status, "## 9. Block tracker")).filter((r) => /^V2\.\d$/.test(r[0])).map((r) => ({ id: r[0], work: r[1], delivery: r[4], phase: r[6] }));
  if (elements.length < 10 || blocks.length < 5) throw new Error("The documents do not have the expected form");
  const inventory = await Promise.all(INVENTORY.map(async ([group, file, title, role]): Promise<Artifact> => {
    const b = await bytes(file).catch(() => null);
    return { group, file, title, role, kind: /\.(md|docx)$/.test(file) ? "documento" : "código", fingerprint: b && sha(b), bytes: b?.length ?? 0 };
  }));
  return { rule: { file: RULE, approved: "2026-12-26", fingerprint: declared, matches: sha(copy) === declared, elements, broken, results }, blocks, origins: await origins(), inventory };
}

/** The same number, with the document it comes from, for a comparison of the volume. Only if the rule is still the approved one: otherwise, null, and nothing is marked. */
export async function volumeLimit(): Promise<{ minimum: number | null; file: string }> {
  try { const { rule } = await methodology(); return { minimum: rule.matches ? await minimumVolume() : null, file: RULE }; } catch { return { minimum: null, file: RULE }; }
}
/** The part of indicators.py that calculates the measures, with the fingerprint of the day that they were explained in Spanish (2027-01-01). If it changes, the page says so. */
const MEASURES = { file: `${M}indicators.py`, from: "def calculate(d, timeframe):", until: "\nNAMES = ", print: "08b9e55509a39ba42b9c546846ec32482f3c392152ca248ae62557152de2eda7" };
/** Whether what the page says of the measures is still what Build does, and whether the rule, with its own ATR, is still the approved one. Null: it cannot be read. */
export async function measuresSource(): Promise<{ file: string; same: boolean | null; rule: boolean | null }> {
  const same = await text(MEASURES.file).then((t) => { const a = t.indexOf(MEASURES.from), z = t.indexOf(MEASURES.until, a); return a < 0 || z < 0 ? null : sha(t.slice(a, z)) === MEASURES.print && /^FORMULAS = 1\b/m.test(t) && /^YEAR = \{"4h": 2190, "1d": 365\}/m.test(t); }).catch(() => null);
  return { file: MEASURES.file, same, rule: await methodology().then((x) => x.rule.matches).catch(() => null) };
}
/** The least volume of a confirmed signal, as the frozen rule writes it. Null if it cannot be read: the page then draws no limit. */
export async function minimumVolume(): Promise<number | null> {
  try {
    const x = /^\| High volume \| Volume of `t` at least ([\d.]+) times/m.exec(await text(RULE));
    return x ? Number(x[1]) : null;
  } catch { return null; }
}
