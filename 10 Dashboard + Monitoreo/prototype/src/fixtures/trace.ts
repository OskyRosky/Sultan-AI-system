/**
 * Trace explorer fixture: the historical 06 -> 07 -> 08 contract check,
 * presented as a DOCUMENTARY EXAMPLE WITH SYNTHETIC ORIGIN.
 *
 * The original artifacts were ephemeral (99 History/MASTER_STATUS.md §8,
 * L222-239). Only the identifiers and statuses cited there are shown as
 * identifiers. Every other node shows its link field definition and a gap.
 * Contract: 10 Dashboard + Monitoreo/docs/04_audit_replay_surface_contract.md.
 */
import type { SourceRef } from "@/lib/evidence";
import { P, src } from "./sources";

export type LinkStatus =
  | "resolved"
  | "missing_reference"
  | "not_persisted"
  | "not_produced"
  | "ambiguous"
  | "integrity_mismatch";

export interface KV {
  key: string;
  /** Raw upstream value exactly as recorded, or null when not recorded. */
  value: string | null;
  source?: SourceRef;
  note?: string;
}

export interface TraceNode {
  id: string;
  step: string;
  title: string;
  producer: string;
  ownerStage: string;
  artifactType: string;
  /** Identifier cited by a record, or null when not recorded. */
  identifier: string | null;
  identifierSource?: SourceRef;
  linkStatus: LinkStatus;
  synthetic: boolean;
  metadata: KV[];
  decisionReason?: KV[];
  gap?: { code: string; text: string };
  sources: SourceRef[];
}

export interface TraceEdge {
  from: string;
  to: string;
  linkField: string;
  definition: SourceRef[];
  verification: "verified_in_source" | "not_applicable";
  status: LinkStatus;
  note: string;
}

export interface TraceExample {
  kind: string;
  id: string;
  title: string;
  originLabel: string;
  recordSource: SourceRef;
  veto: {
    owner: string;
    fields: KV[];
    reason: string;
  };
  nodes: TraceNode[];
  edges: TraceEdge[];
  replay: { status: string; reason: string; futureNeeds: string[] };
}

const MS = (lines: string) => src("99 History", P.masterStatus, `§8 Cross-stage integration status, ${lines}`);

export const TRACE_EXAMPLE: TraceExample = {
  kind: "risk-handoff",
  id: "risk-handoff-package-72f4d1ee28e33fee",
  title: "Verificación de contrato 06 → 07 → 08 (2026-12-01)",
  originLabel:
    "Ejemplo documental de origen sintético. Construido con fixtures sintéticos en un script efímero; ningún artefacto fue persistido. No es una señal activa ni una corrida persistida.",
  recordSource: MS("L222-239"),
  veto: {
    owner: "08 Risk Engine",
    fields: [
      { key: "risk_decision_status", value: "blocked", source: MS("L233") },
      { key: "handoff_to_09", value: "blocked", source: MS("L233") },
      { key: "stage_09_operational_start_allowed", value: "False", source: MS("L233") },
    ],
    reason:
      "El registro atribuye el bloqueo a evidence_completeness_level = framework_only (L236-239). Los reason_codes exactos de esta corrida no fueron registrados.",
  },
  nodes: [
    {
      id: "snapshot",
      step: "1",
      title: "Snapshot fuente y versión",
      producer: "Manifiesto de snapshot de features (Etapa 03), leído por el linaje de Etapa 06",
      ownerStage: "03 Feature Engineering / 06 Backtesting Engine",
      artifactType: "Feature snapshot manifest → InputPackageLineage",
      identifier: null,
      linkStatus: "not_persisted",
      synthetic: true,
      metadata: [
        { key: "snapshot_id", value: null, note: "No registrado para esta corrida." },
        { key: "code_commit", value: null, note: "No registrado para esta corrida." },
        { key: "feature_version", value: null, note: "No registrado para esta corrida." },
      ],
      gap: {
        code: "not_persisted:value_not_recorded",
        text: "El registro no conserva el snapshot_id usado. Los valores de fixture conocidos ('snapshot-1' en tests de 06, 'snapshot-mock-001' en el dry-run de 07) son sintéticos y no pertenecen al espacio de IDs de los manifiestos de Etapa 03. No se muestra ninguna unión con el manifiesto real.",
      },
      sources: [
        src("06 Backtesting Engine", P.s06ManifestValidator, "L115", "snapshot_id"),
        src("06 Backtesting Engine", P.s06PackageBuilder, "InputPackageLineage, L221", "snapshot_id"),
        src("07 Signal Fusion + LLM Motors", P.s07DryRun, "L81", "snapshot_id", "snapshot-mock-001"),
      ],
    },
    {
      id: "motor-b-diagnostic",
      step: "2",
      title: "Diagnóstico de Motor B",
      producer: "RawDiagnosticsHandoffContract (Etapa 06)",
      ownerStage: "06 Backtesting Engine",
      artifactType: "RawDiagnosticsHandoffContract",
      identifier: "raw-handoff-5f313d01d02fb577",
      identifierSource: MS("L229"),
      linkStatus: "not_persisted",
      synthetic: true,
      metadata: [
        { key: "origen", value: "Stage 06 synthetic fixture", source: MS("L229") },
        { key: "strategy_version", value: null, note: "No registrado." },
        {
          key: "trade_count / ending_capital / return_pct",
          value: null,
          note: "Campos de diagnóstico crudo del contrato. Nunca son rendimiento ni alimentan PnL (Q4) o drawdown (Q5).",
          source: src("06 Backtesting Engine", P.s06RawHandoff, "L45-47"),
        },
      ],
      gap: { code: "not_persisted", text: "El artefacto fue efímero; solo su identificador quedó citado." },
      sources: [src("06 Backtesting Engine", P.s06RawHandoff, "class RawDiagnosticsHandoffContract, L33-49")],
    },
    {
      id: "stage07-normalization",
      step: "3",
      title: "Adapter y normalización de Motor B",
      producer: "Adapter de Motor B y normalizador (Etapa 07)",
      ownerStage: "07 Signal Fusion + LLM Motors",
      artifactType: "NormalizedMotorBInput → NormalizedSignalCandidate",
      identifier: null,
      linkStatus: "not_persisted",
      synthetic: true,
      metadata: [
        { key: "adapter_status", value: "accepted_for_dry_run_only", source: MS("L230") },
        { key: "normalized_input_id", value: null, note: "No registrado." },
        { key: "normalized_signal_candidate_id", value: null, note: "No registrado." },
      ],
      gap: { code: "not_persisted", text: "Los identificadores intermedios de Etapa 07 no fueron registrados." },
      sources: [
        src("07 Signal Fusion + LLM Motors", P.s07Normalizer, "normalize_motor_b, L46", "source_artifact_id"),
        src("07 Signal Fusion + LLM Motors", P.s07Normalizer, "_candidate_from_motor_b, L103", "source_input_id"),
      ],
    },
    {
      id: "signal-risk-handoff",
      step: "4",
      title: "Señal fusionada y risk handoff",
      producer: "FusedSignalCandidate → RiskHandoffPackage (Etapa 07)",
      ownerStage: "07 Signal Fusion + LLM Motors",
      artifactType: "RiskHandoffPackage",
      identifier: "risk-handoff-package-72f4d1ee28e33fee",
      identifierSource: MS("L231"),
      linkStatus: "not_persisted",
      synthetic: true,
      metadata: [
        { key: "status", value: "blocked", source: MS("L231") },
        { key: "related_fused_signal_candidate_id", value: null, note: "No registrado." },
        { key: "signal_direction (dry-run)", value: "no_operational_signal", source: src("07 Signal Fusion + LLM Motors", P.s07Normalizer, "_candidate(), signal_direction") },
      ],
      gap: { code: "not_persisted", text: "El paquete fue efímero; solo su identificador y estado quedaron citados." },
      sources: [src("07 Signal Fusion + LLM Motors", P.s07Contracts, "class RiskHandoffPackage, L211")],
    },
    {
      id: "risk-decision",
      step: "5",
      title: "Decisión del Risk Engine",
      producer: "Stage08RiskDecision (Etapa 08)",
      ownerStage: "08 Risk Engine",
      artifactType: "Stage08RiskDecision",
      identifier: null,
      linkStatus: "not_persisted",
      synthetic: true,
      metadata: [
        { key: "intake", value: "ACCEPTED the real package", source: MS("L232") },
        { key: "risk_decision_id", value: null, note: "No registrado." },
      ],
      decisionReason: [
        { key: "risk_decision_status", value: "blocked", source: MS("L233") },
        { key: "handoff_to_09", value: "blocked", source: MS("L233") },
        { key: "stage_09_operational_start_allowed", value: "False", source: MS("L233") },
        { key: "reason_codes", value: null, note: "No registrados para esta corrida. Causa citada: evidence_completeness_level = framework_only (L236-239)." },
      ],
      gap: { code: "not_persisted", text: "La decisión fue efímera; su identificador no fue registrado." },
      sources: [src("08 Risk Engine", P.s08Contracts, "class Stage08RiskDecision, L78")],
    },
    {
      id: "execution",
      step: "6",
      title: "Resultado de ejecución",
      producer: "Motor E — ejecución (Etapa 09)",
      ownerStage: "09 Paper Trading",
      artifactType: "—",
      identifier: null,
      linkStatus: "not_produced",
      synthetic: false,
      metadata: [],
      gap: {
        code: "not_produced:motor_e_not_implemented",
        text: "Motor E es solo contrato. No existen órdenes, fills ni resultado de ejecución. Estado terminal.",
      },
      sources: [
        src("09 Paper Trading", P.s09Closure, "§Scope Not Implemented"),
        src("09 Paper Trading", P.s09MotorE, "Motor E execution contract"),
      ],
    },
  ],
  edges: [
    {
      from: "snapshot",
      to: "motor-b-diagnostic",
      linkField: "manifest.snapshot_id → InputPackageLineage.snapshot_id → RawDiagnosticsHandoffContract.snapshot_id",
      definition: [
        src("06 Backtesting Engine", P.s06ManifestValidator, "L115"),
        src("06 Backtesting Engine", P.s06PackageBuilder, "L221"),
        src("06 Backtesting Engine", P.s06RawHandoff, "L40, L87"),
      ],
      verification: "verified_in_source",
      status: "not_persisted",
      note: "Espacio de IDs compatible por construcción en corridas reales; valor no registrado en este ejemplo.",
    },
    {
      from: "motor-b-diagnostic",
      to: "stage07-normalization",
      linkField: "handoff_contract_id → NormalizedMotorBInput.source_artifact_id",
      definition: [src("07 Signal Fusion + LLM Motors", P.s07Normalizer, "L46")],
      verification: "verified_in_source",
      status: "not_persisted",
      note: "source_artifact_id está tipado como nullable (contracts L125).",
    },
    {
      from: "stage07-normalization",
      to: "signal-risk-handoff",
      linkField:
        "NormalizedSignalCandidate.source_input_id = NormalizedMotorBInput.normalized_input_id (source_motor = 'MotorB') → FusedSignalCandidate.input_candidate_ids → RiskHandoffPackage.related_fused_signal_candidate_id",
      definition: [
        src("07 Signal Fusion + LLM Motors", P.s07Normalizer, "L103"),
        src("07 Signal Fusion + LLM Motors", P.s07Contracts, "L178, L214"),
      ],
      verification: "verified_in_source",
      status: "not_persisted",
      note: "source_motor distingue entre los candidatos de Motor A, B y C.",
    },
    {
      from: "signal-risk-handoff",
      to: "risk-decision",
      linkField:
        "Stage08InputPackage.source_risk_handoff_package_id → Stage08RiskDecision.related_stage08_input_package_id",
      definition: [src("08 Risk Engine", P.s08Contracts, "L49, L80")],
      verification: "verified_in_source",
      status: "not_persisted",
      note: "No hay puntero de la señal hacia la decisión: se requiere búsqueda inversa (API de lectura, V2).",
    },
    {
      from: "risk-decision",
      to: "execution",
      linkField: "— (no existe campo de enlace)",
      definition: [src("09 Paper Trading", P.s09Closure, "§Scope Not Implemented")],
      verification: "not_applicable",
      status: "not_produced",
      note: "Sin productor de ejecución.",
    },
  ],
  replay: {
    status: "no disponible",
    reason:
      "No hay artefactos persistidos, ni estado versionado en tiempo de decisión, ni metadatos de prompt. Ninguna etapa registró un replay_status para este ejemplo, y Etapa 10 no asigna uno.",
    futureNeeds: [
      "Persistencia inmutable de cada artefacto de la cadena con hash e ID",
      "schema_version y generated_at reales en cada artefacto (hoy: DRY_RUN_TIMESTAMP fijo)",
      "snapshot_id y code_commit registrados en el diagnóstico de Motor B",
      "Versiones de reglas y políticas de 07 y 08 en el momento de decisión",
      "reason_codes y blocking_gaps persistidos en Stage08RiskDecision",
      "Índice inverso señal → decisión en la API de lectura",
      "Registro de ejecución de Motor E (cuando exista)",
    ],
  },
};

export const TRACES: TraceExample[] = [TRACE_EXAMPLE];

export const findTrace = (kind: string, id: string): TraceExample | undefined =>
  TRACES.find((t) => t.kind === kind && t.id === id);

export const TRACE_HREF = `/trace/${TRACE_EXAMPLE.kind}/${TRACE_EXAMPLE.id}`;
