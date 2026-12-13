/**
 * Q9 fixture. Each delta needs two persisted daily snapshots. None exist,
 * so every delta stays unavailable (rule R4: no derivation from unavailable inputs).
 */
import { assertFields, unavailable, type Field } from "@/lib/evidence";
import { blueprintQ, P, src } from "./sources";

export interface DeltaSpec {
  id: string;
  label: string;
  producer: string;
  ownerStage: string;
  snapshotNeeded: string;
  today: Field<number>;
  yesterday: Field<number>;
  delta: Field<number>;
}

const noSnap = [{ code: "no_persisted_snapshots", text: "No existe snapshot diario persistido." }];

const spec = (
  id: string,
  label: string,
  producer: string,
  ownerStage: string,
  snapshotNeeded: string,
  path: string,
  locator: string,
): DeltaSpec => {
  const s = [src(ownerStage, path, locator), blueprintQ(9)];
  return {
    id,
    label,
    producer,
    ownerStage,
    snapshotNeeded,
    today: unavailable(`${id}_today`, "Snapshot de hoy", noSnap, s),
    yesterday: unavailable(`${id}_yesterday`, "Snapshot de ayer", noSnap, s),
    delta: unavailable(
      `${id}_delta`,
      "Delta",
      [
        ...noSnap,
        { code: "R4_no_derivation_from_unavailable", text: "El delta no se calcula: ambos insumos están no disponibles." },
      ],
      s,
    ),
  };
};

export const Q9_DELTAS: DeltaSpec[] = [
  spec(
    "signals",
    "Delta de señales",
    "FusedSignalCandidate activos",
    "07 Signal Fusion + LLM Motors",
    "Lista de señales activas con ID, motor y confianza, fechada por día",
    P.s07Contracts,
    "class FusedSignalCandidate, L176",
  ),
  spec(
    "exposure",
    "Delta de exposición",
    "Estado de portafolio (Motor D / Risk Engine)",
    "09 Paper Trading",
    "Exposición por activo y total, fechada por día",
    P.s09MotorD,
    "Motor D contract",
  ),
  spec(
    "vetoes",
    "Nuevos vetos del Risk Engine",
    "Stage08RiskDecision con reason_codes",
    "08 Risk Engine",
    "Decisiones del Risk Engine persistidas con timestamp de decisión",
    P.s08Contracts,
    "class Stage08RiskDecision, L78",
  ),
];

assertFields("changes", Q9_DELTAS.flatMap((d) => [d.today, d.yesterday, d.delta]));
