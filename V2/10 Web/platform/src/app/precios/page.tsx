import type { Metadata } from "next";
import { Suspense } from "react";
import { History } from "@/components/pages/history";

export const metadata: Metadata = { title: "Precios históricos" };
export default function Page() {
  return <Suspense><History /></Suspense>;
}
