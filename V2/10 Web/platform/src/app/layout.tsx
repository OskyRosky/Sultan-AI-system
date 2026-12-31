import type { Metadata, Viewport } from "next";
import { cookies } from "next/headers";
import "@fontsource-variable/inter";
import "./globals.css";
import { Shell } from "@/components/shell";

export const metadata: Metadata = { title: { default: "Sultan AI Trading System V2", template: "%s · Sultan V2" }, description: "Plataforma local de análisis de mercado", robots: { index: false, follow: false } };
export const viewport: Viewport = { width: "device-width", initialScale: 1 };

export default async function Layout({ children }: { children: React.ReactNode }) {
  const jar = await cookies();
  const theme = jar.get("theme")?.value === "light" ? "light" : "dark", view = jar.get("view")?.value === "operational" ? "operational" : "demo";
  return (
    <html lang="es" className={theme} suppressHydrationWarning>
      <body>
        <Shell theme={theme} view={view}>{children}</Shell>
      </body>
    </html>
  );
}
