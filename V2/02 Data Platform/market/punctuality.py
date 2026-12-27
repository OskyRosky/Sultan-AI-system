"""Shared market data: the seven-day test. Did every candle arrive on time?

  poetry run python "V2/02 Data Platform/market/punctuality.py"

It only reads the database, so it can be run at any moment. Rule approved by the owner on
2026-12-27, for a Mac that is off from 21:00 to 7:00 Costa Rica time:
  day     closes at 10:00, 14:00 and 18:00: final within 30 minutes; at least 95% of 4h and of 1d
  night   closes at 22:00, 2:00 and 6:00: all final within 30 minutes of switching the Mac on
A candle counts when it is final for the first time. One that never arrives counts as late.
"""
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone

import load_market as market

HERE = timezone(timedelta(hours=-6), "Costa Rica")       # no daylight saving time
FIRST, LAST = datetime(2026, 12, 27, 18, tzinfo=HERE), datetime(2027, 1, 3, 18, tzinfo=HERE)   # closes, both included
MARGIN, TARGET = timedelta(minutes=30), 0.95
LENGTH = {"4h": timedelta(hours=4), "1d": timedelta(days=1)}


def expected():
    """(timeframe, close) of the calendar, whatever was downloaded."""
    close = FIRST
    while close <= LAST:
        yield "4h", close
        if close.hour == 18:
            yield "1d", close
        close += LENGTH["4h"]


def deadline(close, runs):
    """Latest moment to be on time, or None while the Mac has not run since a night close."""
    if 7 <= close.hour < 21:
        return close + MARGIN
    for started, boot in runs:
        if started >= close:
            return (boot if boot and boot > close else started) + MARGIN
    return None


def judge(assets, arrivals, runs, now):
    """{(group, day): [on time, judged]} and the list of late candles. runs in order of start."""
    score, late = defaultdict(lambda: [0, 0]), []
    for tf, close in expected():
        group = "1d" if tf == "1d" else "4h day" if 7 <= close.hour < 21 else "4h night"
        limit = deadline(close, runs)
        if limit is None and now > LAST + MARGIN:
            limit = close                                # the test ended and nobody ran: late
        for pair, mkt in assets:
            arrived = arrivals.get((pair, mkt, tf, close - LENGTH[tf]))
            if limit is None or (arrived is None and now <= limit):
                continue                                 # too early to say
            good = arrived is not None and arrived <= limit
            cell = score[group, close.date()]
            cell[0] += good
            cell[1] += 1
            if not good:
                late.append((close, tf, pair, arrived))
    return score, late


def result(score, now):
    total = {g: [sum(v[k] for (h, _), v in score.items() if h == g) for k in (0, 1)] for g in ("4h day", "4h night", "1d")}
    passes = {g: n == 0 or ok / n >= (1 if g == "4h night" else TARGET) for g, (ok, n) in total.items()}
    done = now > LAST + MARGIN
    return total, passes, ("PASSED" if all(passes.values()) else "FAILED") if done else "IN PROGRESS"


def main():
    now = datetime.now(timezone.utc)
    db = market.connect()
    with db, db.cursor() as q:
        q.execute("SELECT pair, market FROM market.assets WHERE active ORDER BY 1, 2")
        assets = q.fetchall()
        q.execute("SELECT pair, market, timeframe, open_time, first_confirmed_at FROM market.candles "
                  "WHERE first_confirmed_at IS NOT NULL AND open_time >= %s", (FIRST - LENGTH["1d"],))
        arrivals = {tuple(r[:4]): r[4] for r in q.fetchall()}
        q.execute("SELECT started_at, boot_at FROM market.runs WHERE job = 'update' ORDER BY started_at")
        runs = q.fetchall()
    score, late = judge(assets, arrivals, runs, now)
    total, passes, verdict = result(score, now)
    print(f"Closes from {FIRST:%Y-%m-%d %H:%M} to {LAST:%Y-%m-%d %H:%M}, Costa Rica. {len(assets)} assets.\n")
    print(f"{'Day':<12}{'4h day':>12}{'4h night':>12}{'1d':>12}")
    for day in sorted({d for _, d in score}):
        print(f"{day:%Y-%m-%d}  " + "".join(f"{'/'.join(map(str, score[g, day])) if (g, day) in score else '-':>12}" for g in total))
    for g, (ok, n) in total.items():
        print(f"{g:<10}{ok} of {n} on time" + (f", {100 * ok / n:.1f}%, {'enough' if passes[g] else 'NOT ENOUGH'}" if n else ""))
    for close, tf, pair, arrived in late[:20]:
        print(f"LATE {pair} {tf}, closed {close:%m-%d %H:%M}, " + (f"final {arrived.astimezone(HERE):%m-%d %H:%M}" if arrived else "never final"))
    if len(late) > 20:
        print(f"... and {len(late) - 20} more")
    print(f"RESULT: {verdict}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
