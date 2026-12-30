"""V2.1 Stage A: read what collect.py stored and write the evidence tables.

  python3 -B "V2/02 Data Platform/stage_a/analyze.py"

Makes no request. A1 and A4 go to stage_a/evidence/ (public Binance data). A3 goes to
data/raw/v2_stage_a/derived/, outside Git, because it is derived from CoinMarketCap; only
counts reach stage_a/evidence/. Every stored file is checked again here, whatever collect.py
said: an archive counts only if it matches the provider's checksum. V1 files are read, never written; that needs pandas and pyarrow.
Computes coverage, volume and identity only: no signal, hit, miss or return.
"""
import json
import sys
from datetime import datetime
from decimal import Decimal
from pathlib import Path

import common as c

OUT = Path(__file__).resolve().parent / "evidence"


def rest_rows(pattern, log):
    """Rows of the live files that are intact, and the names of those that are not usable."""
    good, bad = [], []
    for p in sorted((c.RAW / "rest").glob(pattern)):
        state, rows = c.candle_state(p, log)
        if state in ("ok", "empty"):
            good.append(rows)
        else:
            bad.append(f"{p.name}: {state}")
    return c.merge(good)[0], bad


def archive_rows(pair, tf, log, kind="monthly"):
    """Rows of verified archive files only; conflicts; state of every file present."""
    states = {p.name: c.archive_state(p, log) for p in sorted((c.RAW / "archive" / kind / pair / tf).glob("*.zip"))}
    rows, conflicts = c.merge(c.read_zip(c.RAW / "archive" / kind / pair / tf / n) for n, s in states.items() if s == "verified")
    return rows, conflicts, states


def v1_rows(symbol, tf):
    import pandas as pd
    d = pd.concat([pd.read_parquet(p) for p in sorted((c.REPO / "data/curated/ohlcv" / symbol / tf).glob("*.parquet"))])
    d = d.sort_values("ingested_at", kind="stable").drop_duplicates("timestamp", keep="last")
    return {int(t.timestamp() * 1000): r for t, r in zip(d.timestamp, d.to_dict("records"))}


def table(head, rows):
    line = lambda r: "| " + " | ".join(str(x) for x in r) + " |"
    return "\n".join([line(head), line(["---"] * len(head))] + [line(r) for r in rows])


def money(x):
    return f"{x:,.2f}"


def request_time(name, log):
    """When the request of a stored file started, in seconds, from the download record."""
    try:
        return datetime.fromisoformat(log[name]["started"]).timestamp()
    except (KeyError, TypeError, ValueError):
        return None


def confirmation(t, first, second, arch, apart, closed):
    """What confirms the candle of the first read: 'both', 'two reads', 'archive' or 'unverified: ...'.
    `apart` is the time between the two requests in seconds; `closed` says both started after the close."""
    r, other, stored = first[t], second.get(t), arch.get(t)
    if stored is not None and stored != r:
        return "unverified: differs from the archive"
    reads = closed and apart is not None and apart >= 60 and other == r
    if stored is not None:
        return "both" if reads else "archive"
    if reads:
        return "two reads"
    return "unverified: " + ("no second read" if other is None or apart is None else "the two reads differ" if other != r
                             else "a request started before the close" if not closed else "requests less than 60 seconds apart")


def a4():
    first, last = (c.ms(d) for d in c.A4_DAYS)
    days, log = c.grid(first, last + 1, c.STEP["1d"]), c.read_log()
    one, _ = rest_rows("a4_read1.json", log)
    two, _ = rest_rows("a4_read2.json", log)
    arch, _, states = archive_rows("BTCUSDT", "1d", log)
    if sorted(one) != days:
        return None
    v1, rows, basis = v1_rows("BTCUSDT", "1d"), [], []
    started = [request_time(f"rest/a4_read{n}.json", log) for n in (1, 2)]
    apart = abs(started[1] - started[0]) if None not in started else None
    problems = [f"{n}: {x}, not used" for n, x in states.items() if x != "verified"]
    for t in days:
        r, day = one[t], c.utc(t)[:10]
        match = all(float(r[a]) == v1[t][b] for a, b in (("open",) * 2, ("high",) * 2, ("low",) * 2, ("close",) * 2, ("base", "volume")))
        inside = r["low"] * r["base"] <= r["quote"] <= r["high"] * r["base"]
        closed = None not in started and min(started) * 1000 >= t + c.STEP["1d"]
        basis.append(confirmation(t, one, two, arch, apart, closed))
        problems += [f"{day}: {n}" for n, ok in (("V1 differs", match), ("quote outside low/high bounds", inside), (basis[-1], not basis[-1].startswith("unverified"))) if not ok]
        rows.append([day, r["base"], repr(v1[t]["volume"]), "yes" if match else "NO", money(r["quote"]),
                     money(r["low"] * r["base"]), money(r["high"] * r["base"]), "yes" if inside else "NO",
                     money(r["close"] * r["base"]), f"{(r['close'] * r['base'] / r['quote'] - 1) * 100:+.3f}%", basis[-1]])
    q = sum(one[t]["quote"] for t in days)
    b = sum(one[t]["base"] for t in days)
    approx = sum(one[t]["close"] * one[t]["base"] for t in days)
    rows += [["Sum", b, "", "", money(q), "", "", "", money(approx), f"{(approx / q - 1) * 100:+.3f}%", ""],
             ["Mean of 7", f"{b / 7:.5f}", "", "", money(q / 7), "", "", "", money(approx / 7), "", ""]]
    text = "# A4 evidence: BTCUSDT, seven complete UTC days\n\n" + table(
        ["UTC day", "Base volume, BTC (position 5)", "V1 `volume`", "V1 equal (OHLC and volume)", "Quote volume, USDT (position 7)",
         "low x base", "high x base", "Inside bounds", "close x base (approximation)", "Approximation error", "Confirmed by"], rows)
    text += ("\n\n**Confirmed: " + str(sum(not x.startswith("unverified") for x in basis)) + " of 7.** "
             + (f"The two requests started {apart:.1f} seconds apart, by the download record. " if apart is not None else "The time between two requests is not known. ")
             + "`two reads`: equal in every field and requested at least 60 seconds apart. `archive`: equal to a Binance archive file "
             "that matches its published checksum. `both`: the two together.\n\n") + table(
        ["1 USDT in USD", "Seven-day mean, USD", "At least USD 50M"],
        [[k, money(q / 7 * Decimal(k)), "pass" if q / 7 * Decimal(k) >= c.FLOOR else "fail"] for k in ("0.95", "1.00", "1.05")])
    return text + "\n\nProblems: " + ("; ".join(problems) or "none") + ".\n", problems


def disagreements(have, live):
    """Candles present in both Binance sources that differ: time, fields, and live over archive in percent."""
    out = []
    for t in sorted(set(have) & set(live)):
        a, b = have[t], live[t]
        fields = [f for f in c.FIELDS if a[f] != b[f]]
        if fields:
            change = lambda f: f"{(Decimal(b[f]) / Decimal(a[f]) - 1) * 100:+.2f}%" if a[f] else "archive has none"
            out.append([c.utc(t), ", ".join(fields), a["trades"], b["trades"], change("base"), change("quote")])
    return out


def a1():
    if not (c.RAW / "archive").is_dir():
        return None
    log = c.read_log()
    summary, holes, notes, unusable, differ_rows = [], [], [], [], []
    btc = {tf: v1_rows("BTCUSDT", tf) for tf in c.STEP}
    for i in c.INTERVALS:
        for tf, step in c.STEP.items():
            arch, bad, states = archive_rows(i["pair"], tf, log)
            daily, _, _ = archive_rows(i["pair"], tf, log, "daily")
            live, live_bad = rest_rows(f"{i['pair']}_{tf}_*.json", log)
            state = lambda t: states.get(f"{i['pair']}-{tf}-{c.utc(t)[:7]}.zip", "not downloaded")
            notes += [f"{i['id']} {tf}: live file not used, {x}" for x in live_bad]
            lo, hi = c.ms(i["first"]), c.ms(i["last"])
            have = {t: r for t, r in arch.items() if lo <= t < hi}
            traded = [t for t, r in have.items() if r["trades"] > 0]
            stop = c.ms(i["end"]) if i["end"] else hi
            expected = c.grid(c.ms(i["listed"]), stop, step)
            missing = set(expected) - set(have)
            extra = sorted(set(have) - set(expected))
            need = {c.utc(t)[:7]: state(t) for t in expected}
            unusable += [[i["id"], tf, m, x] for m, x in need.items() if x != "verified"]
            both = set(have) & set(live)
            found = disagreements(have, live)
            differ, differ_rows = len(found), differ_rows + [[i["id"], tf] + x for x in found]
            summary.append([i["id"], tf, i["listed"], i["end"] or f"still trading at {c.utc(hi)}",
                            c.utc(min(traded)) if traded else "none", c.utc(max(traded)) if traded else "none",
                            f"{sum(x == 'verified' for x in need.values())} of {len(need)}", len(expected), len(expected) - len(missing), len(missing), len(c.stretches(missing, step)),
                            sum(have[t]["trades"] == 0 for t in have), len(extra), f"{len(both)} / {differ}"])
            for a, b, n in c.stretches(missing, step):
                span = range(a, b + 1, step)
                in_btc = sum(t in btc[tf] for t in span)
                holes.append([i["id"], tf, c.utc(a), c.utc(b + step), n, ", ".join(sorted({state(t) for t in span})), sum(t in daily for t in span), sum(t in live for t in span),
                              "BTCUSDT also missing" if in_btc == 0 else "only this pair" if in_btc == n else "partly"])
            if i["end"]:
                t = expected[-1]
                notes.append(f"{i['id']} {tf}: trading stopped inside the candle that opens {c.utc(t)}, "
                             + (f"present with {have[t]['trades']} trades and marked partial" if t in have else "absent"))
            if extra:
                notes.append(f"{i['id']} {tf}: candles outside the notice times: " + ", ".join(
                    f"{c.utc(a)} to {c.utc(b)} ({n}, {sum(have[t]['trades'] for t in range(a, b + 1, step))} trades)" for a, b, n in c.stretches(extra, step)))
            if bad:
                notes.append(f"{i['id']} {tf}: {len(bad)} archive candles with two different copies")
    gaps = []
    for old, new in (("LUNA-old", "LUNA-2.0"), ("FTT-1", "FTT-2")):
        a, b = (next(i for i in c.INTERVALS if i["id"] == x) for x in (old, new))
        for tf, step in c.STEP.items():
            arch, _, _ = archive_rows(a["pair"], tf, log)
            hole = c.grid(c.ms(a["end"]), c.ms(b["listed"]), step)[1:]
            hole = [t for t in hole if t + step <= c.ms(b["listed"])]
            gaps.append([f"{old} to {new}", tf, a["end"], b["listed"], len(hole), sum(t in arch and arch[t]["trades"] > 0 for t in hole)])
    text = "# A1 evidence: five withdrawals, by listing interval\n\n"
    if unusable:
        text += (f"**INCOMPLETE: {len(unusable)} monthly files are not evidence.** Their candles are counted as missing here, "
                 "which says nothing about whether Binance has them.\n\n")
    text += table(
        ["Interval", "Candle", "Listed, notice UTC", "Trading ended, notice UTC", "First candle with trades", "Last candle with trades",
         "Verified monthly files", "Expected", "Verified candles", "Missing", "Missing stretches", "Zero-trade candles", "Outside notice times", "In both sources / different"], summary)
    text += ("\n\nExpected is counted from the notice times alone: every UTC candle that overlaps the listing. "
             "Verified candles come only from monthly archive files that match Binance's published checksum. The last column compares them with the live endpoint.\n\n"
             "## Every missing stretch\n\n") + (table(
        ["Interval", "Candle", "Missing from", "Until", "Candles", "Monthly file", "In verified daily archive", "In live endpoint", "Same time in BTCUSDT (V1)"], holes) if holes else "None.")
    prices, volume = {"open", "high", "low", "close"}, {"base", "quote", "trades"}
    by = lambda names: [r for r in differ_rows if names & set(r[3].split(", "))]
    text += (f"\n\n## Candles where the archive and the live endpoint differ\n\nVolume or trades: {len(by(volume))} candles, on "
             f"{len({r[2][:10] for r in by(volume)})} dates. Prices: {len(by(prices))} candles. Both sources are kept; which one is "
             "historically right is not established.\n\n") + (table(
        ["Interval", "Candle", "Opens", "Fields that differ", "Trades, archive", "Trades, live", "Base volume, live over archive", "Quote volume, live over archive"],
        differ_rows) if differ_rows else "None.")
    text += "\n\n## Monthly files that are not evidence\n\n" + (table(["Interval", "Candle", "Month", "State"], unusable) if unusable else "None.")
    text += "\n\n## Time between two listings, never joined\n\n" + table(
        ["Between", "Candle", "From", "To", "Whole candles without a listing", "Of those, with trades"], gaps)
    text += "\n\n## Notes\n\n" + ("\n".join(f"- {n}" for n in notes) or "None.") + "\n\n## Identity and sources\n\n" + table(
        ["Interval", "Pair", "Asset", "Listing source", "End source"],
        [[i["id"], i["pair"], i["asset"], f"[source]({i['listed_source']})", f"[source]({i['end_source']})" if i["end_source"] else "—"] for i in c.INTERVALS])
    return text + "\n", summary


# --- A3 ---------------------------------------------------------------------------------
# Two separate questions. Counting: does the asset take one of the 20 altcoin places? Eligibility:
# does it pass the filters? A place is never refilled because its asset fails a filter.
#
# Dated evidence that the ranking does not contain is written by hand, per CoinMarketCap id, in
# data/raw/v2_stage_a/derived/a3_evidence.json (outside Git, because it names ranked assets):
#   {"<id>": {"pair":  [{"pair": "XYZUSDT" or null, "valid_from": day, "valid_to": day or null, "source": url, "dated": day}, ...],
#             "class": {"value": one of CLASSES, "valid_from": day, "valid_to": day or null, "source": url, "dated": day},
#             "checks": {"delisting notice": {"result": "pass" or "fail", "source": url, "dated": day}}}}
# `pair` has one entry per known listing; a null pair states that the project had none in that period.
# `dated` is the publication date; `valid_from` and `valid_to` are the period the source speaks about.
# Without `valid_to`, the source proves the fact only up to its publication. Days start at 00:00 UTC.
#
# Two rules are PROPOSED and applied only to a second, separate result (`proposed`), never to the strict one.
# ChatGPT asked to correct both on 2026-12-27:
#   P-A  a listing notice and daily candles with trades, without one missing day, from the listing to the
#        cut-off, prove that the pair still belonged to the project. Every known interval counts: a
#        withdrawal after that listing, a period without pair or a change of pair stops it, and only a
#        later, dated relisting starts it again.
#   P-B  a source published later that describes the asset's design ("design": true) gives its class only
#        if it states since when ("valid_from"), on or before the ranking day, and CoinMarketCap had
#        already added the asset.
# P-C, absence from missing candles or an unknown ticker, was rejected by ChatGPT and removed: a ticker
# without candles says nothing about the project. Absence needs a dated source that covers the cut-off.
REMOVED = ("stablecoin", "wrapped", "tokenised asset (O-5)")
CLASSES = REMOVED + ("crypto asset",)
# An unknown tag proves nothing. The real answer of 2026-12-27 carries tags of the day of the request,
# not of the ranking: they name an SEC-CFTC taxonomy of March 2026. So tags count only if the asset is
# stamped with the ranking day; otherwise they are a hint and decide nothing.
TAGS = {"stablecoin": "stablecoin", "wrapped-tokens": "wrapped", "tokenized-gold": "tokenised asset (O-5)",
        "tokenized-stock": "tokenised asset (O-5)", "tokenized-commodities": "tokenised asset (O-5)",
        "mineable": "crypto asset", "layer-1": "crypto asset", "layer-2": "crypto asset",
        "smart-contracts": "crypto asset", "memes": "crypto asset"}
DOUBT = ("wrapped", "staked", "staking-derivative", "tokenized", "pegged", "bridged", "stable")
CORE = {("BTC", "Bitcoin"), ("ETH", "Ethereum")}
CORE_SOURCE = dict(source="V2_DECISION_LOG.md, D1", dated="2026-12-26", valid_from="2017-08-17", valid_to=None)
MANUAL = ("spread 0.5%", "spread 1% over 24h", "delisting notice", "regulatory notice",
          "withdrawals or trading frozen", "supply concentration")
PLACES = 20


def is_dated(e):
    try:
        return bool(e and e.get("source")) and c.ms(e["dated"]) > 0
    except (KeyError, TypeError, ValueError):
        return False


def period(e):
    """(start, end) in milliseconds that a dated source proves, or None if it does not say since when."""
    try:
        if not is_dated(e):
            return None
        start, end = c.ms(e["valid_from"]), c.ms(e.get("valid_to") or e["dated"])
        return (start, end) if start <= end else None
    except (KeyError, TypeError, ValueError):
        return None


def opening(e):
    """Start in milliseconds of a listing with a dated notice and no known end, else None."""
    try:
        return c.ms(e["valid_from"]) if is_dated(e) and not e.get("valid_to") else None
    except (KeyError, TypeError, ValueError):
        return None


def still_listed(entries, cut):
    """P-A: the one listing that nothing dated has closed before the cut-off, as (start, entry), or None."""
    try:
        dated = [e for e in entries if is_dated(e)]
        ends = [(e["pair"], c.ms(e["valid_to"])) for e in dated if e.get("pair") and e.get("valid_to")]
        ends += [(None, c.ms(e["valid_from"])) for e in dated if "pair" in e and e["pair"] is None and e.get("valid_from")]
        opened = [(opening(e), e) for e in dated if e.get("pair") and opening(e) is not None and opening(e) < cut]
    except (KeyError, TypeError, ValueError):
        return None                                  # an interval that cannot be read is not ignored
    left = [(start, e) for start, e in opened if not any(pair in (e["pair"], None) and start < end < cut for pair, end in ends)]
    if len({e["pair"] for _, e in left}) != 1:
        return None                                  # none, or a change of pair without a dated end
    return max(left, key=lambda x: x[0])


def designed(asset, note, day):
    """P-B: the source describes the design and says that it was so on or before the ranking day."""
    try:
        return bool(note.get("design") and c.ms(note["valid_from"]) <= c.ms(day) and not note.get("valid_to")
                    and "" < str(asset.get("date_added") or "")[:10] <= day)
    except (KeyError, TypeError, ValueError):
        return False


def covers(e, cut):
    p = period(e)
    return p is not None and p[0] < cut <= p[1]


def cite(e):
    return (f"{e['source']}, published {e['dated']}, effective {e.get('valid_from') or 'not stated'} to "
            f"{e.get('valid_to') or 'publication'}")


def classify(asset, note, day, cut, proposed=None):
    """(class or 'unverified', evidence). Missing, unknown or contradictory evidence is unverified,
    and so is a source, earlier or later, whose stated period does not reach the cut-off."""
    tags = [t if isinstance(t, str) else (t or {}).get("slug", "") for t in asset.get("tags") or []]
    stamp = str(asset.get("last_updated") or "")[:10]
    known = {TAGS[t] for t in tags if t in TAGS} if stamp == day else set()
    removed = known & set(REMOVED)
    found = removed or known
    usable = is_dated(note) and note.get("value") in CLASSES
    by_design = proposed and usable and designed(asset, note, day)
    if usable and (covers(note, cut) or by_design):
        if found and note["value"] not in found:
            return "unverified", f"tags say {', '.join(sorted(found))}, but {note['value']}: {cite(note)}"
        return note["value"], cite(note) + ("" if covers(note, cut) else ", by P-B")
    if len(found) == 1 and (removed or not any(d in t for t in tags for d in DOUBT)):
        return found.pop(), f"tags of the ranking of {day}: {', '.join(t for t in tags if t in TAGS)}"
    if usable:
        return "unverified", f"does not cover the cut-off: {cite(note)}"
    if tags and stamp != day:
        return "unverified", f"tags are of {stamp or 'an unknown day'}, not of the cut-off"
    return "unverified", "no tags in the ranking" if not tags else "tags do not settle the class"


def locate(asset, note, candles, cut, proposed=None):
    """Binance pair of this project at the cut-off: ('present'|'absent'|'unverified', reason, candle state).

    The project behind a pair needs a dated source for the cut-off. A ticker or a price that matches
    never gives it. A listing that ended proves its end, not what came later: 'absent' needs a source
    that states the absence at the cut-off."""
    known = [e for e in c.listings(note) if "pair" in e and period(e)]
    now, by = [e for e in known if covers(e, cut)], ""
    if proposed and not now:
        found = still_listed(c.listings(note), cut)  # a notice may be published before the pair opens
        if found and proposed["unbroken"](found[1]["pair"], found[0], cut):
            now, by = [found[1]], ", by P-A"
    if not now:
        guess = asset["symbol"] + "USDT"
        state, rows, _ = candles(guess)
        why = ("known periods do not reach the cut-off, later status not established: " + "; ".join(f"{e['pair'] or 'no pair'}, {cite(e)}" for e in known)
               if known else "no dated evidence of the project's pair")
        return "unverified", f"{why}; {guess}: {state}" + (", similar price, not proof" if close_to(asset, rows, cut) else ""), None
    if len({e["pair"] for e in now}) > 1:
        return "unverified", "sources disagree at the cut-off: " + "; ".join(f"{e['pair'] or 'no pair'}, {cite(e)}" for e in now), None
    e = now[0]
    if e["pair"] is None:
        return "absent", f"no USDT pair: {cite(e)}", None
    state, rows, first = candles(e["pair"])
    last = cut - c.STEP["1d"]
    if state != "ok":
        return "unverified", f"{e['pair']} identified by {cite(e)}, but its candles are {state}", None
    if last not in rows or not rows[last]["trades"]:
        return "unverified", f"{e['pair']}: no trades on the cut-off day", None
    if not close_to(asset, rows, cut):
        return "unverified", f"{e['pair']}: price differs by more than 5% from the ranking, identity in doubt", None
    return "present", f"{e['pair']}: {cite(e)}{by}", (rows, None if first is None else max(first, opening(e) or period(e)[0]))


def close_to(asset, rows, cut):
    last = rows.get(cut - c.STEP["1d"])
    return bool(last) and abs(last["close"] / Decimal(str(asset["quote"]["USD"]["price"])) - 1) <= Decimal("0.05")


def filters(found, kind, note, cut):
    """Eligibility only. Candle filters need a confirmed pair; the rest need evidence dated by the cut-off."""
    checks = {"class known": "pass" if kind != "unverified" else "unverified", "pair confirmed": "pass" if found else "unverified",
              "volume": "unverified", "12 months": "unverified"}
    mean = None
    if found:
        rows, first = found
        days = c.grid(c.ms(c.REVIEW["first"]), cut, c.STEP["1d"])
        if all(t in rows for t in days):
            mean = sum(rows[t]["quote"] for t in days) / len(days)
            checks["volume"] = "pass" if mean >= c.FLOOR else "fail"
        if first is not None:
            checks["12 months"] = "pass" if first <= c.ms(c.REVIEW["history"]) else "fail"
    for name in MANUAL:
        e = (note or {}).get(name)
        ok = is_dated(e) and c.ms(e["dated"]) < cut and e.get("result") in ("pass", "fail")
        checks[name] = e["result"] if ok else "unverified"
    v = set(checks.values())
    return checks, mean, "excluded" if "fail" in v else "unverified" if "unverified" in v else "fully eligible"


def review(assets, evidence, candles, proposed=None):
    """One row per ranked asset. O-1 to O-5 are proposals. candles(pair) gives (state, rows, first).

    With `sure` places taken for certain and `maybe` in doubt before it, an asset takes a place
    between sure+1 and sure+maybe+1. It is inside for certain only if the highest still fits."""
    cut = c.ms(c.REVIEW["last"]) + c.STEP["1d"]
    by_rank, rows, sure, maybe = {a["cmc_rank"]: a for a in assets}, [], 0, 0
    for rank in range(1, max(by_rank) + 1):
        a = by_rank.get(rank)
        core = a is not None and (a["symbol"], a["name"]) in CORE
        if sure >= PLACES and not core:
            continue
        r = dict(rank=rank, id=a and a.get("id"), symbol=a and a["symbol"], name=a and a["name"], position=None)
        found = None
        if a is None:
            kind, counting, r["why"] = "unverified", "uncertain", ["this rank is missing from the response"]
        else:
            note = dict(evidence.get(str(a.get("id"))) or {})
            if core:
                note["class"] = dict(CORE_SOURCE, value="crypto asset")
                note["pair"] = dict(CORE_SOURCE, pair=a["symbol"] + "USDT")
            kind, why = classify(a, note.get("class"), c.REVIEW["ranking"], cut, proposed)
            where, reason, found = ("not checked", "class already removes it", None) if kind in REMOVED else locate(a, note.get("pair"), candles, cut, proposed)
            counting = ("core" if core else "not counted" if kind in REMOVED or where == "absent"
                        else "counted" if kind == "crypto asset" and where == "present" else "uncertain")
            r.update(pair_state=where, why=[why, reason])
        r.update({"class": kind, "counting": counting})
        if counting in ("counted", "uncertain"):
            low, high = sure + 1, sure + maybe + 1
            r["position"] = (low, high)
            r["membership"] = "in" if counting == "counted" and high <= PLACES else "uncertain"
            sure, maybe = sure + (counting == "counted"), maybe + (counting == "uncertain")
        else:
            r["membership"] = "core" if core else "out"
        if a is not None and r["membership"] != "out":
            r["checks"], r["mean"], r["eligibility"] = filters(found, kind, note.get("checks"), cut)
            r["changes_at_95_105"] = r["mean"] is not None and len({r["mean"] * Decimal(k) >= c.FLOOR for k in ("0.95", "1", "1.05")}) > 1
        rows.append(r)
    fixed = [r["position"][0] for r in rows if r["counting"] == "counted" and r["position"][0] == r["position"][1] <= PLACES]
    members = sum(r["membership"] == "in" for r in rows)
    return rows, dict(members=members, uncertain_members=sum(r["membership"] == "uncertain" for r in rows),
                      open_places=PLACES - members, fixed_positions=fixed,
                      uncertain_positions=[p for p in range(1, PLACES + 1) if p not in fixed])


def pair_candles(log):
    """Seven daily rows of a pair from the live endpoint or, failing that, the verified archive."""
    lo, hi = c.ms(c.REVIEW["first"]), c.ms(c.REVIEW["last"])

    def candles(pair):
        state, rows = c.candle_state(c.RAW / "rest" / "a3" / f"{pair}_week.json", log)
        _, first = c.candle_state(c.RAW / "rest" / "a3" / f"{pair}_first.json", log)
        week = dict(rows)
        if state != "ok":
            week = {t: r for t, r in archive_rows(pair, "1d", log)[0].items() if lo <= t <= hi}
            state = "ok" if week else state
        return state, week, first[0][0] if first else None
    return candles


def pair_history(log):
    """What P-A needs: is the daily series unbroken."""
    def unbroken(pair, start, cut):
        files = sorted((c.RAW / "rest" / "a3").glob(f"{pair}_days_*.json"))
        states = [c.candle_state(p, log) for p in files]
        rows = {t: r for _, page in states for t, r in page}
        return bool(files) and all(s == "ok" for s, _ in states) and all(
            t in rows and rows[t]["trades"] > 0 for t in c.grid(start, cut, c.STEP["1d"]))
    return dict(unbroken=unbroken)


def a3():
    log, path = c.read_log(), c.RAW / "coinmarketcap" / f"listings_{c.REVIEW['ranking']}.json"
    if path.relative_to(c.RAW).as_posix() not in log:
        return None
    entry = log[path.relative_to(c.RAW).as_posix()]
    outcome, detail, data = c.ranking_file(path, log)
    if outcome != "ok":
        text = (f"# A3 attempt: {outcome}\n\n**A3 stays open.** Requested ranking: {c.REVIEW['ranking']}. {detail}. "
                f"Received {entry['received']}. SHA-256 `{entry['sha256']}`.\n\n")
        text += ("The provider states a plan limit. It supports the limitation route only together with dated evidence that the key "
                 "is on the free Basic plan; the auditors decide.\n" if outcome == "explicit plan restriction" else
                 "This answer does not show a limit of the free plan.\n")
        return text, outcome
    notes = c.RAW / "derived" / "a3_evidence.json"
    evidence = json.loads(notes.read_text()) if notes.is_file() else {}
    rows, total = review(data, evidence, pair_candles(log))
    rows2, total2 = review(data, evidence, pair_candles(log), pair_history(log))
    private = c.RAW / "derived" / f"review_{c.REVIEW['ranking']}.json"
    private.parent.mkdir(exist_ok=True)
    private.write_text(json.dumps(dict(summary=total, rows=rows, proposed=dict(summary=total2, rows=rows2)), default=str, indent=1))
    kept = [r for r in rows if "checks" in r]
    count = lambda f, group=rows: sum(1 for r in group if f(r))
    same_day = count(lambda a: str(a.get("last_updated") or "").startswith(c.REVIEW["ranking"]), data)
    source, cut = pair_candles(log), c.ms(c.REVIEW["last"]) + c.STEP["1d"]
    closes = [(a, source(a["symbol"] + "USDT")[1]) for a in data]
    closes = [(a, week) for a, week in closes if cut - c.STEP["1d"] in week]
    today = count(lambda a: classify(dict(a, last_updated=c.REVIEW["ranking"]), None, c.REVIEW["ranking"], cut)[0] in REMOVED, data)
    plain = lambda x: ", ".join(map(str, x)) or "none"
    text = ("# A3 evidence: counts only\n\nReview of 2026-01-05, ranking of 2026-01-04. O-1 to O-5 are applied as proposals; none is decided. "
            "The asset table stays outside Git until CoinMarketCap answers on retention.\n\n" + table(["Quantity", "Value"], [
                ["Assets in the snapshot", len(data)], ["Of those, with tags stamped on the ranking day", same_day],
                ["Prices within 5% of Binance's close of the ranking day, same ticker", f"{count(lambda x: close_to(x[0], x[1], cut), closes)} of {len(closes)}"],
                ["Assets that today's tags would remove, a hint only", today], ["Received", entry["received"]],
                ["Altcoins certainly in the 20", total["members"]], ["Altcoins whose place is uncertain", total["uncertain_members"]],
                ["Places not settled, of 20", total["open_places"]],
                ["Positions settled exactly", plain(total["fixed_positions"])], ["Positions not settled exactly", plain(total["uncertain_positions"])],
                ["Not counted, with evidence", count(lambda r: r["counting"] == "not counted")],
                ["Fully eligible", count(lambda r: r["eligibility"] == "fully eligible", kept)],
                ["Eligibility unverified", count(lambda r: r["eligibility"] == "unverified", kept)],
                ["Excluded by a failed filter", count(lambda r: r["eligibility"] == "excluded", kept)],
                ["Volume result changes with USDT at 0.95 or 1.05", count(lambda r: r["changes_at_95_105"], kept)],
                ["Assets inactive today that the snapshot keeps", "unanswered; the single ranking request does not show it"],
                ["SHA-256 of the raw snapshot", f"`{entry['sha256']}`"], ["SHA-256 of the private table", f"`{c.sha256(private)}`"]]) +
            "\n\n## With the two proposed rules, corrected and not approved\n\nThe table above is strict. This one applies P-A and P-B as corrected after the audit of 2026-12-27, described in `analyze.py`. P-C was rejected and is no longer applied.\n\n" +
            table(["Quantity", "Strict", "Proposed"], [
                ["Altcoins certainly in the 20", total["members"], total2["members"]],
                ["Altcoins whose place is uncertain", total["uncertain_members"], total2["uncertain_members"]],
                ["Positions settled exactly", len(total["fixed_positions"]), len(total2["fixed_positions"])],
                ["Not counted, with evidence", *(count(lambda r: r["counting"] == "not counted", x) for x in (rows, rows2))],
                *[[f"{n}: pass / fail / unverified, altcoins in the 20", *(" / ".join(str(count(lambda r: r["membership"] == "in" and r["checks"][n] == s, x))
                   for s in ("pass", "fail", "unverified")) for x in (rows, rows2))] for n in ("volume", "12 months")],
                ["Altcoins in the 20 excluded by a failed filter", *(count(lambda r: r["membership"] == "in" and r["eligibility"] == "excluded", x) for x in (rows, rows2))],
                ["Altcoins in the 20 whose volume result changes with USDT at 0.95 or 1.05", *(count(lambda r: r["membership"] == "in" and r["changes_at_95_105"], x) for x in (rows, rows2))]]) +
            "\n\nCounting and eligibility are separate: a failed filter never frees a place.\n\n" + table(["Filter", "Pass", "Fail", "Unverified"],
                [[n] + [count(lambda r: r["checks"][n] == s, kept) for s in ("pass", "fail", "unverified")] for n in kept[0]["checks"]] if kept else []) + "\n")
    return text, rows


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for name, run in (("A4", a4), ("A1", a1), ("A3", a3)):
        result = run()
        if result is None:
            print(f"{name}: raw data missing or incomplete, nothing written")
            continue
        (OUT / f"{name}.md").write_text(result[0])
        print(f"{name}: wrote {(OUT / f'{name}.md').relative_to(c.REPO)}")
    sys.exit(0)
