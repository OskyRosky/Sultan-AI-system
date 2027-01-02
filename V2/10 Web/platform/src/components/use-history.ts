"use client";

import * as React from "react";
import { before as until, fits, join, leads, patch, renew, STEP } from "@/lib/candles";
import type { Answer, CandlePage, PriceNow, Timeframe } from "@/lib/contract";
import { printOf } from "@/lib/print";
import { agree, measuresOf, NONE } from "@/lib/technical";
import { useShell } from "./shell";
import { useAnswer } from "./use-answer";

/**
 * The candles of one series. It begins with the last 1,000 and brings the earlier ones by pages, only when they are needed: on going back, for a longer period or for a date.
 * Each page is joined to what is held only if the two touch exactly (lib/candles.ts). If one fails, what there was stays and it is told: nothing is filled in.
 *
 * It keeps itself up to date: the state of the price is asked every minute, and only when a download of Build has changed something are the last candles brought again, 200, or as many as
 * there are since the oldest one that was not confirmed.
 *
 * The same answer says of which calculation the measures of Build are, and whether they are installed and verified. **Without that, they go from the page with that answer,** before anything else is asked.
 * If Build calculated one row again, of any date, what is held does not add up with what there is: everything that was held is brought again, and the two are never put together.
 *
 * A candle of any date can be corrected without any of that changing. So what is held is compared with what there is, a thousand candles at a time and by one word for them all (lib/print.ts): everything
 * after each run of Build, and a thousand more with each answer of the price. **Only the thousand that are not the same are brought again,** and they take their place: what is in sight does not move.
 */
export interface Past {
  kind: "loading" | "ok" | "off" | "error"; reason: string | null; book: CandlePage | null;
  /** How many are held while earlier ones are coming, or null. */
  coming: number | null; failed: boolean;
  /** There are newer candles and they could not be brought. It is tried again by itself. */
  behind: boolean;
  /** There is no connection: what is in sight is not being kept up to date. */
  lost: boolean;
  /** Everything from this moment on, in seconds. -Infinity: from the first candle. */
  need: (from: number) => void;
}
interface Mine { id: string; book: CandlePage | null; want: number; busy: boolean; stop: AbortController; /** What the state of the price said when the candles were brought. */ mark: string | null; stale: boolean; /** Opening of the first candle of all, if it is known. */ first: number | null; /** It had to be brought again, and could not. */ gone: boolean; /** Thousands of candles that are still to be compared, and where the next one ends: null, in the last candle. */ left: number; edge: number | null; /** The last run of Build after which everything was compared. Undefined: they have just been brought. */ ran: string | null | undefined }
class Apart extends Error { }
const TAIL = 200, PAGE = 1000, TOGETHER = 3, open = (x: string) => Date.parse(x) / 1000;
/** What changes when a download of Build leaves something new. The hour of the download is in it, so a correction that moves no count is seen too. */
const markOf = (p: PriceNow) => JSON.stringify([p.brought.lastSuccess, p.closeTime, p.close, p.pending, p.disputed, p.coverage?.candles, p.coverage?.last]);

export function useHistory(pair: string, timeframe: Timeframe): Past {
  const { view } = useShell(), id = `${view}-${pair}-${timeframe}`, price = useAnswer<PriceNow>("price", { pair, timeframe });
  const [state, set] = React.useState<{ id: string } & Omit<Past, "need" | "lost">>({ id: "", kind: "loading", reason: null, book: null, coming: null, failed: false, behind: false }), [turn, again] = React.useState(0);
  const now = React.useRef<Mine>({ id: "", book: null, want: Infinity, busy: false, stop: new AbortController(), mark: null, stale: false, first: null, gone: false, left: 0, edge: null, ran: undefined });

  const tried = React.useRef(0), looked = React.useRef(0);
  const ask = React.useCallback(async (before: number | null, signal: AbortSignal, count?: number) => {
    const r = await fetch(`/api/v1/candles?${new URLSearchParams({ view, pair, timeframe, ...(before === null ? {} : { before: String(before) }), ...(count ? { count: String(count) } : {}) })}`, { cache: "no-store", signal });
    if (!r.ok) throw new Error(String(r.status));
    return (await r.json()) as Answer<CandlePage>;
  }, [view, pair, timeframe]);
  const word = async (before: number | null, count: number, signal: AbortSignal) => {
    const r = await fetch(`/api/v1/candles/print?${new URLSearchParams({ view, pair, timeframe, count: String(count), ...(before === null ? {} : { before: String(before) }) })}`, { cache: "no-store", signal });
    if (!r.ok) throw new Error(String(r.status));
    const a = (await r.json()) as Answer<{ print: string }>;
    if (!a.available) throw new Error("off");
    return a.data.print;
  };
  const must = async (before: number | null, signal: AbortSignal, count?: number) => { const a = await ask(before, signal, count); if (!a.available) throw new Error("off"); return a.data; };

  const run = React.useCallback(async () => {
    const me = now.current, over = () => me.stop.signal.aborted || now.current !== me;
    if (me.busy || !me.book) return;
    me.busy = true;
    try {
      for (;;) {
        if (me.stale) {
          try {
            const held = me.book, doubt = held.state.search(/[^c]/), from = Math.min(held.t[held.t.length - 1], doubt < 0 ? Infinity : held.t[doubt]);      // it has to reach what is held, and the oldest one that was not confirmed
            me.stale = false;
            let tail = await must(null, me.stop.signal, TAIL);
            while (tail.t[0] > from && tail.earlier) { const p = await must(tail.t[0], me.stop.signal); if (!leads(p, tail)) throw new Apart(); tail = join(p, tail); }
            if (over()) return;
            if (!fits(held, tail)) throw new Apart();
            me.book = renew(held, tail);
            set((x) => ({ ...x, book: me.book, behind: false }));
          } catch (e) {
            if (over()) return;
            if (e instanceof Apart) { again((x) => x + 1); return; }
            console.warn("New candles:", e);
            me.mark = null;                                                // the next answer of the price tries again
            set((x) => ({ ...x, behind: true }));
          }
        } else if (me.book.earlier && me.book.t[0] > me.want) {
          try {
            // For a long way, three pages at once: each one begins where the one after it would end if nothing were missing.
            const top = me.book.t[0], far = PAGE * STEP[timeframe], from = [top, top - far, top - 2 * far].slice(0, TOGETHER).filter((x, i) => !i || (me.first !== null && x > me.first && x > me.want));
            for (const page of await Promise.all(from.map((x) => must(x, me.stop.signal)))) { const p = until(page, me.book.t[0]); if (p.t.length) { if (!leads(p, me.book)) throw new Apart(); me.book = join(p, me.book); } }
            if (over()) return;
            const coming = me.book.t.length;
            set((x) => ({ ...x, coming }));
          } catch (e) {
            if (over()) return;
            if (e instanceof Apart) { again((x) => x + 1); return; }
            console.warn("Earlier candles:", e);
            me.want = Infinity;
            set((x) => ({ ...x, book: me.book, coming: null, failed: true }));
          }
        } else if (me.left > 0) {
          try {
            const held = me.book, all = held.t.length;
            let z = all;
            if (me.edge !== null) { while (z > 0 && held.t[z - 1] >= me.edge) z--; if (!z) z = all; }
            const a = Math.max(0, z - PAGE), end = z === all ? null : held.t[z], there = await word(end, z - a, me.stop.signal);
            if (over()) return;
            let first = held.t[a];
            if (there !== printOf(held, a, z)) {
              const fresh = await must(end, me.stop.signal, z - a), next = patch(held, fresh, end);
              if (over()) return;
              if (!next) throw new Apart();
              me.book = next; first = Math.max(first, fresh.t[0]);
              set((x) => ({ ...x, book: me.book }));
            }
            me.edge = a ? first : null;
            me.left = a ? me.left - 1 : 0;
          } catch (e) {
            if (over()) return;
            if (e instanceof Apart) { again((x) => x + 1); return; }
            console.warn("Candles that were held:", e);
            me.left = 0; me.edge = null; me.ran = "";                      // the next answer of the price compares everything again
          }
        } else break;
      }
      if (!over()) set((x) => (x.book === me.book && x.coming === null ? x : { ...x, book: me.book, coming: null, failed: x.coming === null ? x.failed : false }));
    } finally { me.busy = false; }
  }, [ask]);

  React.useEffect(() => {
    const was = now.current, same = was.id === id;      // the same series from the beginning: as far back as it was, and what there is stays in sight until the new one is whole
    const me: Mine = (now.current = { id, book: null, want: same ? was.want : Infinity, busy: false, stop: new AbortController(), mark: null, stale: false, first: null, gone: false, left: 0, edge: null, ran: undefined });
    ask(null, me.stop.signal).then((a) => {
      if (now.current !== me) return;
      me.book = a.available ? a.data : null;
      const b = me.book, more = same && !!b?.earlier && b.t[0] > me.want;
      set((x) => (more && x.id === id && x.book ? { ...x, coming: b.t.length, behind: false } : { id, kind: a.available ? "ok" : "off", reason: a.available ? null : a.reason, book: b, coming: null, failed: false, behind: false }));
      if (me.want < Infinity) void run();
    }).catch(() => {
      if (me.stop.signal.aborted) return;
      me.gone = true;
      set((x) => (same && x.id === id && x.book ? { ...x, behind: true } : { id, kind: "error", reason: null, book: null, coming: null, failed: false, behind: false }));
    });
    return () => me.stop.abort();
  }, [id, ask, run, turn]);

  // The state of the price says when there is something new.
  const at = price.kind === "ok" ? price.at : 0;
  React.useEffect(() => {
    const me = now.current;
    if (price.kind !== "ok" || price.lost || price.checking) return;
    if (state.id === id && state.kind !== "ok") { if (state.kind === "error" || state.kind === "off") again((x) => x + 1); return; }      // it is back: from the beginning
    if (me.id !== id) return;
    const once = at !== tried.current;      // with each answer of the price, once at most
    if (me.gone) { if (once) { tried.current = at; again((x) => x + 1); } return; }
    if (!me.book) return;
    me.first = price.data.coverage ? open(price.data.coverage.first) : null;
    const held = measuresOf(me.book.tech), there = price.data.measures, other = !agree(held, there);
    // Installed, taken away, another SQL, or they did not answer: from the beginning, so that none is half there.
    if (other && once && (held.state !== "ok" || there.state !== "ok" || held.by !== there.by)) { tried.current = at; again((x) => x + 1); return; }
    const mark = markOf(price.data), p = price.data, first = me.mark === null, b = me.book, moved = other && once;      // moved: Build saved or calculated something, and the last candles say from where
    if (moved) tried.current = at;
    // What is held, of any date: whole after a run of Build, and a thousand more each time. What has just been brought is already the one of now.
    if (at !== looked.current) {
      const fresh = me.ran === undefined, end = p.brought.lastEnd;
      looked.current = at;
      if (!fresh) { if (me.ran !== end) { me.ran = end; me.edge = null; me.left = Math.ceil(b.t.length / PAGE) + 1; } else if (!me.left) me.left = 1; } else me.ran = end;
    }
    if (me.mark === mark && !moved) { if (me.left) void run(); return; }
    me.mark = mark;
    if (first && !moved && !state.behind && p.coverage && open(p.coverage.last) === b.t[b.t.length - 1] && [...b.state].filter((x) => x !== "c").length <= p.pending + p.disputed) return;      // what was brought is already that
    me.stale = true;
    void run();
  }, [at, price, state.kind, state.id, state.behind, id, run]);

  const need = React.useCallback((from: number) => {
    const me = now.current;
    if (from >= me.want && me.busy) return;
    me.want = Math.min(me.want, from);
    if (me.book && (!me.book.earlier || me.book.t[0] <= me.want)) return;
    if (!me.busy && me.book) set((x) => ({ ...x, coming: me.book!.t.length, failed: false }));
    void run();
  }, [run]);
  const lost = price.kind === "error" || (price.kind === "ok" && price.lost);
  // Without its installation, or with another one, what is held goes at once: with this answer, and not when the candles come.
  const there = price.kind === "ok" ? price.data.measures : null, mark = state.book?.tech.mark, strip = !!state.book?.tech.v && !!there && (there.state === "off" || (there.state === "ok" && there.by !== mark?.by));
  const book = React.useMemo(() => (strip && state.book ? { ...state.book, tech: NONE } : state.book), [state.book, strip]);
  return state.id === id ? { ...state, book, lost, need } : { kind: "loading", reason: null, book: null, coming: null, failed: false, behind: false, lost, need };
}
