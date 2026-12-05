import { NavLinkCard, PageHeader } from "@/components/panels";

export default function NotFound() {
  return (
    <div className="flex flex-col gap-6">
      <PageHeader eyebrow="404" title="Vista no encontrada" lead="Esta ruta no forma parte del mapa de navegación de Etapa 10." />
      <NavLinkCard href="/" title="Resumen" text="Volver al estado del sistema." />
    </div>
  );
}
