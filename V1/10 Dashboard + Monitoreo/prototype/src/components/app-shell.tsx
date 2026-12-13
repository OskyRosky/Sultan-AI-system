"use client";

import * as React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { CandlestickChart, FileSearch, Gauge, Globe2, Layers, Lock, Radio, Database, History } from "lucide-react";
import { cn } from "@/lib/utils";
import { TRACE_HREF } from "@/fixtures/trace";

const NAV = [
  { href: "/", label: "Resumen", q: "P10", Icon: Gauge, match: (p: string) => p === "/" },
  { href: "/context", label: "Contexto de mercado", q: "P1 · P6", Icon: Globe2, match: (p: string) => p.startsWith("/context") },
  { href: "/history", label: "Precios históricos", q: "Datos históricos locales", Icon: CandlestickChart, match: (p: string) => p.startsWith("/history") },
  { href: "/signals", label: "Señales y motores", q: "P2 · P7", Icon: Radio, match: (p: string) => p.startsWith("/signals") },
  { href: "/portfolio", label: "Riesgo y rendimiento", q: "P3 · P4 · P5", Icon: Layers, match: (p: string) => p.startsWith("/portfolio") },
  { href: "/data-health", label: "Pipelines y feeds", q: "P8", Icon: Database, match: (p: string) => p.startsWith("/data-health") },
  { href: "/changes", label: "Cambios diarios", q: "P9", Icon: History, match: (p: string) => p.startsWith("/changes") },
  { href: TRACE_HREF, label: "Explorador de trazas", q: "Investigación", Icon: FileSearch, match: (p: string) => p.startsWith("/trace") },
];

function ModeChip({ label }: { label: string }) {
  return (
    <Link
      href="/"
      className="inline-flex items-center gap-1.5 whitespace-nowrap rounded-md border border-blocked/40 bg-blocked-bg px-2 py-1 text-[11.5px] font-medium text-blocked"
    >
      <Lock className="size-3.5" aria-hidden />
      {label} bloqueado
    </Link>
  );
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname() ?? "/";
  return (
    <div className="min-h-screen lg:grid lg:grid-cols-[256px_1fr]">
      <aside className="border-b border-line bg-panel lg:sticky lg:top-0 lg:h-screen lg:border-b-0 lg:border-r">
        <div className="flex items-center justify-between gap-3 px-4 py-4 lg:block lg:px-5 lg:py-6">
          <div>
            <div className="text-[15px] font-semibold tracking-tight text-ink">SULTAN</div>
            <div className="text-[11.5px] text-muted">Etapa 10 · Dashboard + Monitoreo</div>
          </div>
          <div className="flex flex-col gap-1.5 sm:flex-row lg:mt-4 lg:flex-col lg:items-start">
            <ModeChip label="Paper" />
            <ModeChip label="Live" />
          </div>
        </div>
        <nav aria-label="Navegación principal" className="overflow-x-auto px-2 pb-2 lg:px-3 lg:pb-0">
          <ul className="flex gap-1 lg:flex-col">
            {NAV.map((item) => {
              const active = item.match(pathname);
              return (
                <li key={item.label}>
                  <Link
                    href={item.href}
                    aria-current={active ? "page" : undefined}
                    className={cn(
                      "flex items-center gap-2.5 whitespace-nowrap rounded-md px-3 py-2 text-[13px] transition-colors",
                      active
                        ? "bg-line text-ink shadow-[inset_2px_0_0_0_var(--color-ink-2)]"
                        : "text-ink-2 hover:bg-panel-2 hover:text-ink",
                    )}
                  >
                    <item.Icon className={cn("size-4 shrink-0", active ? "text-ink" : "text-faint")} aria-hidden />
                    <span className="flex flex-col">
                      <span className="font-medium">{item.label}</span>
                      <span className="hidden text-[11px] text-faint lg:block">{item.q}</span>
                    </span>
                  </Link>
                </li>
              );
            })}
          </ul>
        </nav>
        <div className="hidden px-5 pt-6 text-[11.5px] leading-relaxed text-faint lg:block">
          Prototipo documental V1. Datos de fixtures locales tipados. Sin conexión a feeds, bases de datos, brokers,
          exchanges, FastAPI ni servicios de monitoreo.
        </div>
      </aside>
      <div className="min-w-0">
        <div className="border-b border-line bg-panel/60 px-4 py-2 text-[12px] text-muted lg:px-8">
          <span className="font-medium text-ink-2">Prototipo no operativo</span> ·{" "}
          <span className="code">stage_10_operational_start_allowed = false</span> · fixtures locales
        </div>
        <main className="mx-auto w-full max-w-[1200px] px-4 py-6 lg:px-8 lg:py-8">{children}</main>
      </div>
    </div>
  );
}
