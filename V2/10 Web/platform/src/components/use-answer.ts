"use client";

import * as React from "react";
import { follow, type Loaded, peek } from "@/lib/feed";
import { useShell } from "./shell";

export type { Loaded } from "@/lib/feed";
const WAITING: Loaded<never> = { kind: "loading" }, MINUTE = 60000;

/** Asks the backend for the view that is open, and asks again by itself: see lib/feed.ts. */
export function useAnswer<T>(route: string, query: Record<string, string> = {}, every = MINUTE): Loaded<T> {
  const { view } = useShell(), address = `/api/v1/${route}?${new URLSearchParams({ view, ...query })}`;
  const watch = React.useCallback((tell: () => void) => follow(address, every, tell), [address, every]);
  return React.useSyncExternalStore(watch, () => peek(address) as Loaded<T>, () => WAITING);
}
