"use client";

import clsx from "clsx";
import { Activity, BookOpen, CandlestickChart, LayoutDashboard, Menu, Moon, Sun, Waypoints, X } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import * as React from "react";
import type { PriceBrief, View } from "@/lib/contract";
import { date, time } from "@/lib/format";
import { useAnswer } from "./use-answer";

type Theme = "dark" | "light";
const Context = React.createContext<{ view: View; theme: Theme; setView: (v: View) => void }>({ view: "demo", theme: "dark", setView: () => {} });
export const useShell = () => React.useContext(Context);

export const NAV = [
  { href: "/", label: "General", Icon: LayoutDashboard },
  { href: "/precios", label: "Precios históricos", Icon: CandlestickChart },
  { href: "/senales", label: "Señales y motores", Icon: Waypoints },
  { href: "/salud", label: "Salud del sistema", Icon: Activity },
  { href: "/metodologia", label: "Metodología", Icon: BookOpen },
];
const keep = (k: string, v: string) => { document.cookie = `${k}=${v}; path=/; max-age=31536000; samesite=strict`; };

/** Three candles that rise: the mark. */
const Mark = () => (
  <svg viewBox="0 0 28 28" className="size-8 shrink-0" aria-hidden><rect width="28" height="28" rx="7" fill="var(--ink)" />
    <g stroke="var(--bg)" strokeWidth="1.6" strokeLinecap="round"><path d="M8 13v10M14 9v11M20 5v11" /></g>
    <g fill="var(--bg)"><rect x="6" y="15.5" width="4" height="5" rx="1" /><rect x="12" y="11.5" width="4" height="6" rx="1" /><rect x="18" y="7.5" width="4" height="6" rx="1" /></g></svg>
);

export function Shell({ children, ...first }: { children: React.ReactNode; theme: Theme; view: View }) {
  const path = usePathname() ?? "/";
  const [theme, setTheme] = React.useState<Theme>(first.theme), [view, setViewState] = React.useState<View>(first.view), [open, setOpen] = React.useState(false);
  const setView = React.useCallback((v: View) => { keep("view", v); setViewState(v); }, []);
  React.useEffect(() => { document.documentElement.className = theme; }, [theme]);
  React.useEffect(() => setOpen(false), [path]);
  const value = React.useMemo(() => ({ view, theme, setView }), [view, theme, setView]);
  const flip = () => { const t = theme === "dark" ? "light" : "dark"; keep("theme", t); setTheme(t); };
  const here = NAV.find((n) => (n.href === "/" ? path === "/" || path === "/activo" : path.startsWith(n.href)));
  return (
    <Context.Provider value={value}>
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:z-50 focus:bg-panel focus:p-3">Ir al contenido</a>
      <div className="min-h-screen lg:grid lg:grid-cols-[236px_minmax(0,1fr)]">
        <aside className="z-40 border-line bg-panel max-lg:sticky max-lg:top-0 max-lg:border-b lg:sticky lg:top-0 lg:flex lg:h-screen lg:flex-col lg:border-r">
          <div className="flex items-center gap-3 px-4 py-3 lg:px-5 lg:py-5">
            <Mark />
            <div className="min-w-0 leading-tight"><div className="text-[17px] font-semibold tracking-tight">Sultan</div><div className="truncate text-[13px] text-mut">AI Trading System V2</div></div>
            <button type="button" onClick={() => setOpen(!open)} aria-expanded={open} aria-controls="menu" className="ml-auto grid size-11 place-items-center rounded-lg lg:hidden" aria-label={open ? "Cerrar menú" : "Abrir menú"}>{open ? <X className="size-5" /> : <Menu className="size-5" />}</button>
          </div>
          <div id="menu" className={clsx("flex-1 flex-col px-3 pb-4 lg:flex", open ? "flex" : "hidden")}>
            <nav aria-label="Secciones"><ul className="flex flex-col gap-1">
              {NAV.map(({ href, label, Icon }) => (
                <li key={href}><Link href={href} aria-current={here?.href !== href ? undefined : path === href ? "page" : "true"} className={clsx("flex min-h-11 items-center gap-3 rounded-lg px-3 text-[15px] font-medium", here?.href === href ? "bg-raise text-ink" : "text-soft hover:bg-raise/60 hover:text-ink")}>
                  <Icon className={clsx("size-[18px] shrink-0", here?.href === href ? "text-accent" : "text-mut")} aria-hidden />{label}</Link></li>
              ))}
            </ul></nav>
            <button type="button" onClick={flip} className="mt-4 flex min-h-11 items-center gap-3 rounded-lg px-3 text-[15px] text-soft hover:bg-raise/60 lg:mt-auto">
              {theme === "dark" ? <Sun className="size-[18px] text-mut" aria-hidden /> : <Moon className="size-[18px] text-mut" aria-hidden />}{theme === "dark" ? "Modo claro" : "Modo oscuro"}</button>
          </div>
        </aside>
        <div className="min-w-0">
          <div role="note" className={clsx("flex flex-wrap items-center gap-x-4 gap-y-2 border-b border-line px-4 py-2.5 lg:sticky lg:top-0 lg:z-30 lg:px-7", view === "demo" ? "bg-[var(--synth-bg)]" : "bg-panel")}>
            {view === "demo"
              ? <p className="text-[14px]"><b className="font-semibold text-synth">DATOS SINTÉTICOS</b><Cut /><span className="ml-3 text-soft max-[1500px]:hidden">Precios y señales inventados. Nada de esto es el mercado.</span></p>
              : <p className="text-[14px]"><b className="font-semibold">Vista operacional</b><Real /></p>}
            <div className="ml-auto flex items-center gap-4">
              <Clock />
              <div className="seg" role="group" aria-label="Vista">
                <button type="button" aria-pressed={view === "demo"} onClick={() => setView("demo")}>Demostración</button>
                <button type="button" aria-pressed={view === "operational"} onClick={() => setView("operational")}>Operacional</button>
              </div>
            </div>
          </div>
          <main id="main" className="px-4 py-5 lg:px-7 lg:py-6">{children}</main>
        </div>
      </div>
    </Context.Provider>
  );
}

/** Until when the data goes. It is another thing than what time it is. */
function Cut() {
  const s = useAnswer<{ cut: string }>("status");
  return <span className="ml-3 whitespace-nowrap text-ink" data-cut>{s.kind === "ok" ? `Corte: ${date(s.data.cut)}, ${time(s.data.cut)}` : ""}</span>;
}

function Clock() {
  const [now, set] = React.useState<Date | null>(null);
  React.useEffect(() => { set(new Date()); const i = setInterval(() => set(new Date()), 15000); return () => clearInterval(i); }, []);
  return <time className="text-[13.5px] text-soft max-xl:hidden">{now ? `Ahora: ${date(now, false)}, ${time(now)} Costa Rica` : ""}</time>;
}

/** What is connected in the operational view, asked to the server and not written here. */
function Real() {
  const prices = useAnswer<PriceBrief[]>("prices");
  return <span className="ml-2 text-soft max-sm:hidden">{prices.kind === "ok" ? prices.lost ? "Sin conexión con los precios reales." : "Precios reales de Binance. El precio actual es provisional. Condición, zonas y señales: sin conectar." : "Solo datos reales autorizados. Hoy no hay ninguno conectado."}</span>;
}
