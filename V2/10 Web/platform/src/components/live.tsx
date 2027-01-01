"use client";

import clsx from "clsx";
import * as React from "react";
import { exact } from "@/lib/candles";
import type { Forming, LiveNow, Timeframe } from "@/lib/contract";
import { seconds } from "@/lib/format";
import { useShell } from "./shell";
import { useAnswer } from "./use-answer";

/** What can be shown of the price of now at this moment. `dim`: older than 30 seconds. Older than 60, without an answer, or with its candle closed, there is none. */
export interface Now { price: Forming | null; candle: Forming | null; dim: boolean; waiting: boolean }
const EVERY = 10000, DIM = 30000, GONE = 60000, NOTHING: Now = { price: null, candle: null, dim: false, waiting: false };

/** If the last question failed, or its answer did not arrive, there is none, as in the server. It is asked every ten seconds, only for what is on the screen and with the page in sight. Each answer grows old here too, by itself, although no other one arrives. */
export function useLive(pair: string, timeframe: Timeframe): Now {
  const got = useAnswer<LiveNow>("live", { pair, timeframe }, EVERY), [, turn] = React.useReducer((x: number) => x + 1, 0);
  const passed = got.kind === "ok" ? Date.now() - got.at : 0;
  const good = (x: Forming | null) => (x && got.kind === "ok" && !got.lost && passed >= 0 && x.age + passed <= GONE && passed < x.left ? x : null);
  const d = got.kind === "ok" ? got.data : null, price = good(d?.price ?? null), candle = good(d?.candle ?? null), dim = !!price && price.age + passed > DIM;
  React.useEffect(() => {
    const ends = [price, candle].flatMap((x) => (x ? [x.left - passed, GONE - x.age - passed + 1, DIM - x.age - passed + 1] : [])).filter((x) => x > 0);
    if (!ends.length) return;
    const t = setTimeout(turn, Math.min(...ends) + 5);
    return () => clearTimeout(t);
  });
  return got.kind === "loading" ? { ...NOTHING, waiting: true } : { price, candle, dim, waiting: false };
}

/** Beside the last confirmed close, and never in its place. */
export function LiveBox({ now, market, className }: { now: Now; market: string; className?: string }) {
  const { view } = useShell(), p = now.price;
  return (
    <div className={clsx("min-w-[230px]", className)} data-live={p ? (now.dim ? "dim" : "on") : now.waiting ? "waiting" : "off"}>
      {p ? <>
        <div className={clsx("flex flex-wrap items-baseline gap-x-3 gap-y-1", now.dim && "text-mut")}><span className="text-[30px] font-medium leading-none" title={p.c} data-live-price>{exact(p.c)}</span><span className="rounded border border-dashed border-accent px-1.5 text-[13px] font-medium text-accent">Provisional · vela en formación</span></div>
        <div className="note mt-1.5">Precio actual, en USDT. {market === "perpetual" ? "Perpetuo" : "Spot"}. {view === "demo" ? <span className="text-synth">Inventado, </span> : "Binance, "}<time dateTime={p.at} data-live-at>{seconds(p.at)}</time></div></>
        : <><div className="pt-1 text-[16px] font-medium text-soft">{now.waiting ? "Pidiendo el precio actual…" : "Precio actual no disponible"}</div><div className="note mt-1.5">{now.waiting ? "" : "El último cierre confirmado no cambia por eso."}</div></>}
    </div>
  );
}
