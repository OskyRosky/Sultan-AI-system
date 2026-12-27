"""V2.1 Stage A: read what collect.py stored and write the evidence tables.

  python3 -B "V2/02 Data Platform/stage_a/analyze.py"

Makes no request. A1 and A4 go to stage_a/evidence/ (public Binance data). A3 goes to
data/raw/v2_stage_a/derived/, outside Git, because it is derived from CoinMarketCap; only
counts reach stage_a/evidence/. V1 files are read, never written; that needs pandas and pyarrow.
Computes coverage, volume and identity only: no signal, hit, miss or return.
"""
import hashlib
import json
import sys
from decimal import Decimal
from pathlib import Path

import common as c

OUT = Path(__file__).resolve().parent / "evidence"


def rest_rows(pattern):
    out = []
    for p in sorted((c.RAW / "rest").glob(pattern)):
        body = json.loads(p.read_text())
        if isinstance(body, list):                    # an error body is a JSON object
            out.append([c.parse_row(r) for r in body])
    return c.merge(out)


def archive_rows(pair, tf, kind="monthly"):
    folder = c.RAW / "archive" / kind / pair / tf
    zips = [p for p in sorted(folder.glob("*.zip")) if p.read_bytes()[:2] == b"PK"]   # a 404 body is XML
    return c.merge(c.read_zip(p) for p in zips)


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


def a4():
    first, last = (c.ms(d) for d in c.A4_DAYS)
    days = c.grid(first, last + 1, c.STEP["1d"])
    one, _ = rest_rows("a4_read1.json")
    two, _ = rest_rows("a4_read2.json")
    arch, _ = archive_rows("BTCUSDT", "1d")
    if sorted(one) != days:
        return None
    v1, rows, problems = v1_rows("BTCUSDT", "1d"), [], []
    for t in days:
        r, day = one[t], c.utc(t)[:10]
        match = all(float(r[a]) == v1[t][b] for a, b in (("open",) * 2, ("high",) * 2, ("low",) * 2, ("close",) * 2, ("base", "volume")))
        inside = r["low"] * r["base"] <= r["quote"] <= r["high"] * r["base"]
        final = two.get(t) == r and arch.get(t) == r
        problems += [f"{day}: {n}" for n, ok in (("V1 differs", match), ("quote outside low/high bounds", inside), ("not final", final)) if not ok]
        rows.append([day, r["base"], repr(v1[t]["volume"]), "yes" if match else "NO", money(r["quote"]),
                     money(r["low"] * r["base"]), money(r["high"] * r["base"]), "yes" if inside else "NO",
                     money(r["close"] * r["base"]), f"{(r['close'] * r['base'] / r['quote'] - 1) * 100:+.3f}%", "yes" if final else "NO"])
    q = sum(one[t]["quote"] for t in days)
    b = sum(one[t]["base"] for t in days)
    approx = sum(one[t]["close"] * one[t]["base"] for t in days)
    rows += [["Sum", b, "", "", money(q), "", "", "", money(approx), f"{(approx / q - 1) * 100:+.3f}%", ""],
             ["Mean of 7", f"{b / 7:.5f}", "", "", money(q / 7), "", "", "", money(approx / 7), "", ""]]
    text = "# A4 evidence: BTCUSDT, seven complete UTC days\n\n" + table(
        ["UTC day", "Base volume, BTC (position 5)", "V1 `volume`", "V1 equal (OHLC and volume)", "Quote volume, USDT (position 7)",
         "low x base", "high x base", "Inside bounds", "close x base (approximation)", "Approximation error", "Final"], rows)
    text += "\n\nFinal: two live reads at least 60 seconds apart and the published archive file agree on every field.\n\n" + table(
        ["1 USDT in USD", "Seven-day mean, USD", "At least USD 50M"],
        [[k, money(q / 7 * Decimal(k)), "pass" if q / 7 * Decimal(k) >= c.FLOOR else "fail"] for k in ("0.95", "1.00", "1.05")])
    return text + "\n\nProblems: " + ("; ".join(problems) or "none") + ".\n", problems


def a1():
    if not (c.RAW / "archive").is_dir():
        return None
    summary, holes, notes = [], [], []
    btc = {tf: v1_rows("BTCUSDT", tf) for tf in c.STEP}
    for i in c.INTERVALS:
        for tf, step in c.STEP.items():
            arch, bad = archive_rows(i["pair"], tf)
            daily, _ = archive_rows(i["pair"], tf, "daily")
            live, _ = rest_rows(f"{i['pair']}_{tf}_*.json")
            if not arch:
                return None
            lo = c.ms(i["first"])
            hi = c.ms(i["last"]) if i["last"] else max(arch) + step
            have = {t: r for t, r in arch.items() if lo <= t < hi}
            traded = [t for t, r in have.items() if r["trades"] > 0]
            stop = c.ms(i["end"]) if i["end"] else hi
            expected = c.grid(c.ms(i["listed"]), stop, step)
            missing = set(expected) - set(have)
            extra = sorted(set(have) - set(expected))
            both = set(have) & set(live)
            differ = sum(have[t] != live[t] for t in both)
            summary.append([i["id"], tf, i["listed"], i["end"] or f"still trading at {c.utc(hi)}",
                            c.utc(min(traded)) if traded else "none", c.utc(max(traded)) if traded else "none",
                            len(expected), len(expected) - len(missing), len(missing), len(c.stretches(missing, step)),
                            sum(have[t]["trades"] == 0 for t in have), len(extra), f"{len(both)} / {differ}"])
            for a, b, n in c.stretches(missing, step):
                span = range(a, b + 1, step)
                in_btc = sum(t in btc[tf] for t in span)
                holes.append([i["id"], tf, c.utc(a), c.utc(b + step), n, sum(t in daily for t in span), sum(t in live for t in span),
                              "exchange-wide: BTCUSDT also missing" if in_btc == 0 else "only this pair" if in_btc == n else "partly"])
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
            arch, _ = archive_rows(a["pair"], tf)
            hole = c.grid(c.ms(a["end"]), c.ms(b["listed"]), step)[1:]
            hole = [t for t in hole if t + step <= c.ms(b["listed"])]
            gaps.append([f"{old} to {new}", tf, a["end"], b["listed"], len(hole), sum(t in arch and arch[t]["trades"] > 0 for t in hole)])
    text = "# A1 evidence: five withdrawals, by listing interval\n\n" + table(
        ["Interval", "Candle", "Listed, notice UTC", "Trading ended, notice UTC", "First candle with trades", "Last candle with trades",
         "Expected", "Obtained", "Missing", "Missing stretches", "Zero-trade candles", "Outside notice times", "In both sources / different"], summary)
    text += ("\n\nExpected is counted from the notice times alone: every UTC candle that overlaps the listing. "
             "Obtained comes from Binance's monthly archive files. The last column compares them with the live endpoint.\n\n"
             "## Every missing stretch\n\n") + (table(
        ["Interval", "Candle", "Missing from", "Until", "Candles", "In daily archive", "In live endpoint", "Same time in BTCUSDT (V1)"], holes) if holes else "None.")
    text += "\n\n## Time between two listings, never joined\n\n" + table(
        ["Between", "Candle", "From", "To", "Whole candles without a listing", "Of those, with trades"], gaps)
    text += "\n\n## Notes\n\n" + ("\n".join(f"- {n}" for n in notes) or "None.") + "\n\n## Identity and sources\n\n" + table(
        ["Interval", "Pair", "Asset", "Listing source", "End source"],
        [[i["id"], i["pair"], i["asset"], f"[source]({i['listed_source']})", f"[source]({i['end_source']})" if i["end_source"] else "—"] for i in c.INTERVALS])
    return text + "\n", summary


CLASS = [("stablecoin", ("stablecoin",)), ("wrapped", ("wrapped-tokens",)),
         ("tokenised asset (O-5)", ("tokenized-gold", "tokenized-stock", "tokenized-commodities", "tokenized-treasury", "tokenized-assets"))]
DOUBT = ("wrapped", "staked", "staking-derivative", "tokenized", "pegged", "bridged")


def classify(tags):
    tags = [t if isinstance(t, str) else t.get("slug", "") for t in tags or []]
    for name, known in CLASS:
        if set(tags) & set(known):
            return name
    return "unclear" if any(d in t for t in tags for d in DOUBT) else "crypto asset"


def review(assets, pair_data):
    """O-1 to O-5 as proposals. pair_data(symbol) gives (first candle, seven daily rows)."""
    rows, places = [], 0
    days = c.grid(c.ms(c.REVIEW["first"]), c.ms(c.REVIEW["last"]) + 1, c.STEP["1d"])
    for a in sorted(assets, key=lambda x: x["cmc_rank"]):
        core, kind = a["symbol"] in ("BTC", "ETH"), classify(a.get("tags"))
        first, week = pair_data(a["symbol"])
        r = dict(rank=a["cmc_rank"], symbol=a["symbol"], name=a["name"], kind=kind)
        last_close = week.get(days[-1], {}).get("close")
        price = Decimal(str(a["quote"]["USD"]["price"]))
        listed = bool(week)
        same = listed and last_close and abs(last_close / price - 1) <= Decimal("0.05")
        if not core and kind not in ("crypto asset", "unclear"):
            r["result"] = f"removed before counting: {kind}"
        elif not listed:
            r["result"] = "removed before counting: no Binance USDT candles in the window"
        elif not core and places == 20:
            break
        else:
            places += not core
            full = all(t in week for t in days)
            mean = sum(week[t]["quote"] for t in days) / 7 if full else None
            checks = {"class": "unverified" if kind == "unclear" else "pass",
                      "same asset, price within 5%": "pass" if same else "unverified",
                      "volume": "unverified" if mean is None else "pass" if mean >= c.FLOOR else "fail",
                      "12 months": "unverified" if first is None else "pass" if first <= c.ms(c.REVIEW["history"]) else "fail"}
            checks.update({k: "unverified" for k in ("spread 0.5%", "spread 1% over 24h", "delisting notice",
                                                     "regulatory notice", "withdrawals or trading frozen", "supply concentration")})
            r.update(checks=checks, mean=mean, changes_at_95_105=mean is not None and len({mean * Decimal(k) >= c.FLOOR for k in ("0.95", "1", "1.05")}) > 1)
            v = set(checks.values())
            r["result"] = "excluded" if "fail" in v else "unverified" if "unverified" in v else "fully eligible"
        rows.append(r)
    return rows, places


def a3():
    path = c.RAW / "coinmarketcap" / f"listings_{c.REVIEW['ranking']}.json"
    if not path.is_file():
        return None
    body = json.loads(path.read_text())
    status = body.get("status", {})
    if not body.get("data"):
        return (f"# A3 evidence\n\nThe free plan did not return the ranking. error_code {status.get('error_code')}, "
                f"message: {status.get('error_message')}. Received {status.get('timestamp')}.\n"), None

    def pair_data(symbol):
        first, _ = rest_rows(f"a3/{symbol}USDT_first.json")
        week, _ = rest_rows(f"a3/{symbol}USDT_week.json")
        if not week:
            lo, hi = c.ms(c.REVIEW["first"]), c.ms(c.REVIEW["last"])
            week = {t: r for t, r in archive_rows(symbol + "USDT", "1d")[0].items() if lo <= t <= hi}
        return min(first, default=None), week
    rows, places = review(body["data"], pair_data)
    kept = [r for r in rows if "checks" in r]
    private = c.RAW / "derived" / f"review_{c.REVIEW['ranking']}.json"
    private.parent.mkdir(exist_ok=True)
    private.write_text(json.dumps(rows, default=str, indent=1))
    map_path = c.RAW / "coinmarketcap" / "map_inactive.json"
    inactive = {x["id"] for x in (json.loads(map_path.read_text()).get("data") or [])} if map_path.is_file() else set()
    count = lambda f: sum(1 for r in kept if f(r))
    names = list(kept[0]["checks"])
    text = ("# A3 evidence: counts only\n\nReview of 2026-01-05, ranking of 2026-01-04. O-1 to O-5 are applied as proposals; none is decided. "
            "The asset table stays outside Git until CoinMarketCap answers on retention.\n\n" + table(["Quantity", "Value"], [
                ["Assets in the snapshot", len(body["data"])], ["Credits used", status.get("credit_count")],
                ["Received", status.get("timestamp")], ["Altcoin places filled, of 20", places],
                ["Removed before counting", len(rows) - len(kept)],
                ["Fully eligible", count(lambda r: r["result"] == "fully eligible")], ["Unverified", count(lambda r: r["result"] == "unverified")],
                ["Excluded", count(lambda r: r["result"] == "excluded")],
                ["Volume result changes with USDT at 0.95 or 1.05", count(lambda r: r["changes_at_95_105"])],
                ["Snapshot assets that CoinMarketCap lists as inactive today", sum(x["id"] in inactive for x in body["data"])],
                ["SHA-256 of the raw snapshot", f"`{hashlib.sha256(path.read_bytes()).hexdigest()}`"],
                ["SHA-256 of the private table", f"`{hashlib.sha256(private.read_bytes()).hexdigest()}`"]]) +
            "\n\n" + table(["Filter", "Pass", "Fail", "Unverified"],
                           [[n] + [count(lambda r: r["checks"][n] == s) for s in ("pass", "fail", "unverified")] for n in names]) + "\n")
    return text, rows


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for name, run in (("A4", a4), ("A1", a1), ("A3", a3)):
        result = run()
        if result is None:
            print(f"{name}: raw data not present, nothing written")
            continue
        (OUT / f"{name}.md").write_text(result[0])
        print(f"{name}: wrote {(OUT / f'{name}.md').relative_to(c.REPO)}")
    sys.exit(0)
