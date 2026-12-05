import Link from "next/link";
import { FieldRow, StateBadge } from "@/components/evidence";
import { NavLinkCard, PageHeader, ProducerPanel, QuestionHeader, SectionCard } from "@/components/panels";
import { Q9_DELTAS } from "@/fixtures/changes";
import { PRODUCERS } from "@/fixtures/producers";
import { question } from "@/fixtures/questions";

const LINKS: Record<string, string> = { signals: "/signals", exposure: "/portfolio", vetoes: "/signals" };

export default function ChangesPage() {
  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        eyebrow="Cambios diarios · Pregunta 9"
        title="Ningún delta es calculable"
        lead="Cada delta compara dos snapshots diarios persistidos. No existe ninguno, así que los deltas permanecen no disponibles en lugar de mostrarse como cero."
      />
      <SectionCard title="Pregunta 9">
        <QuestionHeader q={question(9)} />
      </SectionCard>
      <div className="grid gap-4 lg:grid-cols-3">
        {Q9_DELTAS.map((d) => (
          <SectionCard key={d.id} title={d.label} description={`Productor: ${d.producer} · ${d.ownerStage}`} aside={<StateBadge kind="unavailable" />}>
            <div className="mb-3 text-[12.5px] text-ink-2">
              <span className="text-faint">Snapshot requerido: </span>
              {d.snapshotNeeded}
            </div>
            <div className="rounded-md border border-line px-3">
              <FieldRow f={d.yesterday} compact />
              <FieldRow f={d.today} compact />
              <FieldRow f={d.delta} compact />
            </div>
            <Link href={LINKS[d.id]} className="mt-3 inline-block text-[12.5px] text-declared hover:underline">
              Ver vista de origen
            </Link>
          </SectionCard>
        ))}
      </div>
      <SectionCard title="Productor y dependencias">
        <ProducerPanel p={PRODUCERS[9]} />
      </SectionCard>
      <div className="grid gap-3 md:grid-cols-2">
        <NavLinkCard href="/signals" title="Señales y motores" text="Origen de las señales y de los vetos del Risk Engine." />
        <NavLinkCard href="/portfolio" title="Riesgo y rendimiento" text="Origen de la exposición." />
      </div>
    </div>
  );
}
