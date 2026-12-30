"""V2.4, decision E-5: what happened to each new signal, from 2027-01-01 on. A last, isolated step of the daily job.

It reads the signals and the candles, and writes only in evaluation.followup, one row each time that something changes. It changes nothing
of `market`, and a failure here is only of this step. The window is always counted from the close of the candle of the signal.
"""
from datetime import datetime, timezone

from outcomes import LENGTH, WINDOW, Candle, expected, issuance, outcome

START = datetime(2027, 1, 1, tzinfo=timezone.utc)
LOCK = 20270101
KEPT = ("state", "waiting", "result", "decided_at", "class", "revised_result", "withdrawn", "marks", "reason")

# Each live signal with its history: first the decision, then its events
HISTORY = """
SELECT s.signal_id, s.rule, s.pair, s.market, s.timeframe, s.side, s.published_at, x.kind, x.state, x.decided_at, x.close, x.invalidation, x.target
FROM market.signals s CROSS JOIN LATERAL (
    SELECT 0 AS n, 'first' AS kind, s.state, s.decided_at, s.close, s.invalidation, s.target
    UNION ALL SELECT e.event_id, e.kind, e.state, e.decided_at, e.close, e.invalidation, e.target FROM market.signal_events e WHERE e.signal_id = s.signal_id) x
WHERE s.origin = 'live' AND s.published_at >= %s ORDER BY s.signal_id, x.n"""


def utc(t):
    return t.astimezone(timezone.utc) if isinstance(t, datetime) else t


def follow(history, candles, now, corrected=()):
    """What is known at `now` of one signal, or None if it was never issued.

    history: dicts, in order. candles: {opening: (close, final)} of its window. corrected: (opening, moment) of each correction of
    one of them, that is told whether or not it changes the outcome. With the window ended, a candle that is not there excludes
    the signal, unless another one waits for its second read. If it arrives later, that is another version."""
    first = next((h for h in history if h["state"] == "issued"), None)
    if not first:
        return None
    P, tf, side = first["published_at"], first["timeframe"], first["side"]
    wanted = expected(tf, P)
    there = [Candle(t, *candles[t]) for t in wanted if t in candles]
    judge = lambda h: outcome(tf, side, P, h["close"], h["invalidation"], h["target"], there, now)  # noqa: E731
    got, end = judge(first), P + WINDOW
    last = [h for h in history if h["state"] == "issued"][-1]          # the last levels that were issued: a withdrawal by silence brings others, that never were
    levels = lambda h: (h["close"], h["invalidation"], h["target"])  # noqa: E731
    marks, reasons = [], []
    for h in history[history.index(first) + 1:]:
        if h["kind"] in ("withdrawn", "revised", "reinstated"):
            when = "" if h["kind"] != "withdrawn" else ", not decided yet" if got.decided is None else ", before it was decided" if h["decided_at"] < got.decided else ", after it was decided"
            marks.append(f"{h['kind']} {h['decided_at']:%Y-%m-%d %H:%M:%S}{when}")
    marks += [f"candle of {t:%Y-%m-%d %H:%M} corrected {at:%Y-%m-%d %H:%M:%S}" for t, at in corrected]
    if got.state == "open" and now >= end:
        reasons.append("a candle of its window waits for its second read")
    elif got.state == "excluded":
        reasons.append("missing: " + ", ".join(f"{t:%Y-%m-%d %H:%M}" for t in wanted if t not in candles))
    return dict(signal_id=first["signal_id"], rule=first["rule"], pair=first["pair"], timeframe=tf, side=side, published_at=P, issued_at=first["decided_at"], window_end=end, close=first["close"], invalidation=first["invalidation"], target=first["target"], state=got.state,
                waiting=got.state == "open" and now >= end, result=got.result, decided_at=got.decided, **{"class": issuance(P, first["decided_at"], got.decided) if got.result else None},
                revised_result=judge(last).result if levels(last) != levels(first) else None, withdrawn=history[-1]["state"] != "issued", marks="; ".join(marks), reason="; ".join(reasons))


def changed(before, row, corrected):
    """Why a new version is written, in words. before: the former values, or None. corrected: openings of the candles of its window that were ever corrected."""
    if before is None:
        return "first version"
    show = lambda v: "none" if v in (None, "") else f"{v:%Y-%m-%d %H:%M}" if isinstance(v, datetime) else "yes" if v is True else "no" if v is False else str(v)  # noqa: E731
    text = "; ".join(f"{k}: {show(a)} -> {show(row[k])}" for k, a in zip(KEPT, before) if a != row[k])
    if before[0] != "open" and any(a != row[k] for k, a in zip(KEPT[:4], before)):       # what had ended has changed: its candles are others
        text = ("candle corrected: " + ", ".join(f"{t:%Y-%m-%d %H:%M}" for t in corrected) if corrected else "the candles of its window are others") + ". " + text
    return text


def as_of(moment, current, former):
    """{opening: (close, final)} of the candles of a window as they were just before `moment`.

    current: rows (opening, close, saved, confirmed). former: rows (opening, close, saved, replaced, treated). treated: the signals were calculated
    with it before it was replaced, and that is only done with candles that have their second read."""
    out = {t: (close, confirmed is not None and confirmed < moment) for t, close, saved, confirmed in current if saved < moment}
    for t, close, saved, replaced, treated in sorted(former, key=lambda r: r[3], reverse=True):       # the oldest that had not been replaced yet is the one that was there
        if replaced >= moment:
            out.pop(t, None)
            if saved < moment:
                out[t] = close, treated
    return out


def update(db, now=None):
    """Follows all of them. Returns how many rows were added. With several corrections since the last time, what each one replaced is told first, in its order."""
    now, added = now or datetime.now(timezone.utc), 0
    with db, db.cursor() as q:
        q.execute("SET LOCAL statement_timeout = '30s'")
        q.execute("SELECT pg_advisory_xact_lock(%s)", (LOCK,))
        q.execute(HISTORY, (START,))
        names, signals = [c[0] for c in q.description], {}
        for r in q.fetchall():
            row = {k: utc(v) for k, v in zip(names, r)}
            signals.setdefault(row["signal_id"], []).append(row)
        q.execute(f"SELECT signal_id, known_at, {', '.join(chr(34) + k + chr(34) for k in KEPT)} FROM evaluation.followup_now")
        known, told = {}, {}
        for r in q.fetchall():
            told[r[0]], known[r[0]] = utc(r[1]), tuple(utc(v) for v in r[2:])
        q.execute("SELECT max(run_id) FROM market.runs")
        run = q.fetchone()[0]
        for s, history in signals.items():
            h = history[0]
            series = (h["pair"], h["market"], h["timeframe"])
            window = (*series, h["published_at"], h["published_at"] + WINDOW)
            q.execute("SELECT open_time, close, saved_at, confirmed_at FROM market.candles WHERE (pair, market, timeframe) = (%s, %s, %s) AND open_time >= %s AND open_time < %s", window)
            current = [(utc(t), float(c), utc(saved), utc(confirmed)) for t, c, saved, confirmed in q.fetchall()]
            q.execute("SELECT c.open_time, c.close, c.saved_at, c.replaced_at, EXISTS (SELECT 1 FROM market.signal_work w JOIN market.runs r USING (run_id) WHERE w.read AND (w.pair, w.market, w.timeframe) = (c.pair, c.market, c.timeframe) "
                      "AND w.through >= c.open_time AND r.started_at > c.saved_at AND r.finished_at <= c.replaced_at) FROM market.candle_changes c WHERE (c.pair, c.market, c.timeframe) = (%s, %s, %s) AND c.open_time >= %s AND c.open_time < %s ORDER BY 4, 1", window)
            former = [(utc(t), float(c), utc(saved), utc(at), treated) for t, c, saved, at, treated in q.fetchall()]
            corrected = [(t, at) for t, _, _, at, _ in former]
            for moment in [*sorted({at for _, at in corrected if told.get(s, h["published_at"]) < at < now}), None]:       # just before each correction, and now
                at = moment or now
                there = as_of(moment, current, former) if moment else {t: (c, f is not None) for t, c, _, f in current}
                seen = [x for x in corrected if not moment or x[1] < moment]
                row = follow([x for x in history if not moment or x["decided_at"] < moment], there, at, seen)
                if row and known.get(s) != tuple(row[k] for k in KEPT):
                    row |= dict(run=run, known_at=at, change=changed(known.get(s), row, sorted({t for t, _ in seen})))
                    q.execute(f"INSERT INTO evaluation.followup ({', '.join(chr(34) + k + chr(34) for k in row)}) VALUES ({', '.join(['%s'] * len(row))})", list(row.values()))
                    known[s], added = tuple(row[k] for k in KEPT), added + 1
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
