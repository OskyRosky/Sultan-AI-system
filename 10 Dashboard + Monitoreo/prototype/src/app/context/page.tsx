import { FieldRow } from "@/components/evidence";
import { NavLinkCard, PageHeader, ProducerPanel, QuestionHeader, SectionCard } from "@/components/panels";
import { PRODUCERS, Q1_REGIME, Q6_EVENTS } from "@/fixtures/producers";
import { question } from "@/fixtures/questions";

export default function ContextPage() {
  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        eyebrow="Contexto de mercado · Preguntas 1 y 6"
        title="Régimen y eventos sin respuesta en runtime"
        lead="El régimen de mercado y la actividad del agente de noticias dependen de productores que hoy no existen en runtime. Se muestran sus productores, los insumos que necesitarían y la razón de la ausencia."
      />
      <SectionCard title="Régimen de mercado actual" aside={<span className="code text-[12px] text-faint">Capa 4 · Motor A</span>}>
        <div className="flex flex-col gap-4">
          <QuestionHeader q={question(1)} />
          <div className="rounded-md border border-line px-4">
            <FieldRow f={Q1_REGIME} />
          </div>
          <ProducerPanel p={PRODUCERS[1]} />
        </div>
      </SectionCard>
      <SectionCard title="Agente de noticias · últimas 6 horas" aside={<span className="code text-[12px] text-faint">Motor C · sin autoridad de ejecución</span>}>
        <div className="flex flex-col gap-4">
          <QuestionHeader q={question(6)} />
          <div className="rounded-md border border-line px-4">
            <FieldRow f={Q6_EVENTS} />
          </div>
          <ProducerPanel p={PRODUCERS[6]} />
        </div>
      </SectionCard>
      <div className="grid gap-3 md:grid-cols-2">
        <NavLinkCard href="/signals" title="Señales y motores" text="Cómo se fusionarían régimen, eventos y Motor B en una señal." />
        <NavLinkCard href="/data-health" title="Pipelines y feeds" text="El régimen depende de datos frescos verificados." />
      </div>
    </div>
  );
}
