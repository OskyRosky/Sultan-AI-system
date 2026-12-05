import { FlaskConical } from "lucide-react";
import { FieldRow } from "@/components/evidence";
import { NavLinkCard, PageHeader, ProducerPanel, QuestionHeader, SectionCard } from "@/components/panels";
import { EVIDENCE_MATURITY } from "@/fixtures/governance";
import { PRODUCERS, Q2_ACTIVE_SIGNALS, Q7_COUNTS, Q7_FRAMEWORK_BLOCK } from "@/fixtures/producers";
import { question } from "@/fixtures/questions";
import { TRACE_HREF } from "@/fixtures/trace";
import Link from "next/link";

const confidence = EVIDENCE_MATURITY.filter((f) => f.id === "confidence_status" || f.id === "confidence_score");

export default function SignalsPage() {
  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        eyebrow="Señales y motores · Preguntas 2 y 7"
        title="No hay señales operativas que mostrar"
        lead="Las señales activas no se han evaluado y la actividad del motor técnico en 24 horas no se puede calcular. Lo que sí está documentado es por qué todo resulta bloqueado bajo evidencia framework_only."
      >
        <Link
          href={TRACE_HREF}
          className="inline-flex w-fit items-center gap-2 rounded-md border border-synthetic/40 px-3 py-2 text-[13px] font-medium text-synthetic hover:bg-panel-2"
        >
          <FlaskConical className="size-4" aria-hidden />
          Abrir el ejemplo documental de traza (origen sintético)
        </Link>
      </PageHeader>

      <SectionCard title="Señales activas y confianza" aside={<span className="code text-[12px] text-faint">Etapa 07 · FusedSignalCandidate</span>}>
        <div className="flex flex-col gap-4">
          <QuestionHeader q={question(2)} />
          <div className="rounded-md border border-line px-4">
            <FieldRow f={Q2_ACTIVE_SIGNALS} />
            {confidence.map((f) => (
              <FieldRow key={f.id} f={f} />
            ))}
          </div>
          <ProducerPanel p={PRODUCERS[2]} />
        </div>
      </SectionCard>

      <SectionCard title="Motor técnico · últimas 24 horas" aside={<span className="code text-[12px] text-faint">Motor B · Etapa 08</span>}>
        <div className="flex flex-col gap-4">
          <QuestionHeader q={question(7)} />
          <div className="rounded-md border border-line px-4">
            {Q7_COUNTS.map((f) => (
              <FieldRow key={f.id} f={f} compact />
            ))}
          </div>
          <div className="rounded-md border border-blocked/30 px-4">
            <FieldRow f={Q7_FRAMEWORK_BLOCK} />
          </div>
          <ProducerPanel p={PRODUCERS[7]} />
        </div>
      </SectionCard>

      <div className="grid gap-3 md:grid-cols-2">
        <NavLinkCard href={TRACE_HREF} title="Explorador de trazas" text="Seguir el ejemplo sintético hasta la decisión bloqueada del Risk Engine." />
        <NavLinkCard href="/changes" title="Cambios diarios" text="Delta de señales y nuevos vetos frente a ayer." />
      </div>
    </div>
  );
}
