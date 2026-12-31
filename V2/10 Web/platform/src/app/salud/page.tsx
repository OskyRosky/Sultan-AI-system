import type { Metadata } from "next";
import { Suspense } from "react";
import { HealthPage } from "@/components/pages/health";

export const metadata: Metadata = { title: "Salud del sistema" };
export default function Page() {
  return <Suspense><HealthPage /></Suspense>;
}
