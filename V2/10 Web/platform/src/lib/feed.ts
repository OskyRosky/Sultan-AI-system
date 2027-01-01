import type { Answer } from "./contract.ts";

/**
 * One question to the backend that is asked again by itself, and is shared by all the parts of the page that need it.
 *
 * It is asked every so often, on coming back to the page, one second after each close of a 4h candle, and more often while there is no connection. With the page hidden nothing is asked.
 * `lost`: the last attempt had no answer. What there was stays in sight, and **it cannot be called current**. `checking`: the page comes back after a while and the answer has not arrived yet.
 */
export type Loaded<T> = { kind: "loading" } | { kind: "error" } | { kind: "off"; reason: string } | { kind: "ok"; data: T; asOf: string; synthetic: boolean; lost: boolean; checking: boolean; /** When it was last answered, by the clock of the page. */ at: number };
const LOADING = { kind: "loading" } as const, AGAIN = 10000, FOUR = 14400000, LIMIT = 12000;

class Feed {
  value: Loaded<unknown> = LOADING;
  readonly subs = new Set<() => void>();
  private text = ""; private timer = 0; private stop: AbortController | null = null;
  constructor(readonly address: string, readonly every: number) { }

  private put(v: Loaded<unknown>) { this.value = v; for (const f of this.subs) f(); }
  /** Before asking: if the last answer is old, it is not taken for good while the new one comes. */
  private doubt() { const v = this.value; if (v.kind === "ok" && !v.lost && !v.checking && Math.abs(Date.now() - v.at) > this.every * 1.5) this.put({ ...v, checking: true }); }

  ask = async () => {
    window.clearTimeout(this.timer);
    if (document.hidden && this.value.kind !== "loading") return;            // it is asked on coming back
    if (this.stop) return;
    this.doubt();
    const stop = (this.stop = new AbortController()), limit = window.setTimeout(() => stop.abort(), LIMIT);
    try {
      const r = await fetch(this.address, { cache: "no-store", signal: stop.signal });
      if (!r.ok) throw new Error(String(r.status));
      const a = (await r.json()) as Answer<unknown>;
      if (this.stop !== stop) return;
      if (!a.available) { this.text = ""; this.put({ kind: "off", reason: a.reason }); } else {
        // An invented figure never goes into the operational view, nor a real one into the other. The documents of the methodology are the official ones in both.
        if (a.synthetic !== (a.view === "demo") || (!this.address.includes(`view=${a.view}`) && !this.address.startsWith("/api/v1/methodology"))) throw new Error("Of another view");
        const text = JSON.stringify(a.data), old = this.value, same = old.kind === "ok" && text === this.text;
        this.text = text;
        this.put({ kind: "ok", data: same ? old.data : a.data, asOf: a.asOf, synthetic: a.synthetic, lost: false, checking: false, at: Date.now() });      // the same answer is the same object: nothing is drawn again
      }
    } catch {
      if (this.stop !== stop) return;
      const v = this.value;
      if (v.kind === "ok") { if (!v.lost) this.put({ ...v, lost: true, checking: false }); } else this.put({ kind: "error" });
    } finally { window.clearTimeout(limit); if (this.stop === stop) { this.stop = null; this.arm(); } }
  };
  private arm() {
    window.clearTimeout(this.timer);
    if (!this.subs.size) return;
    const v = this.value, bad = v.kind === "error" || (v.kind === "ok" && v.lost);
    this.timer = window.setTimeout(this.ask, Math.min(bad ? AGAIN : this.every, FOUR - (Date.now() % FOUR) + 1000));
  }
  private seen = () => { if (!document.hidden) { this.doubt(); void this.ask(); } };
  open() { document.addEventListener("visibilitychange", this.seen); window.addEventListener("focus", this.seen); window.addEventListener("pageshow", this.seen); void this.ask(); }
  close() { document.removeEventListener("visibilitychange", this.seen); window.removeEventListener("focus", this.seen); window.removeEventListener("pageshow", this.seen); window.clearTimeout(this.timer); const s = this.stop; this.stop = null; s?.abort(); }
}

const feeds = new Map<string, Feed>();
/** Asks again now, if somebody is looking: for an answer that said that it was not whole yet. */
export const nudge = (address: string) => void feeds.get(address)?.ask();
export const peek = (address: string): Loaded<unknown> => feeds.get(address)?.value ?? LOADING;
/** Another view or address is another question: nothing of the former one is kept, so an invented answer never stays under the operational view. */
export function follow(address: string, every: number, tell: () => void): () => void {
  let f = feeds.get(address);
  const fresh = !f;
  if (!f) feeds.set(address, (f = new Feed(address, every)));
  f.subs.add(tell);
  if (fresh) f.open();
  const mine = f;
  return () => { mine.subs.delete(tell); setTimeout(() => { if (!mine.subs.size && feeds.get(address) === mine) { mine.close(); feeds.delete(address); } }); };
}
