import * as React from "react";
import {
  BookOpen,
  CircleDashed,
  CircleSlash,
  FileText,
  FlaskConical,
  HelpCircle,
  Lock,
  Activity,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { displayKind, type DisplayKind, type Field, type SourceRef } from "@/lib/evidence";
import { cn } from "@/lib/utils";

const KIND: Record<
  DisplayKind,
  { label: string; variant: "blocked" | "unverified" | "unavailable" | "declared" | "pending" | "rule" | "neutral"; Icon: React.ComponentType<{ className?: string }> }
> = {
  blocked: { label: "Bloqueado", variant: "blocked", Icon: Lock },
  not_evaluated: { label: "No evaluado", variant: "pending", Icon: CircleDashed },
  unverified: { label: "No verificado", variant: "unverified", Icon: HelpCircle },
  unavailable: { label: "No disponible", variant: "unavailable", Icon: CircleSlash },
  declared_zero: { label: "Cero declarado", variant: "declared", Icon: FileText },
  declared: { label: "Declarado", variant: "declared", Icon: FileText },
  rule: { label: "Regla documentada", variant: "rule", Icon: BookOpen },
  measured: { label: "Medido", variant: "neutral", Icon: Activity },
};

export function StateBadge({ kind, className }: { kind: DisplayKind; className?: string }) {
  const k = KIND[kind];
  return (
    <Badge variant={k.variant} className={className} data-state={kind}>
      <k.Icon className="size-3.5" aria-hidden />
      {k.label}
    </Badge>
  );
}

export function SyntheticBadge() {
  return (
    <Badge variant="synthetic" data-state="synthetic">
      <FlaskConical className="size-3.5" aria-hidden />
      Origen sintético
    </Badge>
  );
}

const ORIGIN: Record<string, string> = { measured: "medido", declared: "declarado", derived: "derivado", none: "ninguno" };
const AVAIL: Record<string, string> = {
  available: "disponible",
  unavailable: "no disponible",
  unverified: "no verificado",
  not_applicable: "no aplica",
};
const EVAL: Record<string, string> = {
  passed: "aprobado",
  failed: "fallido",
  not_evaluated: "no evaluado",
  not_applicable: "no aplica",
};

function rawText(v: unknown): string {
  if (v === null || v === undefined) return "null";
  return String(v);
}

function ValueDisplay({ f, kind }: { f: Field<unknown>; kind: DisplayKind }) {
  switch (kind) {
    case "declared_zero":
      return (
        <span className="tabular text-2xl font-semibold text-declared">
          0{f.unit ? <span className="ml-1 text-sm font-normal text-ink-2">{f.unit}</span> : null}
        </span>
      );
    case "blocked":
    case "declared":
      return <span className="code rounded bg-panel-2 px-1.5 py-0.5 text-ink">{rawText(f.value)}</span>;
    case "rule":
      return <span className="text-[14px] font-medium text-ink">{rawText(f.value)}</span>;
    case "measured":
      return (
        <span className="tabular text-xl font-semibold">
          {rawText(f.value)}
          {f.unit ? ` ${f.unit}` : ""}
        </span>
      );
    default:
      return (
        <span className="tabular text-xl font-semibold text-faint" aria-label="sin valor">
          —
        </span>
      );
  }
}

export function SourceLine({ s }: { s: SourceRef }) {
  return (
    <li className="leading-snug">
      <span className="text-ink-2">{s.stage}</span>
      <span className="text-faint"> · </span>
      <span className="code text-muted">{s.path}</span>
      <span className="text-faint"> · </span>
      <span className="text-muted">{s.locator}</span>
      {s.field ? (
        <>
          <span className="text-faint"> · </span>
          <span className="code text-ink-2">
            {s.field}
            {s.rawValue !== undefined ? ` = ${s.rawValue}` : ""}
          </span>
        </>
      ) : null}
    </li>
  );
}

/** One evidence field: label, value, state badge, and an expandable detail. */
export function FieldRow({ f, compact = false }: { f: Field<unknown>; compact?: boolean }) {
  const kind = displayKind(f);
  const primaryReason = f.reasons[0]?.text;
  return (
    <div className={cn("border-b border-line last:border-b-0", compact ? "py-2.5" : "py-3.5")} data-field={f.id} data-kind={kind}>
      <div className="flex flex-wrap items-start justify-between gap-x-4 gap-y-2">
        <div className="min-w-0 flex-1 basis-56">
          <div className="text-[13px] font-medium text-ink-2">{f.label}</div>
          {kind === "blocked" && f.authority ? (
            <div className="mt-0.5 text-[12px] text-muted">Autoridad: {f.authority}</div>
          ) : null}
          {f.context ? <div className="mt-0.5 text-[12px] text-muted">{f.context}</div> : null}
        </div>
        <div className="flex items-center gap-2.5">
          <ValueDisplay f={f} kind={kind} />
          <StateBadge kind={kind} />
          {f.synthetic ? <SyntheticBadge /> : null}
        </div>
      </div>
      {primaryReason && !compact ? <p className="mt-1.5 max-w-3xl text-[12.5px] leading-relaxed text-muted">{primaryReason}</p> : null}
      <details className="group mt-1.5">
        <summary className="inline-flex items-center gap-1 text-[12px] text-faint hover:text-ink-2">
          <span className="transition-transform group-open:rotate-90">›</span> Detalle y fuente
        </summary>
        <dl className="mt-2 grid grid-cols-[max-content_1fr] gap-x-4 gap-y-1 rounded-md border border-line bg-bg/60 p-3 text-[12px]">
          <dt className="text-faint">Valor fuente</dt>
          <dd className="code text-ink">
            {f.sources.some((s) => s.rawValue !== undefined) ? (
              <ul className="space-y-0.5">
                {f.sources
                  .filter((s) => s.rawValue !== undefined)
                  .map((s, i) => (
                    <li key={i}>
                      {s.field} = {s.rawValue}
                    </li>
                  ))}
              </ul>
            ) : (
              rawText(f.value)
            )}
          </dd>
          <dt className="text-faint">Origen</dt>
          <dd className="text-ink-2">{ORIGIN[f.origin]}</dd>
          <dt className="text-faint">Disponibilidad</dt>
          <dd className="text-ink-2">{AVAIL[f.availability]}</dd>
          <dt className="text-faint">Evaluación</dt>
          <dd className="text-ink-2">{EVAL[f.evaluation]}</dd>
          <dt className="text-faint">Bloqueo</dt>
          <dd className="text-ink-2">{f.blocking === "blocked" ? `bloqueado · ${f.authority ?? ""}` : "ninguno"}</dd>
          <dt className="text-faint">Razones</dt>
          <dd>
            <ul className="space-y-0.5">
              {f.reasons.map((r) => (
                <li key={r.code}>
                  <span className="code text-ink-2">{r.code}</span>
                  <span className="text-muted"> — {r.text}</span>
                </li>
              ))}
            </ul>
          </dd>
          <dt className="text-faint">Fuentes</dt>
          <dd>
            <ul className="space-y-1">
              {f.sources.map((s, i) => (
                <SourceLine key={i} s={s} />
              ))}
            </ul>
          </dd>
        </dl>
      </details>
    </div>
  );
}

/** Legend that explains the treatments once per screen, not per row. */
export function StateLegend({ kinds }: { kinds: DisplayKind[] }) {
  return (
    <div className="flex flex-wrap items-center gap-2" aria-label="Leyenda de estados">
      {kinds.map((k) => (
        <StateBadge key={k} kind={k} />
      ))}
    </div>
  );
}
