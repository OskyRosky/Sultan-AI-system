import * as React from "react";
import { CheckCircle2, CircleOff, CircleSlash, GitMerge, ShieldAlert, Unlink, ArchiveX } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import type { LinkStatus } from "@/fixtures/trace";

export const LINK_STATUS: Record<
  LinkStatus,
  { label: string; text: string; variant: "neutral" | "unavailable" | "unverified" | "blocked" | "pending"; Icon: React.ComponentType<{ className?: string }> }
> = {
  resolved: { label: "Resuelto", text: "Referencia presente, artefacto encontrado, hash coincide.", variant: "neutral", Icon: CheckCircle2 },
  missing_reference: { label: "Referencia ausente", text: "El campo de enlace es null en el artefacto.", variant: "unverified", Icon: Unlink },
  not_persisted: { label: "No persistido", text: "El artefacto o su valor no se conservó; el ID no es navegable.", variant: "unavailable", Icon: ArchiveX },
  not_produced: { label: "No producido", text: "No existe productor para este nodo. Estado terminal.", variant: "unavailable", Icon: CircleSlash },
  ambiguous: { label: "Ambiguo", text: "La búsqueda devuelve más de un candidato; nunca se elige uno automáticamente.", variant: "pending", Icon: GitMerge },
  integrity_mismatch: { label: "Integridad no coincide", text: "El hash difiere del registrado; el contenido se rechaza.", variant: "blocked", Icon: ShieldAlert },
};

export function LinkStatusBadge({ status }: { status: LinkStatus }) {
  const s = LINK_STATUS[status];
  return (
    <Badge variant={s.variant} data-link-status={status}>
      <s.Icon className="size-3.5" aria-hidden />
      {s.label}
    </Badge>
  );
}

export function ReplayUnavailableBadge() {
  return (
    <Badge variant="unavailable">
      <CircleOff className="size-3.5" aria-hidden />
      Replay histórico no disponible
    </Badge>
  );
}
