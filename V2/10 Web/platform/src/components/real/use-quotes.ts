"use client";

import * as React from "react";
import type { LiveAll, Quotes, Timeframe } from "@/lib/contract";
import { nudge } from "@/lib/feed";
import { useShell } from "../shell";
import { type Loaded, useAnswer } from "../use-answer";

/** The 29, and again soon while the figures of some are being worked out. */
export function useQuotes(timeframe: Timeframe): Loaded<Quotes> {
  const { view } = useShell(), got = useAnswer<Quotes>("quotes", { timeframe }), short = got.kind === "ok" && !got.lost && got.data.ready < got.data.due, at = got.kind === "ok" ? got.at : 0;
  React.useEffect(() => { if (!short) return; const t = setTimeout(() => nudge(`/api/v1/quotes?${new URLSearchParams({ view, timeframe })}`), 1200); return () => clearTimeout(t); }, [short, at, view, timeframe]);
  return got;
}

/** Every 25 seconds, so that none gets to be dimmed: 70 questions to Binance in a minute, of the 300 of the contract. The same rules as for one asset (live.tsx). */
const EVERY = 25000, DIM = 30000, GONE = 60000;
export interface Lives { of: (pair: string) => { c: string; at: string; dim: boolean } | null; waiting: boolean; first: string | null; last: string | null; some: boolean }
export function useLives(off: boolean): Lives {
  const got = useAnswer<LiveAll>("lives", {}, EVERY), [, turn] = React.useReducer((x: number) => x + 1, 0), ok = got.kind === "ok" && !got.lost && !off;
  const passed = got.kind === "ok" ? Date.now() - got.at : 0, all = got.kind === "ok" ? got.data.prices : {};
  const of = (pair: string) => { const x = ok ? all[pair] : null; return x && passed >= 0 && x.age + passed <= GONE && passed < x.left ? { c: x.c, at: x.at, dim: x.age + passed > DIM } : null; };
  const seen = Object.keys(all).map(of).filter((x) => x !== null).map((x) => x.at).sort();
  React.useEffect(() => {
    const ends = (ok ? Object.values(all) : []).flatMap((x) => (x ? [x.left - passed, GONE - x.age - passed + 1, DIM - x.age - passed + 1] : [])).filter((x) => x > 0);
    if (!ends.length) return;
    const t = setTimeout(turn, Math.min(...ends) + 5);
    return () => clearTimeout(t);
  });
  return { of, waiting: got.kind === "loading" && !off, first: seen[0] ?? null, last: seen.at(-1) ?? null, some: seen.length > 0 };
}
