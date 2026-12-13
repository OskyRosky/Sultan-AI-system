import Link from "next/link";
import { Archive, Database, Lock } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { buttonVariants } from "@/components/ui/button";
import { OhlcvChart } from "@/components/ohlcv-chart";
import { NavLinkCard, PageHeader, SectionCard } from "@/components/panels";
import {
  closeTimeUtc,
  fmtUtc,
  OHLCV_PUBLIC_PATH,
  readOhlcvManifest,
  TIMEFRAME_LABEL,
  TIMEFRAME_MS,
  type OhlcvDataset,
} from "@/lib/ohlcv";
import { cn } from "@/lib/utils";

const TF_ORDER = ["4h", "1d"];

function Selector({
  label,
  items,
  active,
  href,
  name,
}: {
  label: string;
  items: { key: string; text: string }[];
  active: string;
  href: (key: string) => string;
  name: string;
}) {
  return (
    <div className="flex flex-col gap-1.5">
      <span className="text-[11.5px] font-semibold uppercase tracking-wider text-faint">{label}</span>
      <div role="tablist" aria-label={label} className="flex flex-wrap gap-2" data-selector={name}>
        {items.map((it) => (
          <Link
            key={it.key}
            role="tab"
            aria-selected={it.key === active}
            data-active={it.key === active}
            href={href(it.key)}
            scroll={false}
            className={cn(buttonVariants({ variant: "segment", size: "sm" }), "code")}
          >
            {it.text}
          </Link>
        ))}
      </div>
    </div>
  );
}

function Coverage({ d, generatedAt }: { d: OhlcvDataset; generatedAt: string }) {
  const rows: [string, React.ReactNode][] = [
    ["Fuente", <span key="s" className="code">02 Data Platform · data/curated/ohlcv/{d.symbol}/{d.timeframe}/ · {d.sources.join(", ")}</span>],
    ["Exchange", <span key="e" className="code">{d.exchanges.join(", ")}</span>],
    ["Cobertura", <span key="c" className="code">{fmtUtc(d.first_candle_utc)} → {fmtUtc(d.last_candle_utc)}</span>],
    ["Velas válidas", <span key="v" className="tabular">{d.valid_candles.toLocaleString("es-CR")}</span>],
    [
      "Última vela disponible",
      <span key="l">
        <span className="code">{fmtUtc(d.last_candle_utc)}</span>
        <span className="text-faint"> · apertura; cierre {fmtUtc(closeTimeUtc(d.last_candle_utc, d.timeframe))}</span>
      </span>,
    ],
    [
      "Huecos",
      d.gaps.length === 0 ? (
        <span key="g">Ninguno</span>
      ) : (
        <span key="g">
          {d.gaps.length} huecos · {d.missing_candles_total} velas ausentes (visibles en el gráfico)
        </span>
      ),
    ],
    [
      "Duplicados",
      <span key="d">
        {d.duplicate_rows.toLocaleString("es-CR")} filas solapadas en {d.source_files} archivos; {d.conflicting_keys} velas con versiones distintas,
        resueltas por la regla de Etapa 02; {d.unresolved_conflicts} sin resolver
      </span>,
    ],
    ["Export generado", <span key="x" className="code">{fmtUtc(generatedAt.replace(/:\d\dZ$/, ":00Z"))}</span>],
  ];
  return (
    <dl className="grid grid-cols-1 gap-x-6 gap-y-2 text-[13px] sm:grid-cols-[max-content_1fr]" data-coverage={`${d.symbol}_${d.timeframe}`}>
      {rows.map(([k, v]) => (
        <div key={k} className="contents">
          <dt className="text-faint">{k}</dt>
          <dd className="text-ink-2">{v}</dd>
        </div>
      ))}
    </dl>
  );
}

export default async function HistoryPage({
  searchParams,
}: {
  searchParams: Promise<{ [key: string]: string | string[] | undefined }>;
}) {
  const sp = await searchParams;
  const manifest = await readOhlcvManifest();
  const datasets = manifest?.datasets ?? [];
  const pairs = [...new Set(datasets.map((d) => d.symbol))].sort();
  const reqPair = typeof sp.par === "string" ? sp.par : "";
  const pair = pairs.includes(reqPair) ? reqPair : pairs[0];
  const intervals = datasets
    .filter((d) => d.symbol === pair)
    .map((d) => d.timeframe)
    .sort((a, b) => TF_ORDER.indexOf(a) - TF_ORDER.indexOf(b));
  const reqTf = typeof sp.intervalo === "string" ? sp.intervalo : "";
  const tf = intervals.includes(reqTf) ? reqTf : intervals.includes("1d") ? "1d" : intervals[0];
  const d = datasets.find((x) => x.symbol === pair && x.timeframe === tf);
  const href = (p: string, t: string) => `/history?par=${p}&intervalo=${t}`;

  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        eyebrow="Precios históricos · Etapa 02"
        title="Datos históricos locales"
        lead="Velas OHLCV cerradas de Binance tal como las guardó Etapa 02 en su capa curated. Export offline de solo lectura: no es un feed en vivo, no se consulta ningún mercado y los huecos se muestran sin rellenar."
      >
        <div className="flex flex-wrap gap-2">
          <Badge variant="neutral" data-label="datos-historicos-locales">
            <Archive className="size-3.5" aria-hidden />
            Datos históricos locales
          </Badge>
          <Badge variant="neutral">
            <Database className="size-3.5" aria-hidden />
            Solo lectura
          </Badge>
          <Badge variant="blocked">
            <Lock className="size-3.5" aria-hidden />
            Paper y live siguen bloqueados
          </Badge>
        </div>
      </PageHeader>

      {!manifest || !d ? (
        <SectionCard title="Serie no disponible">
          <div className="chart-empty flex h-56 items-center justify-center rounded border-b border-l border-line-strong px-6 text-center text-[13px] text-muted" data-chart="ohlcv-unavailable">
            No se encontró el export local en <span className="code mx-1">public/data/ohlcv/manifest.json</span>. Ejecuta
            <span className="code mx-1">scripts/export_ohlcv.py</span> desde la raíz del repositorio (ver README).
          </div>
        </SectionCard>
      ) : (
        <>
          <SectionCard
            title={`${pair} · ${TIMEFRAME_LABEL[tf] ?? tf}`}
            description="Velas y volumen sobre el mismo eje de tiempo UTC. Arrastra el control inferior o usa la rueda para cambiar el rango."
          >
            <div className="mb-4 flex flex-wrap gap-6" data-selection={`${pair}_${tf}`}>
              <Selector label="Par" name="par" items={pairs.map((p) => ({ key: p, text: p }))} active={pair} href={(p) => {
                const tfs = datasets.filter((x) => x.symbol === p).map((x) => x.timeframe);
                return href(p, tfs.includes(tf) ? tf : tfs[0]);
              }} />
              <Selector label="Intervalo" name="intervalo" items={intervals.map((t) => ({ key: t, text: t }))} active={tf} href={(t) => href(pair, t)} />
            </div>
            <OhlcvChart
              key={`${pair}_${tf}`}
              src={`${OHLCV_PUBLIC_PATH}/${d.file}`}
              symbol={pair}
              timeframe={tf}
              intervalMs={TIMEFRAME_MS[tf]}
              expectedCount={d.valid_candles}
            />
            <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-[11.5px] text-faint">
              <span>Eje de tiempo en UTC · apertura de cada vela</span>
              {d.gaps.length > 0 ? (
                <span className="inline-flex items-center gap-1.5">
                  <span className="inline-block size-2.5 rounded-sm bg-unverified/30" aria-hidden /> Franja ámbar: hueco en la fuente (sin velas inventadas)
                </span>
              ) : null}
            </div>
          </SectionCard>

          <div className="grid gap-6 lg:grid-cols-[1.25fr_1fr]">
            <SectionCard title="Fuente y cobertura" description="Calculado por el export a partir de los Parquet de Etapa 02.">
              <Coverage d={d} generatedAt={manifest.generated_at_utc} />
            </SectionCard>
            <SectionCard title="Huecos en la serie" description="Velas esperadas que no existen en la fuente curated.">
              {d.gaps.length === 0 ? (
                <p className="text-[13px] text-ink-2">Sin huecos: cada vela sigue a la anterior con el intervalo exacto.</p>
              ) : (
                <ul className="flex flex-col divide-y divide-line text-[12.5px]" data-gaps={d.gaps.length}>
                  {d.gaps.map((g) => (
                    <li key={g.after} className="flex flex-wrap justify-between gap-2 py-1.5">
                      <span className="code text-ink-2">
                        {fmtUtc(g.after)} → {fmtUtc(g.before)}
                      </span>
                      <span className="text-muted">{g.missing_candles} {g.missing_candles === 1 ? "vela" : "velas"}</span>
                    </li>
                  ))}
                </ul>
              )}
            </SectionCard>
          </div>

          <SectionCard title="Cómo se preparó" description="Reproducible y offline.">
            <ul className="list-inside list-disc space-y-1 text-[13px] text-ink-2 marker:text-faint">
              <li>
                Regla de unicidad del contrato de Etapa 02: <span className="code">exchange + symbol + timeframe + timestamp</span>.
              </li>
              <li>
                Solapes entre corridas resueltos como el upsert de <span className="code">ohlcv_curated</span>: gana la escritura más
                reciente (<span className="code">ingested_at</span>, luego <span className="code">validated_at</span>).
              </li>
              <li>Huecos reportados y visibles; nunca se rellenan ni se interpolan.</li>
              <li>
                Los Parquet originales no se modifican y no entran al bundle: el navegador lee el JSON local desde{" "}
                <span className="code">{OHLCV_PUBLIC_PATH}/</span>.
              </li>
            </ul>
            <p className="mt-3 text-[12px] text-muted">
              Esta vista no responde ninguna de las 10 preguntas en tiempo real. La salud y frescura actuales de los feeds siguen
              sin verificar (Pregunta 8).
            </p>
          </SectionCard>
        </>
      )}

      <div className="grid gap-3 md:grid-cols-2">
        <NavLinkCard href="/data-health" title="Pipelines y feeds" text="Productores de Etapa 02 y estado actual no verificado." />
        <NavLinkCard href="/context" title="Contexto de mercado" text="Régimen y eventos sin respuesta en runtime." />
      </div>
    </div>
  );
}
