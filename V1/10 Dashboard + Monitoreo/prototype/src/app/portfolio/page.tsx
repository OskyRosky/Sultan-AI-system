import Link from "next/link";
import { FieldRow, StateLegend } from "@/components/evidence";
import { ChartPanel, NavLinkCard, PageHeader, ProducerPanel, QuestionHeader, SectionCard } from "@/components/panels";
import { buttonVariants } from "@/components/ui/button";
import {
  PNL_BREAKDOWNS,
  PNL_PERIODS,
  Q3_LIMITS,
  Q3_MEASUREMENTS,
  Q4_PNL,
  Q5_DAILY_LIMITS,
  Q5_MEASUREMENTS,
  Q5_RULES,
  type PnlPeriod,
} from "@/fixtures/portfolio";
import { PRODUCERS } from "@/fixtures/producers";
import { question } from "@/fixtures/questions";
import { cn } from "@/lib/utils";

function Split({ measured, rules, measuredTitle, rulesTitle }: { measured: React.ReactNode; rules: React.ReactNode; measuredTitle: string; rulesTitle: string }) {
  return (
    <div className="grid gap-4 lg:grid-cols-2">
      <div className="rounded-md border border-line px-4 pt-3" data-group="measurements">
        <div className="text-[11.5px] font-semibold uppercase tracking-wider text-faint">{measuredTitle}</div>
        {measured}
      </div>
      <div className="rounded-md border border-dashed border-rule/40 bg-rule-bg/30 px-4 pt-3" data-group="rules">
        <div className="text-[11.5px] font-semibold uppercase tracking-wider text-rule">{rulesTitle}</div>
        {rules}
      </div>
    </div>
  );
}

export default async function PortfolioPage({
  searchParams,
}: {
  searchParams: Promise<{ [key: string]: string | string[] | undefined }>;
}) {
  const sp = await searchParams;
  const raw = typeof sp.periodo === "string" ? sp.periodo : "dia";
  const period: PnlPeriod = (PNL_PERIODS.some((p) => p.key === raw) ? raw : "dia") as PnlPeriod;
  const current = PNL_PERIODS.find((p) => p.key === period)!;
  const pnl = Q4_PNL[period];

  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        eyebrow="Riesgo y rendimiento · Preguntas 3, 4 y 5"
        title="Límites documentados, sin mediciones"
        lead="No hay cuenta de paper, posiciones ni serie de equity. Las mediciones permanecen no disponibles y nunca se muestran como cero. Los límites del mandato se presentan aparte, como reglas."
      >
        <StateLegend kinds={["unavailable", "rule"]} />
      </PageHeader>

      <SectionCard title="Riesgo total del portafolio" aside={<span className="code text-[12px] text-faint">Etapa 08 · Motor D</span>}>
        <div className="flex flex-col gap-4">
          <QuestionHeader q={question(3)} />
          <Split
            measuredTitle="Mediciones"
            rulesTitle="Límites documentados · Memo §5.2"
            measured={Q3_MEASUREMENTS.map((f) => <FieldRow key={f.id} f={f} compact />)}
            rules={Q3_LIMITS.map((f) => <FieldRow key={f.id} f={f} compact />)}
          />
          <ProducerPanel p={PRODUCERS[3]} />
        </div>
      </SectionCard>

      <SectionCard id="pnl" title="PnL por período" aside={<span className="code text-[12px] text-faint">Motor E · ledger (V2)</span>}>
        <div className="flex flex-col gap-4">
          <QuestionHeader q={question(4)} />
          <div role="tablist" aria-label="Período de PnL" className="flex flex-wrap gap-2">
            {PNL_PERIODS.map((p) => (
              <Link
                key={p.key}
                role="tab"
                aria-selected={p.key === period}
                data-active={p.key === period}
                href={`/portfolio?periodo=${p.key}#pnl`}
                scroll={false}
                className={cn(buttonVariants({ variant: "segment", size: "sm" }))}
              >
                {p.label}
              </Link>
            ))}
          </div>
          <div className="text-[12.5px] text-muted" data-period={period}>
            <span className="text-faint">Período seleccionado: </span>
            <span className="text-ink-2">{current.label}</span> · {current.window}
          </div>
          <div className="grid gap-4 lg:grid-cols-[1fr_1.1fr]">
            <div className="rounded-md border border-line px-4">
              {pnl.map((f) => (
                <FieldRow key={f.id} f={f} compact />
              ))}
            </div>
            <ChartPanel
              title={`PnL — ${current.label.toLowerCase()}`}
              reason="Sin ledger ni pipeline de PnL. No se dibuja una serie plana ni barras en cero."
              axis={`Desglose previsto: ${PNL_BREAKDOWNS.join(", ")}`}
            />
          </div>
          <ProducerPanel p={PRODUCERS[4]} />
        </div>
      </SectionCard>

      <SectionCard title="Drawdown del sistema" aside={<span className="code text-[12px] text-faint">Regla del mandato · distinta del MDD de promoción</span>}>
        <div className="flex flex-col gap-4">
          <QuestionHeader q={question(5)} />
          <Split
            measuredTitle="Mediciones"
            rulesTitle="Reglas documentadas · Memo §5.1 y Blueprint §8"
            measured={Q5_MEASUREMENTS.map((f) => <FieldRow key={f.id} f={f} compact />)}
            rules={Q5_RULES.map((f) => <FieldRow key={f.id} f={f} compact />)}
          />
          <ChartPanel
            title="Drawdown desde el máximo"
            reason="Sin serie de equity. Las líneas de 10% y 20% se dibujarán solo sobre una serie medida."
            axis="Eje Y: drawdown % · referencias: alerta 10%, límite 20%"
          />
          <div className="rounded-md border border-line bg-bg/50 p-3 text-[12.5px] text-muted">
            El criterio <span className="code text-ink-2">MDD en paper &lt; 15%</span> es una condición de promoción
            paper → live-small, no un límite del sistema. Se muestra en{" "}
            <Link href="/#promocion-paper" className="text-declared hover:underline">
              Resumen · criterio de promoción
            </Link>
            .
          </div>
          <div className="rounded-md border border-dashed border-rule/40 bg-rule-bg/30 px-4 pt-3">
            <div className="text-[11.5px] font-semibold uppercase tracking-wider text-rule">Otros límites de pérdida · Memo §5.1</div>
            {Q5_DAILY_LIMITS.map((f) => (
              <FieldRow key={f.id} f={f} compact />
            ))}
          </div>
          <ProducerPanel p={PRODUCERS[5]} />
        </div>
      </SectionCard>

      <div className="grid gap-3 md:grid-cols-2">
        <NavLinkCard href="/#promocion-paper" title="Criterio de promoción paper" text="MDD < 15% y los otros cuatro criterios, sin evaluar." />
        <NavLinkCard href="/changes" title="Cambios diarios" text="Delta de exposición frente a ayer." />
      </div>
    </div>
  );
}
