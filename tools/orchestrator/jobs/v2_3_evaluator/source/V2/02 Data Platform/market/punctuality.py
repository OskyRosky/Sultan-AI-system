"""Shared market data: the seven-day test. Did every candle arrive on time?

  poetry run python "V2/02 Data Platform/market/punctuality.py"

It only reads the database, so it can be run at any moment. Rule approved by the owner on
2026-12-27, for a Mac that is off from 21:00 to 7:00 Costa Rica time:
  day     closes at 10:00, 14:00 and 18:00: final within 30 minutes; at least 95% of 4h and of 1d
  night   closes at 22:00, 2:00 and 6:00: all final within 30 minutes of switching the Mac on
A candle counts when it is final for the first time. Assets, window and number of candles are frozen
here: PASSED needs all of them judged, whatever the database holds.
"""
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone

import load_market as market

HERE = timezone(timedelta(hours=-6), "Costa Rica")       # no daylight saving time
FIRST, LAST = datetime(2026, 12, 27, 18, tzinfo=HERE), datetime(2027, 1, 3, 18, tzinfo=HERE)   # closes, both included
MARGIN = timedelta(minutes=30)
LENGTH = {"4h": timedelta(hours=4), "1d": timedelta(days=1)}
ASSETS = tuple((f"{s}USDT", "spot") for s in (
    "ADA AVAX BCH BNB BTC DASH DOGE DOT ETC ETH FET FIL HBAR LINK LTC NEAR PEPE RUNE SHIB SOL SUSHI TAO TRX TWT UNI WOO XLM XRP").split()
    ) + (("XMRUSDT", "perpetual"),)
EXPECTED = {"4h day": 638, "4h night": 609, "1d": 232}   # 29 assets by 22, 21 and 8 closes
SHARE = {"4h day": 0.95, "4h night": 1.0, "1d": 0.95}
# A pair that Binance stops during the window: {("XYZUSDT", "spot"): (first close without candle, link to
# Binance's notice)}. Only the owner adds an entry. Its candles leave the count, and the report says so.
UNAVAILABLE = {}
STATES = ("on time", "late", "missing", "invalid", "pending")


def expected():
    """(group, timeframe, close) of the calendar, whatever was downloaded."""
    close = FIRST
    while close <= LAST:
        yield ("4h day" if 7 <= close.hour < 21 else "4h night"), "4h", close
        if close.hour == 18:
            yield "1d", "1d", close
        close += LENGTH["4h"]


def deadline(group, close, runs):
    """Latest moment to be on time, or None while the Mac has not run since a night close."""
    if group != "4h night":
        return close + MARGIN
    for started, boot in runs:
        if started >= close:
            return (boot if boot and boot > close else started) + MARGIN
    return None


def state(arrived, close, limit, now):
    if arrived is not None:
        if arrived < close or arrived > now or limit is None:
            return "invalid"                             # before the candle closed, in the future, or without any run
        return "on time" if arrived <= limit else "late"
    if now <= LAST + MARGIN and (limit is None or now <= limit):
        return "pending"
    return "missing"


def judge(assets, arrivals, runs, now, unavailable=None):
    """One (group, close, pair, state, arrival) per expected candle, and the candles left out by a notice."""
    unavailable, out, left_out = unavailable or {}, [], Counter()
    for group, tf, close in expected():
        limit = deadline(group, close, runs)
        for pair, mkt in assets:
            since = unavailable.get((pair, mkt))
            if since and close >= since[0]:
                left_out[group] += 1
                continue
            arrived = arrivals.get((pair, mkt, tf, close - LENGTH[tf]))
            out.append((group, close, pair, state(arrived, close, limit, now), arrived))
    return out, left_out


def result(judged, left_out, now):
    """({group: Counter of states}, list of reasons not to pass, verdict)."""
    total = {g: Counter(s for h, _, _, s, _ in judged if h == g) for g in EXPECTED}
    reasons = []
    for g, n in EXPECTED.items():
        if sum(total[g].values()) + left_out[g] != n:
            reasons.append(f"{g}: {sum(total[g].values())} candles judged and {left_out[g]} left out, {n} expected")
            continue
        n -= left_out[g]
        if n == 0:
            reasons.append(f"{g}: no candle left to judge")
        elif total[g]["on time"] + total[g]["pending"] < SHARE[g] * n:
            reasons.append(f"{g}: {total[g]['on time']} of {n} on time, {SHARE[g]:.0%} needed")
    if now <= LAST + MARGIN:
        return total, reasons, "IN PROGRESS"
    if any(t["pending"] for t in total.values()):
        reasons.append("some candles are still pending")
    return total, reasons, "FAILED" if reasons else "PASSED"


def main():
    now = datetime.now(timezone.utc)
    db = market.connect()
    db.set_session(readonly=True)
    with db, db.cursor() as q:
        q.execute("SELECT pair, market FROM market.assets WHERE active")
        stored = set(q.fetchall())
        q.execute("SELECT pair, market, timeframe, open_time, first_confirmed_at FROM market.candles "
                  "WHERE first_confirmed_at IS NOT NULL AND open_time >= %s", (FIRST - LENGTH["1d"],))
        arrivals = {tuple(r[:4]): r[4] for r in q.fetchall()}
        q.execute("SELECT started_at, boot_at FROM market.runs WHERE job = 'update' ORDER BY started_at")
        runs = q.fetchall()
    judged, left_out = judge(ASSETS, arrivals, runs, now, UNAVAILABLE)
    total, reasons, verdict = result(judged, left_out, now)
    print(f"Closes from {FIRST:%Y-%m-%d %H:%M} to {LAST:%Y-%m-%d %H:%M}, Costa Rica. {len(ASSETS)} assets, frozen list.\n")
    if stored != set(ASSETS):
        print(f"NOTE: the active assets of the database are not the frozen list: {sorted(stored ^ set(ASSETS))}")
    print(f"{'Day':<12}" + "".join(f"{g + ', on time':>20}" for g in EXPECTED))
    for day in sorted({c.date() for _, c, _, s, _ in judged if s != "pending"}):
        cells = {g: [s for h, c, _, s, _ in judged if h == g and c.date() == day] for g in EXPECTED}
        print(f"{day:%Y-%m-%d}  " + "".join(f"{f'{s.count(STATES[0])} of {len(s)}' if s else '-':>20}" for s in cells.values()))
    print(f"\n{'Group':<12}{'expected':>10}" + "".join(f"{s:>10}" for s in STATES) + f"{'left out':>10}")
    for g, t in total.items():
        print(f"{g:<12}{EXPECTED[g]:>10}" + "".join(f"{t[s]:>10}" for s in STATES) + f"{left_out[g]:>10}")
    for (pair, mkt), (since, notice) in UNAVAILABLE.items():
        print(f"LEFT OUT {pair} {mkt} since {since:%m-%d %H:%M}: {notice}")
    bad = [x for x in judged if x[3] in ("late", "missing", "invalid")]
    for group, close, pair, s, arrived in bad[:20]:
        print(f"{s.upper()} {pair} {group}, closed {close:%m-%d %H:%M}" + (f", final {arrived.astimezone(HERE):%m-%d %H:%M}" if arrived else ""))
    if len(bad) > 20:
        print(f"... and {len(bad) - 20} more")
    for r in reasons:
        print(f"{'CANNOT PASS' if verdict == 'IN PROGRESS' else 'REASON'}: {r}")
    print(f"RESULT: {verdict}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
