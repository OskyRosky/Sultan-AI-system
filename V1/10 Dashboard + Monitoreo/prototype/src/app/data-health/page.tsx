import { Archive } from "lucide-react";
import { FieldRow, StateLegend } from "@/components/evidence";
import { NavLinkCard, PageHeader, ProducerPanel, QuestionHeader, SectionCard } from "@/components/panels";
import { Badge } from "@/components/ui/badge";
import {
  FEEDS,
  FEED_STATUS,
  FRESHNESS_THRESHOLD,
  LOG_OBSERVATION,
  Q8_INTENDED_FIELDS,
  Q8_PRODUCERS,
} from "@/fixtures/data-health";
import { PRODUCERS } from "@/fixtures/producers";
import { question } from "@/fixtures/questions";

export default function DataHealthPage() {
  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        eyebrow="Pipelines y feeds · Pregunta 8"
        title="Salud y frescura no verificadas"
        lead="Etapa 02 es el único productor real de esta pregunta, pero Etapa 10 V1 no se conecta a su base de datos. Se documentan los productores y campos previstos; el estado actual queda como no verificado."
      >
        <StateLegend kinds={["unverified", "unavailable"]} />
      </PageHeader>

      <SectionCard title="Pregunta 8">
        <QuestionHeader q={question(8)} />
      </SectionCard>

      <SectionCard title="Estado por feed" description="Binance OHLCV · símbolos y timeframes documentados por Etapa 02.">
        <div className="grid gap-4 md:grid-cols-2">
          {FEEDS.map((feed) => (
            <div key={feed.id} className="rounded-md border border-line px-4 pt-3" data-feed={feed.id}>
              <div className="flex items-center justify-between">
                <span className="code text-[13px] font-semibold text-ink">
                  {feed.symbol} · {feed.timeframe}
                </span>
              </div>
              {FEED_STATUS[feed.id].map((f) => (
                <FieldRow key={f.id} f={f} compact />
              ))}
            </div>
          ))}
        </div>
        <div className="mt-4 rounded-md border border-line px-4">
          <FieldRow f={FRESHNESS_THRESHOLD} />
        </div>
      </SectionCard>

      <SectionCard title="Productores documentados y campos previstos" aside={<span className="code text-[12px] text-faint">02 Data Platform · PostgreSQL</span>}>
        <div className="grid gap-4 lg:grid-cols-[0.9fr_1.1fr]">
          <div className="overflow-x-auto">
            <table className="w-full min-w-[320px] text-left text-[13px]">
              <thead className="text-[11.5px] uppercase tracking-wider text-faint">
                <tr>
                  <th className="pb-2 font-semibold">Objeto</th>
                  <th className="pb-2 font-semibold">Tipo</th>
                  <th className="pb-2 font-semibold">Definición</th>
                </tr>
              </thead>
              <tbody>
                {Q8_PRODUCERS.map((p) => (
                  <tr key={p.name} className="border-t border-line">
                    <td className="py-2 pr-3 code text-ink">{p.name}</td>
                    <td className="py-2 pr-3 text-muted">{p.kind}</td>
                    <td className="py-2 text-[12px] text-muted">{p.locator}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <ul className="flex flex-col gap-3">
            {Q8_INTENDED_FIELDS.map((f) => (
              <li key={f.label} className="rounded-md border border-line p-3">
                <div className="text-[13px] font-medium text-ink">{f.label}</div>
                <div className="code mt-1 text-muted">{f.source}</div>
                <div className="mt-1 text-[12px] text-faint">{f.note}</div>
              </li>
            ))}
          </ul>
        </div>
      </SectionCard>

      <SectionCard
        title="Evidencia histórica de logs"
        description="Observación de archivos en disco. No es una medición actual de salud ni de frescura."
        aside={
          <Badge variant="neutral">
            <Archive className="size-3.5" aria-hidden />
            Histórico · no es medición
          </Badge>
        }
      >
        <dl className="grid grid-cols-[max-content_1fr] gap-x-6 gap-y-2 text-[13px]">
          <dt className="text-faint">Ruta</dt>
          <dd className="code text-ink-2">{LOG_OBSERVATION.path}</dd>
          <dt className="text-faint">Observado</dt>
          <dd className="text-ink-2">
            {LOG_OBSERVATION.observedAtUtc} · {LOG_OBSERVATION.observedBy}
          </dd>
          <dt className="text-faint">Archivos</dt>
          <dd className="tabular text-ink-2">{LOG_OBSERVATION.fileCount}</dd>
          <dt className="text-faint">Primer log de corrida</dt>
          <dd className="code text-ink-2">{LOG_OBSERVATION.earliestRunLog}</dd>
          <dt className="text-faint">Último log de corrida</dt>
          <dd className="code text-ink-2">{LOG_OBSERVATION.latestRunLog}</dd>
          <dt className="text-faint">Final del último log</dt>
          <dd className="text-ink-2">{LOG_OBSERVATION.latestRunEnding}</dd>
          <dt className="text-faint">Versionado en Git</dt>
          <dd className="text-ink-2">No (ignorado por .gitignore)</dd>
          <dt className="text-faint">Discrepancia</dt>
          <dd className="text-ink-2">{LOG_OBSERVATION.conflictsWith}</dd>
        </dl>
        <p className="mt-3 text-[12.5px] text-muted">
          Que existan logs recientes indica que algo en el host sigue ejecutando corridas. No prueba que los datos estén
          frescos ni que el scheduler esté sano.
        </p>
      </SectionCard>

      <SectionCard title="Productor y dependencias V2">
        <ProducerPanel p={PRODUCERS[8]} />
      </SectionCard>

      <div className="grid gap-3 md:grid-cols-2">
        <NavLinkCard href="/context" title="Contexto de mercado" text="El régimen depende de datos frescos." />
        <NavLinkCard href="/" title="Resumen" text="Estado de paper y live." />
      </div>
    </div>
  );
}
