import { FileText, TriangleAlert } from "lucide-react";
import type { Methodology, OriginId } from "@/lib/contract";

const name = (f: string) => f.split("/").pop();

/** Where it was read. If that part of the document is not the same any more, it says so. */
export function From({ m, ids }: { m: Methodology; ids: OriginId[] }) {
  const all = ids.map((i) => m.origins[i]), changed = all.filter((o) => o.same !== true);
  return (
    <div className="note"><p className="flex gap-2"><FileText className="mt-0.5 size-4 shrink-0" aria-hidden /><span>Fuente: {all.map((o, i) => <span key={o.file + o.place} title={o.file}>{i ? "; " : ""}{name(o.file)}, {o.place}</span>)}</span></p>
      {changed.length ? <p className="mt-1 flex gap-2 text-warn" data-changed><TriangleAlert className="mt-0.5 size-4 shrink-0" aria-hidden />{changed.some((o) => o.same === null) ? "Uno de esos documentos no se pudo leer." : "Ese documento cambió después de escribir esta explicación. Manda el documento."}</p> : null}</div>
  );
}

export const PHASE: Record<string, [string, string]> = { Accepted: ["Aceptado", "bg-up"], "In progress": ["En curso", "bg-accent"], Returned: ["En corrección", "bg-warn"], Delivered: ["Entregado", "bg-accent"], Audited: ["Auditado", "bg-accent"], "Not started": ["No iniciado", "bg-[var(--none)]"] };
/** The phase of a block, read from MASTER_STATUS.md and never written here. */
export function Phase({ m, id }: { m: Methodology; id: string }) {
  const b = m.blocks.find((x) => x.id === id), [word, tone] = !b ? ["Sin registro", "bg-[var(--none)]"] : b.delivery === "Outside" ? ["Fuera del alcance", "bg-[var(--none)]"] : PHASE[b.phase] ?? [b.phase, "bg-[var(--none)]"];
  return <span className="inline-flex items-center gap-2 whitespace-nowrap text-[14px] text-soft"><i className={`size-2.5 rounded-full ${tone}`} />{word}</span>;
}
