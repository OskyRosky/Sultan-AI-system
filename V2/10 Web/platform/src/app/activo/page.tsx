import type { Metadata } from "next";
import { Suspense } from "react";
import { AssetPage } from "@/components/pages/asset";

export const metadata: Metadata = { title: "Vista del activo" };
export default function Page() {
  return <Suspense><AssetPage /></Suspense>;
}
