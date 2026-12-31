import type { Metadata } from "next";
import { Suspense } from "react";
import { Methodology } from "@/components/pages/methodology";

export const metadata: Metadata = { title: "Metodología" };
export default function Page() {
  return <Suspense><Methodology /></Suspense>;
}
