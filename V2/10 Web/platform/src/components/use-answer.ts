"use client";

import * as React from "react";
import type { Answer } from "@/lib/contract";
import { useShell } from "./shell";

export type Loaded<T> = { kind: "loading" } | { kind: "error" } | { kind: "off"; reason: string } | { kind: "ok"; data: T; asOf: string; synthetic: boolean };

/** Asks the backend for the view that is open. Another view or address throws away the previous answer, so that a synthetic one never stays under the operational view. */
export function useAnswer<T>(route: string, query: Record<string, string> = {}): Loaded<T> {
  const { view } = useShell();
  const address = `/api/v1/${route}?${new URLSearchParams({ view, ...query })}`;
  const [state, set] = React.useState<{ address: string; value: Loaded<T> }>({ address: "", value: { kind: "loading" } });
  React.useEffect(() => {
    const stop = new AbortController();
    fetch(address, { cache: "no-store", signal: stop.signal })
      .then(async (r) => {
        if (!r.ok) throw new Error(String(r.status));
        const a = (await r.json()) as Answer<T>;
        set({ address, value: a.available ? { kind: "ok", data: a.data, asOf: a.asOf, synthetic: a.synthetic } : { kind: "off", reason: a.reason } });
      })
      .catch(() => { if (!stop.signal.aborted) set({ address, value: { kind: "error" } }); });
    return () => stop.abort();
  }, [address]);
  return state.address === address ? state.value : { kind: "loading" };
}
