import * as React from "react";
import Link from "next/link";
import { ArrowRight, CircleSlash } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { SourceLine } from "@/components/evidence";
import { EChart, type MeasuredSeries } from "@/components/echart";
import type { ProducerSpec } from "@/fixtures/producers";
import type { OperationalQuestion } from "@/fixtures/questions";
import { cn } from "@/lib/utils";

export function PageHeader({
  eyebrow,
  title,
  lead,
  children,
}: {
  eyebrow: string;
  title: string;
  lead: string;
  children?: React.ReactNode;
}) {
  return (
    <header className="mb-6 flex flex-col gap-3 border-b border-line pb-5">
      <div className="text-[11.5px] font-semibold uppercase tracking-[0.14em] text-faint">{eyebrow}</div>
      <h1 className="text-[26px] font-semibold leading-tight tracking-tight text-ink">{title}</h1>
      <p className="max-w-3xl text-[14px] leading-relaxed text-ink-2">{lead}</p>
      {children}
    </header>
  );
}

/** The Blueprint question, verbatim, with its detail and window. */
export function QuestionHeader({ q }: { q: OperationalQuestion }) {
  return (
    <div className="flex flex-col gap-2" data-question={q.n}>
      <div className="flex flex-wrap items-center gap-2">
        <Badge variant="neutral" className="code">
          P{q.n}
        </Badge>
        <span className="text-[11.5px] text-faint">Blueprint §8 · texto original</span>
      </div>
      <h2 className="text-[17px] font-semibold leading-snug text-ink">{q.question}</h2>
      <p className="text-[13px] text-muted">{q.detail}</p>
      <div className="flex flex-wrap items-center gap-2 text-[12px]">
        <span className="text-faint">Ventana:</span>
        <span className="text-ink-2">{q.window}</span>
        {q.windowStatus === "assumption_pending_decision" ? (
          <Badge variant="pending">Supuesto · decisión pendiente</Badge>
        ) : null}
      </div>
    </div>
  );
}

export function ProducerPanel({ p, className }: { p: ProducerSpec; className?: string }) {
  return (
    <div className={cn("grid gap-4 rounded-md border border-line bg-bg/50 p-4 text-[13px] md:grid-cols-2", className)}>
      <div>
        <div className="mb-1 text-[11.5px] font-semibold uppercase tracking-wider text-faint">Productor</div>
        <div className="font-medium text-ink">{p.producer}</div>
        <div className="mt-0.5 text-muted">Dueño: {p.ownerStage}</div>
        <div className="mb-1 mt-3 text-[11.5px] font-semibold uppercase tracking-wider text-faint">Insumos esperados</div>
        <ul className="list-inside list-disc space-y-0.5 text-ink-2 marker:text-faint">
          {p.expectedInputs.map((x) => (
            <li key={x}>{x}</li>
          ))}
        </ul>
      </div>
      <div>
        <div className="mb-1 text-[11.5px] font-semibold uppercase tracking-wider text-faint">Por qué no hay respuesta en runtime</div>
        <p className="text-ink-2">{p.whyUnavailable}</p>
        <div className="mb-1 mt-3 text-[11.5px] font-semibold uppercase tracking-wider text-faint">Requiere en V2</div>
        <ul className="list-inside list-disc space-y-0.5 text-ink-2 marker:text-faint">
          {p.v2Needs.map((x) => (
            <li key={x}>{x}</li>
          ))}
        </ul>
        <div className="mb-1 mt-3 text-[11.5px] font-semibold uppercase tracking-wider text-faint">Evidencia</div>
        <ul className="space-y-1 text-[12px]">
          {p.artifacts.map((s, i) => (
            <SourceLine key={i} s={s} />
          ))}
        </ul>
      </div>
    </div>
  );
}

/**
 * Chart panel. Apache ECharts is the target renderer (see EChart). In V1 no
 * legitimate series exists, so the panel renders a designed unavailable
 * state: an empty frame, no line, no zero-filled bars.
 */
export function ChartPanel({
  title,
  reason,
  axis,
  series = null,
}: {
  title: string;
  reason: string;
  axis: string;
  series?: MeasuredSeries | null;
}) {
  if (series && series.origin === "measured" && series.asOf && series.points.length > 0) {
    return (
      <div className="rounded-md border border-line bg-bg/50 p-4" data-chart="measured">
        <div className="mb-3 text-[13px] font-medium text-ink-2">{title}</div>
        <EChart series={series} />
      </div>
    );
  }
  return (
    <div className="rounded-md border border-line bg-bg/50 p-4" data-chart="unavailable">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div className="text-[13px] font-medium text-ink-2">{title}</div>
        <Badge variant="unavailable">
          <CircleSlash className="size-3.5" aria-hidden />
          Serie no disponible
        </Badge>
      </div>
      <div className="chart-empty relative h-36 rounded border-b border-l border-line-strong">
        <div className="absolute inset-0 flex items-center justify-center px-6 text-center text-[12.5px] text-muted">
          {reason}
        </div>
      </div>
      <div className="mt-2 text-[11.5px] text-faint">{axis} · renderer objetivo: Apache ECharts</div>
    </div>
  );
}

export function SectionCard({
  title,
  description,
  children,
  aside,
  id,
}: {
  title: string;
  description?: string;
  children: React.ReactNode;
  aside?: React.ReactNode;
  id?: string;
}) {
  return (
    <Card id={id}>
      <CardHeader className="flex-row flex-wrap items-start justify-between gap-3">
        <div className="flex min-w-0 flex-col gap-1">
          <CardTitle>{title}</CardTitle>
          {description ? <CardDescription>{description}</CardDescription> : null}
        </div>
        {aside}
      </CardHeader>
      <CardContent>{children}</CardContent>
    </Card>
  );
}

export function NavLinkCard({ href, title, text }: { href: string; title: string; text: string }) {
  return (
    <Link
      href={href}
      className="group flex items-start justify-between gap-3 rounded-md border border-line bg-panel-2/60 p-3.5 transition-colors hover:border-line-strong hover:bg-panel-2"
    >
      <span>
        <span className="block text-[13.5px] font-medium text-ink">{title}</span>
        <span className="mt-0.5 block text-[12.5px] text-muted">{text}</span>
      </span>
      <ArrowRight className="mt-0.5 size-4 shrink-0 text-faint transition-transform group-hover:translate-x-0.5 group-hover:text-ink-2" />
    </Link>
  );
}
