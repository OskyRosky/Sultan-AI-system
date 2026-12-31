import "server-only";
import { createHash } from "node:crypto";
import { promises as fs } from "node:fs";
import path from "node:path";
import type { Methodology } from "@/lib/contract";

/** Reads the official documents of the repository each time. Nothing of the rule is copied into the application. */
const HISTORY = process.env.SULTAN_HISTORY ?? path.resolve(/* turbopackIgnore: true */ process.cwd(), "../../99 History");
const RULE = "V2_D2_RULE_1_0.md";
const DOCUMENTS: [string, string, string][] = [
  [RULE, "Regla 1.0", "La regla de señales, congelada"],
  ["V2_DECISION_LOG.md", "Decisiones", "Qué decidió el dueño y cuándo"],
  ["MASTER_STATUS.md", "Estado maestro", "Bloques, fases y criterios"],
  ["V2_1_ASSET_LIST.md", "Universo", "Los activos y por qué están"],
  ["V2_1_DATA_AND_FEATURES.md", "Datos", "Velas, volumen y calidad"],
  ["V2_2_STRUCTURE_ZONES_VOLUME.md", "Estructura", "Condición, zonas y volumen"],
  ["V2_3_SIGNALS.md", "Señales", "Publicación y verificación"],
  ["V2_4_EVALUATION.md", "Evaluación", "Cómo se medirán las señales"],
  ["V2_7_WEB.md", "Web", "Alcance y criterios de esta plataforma"],
];
const text = (n: string) => fs.readFile(path.join(/* turbopackIgnore: true */ HISTORY, n), "utf-8");
const sha = (s: string) => createHash("sha256").update(s, "utf-8").digest("hex");
const plain = (s: string) => s.replace(/\[([^\]]+)\]\([^)]*\)/g, "$1").replace(/[`*]/g, "").trim();
const cells = (l: string) => l.trim().replace(/^\||\|$/g, "").split("|").map(plain);
const table = (block: string) => block.split("\n").filter((l) => /^\|/.test(l.trim()) && !/^\|[\s:|-]+\|$/.test(l.trim())).slice(1).map(cells);
const section = (doc: string, from: string) => {
  const i = doc.indexOf(from);
  if (i < 0) return "";
  const level = /^#+/.exec(from)![0].length, rest = doc.slice(i + from.length), end = rest.search(new RegExp(`\\n#{1,${level}} `));
  return end < 0 ? rest : rest.slice(0, end);
};

export async function methodology(): Promise<Methodology> {
  const [rule, status] = await Promise.all([text(RULE), text("MASTER_STATUS.md")]);
  const declared = /`([0-9a-f]{64})`/.exec(rule)?.[1] ?? "", copy = rule.slice(rule.indexOf("\n---\n") + 5).replace(/^\n+/, "");
  const elements = table(section(rule, "### 1. Signal rule")).filter((r) => r.length === 2).map(([name, t]) => ({ name, text: t }));
  const broken = section(rule, "#### Broken trend and recovery").split(/\n(?=\d+\. )/).slice(1).map((x) => plain(x.split("\n\n")[0].replace(/^\d+\. /, "").replace(/\s+/g, " ")));
  const results = table(section(rule, "### 5. Reading the result")).filter((r) => r.length === 2).map(([name, t]) => ({ name, text: t }));
  const blocks = table(section(status, "## 9. Block tracker")).filter((r) => /^V2\.\d$/.test(r[0])).map((r) => ({ id: r[0], work: r[1], delivery: r[4], phase: r[6] }));
  if (elements.length < 10 || blocks.length < 5) throw new Error("The documents do not have the expected form");
  const documents = await Promise.all(DOCUMENTS.map(async ([file, title, role]) => { const t = await text(file); return { file, title, role, fingerprint: sha(t), bytes: Buffer.byteLength(t) }; }));
  return { rule: { file: RULE, approved: "2026-12-26", fingerprint: declared, matches: sha(copy) === declared, elements, broken, results }, blocks, documents };
}

/** The least volume of a confirmed signal, as the frozen rule writes it. Null if it cannot be read: the page then draws no limit. */
export async function minimumVolume(): Promise<number | null> {
  try {
    const x = /^\| High volume \| Volume of `t` at least ([\d.]+) times/m.exec(await text(RULE));
    return x ? Number(x[1]) : null;
  } catch { return null; }
}
