import type { Metadata } from "next";
import { Suspense } from "react";
import { Signals } from "@/components/pages/signals";

export const metadata: Metadata = { title: "Señales y motores" };
export default function Page() {
  return <Suspense><Signals /></Suspense>;
}
