import Link from "next/link";
import { Lock } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { FieldRow, StateBadge, StateLegend, SourceLine } from "@/components/evidence";
import { NavLinkCard, SectionCard } from "@/components/panels";
import {
  DECLARED_ZEROS,
  EVIDENCE_MATURITY,
  LIVE_BLOCKERS,
  PAPER_BLOCKERS,
  PAPER_PROMOTION_GATE,
  STAGE10_FLAGS,
} from "@/fixtures/governance";
import { question } from "@/fixtures/questions";
import { TRACE_HREF } from "@/fixtures/trace";
import { displayKind } from "@/lib/evidence";

function ModeCard({ mode, blockers }: { mode: string; blockers: typeof PAPER_BLOCKERS }) {
  return (
    <Card className="border-blocked/30" data-mode={mode.toLowerCase()}>
      <CardHeader className="flex-row items-center justify-between gap-3">
        <CardTitle className="text-[16px]">{mode}</CardTitle>
        <span className="inline-flex items-center gap-1.5 rounded-md border border-blocked/50 bg-blocked-bg px-2.5 py-1 text-[13px] font-semibold text-blocked">
          <Lock className="size-4" aria-hidden /> Bloqueado
        </span>
      </CardHeader>
      <CardContent className="py-1">
        {blockers.map((f) => (
          <FieldRow key={f.id} f={f} compact />
        ))}
      </CardContent>
    </Card>
  );
}

const EVIDENCE_EXISTS = [
  {
    what: "Datos de mercado reales BTC/ETH y snapshot de features",
    stage: "02 · 03",
    state: "Histórico; frescura actual no verificada",
    href: "/data-health",
  },
  {
    what: "Frameworks de Motor B, Signal Fusion y Risk Engine con dry-runs",
    stage: "06 · 07 · 08",
    state: "Fixtures sintéticos; evidencia framework_only",
    href: TRACE_HREF,
  },
  {
    what: "Contratos de Motor D, Motor E, entorno paper y promoción",
    stage: "09",
    state: "Solo documentación; runtime no iniciado",
    href: "#promocion-paper",
  },
];

export default function Home() {
  const q10 = question(10);
  return (
    <div className="flex flex-col gap-6">
      <section aria-labelledby="estado" className="flex flex-col gap-5">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
          <div className="flex flex-col gap-1">
            <div className="text-[11.5px] font-semibold uppercase tracking-[0.14em] text-faint">Resumen · Pregunta 10</div>
            <h1 id="estado" className="text-[26px] font-semibold leading-tight tracking-tight">
              Paper y live están bloqueados
            </h1>
            <p className="max-w-2xl text-[14px] text-ink-2">
              Ningún modo operativo está permitido. Cada bloqueo pertenece a su autoridad de origen; este tablero solo lo
              muestra.
            </p>
            <p className="mt-1 text-[12.5px] text-muted" data-question={q10.n}>
              <span className="code text-ink-2">P{q10.n}</span> · {q10.question}{" "}
              <span className="text-faint">— {q10.detail}</span>
            </p>
          </div>
          <div
            className="flex items-center gap-3 rounded-lg border border-blocked/40 bg-blocked-bg px-4 py-3"
            data-semaforo="rojo"
          >
            <span className="flex gap-1.5" aria-hidden>
              <span className="size-3 rounded-full bg-blocked" />
              <span className="size-3 rounded-full border border-line-strong" />
              <span className="size-3 rounded-full border border-line-strong" />
            </span>
            <span className="text-[14px] font-semibold text-blocked">Semáforo: rojo</span>
          </div>
        </div>
        <div className="grid gap-4 md:grid-cols-2">
          <ModeCard mode="Paper" blockers={PAPER_BLOCKERS} />
          <ModeCard mode="Live" blockers={LIVE_BLOCKERS} />
        </div>
        <p className="text-[12px] text-faint">
          Regla de presentación: rojo cuando paper y live están bloqueados por sus autoridades. Las condiciones de amarillo y
          verde no están definidas en V1 (decisión V2). Valores tomados de{" "}
          <span className="code">09 Paper Trading/docs/99_paper_trading_closure.md</span> §Final Stage 09 V1 State.
        </p>
      </section>

      <div className="grid gap-6 lg:grid-cols-[1.15fr_1fr]">
        <SectionCard title="Madurez de evidencia y confianza" description="Valores fuente preservados de Etapas 06–09.">
          {EVIDENCE_MATURITY.map((f) => (
            <FieldRow key={f.id} f={f} compact />
          ))}
        </SectionCard>
        <SectionCard title="Dónde empezar una investigación">
          <div className="flex flex-col gap-2.5">
            <NavLinkCard
              href={TRACE_HREF}
              title="Explorador de trazas · ejemplo documental sintético"
              text="De la fuente del snapshot a la decisión del Risk Engine y la ejecución, con cada brecha visible."
            />
            <NavLinkCard href="/signals" title="Señales y motores" text="Por qué no hay señales activas y qué bloquea al motor técnico." />
            <NavLinkCard href="/data-health" title="Pipelines y feeds" text="Productores de Etapa 02 y estado no verificado." />
            <NavLinkCard href="/portfolio" title="Riesgo y rendimiento" text="Límites documentados frente a mediciones no disponibles." />
          </div>
        </SectionCard>
      </div>

      <SectionCard title="Qué evidencia existe" description="Lo que hay en el repositorio y lo que permite afirmar.">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[560px] text-left text-[13px]">
            <thead className="text-[11.5px] uppercase tracking-wider text-faint">
              <tr>
                <th className="pb-2 font-semibold">Evidencia</th>
                <th className="pb-2 font-semibold">Etapa</th>
                <th className="pb-2 font-semibold">Alcance</th>
                <th className="pb-2" />
              </tr>
            </thead>
            <tbody>
              {EVIDENCE_EXISTS.map((e) => (
                <tr key={e.what} className="border-t border-line">
                  <td className="py-2.5 pr-3 text-ink">{e.what}</td>
                  <td className="py-2.5 pr-3 code text-ink-2">{e.stage}</td>
                  <td className="py-2.5 pr-3 text-muted">{e.state}</td>
                  <td className="py-2.5 text-right">
                    <Link href={e.href} className="text-[12.5px] text-declared hover:underline">
                      Ver
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </SectionCard>

      <SectionCard
        id="promocion-paper"
        title="Criterio de promoción paper → live-small"
        description="Cinco criterios simultáneos del Investment Memo §7.2. Ninguno se ha evaluado: el runtime de paper no se inició. Este criterio es distinto del drawdown del sistema (P5)."
        aside={<StateLegend kinds={["rule", "not_evaluated", "declared_zero"]} />}
      >
        <div className="overflow-x-auto">
          <table className="w-full min-w-[620px] text-left text-[13px]">
            <thead className="text-[11.5px] uppercase tracking-wider text-faint">
              <tr>
                <th className="pb-2 font-semibold">Criterio</th>
                <th className="pb-2 font-semibold">Regla documentada</th>
                <th className="pb-2 font-semibold">Evaluación</th>
                <th className="pb-2 font-semibold">Flags fuente (Etapa 09)</th>
              </tr>
            </thead>
            <tbody>
              {PAPER_PROMOTION_GATE.map((c) => (
                <tr key={c.id} className="border-t border-line align-top" data-criterion={c.id}>
                  <td className="py-3 pr-3 font-medium text-ink">{c.label}</td>
                  <td className="py-3 pr-3">
                    <div className="text-ink-2">{c.threshold.value}</div>
                    <StateBadge kind="rule" className="mt-1.5" />
                  </td>
                  <td className="py-3 pr-3">
                    <StateBadge kind={displayKind(c.status)} />
                  </td>
                  <td className="py-3 code text-muted">
                    {c.status.sources.map((s) => (
                      <div key={s.field}>
                        {s.field} = {s.rawValue}
                      </div>
                    ))}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="mt-3 text-[12.5px] text-muted">
          Un flag fuente en <span className="code">false</span> significa que el criterio no se ha demostrado, no que haya
          fallado. Todos deben cumplirse a la vez; sin evidencia, el resultado es bloqueado.
        </p>
        <div className="mt-4 grid gap-0 rounded-md border border-line px-4 md:grid-cols-2 md:gap-6">
          {DECLARED_ZEROS.map((f) => (
            <FieldRow key={f.id} f={f} />
          ))}
        </div>
        <ul className="mt-3 space-y-1 text-[12px]">
          {PAPER_PROMOTION_GATE[0].threshold.sources.map((s, i) => (
            <SourceLine key={i} s={s} />
          ))}
        </ul>
      </SectionCard>

      <SectionCard title="Estado de Etapa 10" description="Handoff documental recibido; inicio operativo bloqueado.">
        {STAGE10_FLAGS.map((f) => (
          <FieldRow key={f.id} f={f} compact />
        ))}
        <div className="mt-3 flex flex-wrap gap-2 text-[12px] text-muted">
          <Badge variant="neutral">Etapa 11 · receptor documental bloqueado</Badge>
        </div>
      </SectionCard>
    </div>
  );
}
