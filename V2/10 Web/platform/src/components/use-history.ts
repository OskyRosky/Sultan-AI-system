"use client";

import * as React from "react";
import { join } from "@/lib/candles";
import type { Answer, CandlePage, Timeframe } from "@/lib/contract";
import { useShell } from "./shell";

/**
 * The candles of one series. It begins with the last 1,000 and brings the earlier ones by pages, only when they are needed: on going back, for a longer period or for a date.
 * Each page is joined to what is held only if the two touch exactly (lib/candles.ts). If one fails, what there was stays and it is told: nothing is filled in.
 */
export interface Past {
  kind: "loading" | "ok" | "off" | "error"; reason: string | null; book: CandlePage | null;
  /** How many are held while earlier ones are coming, or null. */
  coming: number | null; failed: boolean;
  /** Everything from this moment on, in seconds. -Infinity: from the first candle. */
  need: (from: number) => void;
}
export function useHistory(pair: string, timeframe: Timeframe): Past {
  const { view } = useShell(), id = `${view}-${pair}-${timeframe}`;
  const [state, set] = React.useState<{ id: string } & Omit<Past, "need">>({ id: "", kind: "loading", reason: null, book: null, coming: null, failed: false });
  const now = React.useRef<{ id: string; book: CandlePage | null; want: number; busy: boolean; stop: AbortController }>({ id: "", book: null, want: Infinity, busy: false, stop: new AbortController() });

  const ask = React.useCallback(async (before: number | null, signal: AbortSignal) => {
    const r = await fetch(`/api/v1/candles?${new URLSearchParams({ view, pair, timeframe, ...(before === null ? {} : { before: String(before) }) })}`, { cache: "no-store", signal });
    if (!r.ok) throw new Error(String(r.status));
    return (await r.json()) as Answer<CandlePage>;
  }, [view, pair, timeframe]);

  const run = React.useCallback(async () => {
    const me = now.current;
    if (me.busy || !me.book) return;
    me.busy = true;
    try {
      while (me.book.earlier && me.book.t[0] > me.want) {
        const a = await ask(me.book.t[0], me.stop.signal);
        if (!a.available) throw new Error("off");
        me.book = join(a.data, me.book);
        if (now.current !== me) return;
        const coming = me.book.t.length;
        set((x) => ({ ...x, coming }));
      }
      if (now.current === me) set((x) => ({ ...x, book: me.book, coming: null, failed: false }));
    } catch (e) {
      if (me.stop.signal.aborted || now.current !== me) return;
      console.warn("Earlier candles:", e);
      me.want = Infinity;
      set((x) => ({ ...x, book: me.book, coming: null, failed: true }));
    } finally { me.busy = false; }
  }, [ask]);

  React.useEffect(() => {
    const me = (now.current = { id, book: null as CandlePage | null, want: Infinity, busy: false, stop: new AbortController() });
    ask(null, me.stop.signal).then((a) => {
      if (now.current !== me) return;
      me.book = a.available ? a.data : null;
      set({ id, kind: a.available ? "ok" : "off", reason: a.available ? null : a.reason, book: me.book, coming: null, failed: false });
      if (me.want < Infinity) void run();
    }).catch(() => { if (!me.stop.signal.aborted) set({ id, kind: "error", reason: null, book: null, coming: null, failed: false }); });
    return () => me.stop.abort();
  }, [id, ask, run]);

  const need = React.useCallback((from: number) => {
    const me = now.current;
    if (from >= me.want && me.busy) return;
    me.want = Math.min(me.want, from);
    if (me.book && (!me.book.earlier || me.book.t[0] <= me.want)) return;
    if (!me.busy && me.book) set((x) => ({ ...x, coming: me.book!.t.length, failed: false }));
    void run();
  }, [run]);
  return state.id === id ? { ...state, need } : { kind: "loading", reason: null, book: null, coming: null, failed: false, need };
}
