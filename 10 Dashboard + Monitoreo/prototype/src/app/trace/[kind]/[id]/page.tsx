import Link from "next/link";
import { ArrowDown, FlaskConical, Lock } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { SourceLine, SyntheticBadge } from "@/components/evidence";
import { NavLinkCard, PageHeader, SectionCard } from "@/components/panels";
import { LINK_STATUS, LinkStatusBadge, ReplayUnavailableBadge } from "@/components/trace";
import { findTrace, TRACE_HREF, TRACES, type KV, type LinkStatus, type TraceExample } from "@/fixtures/trace";
import { cn } from "@/lib/utils";

export function generateStaticParams() {
  return TRACES.map((t) => ({ kind: t.kind, id: t.id }));
}

const DEFAULT_NODE = "signal-risk-handoff";

function KVList({ items }: { items: KV[] }) {
  return (
    <dl className="flex flex-col divide-y divide-line rounded-md border border-line">
      {items.map((kv) => (
        <div key={kv.key} className="grid gap-1 px-3 py-2 sm:grid-cols-[minmax(160px,max-content)_1fr] sm:gap-4">
          <dt className="code text-muted">{kv.key}</dt>
          <dd className="min-w-0">
            {kv.value === null ? (
              <span className="text-[12.5px] italic text-faint">no registrado</span>
            ) : (
              <span className="code rounded bg-panel-2 px-1.5 py-0.5 text-ink">{kv.value}</span>
            )}
            {kv.note ? <div className="mt-1 text-[12px] text-muted">{kv.note}</div> : null}
            {kv.source ? (
              <ul className="mt-1 text-[11.5px]">
                <SourceLine s={kv.source} />
              </ul>
            ) : null}
          </dd>
        </div>
      ))}
    </dl>
  );
}

function VetoHeader({ t }: { t: TraceExample }) {
  return (
    <div className="z-10 lg:sticky lg:top-0" data-veto="pinned">
      <Card className="border-blocked/50 bg-blocked-bg/70 backdrop-blur">
        <CardContent className="flex flex-col gap-3 py-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2.5">
              <Lock className="size-5 text-blocked" aria-hidden />
              <span className="text-[15px] font-semibold text-blocked">Decisión del Risk Engine: bloqueada</span>
            </div>
            <span className="text-[12.5px] text-ink-2">
              Dueño: <span className="font-medium text-ink">{t.veto.owner}</span> · el veto prevalece sobre toda la cadena
            </span>
          </div>
          <div className="flex flex-wrap gap-2">
            {t.veto.fields.map((f) => (
              <span key={f.key} className="code rounded border border-blocked/30 bg-bg/60 px-2 py-1 text-ink">
                {f.key} = {f.value}
              </span>
            ))}
          </div>
          <p className="text-[12.5px] text-ink-2">{t.veto.reason}</p>
        </CardContent>
      </Card>
    </div>
  );
}

export default async function TracePage({
  params,
  searchParams,
}: {
  params: Promise<{ kind: string; id: string }>;
  searchParams: Promise<{ [key: string]: string | string[] | undefined }>;
}) {
  const { kind, id } = await params;
  const sp = await searchParams;
  const t = findTrace(decodeURIComponent(kind), decodeURIComponent(id));

  if (!t) {
    return (
      <div className="flex flex-col gap-6">
        <PageHeader
          eyebrow="Explorador de trazas"
          title="Traza no documentada"
          lead="No existe un registro citado para este identificador. El explorador no inventa artefactos ni uniones."
        >
          <div className="code text-[12.5px] text-muted">
            {decodeURIComponent(kind)} / {decodeURIComponent(id)}
          </div>
        </PageHeader>
        <NavLinkCard href={TRACE_HREF} title="Ejemplo documental disponible" text="Verificación de contrato 06 → 07 → 08 (origen sintético)." />
      </div>
    );
  }

  const selectedId = typeof sp.nodo === "string" && t.nodes.some((n) => n.id === sp.nodo) ? sp.nodo : DEFAULT_NODE;
  const node = t.nodes.find((n) => n.id === selectedId)!;
  const base = `/trace/${t.kind}/${t.id}`;
  const evidenced = new Set<LinkStatus>([...t.nodes.map((n) => n.linkStatus), ...t.edges.map((e) => e.status)]);

  return (
    <div className="flex flex-col gap-5">
      <PageHeader eyebrow="Explorador de trazas · investigación" title={t.title} lead="Desde el snapshot fuente hasta la decisión del Risk Engine y el resultado de ejecución.">
        <div className="flex items-start gap-2.5 rounded-md border border-synthetic/40 bg-panel-2/60 p-3 text-[13px] text-ink-2" data-origin="synthetic">
          <FlaskConical className="mt-0.5 size-4 shrink-0 text-synthetic" aria-hidden />
          <span>{t.originLabel}</span>
        </div>
        <ul className="text-[12px]">
          <SourceLine s={t.recordSource} />
        </ul>
      </PageHeader>

      <VetoHeader t={t} />

      <div className="grid gap-5 lg:grid-cols-[minmax(0,0.95fr)_minmax(0,1.05fr)]">
        <section aria-label="Cadena de trazabilidad">
          <ol className="flex flex-col">
            {t.nodes.map((n, i) => {
              const edge = t.edges.find((e) => e.from === n.id);
              const active = n.id === selectedId;
              return (
                <li key={n.id} className="flex flex-col">
                  <Link
                    href={`${base}?nodo=${n.id}`}
                    scroll={false}
                    aria-current={active ? "true" : undefined}
                    data-node={n.id}
                    className={cn(
                      "flex flex-col gap-2 rounded-lg border p-3.5 transition-colors",
                      active ? "border-ink-2 bg-panel-2" : "border-line bg-panel hover:border-line-strong",
                    )}
                  >
                    <div className="flex items-start justify-between gap-3">
                      <div className="min-w-0">
                        <div className="text-[11px] font-semibold uppercase tracking-wider text-faint">
                          Paso {n.step} · {n.ownerStage}
                        </div>
                        <div className="text-[14px] font-semibold text-ink">{n.title}</div>
                      </div>
                      {n.id === "risk-decision" ? (
                        <span className="inline-flex shrink-0 items-center gap-1 rounded-md border border-blocked/40 bg-blocked-bg px-2 py-0.5 text-[11.5px] font-medium text-blocked">
                          <Lock className="size-3.5" aria-hidden /> Bloqueada
                        </span>
                      ) : null}
                    </div>
                    <div className="code text-muted">{n.identifier ?? "ID no registrado"}</div>
                    <div className="flex flex-wrap gap-1.5">
                      <LinkStatusBadge status={n.linkStatus} />
                      {n.synthetic ? <SyntheticBadge /> : null}
                    </div>
                  </Link>
                  {edge && i < t.nodes.length - 1 ? (
                    <div className="ml-5 flex gap-3 border-l border-dashed border-line-strong py-2.5 pl-4" data-edge={`${edge.from}->${edge.to}`}>
                      <ArrowDown className="mt-0.5 size-3.5 shrink-0 text-faint" aria-hidden />
                      <div className="flex min-w-0 flex-col gap-1">
                        <div className="code text-[11.5px] text-ink-2">{edge.linkField}</div>
                        <div className="flex flex-wrap items-center gap-1.5">
                          <LinkStatusBadge status={edge.status} />
                          <span className="text-[11.5px] text-faint">
                            {edge.verification === "verified_in_source" ? "Campo verificado en el código fuente" : "Sin campo de enlace"}
                          </span>
                        </div>
                        <div className="text-[11.5px] text-muted">{edge.note}</div>
                      </div>
                    </div>
                  ) : null}
                </li>
              );
            })}
          </ol>
        </section>

        <section aria-label="Detalle del nodo" className="lg:sticky lg:top-44 lg:self-start">
          <Card data-selected-node={node.id}>
            <CardHeader>
              <div className="text-[11px] font-semibold uppercase tracking-wider text-faint">Nodo seleccionado · paso {node.step}</div>
              <CardTitle className="text-[17px]">{node.title}</CardTitle>
              <div className="flex flex-wrap gap-1.5">
                <LinkStatusBadge status={node.linkStatus} />
                {node.synthetic ? <SyntheticBadge /> : null}
              </div>
            </CardHeader>
            <CardContent className="flex flex-col gap-4 text-[13px]">
              <dl className="grid grid-cols-[max-content_1fr] gap-x-4 gap-y-1.5">
                <dt className="text-faint">Productor</dt>
                <dd className="text-ink">{node.producer}</dd>
                <dt className="text-faint">Dueño</dt>
                <dd className="text-ink-2">{node.ownerStage}</dd>
                <dt className="text-faint">Artefacto</dt>
                <dd className="code text-ink-2">{node.artifactType}</dd>
                <dt className="text-faint">Identificador</dt>
                <dd>
                  {node.identifier ? (
                    <span className="code text-ink" title="No navegable: el artefacto no fue persistido">
                      {node.identifier}
                    </span>
                  ) : (
                    <span className="italic text-faint">no registrado</span>
                  )}
                </dd>
              </dl>
              {node.identifierSource ? (
                <ul className="text-[11.5px]">
                  <SourceLine s={node.identifierSource} />
                </ul>
              ) : null}
              {node.decisionReason ? (
                <div>
                  <div className="mb-1.5 text-[11.5px] font-semibold uppercase tracking-wider text-blocked">Decisión y razón</div>
                  <KVList items={node.decisionReason} />
                </div>
              ) : null}
              {node.metadata.length > 0 ? (
                <div>
                  <div className="mb-1.5 text-[11.5px] font-semibold uppercase tracking-wider text-faint">Versión y metadatos</div>
                  <KVList items={node.metadata} />
                </div>
              ) : null}
              {node.gap ? (
                <div className="rounded-md border border-dashed border-line-strong bg-bg/60 p-3">
                  <div className="mb-1 flex flex-wrap items-center gap-2">
                    <span className="text-[11.5px] font-semibold uppercase tracking-wider text-faint">Brecha</span>
                    <span className="code text-ink-2">{node.gap.code}</span>
                  </div>
                  <p className="text-ink-2">{node.gap.text}</p>
                </div>
              ) : null}
              <div>
                <div className="mb-1.5 text-[11.5px] font-semibold uppercase tracking-wider text-faint">Definición en código y documentos</div>
                <ul className="space-y-1 text-[12px]">
                  {node.sources.map((s, i) => (
                    <SourceLine key={i} s={s} />
                  ))}
                </ul>
              </div>
            </CardContent>
          </Card>
        </section>
      </div>

      <SectionCard title="Estados de enlace del contrato" description="Definidos en 04_audit_replay_surface_contract.md. Se marcan los que este ejemplo evidencia.">
        <ul className="grid gap-2.5 md:grid-cols-2">
          {(Object.keys(LINK_STATUS) as LinkStatus[]).map((s) => (
            <li key={s} className="flex items-start gap-3 rounded-md border border-line p-3">
              <LinkStatusBadge status={s} />
              <div className="min-w-0">
                <div className="text-[12.5px] text-ink-2">{LINK_STATUS[s].text}</div>
                <div className="mt-0.5 text-[11.5px] text-faint">{evidenced.has(s) ? "Evidenciado en este ejemplo" : "No evidenciado en este ejemplo"}</div>
              </div>
            </li>
          ))}
        </ul>
        <p className="mt-3 text-[12px] text-muted">El origen sintético es una marca aparte y no es un estado de enlace.</p>
      </SectionCard>

      <SectionCard title="Replay histórico" aside={<ReplayUnavailableBadge />}>
        <p className="text-[13px] text-ink-2">{t.replay.reason}</p>
        <div className="mb-1.5 mt-4 text-[11.5px] font-semibold uppercase tracking-wider text-faint">Lo que un replay futuro (V2) necesitaría</div>
        <ul className="list-inside list-disc space-y-1 text-[13px] text-ink-2 marker:text-faint">
          {t.replay.futureNeeds.map((x) => (
            <li key={x}>{x}</li>
          ))}
        </ul>
        <p className="mt-3 text-[12px] text-muted">
          Inspeccionar metadatos de traza no equivale a un replay. Ningún replay se ejecutó en este prototipo.
        </p>
      </SectionCard>

      <div className="grid gap-3 md:grid-cols-2">
        <NavLinkCard href="/signals" title="Señales y motores" text="Volver a señales activas y actividad del motor técnico." />
        <NavLinkCard href="/" title="Resumen" text="Paper y live bloqueados." />
      </div>
    </div>
  );
}
