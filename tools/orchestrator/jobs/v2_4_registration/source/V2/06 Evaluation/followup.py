"""V2.4, decision E-5: what happened to each new signal, from 2027-01-01 on. A last, isolated step of the daily job.

It reads the signals and the candles, and writes only in evaluation.followup, one row each time that something changes. It changes nothing
of `market`, and a failure here is only of this step. The window is always counted from the close of the candle of the signal.
"""
from datetime import datetime, timedelta, timezone

from outcomes import LENGTH, WINDOW, Candle, expected, issuance, outcome

START = datetime(2027, 1, 1, tzinfo=timezone.utc)
LOCK = 20270101
KEPT = ("state", "waiting", "result", "decided_at", "class", "revised_result", "marks", "reason")

# Each live signal with its history: first the decision, then its events
HISTORY = """
SELECT s.signal_id, s.pair, s.market, s.timeframe, s.side, s.published_at, x.kind, x.state, x.decided_at, x.close, x.invalidation, x.target
FROM market.signals s CROSS JOIN LATERAL (
    SELECT 0 AS n, 'first' AS kind, s.state, s.decided_at, s.close, s.invalidation, s.target
    UNION ALL SELECT e.event_id, e.kind, e.state, e.decided_at, e.close, e.invalidation, e.target FROM market.signal_events e WHERE e.signal_id = s.signal_id) x
WHERE s.origin = 'live' AND s.published_at >= %s ORDER BY s.signal_id, x.n"""


def utc(t):
    return t.astimezone(timezone.utc) if isinstance(t, datetime) else t


def follow(history, candles, through, now):
    """What is known at `now` of one signal, or None if it was never issued.

    history: dicts, in order. candles: {opening: (close, final)} of its window. through: last candle that its series has, whatever it is.
    A candle that does not exist is missing only if a later one does: before, it may simply not have been downloaded."""
    first = next((h for h in history if h["state"] == "issued"), None)
    if not first:
        return None
    P, tf, side = first["published_at"], first["timeframe"], first["side"]
    wanted = expected(tf, P)
    there = [Candle(t, *candles[t]) for t in wanted if t in candles]
    late = any(t not in candles and (through is None or t >= through) for t in wanted)
    judge = lambda h: outcome(tf, side, P, h["close"], h["invalidation"], h["target"], there, min(now, P + WINDOW - timedelta(microseconds=1)) if late else now)  # noqa: E731
    got, end = judge(first), P + WINDOW
    last = [h for h in history if h["state"] != "withdrawn"][-1]
    levels = lambda h: (h["close"], h["invalidation"], h["target"])  # noqa: E731
    marks, reasons = [], []
    for h in history[history.index(first) + 1:]:
        if h["kind"] in ("withdrawn", "revised", "reinstated"):
            word = h["kind"] + ("" if h["kind"] != "withdrawn" or got.decided is None else " before it was decided" if h["decided_at"] < got.decided else " after it was decided")
            marks += [word] if word not in marks else []
    if late and now >= end:
        reasons.append("a candle of its window has not been downloaded yet")
    elif got.state == "open" and now >= end:
        reasons.append("a candle of its window waits for its second read")
    elif got.state == "excluded":
        reasons.append("missing: " + ", ".join(f"{t:%Y-%m-%d %H:%M}" for t in wanted if t not in candles))
    return dict(signal_id=first["signal_id"], pair=first["pair"], timeframe=tf, side=side, published_at=P, issued_at=first["decided_at"], window_end=end, close=first["close"], invalidation=first["invalidation"], target=first["target"], state=got.state,
                waiting=got.state == "open" and now >= end, result=got.result, decided_at=got.decided, **{"class": issuance(P, first["decided_at"], got.decided) if got.result else None},
                revised_result=judge(last).result if levels(last) != levels(first) else None, marks="; ".join(marks), reason="; ".join(reasons))


def update(db, now=None):
    """Follows all of them. Returns how many rows were added."""
    now, added = now or datetime.now(timezone.utc), 0
    with db, db.cursor() as q:
        q.execute("SET LOCAL statement_timeout = '30s'")
        q.execute("SELECT pg_advisory_xact_lock(%s)", (LOCK,))
        q.execute(HISTORY, (START,))
        names, signals = [c[0] for c in q.description], {}
        for r in q.fetchall():
            row = {k: utc(v) for k, v in zip(names, r)}
            signals.setdefault(row["signal_id"], []).append(row)
        q.execute(f"SELECT signal_id, {', '.join(chr(34) + k + chr(34) for k in KEPT)} FROM evaluation.followup_now")
        known = {r[0]: tuple(utc(v) for v in r[1:]) for r in q.fetchall()}
        through = {}
        for s, history in signals.items():
            h = history[0]
            series = (h["pair"], h["market"], h["timeframe"])
            if series not in through:
                q.execute("SELECT max(open_time) FROM market.candles WHERE (pair, market, timeframe) = (%s, %s, %s)", series)
                through[series] = utc(q.fetchone()[0])
            q.execute("SELECT open_time, close, confirmed_at IS NOT NULL FROM market.candles WHERE (pair, market, timeframe) = (%s, %s, %s) AND open_time >= %s AND open_time < %s", (*series, h["published_at"], h["published_at"] + WINDOW))
            row = follow(history, {utc(t): (float(c), f) for t, c, f in q.fetchall()}, through[series], now)
            if row and known.get(s) != tuple(row[k] for k in KEPT):
                q.execute(f"INSERT INTO evaluation.followup ({', '.join(chr(34) + k + chr(34) for k in row)}) VALUES ({', '.join(['%s'] * len(row))})", list(row.values()))
                added += 1
    return added


def step(connect):
    """For the daily job: (sentence, problems). Nothing that happens here goes out as an error."""
    db = None
    try:
        db = connect()
        return f"follow-up: {update(db)} changes", []
    except (Exception, SystemExit) as e:
        return "follow-up: failed", [f"follow-up: {type(e).__name__}"]
    finally:
        if db is not None:
            db.close()


assert set(LENGTH) == {"4h", "1d"}
