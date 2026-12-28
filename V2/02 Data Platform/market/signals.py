"""V2.3: bullish and bearish signals of rule 1.0. Information only: it places no order and looks at nothing later.

  poetry run python "V2/02 Data Platform/market/signals.py"

The daily job runs it as its last step. Scope: V2_3_SIGNALS.md. Hand-worked examples: V2_3_EXAMPLES.md.
A signal is a reaction with high volume at a zone, of market.structure_final and of no other source. The whole
record is compared in each run with what the rule gives on today's data; a difference is added as an event.
"""
import hashlib
import math
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from psycopg2.extras import execute_values

import load_market as market

RULE, VERSION = "1.0", 2                                # the frozen rule; this file
SILENCE, LATE, FLOOR = timedelta(hours=120), timedelta(minutes=30), 50e6
DAY = timedelta(days=1)
LENGTH = {"4h": timedelta(hours=4), "1d": DAY}
SIDES = {"bullish": "support", "bearish": "resistance"}
KEY = ("pair", "market", "timeframe", "side", "open_time")
VALUES = ("condition", "zone_low", "zone_high", "zone_pivots", "zone_touches", "close", "volume", "volume_mean", "volume_ratio", "distance",
          "invalidation", "target", "silenced_by", "both_sides", "daily_open", "daily_context", "daily_reason", "volume_note")
LOCK = market.LOCK + 1
AFTER = "issued after a correction of the candles"


# ------------------------------------------------------------------ the rule, without database
def silence(times):
    """times: publications of one asset, timeframe and side, in order. For each, None if it is issued, or
    the position of the one that silences it. A silenced one does not restart the count."""
    out, last = [], None
    for i, t in enumerate(times):
        if last is None or t - times[last] >= SILENCE:
            out.append(None)
            last = i
        else:
            out.append(last)
    return out


def levels(side, low, high, close):
    """(invalidation, target): far edge of the zone, and the same distance on the other side of the close."""
    far = low if side == "bullish" else high
    return far, close + (close - far)


def daily_context(side, published, days, stored):
    """(daily candle, label, reason) for a 4h signal, at the moment of its publication.

    days: definitive daily candles, {opening: (enough_history, condition after the close, sides issued)}.
    stored: openings of all the daily candles there are, confirmed or not."""
    day = published.replace(hour=0, minute=0, second=0, microsecond=0) - DAY          # the last one closed, by the clock
    if day not in days:
        return day, "unavailable", "daily candle not confirmed" if day in stored else "daily candle missing"
    enough, condition, issued = days[day]
    if not enough:
        return day, "unavailable", "fewer than 150 earlier daily candles"
    if len(issued) == 2:
        return day, "no daily direction", "signals on both sides"
    if issued:
        direction, reason = next(iter(issued)), f"{next(iter(issued))} signal"
    else:
        direction, reason = {"rising": "bullish", "falling": "bearish"}.get(condition), f"{condition}, no new signal"
    return day, "no daily direction" if direction is None else "agree" if direction == side else "disagree", reason


def volume_note(mkt, opened, amounts):
    """Traded amount of the seven UTC days before the one on which the candle opens. amounts: {day: USDT}, final days only."""
    if mkt == "perpetual":
        return "perpetual contract"
    first = opened.replace(hour=0, minute=0, second=0, microsecond=0)
    week = [amounts.get(first - n * DAY) for n in range(1, 8)]
    if None in week:
        return "unverified"
    return "little volume" if math.fsum(week) / 7 < FLOOR else "enough volume"


def calculate(mkt, tf, reactions, amounts, days=None, stored=()):
    """{(side, opening): (state, values)} of one series: what the rule gives on these data.

    reactions: dicts with open_time, condition, close, volume, volume_ratio and the zones."""
    out = {}
    for side, zone in SIDES.items():
        found = [r for r in reactions if r[f"{zone}_reaction"] == "high volume"]
        by = silence([r["open_time"] + LENGTH[tf] for r in found])
        for r, i in zip(found, by):
            t = r["open_time"]
            low, high = r[f"{zone}_low"], r[f"{zone}_high"]
            far, target = levels(side, low, high, r["close"])
            context = daily_context(side, t + LENGTH[tf], days, stored) if tf == "4h" else (None, None, None)
            out[side, t] = ("issued" if i is None else "silenced", dict(zip(VALUES, (
                r["condition"], low, high, r[f"{zone}_pivots"], r[f"{zone}_touches"], r["close"], r["volume"], r["volume"] / r["volume_ratio"], r["volume_ratio"],
                r[f"{zone}_distance"], far, target, None if i is None else found[i]["open_time"], False, *context, volume_note(mkt, t, amounts)))))
    for (side, t), (state, values) in out.items():
        other = out.get(("bearish" if side == "bullish" else "bullish", t))
        values["both_sides"] = state == "issued" and other is not None and other[0] == "issued"
    return out


def changes(recorded, valid):
    """What to add to the record so that it says what is valid. Yields (key, kind, state, values, reason).

    recorded: {key: (state now, values, was it ever issued)}. kind None: the first decision on that reaction.
    The record keeps what was known. That a daily candle has lost its confirmation is not a new decision on the signal, so
    it adds no event here: market.signal_validity says since when, and market.signals_today shows the label as unavailable."""
    for key, (state, new) in valid.items():
        if key not in recorded:
            yield key, None, state, new, None
            continue
        before, old, ever = recorded[key]
        if new["daily_context"] == "unavailable" and old["daily_context"] != "unavailable":
            new = new | {k: old[k] for k in ("daily_open", "daily_context", "daily_reason")}
        if new["volume_note"] == "unverified":
            new = new | {"volume_note": old["volume_note"]}
        if state != before:
            by = f"a signal of the same side, on the candle of {new['silenced_by']:%Y-%m-%d %H:%M} UTC, silences it" if state == "silenced" else ""
            if state == "issued":
                yield key, "reinstated" if ever else "issued", state, new, "the corrected candles give this signal" + (" again" if ever else "")
            else:
                yield key, "withdrawn" if before == "issued" else "silenced", state, new, "after a correction, " + by
        elif new != old:
            yield key, "revised", state, new, "new values: " + ", ".join(k for k in VALUES if new[k] != old[k])
    for key, (before, old, _) in recorded.items():
        if key not in valid and before != "withdrawn":
            yield key, "withdrawn", "withdrawn", old | {"silenced_by": None, "both_sides": False}, "the corrected candles no longer give this reaction with high volume"


# ------------------------------------------------------------------ words
def number(x):
    return f"{x:,.2f}" if abs(x) >= 1000 else f"{x:.6g}" if abs(x) >= 0.001 else f"{x:.10f}".rstrip("0")


def warnings(v, late=False, corrected=False):
    """What the reader has to know before anything else."""
    note = {"little volume": "little volume: below USD 50M a day", "unverified": "volume unverified: seven final days are not available",
            "perpetual contract": "perpetual contract: its volume is not spot volume"}.get(v["volume_note"])
    return "; ".join(x for x in (note, "both sides: this candle also gives the opposite signal" if v["both_sides"] else None,
                                 "daily context unavailable" if v["daily_context"] == "unavailable" else None,
                                 "issued late: more than 30 minutes after the close" if late else None,
                                 AFTER if corrected else None) if x)


def explain(key, state, v, notes, reason=None):
    """The signal in words, from its stored fields and nothing else."""
    pair, _, tf, side, opened = key
    up, name = side == "bullish", "1D" if tf == "1d" else tf
    text = [f"{side.capitalize()} signal of {pair} on {name}, published on {opened + LENGTH[tf]:%Y-%m-%d %H:%M} UTC."]
    if state == "silenced":
        text = [f"{side.capitalize()} reaction of {pair} on {name} at the close of {opened + LENGTH[tf]:%Y-%m-%d %H:%M} UTC, not issued: "
                f"the signal of the candle of {v['silenced_by']:%Y-%m-%d %H:%M} UTC silences its side for 120 hours."]
    if state == "withdrawn":
        text = [f"WITHDRAWN: {reason}. It was: {side} on {pair}, {name}, close of {opened + LENGTH[tf]:%Y-%m-%d %H:%M} UTC."]
    text += [f"Condition: {v['condition']}.",
             f"Price came to the {'support' if up else 'resistance'} zone, {number(v['zone_low'])} to {number(v['zone_high'])} ({v['zone_pivots']} pivots, "
             f"{v['zone_touches']} separate touches), and closed {'above' if up else 'below'} it at {number(v['close'])}.",
             f"Volume: {v['volume_ratio']:.2f} times the mean of the 20 candles before; the rule asks for 1.5.",
             f"Invalidation: {number(v['invalidation'])}, {v['distance']:.2f} ATR from the close. Target of the rule: {number(v['target'])}, the same distance on the other side."]
    if v["daily_context"]:
        label = {"agree": "They agree", "disagree": "They disagree", "no daily direction": "No daily direction", "unavailable": "Context unavailable"}[v["daily_context"]]
        text.append(f"1D, candle of {v['daily_open']:%Y-%m-%d}: {v['daily_reason']}. {label}.")
    if notes:
        text.append(f"Warnings: {notes}.")
    text.append("Probability not yet estimated. This is information, not an order.")
    return " ".join(text)


# ------------------------------------------------------------------ the record
def create(db):
    """Tables and views, only when signals.sql changed: replacing a view waits for whoever is reading it."""
    text = (Path(__file__).resolve().parent / "signals.sql").read_text()
    mark = "signals.sql " + hashlib.sha256(text.encode()).hexdigest()
    with db, db.cursor() as q:
        q.execute("SELECT obj_description(to_regclass('market.signals_now'), 'pg_class')")
        if q.fetchone()[0] != mark:
            q.execute("SET LOCAL lock_timeout = '60s'")
            q.execute(text)
            q.execute("COMMENT ON VIEW market.signals_now IS %s", (mark,))


def rows(q, sql, *args):
    q.execute(sql, args)
    names = [c.name for c in q.description]
    return [dict(zip(names, r)) for r in q.fetchall()]


def utc(t):
    return t.astimezone(timezone.utc) if isinstance(t, datetime) else t


def grouped(items, drop=()):
    out = {}
    for r in items:
        out.setdefault((r["pair"], r["market"], r["timeframe"]), []).append({k: utc(v) for k, v in r.items()})
    return out


INPUTS = """
    SELECT a.pair, a.market, t.timeframe, v.through, c.formulas, i.through AS before,
           max(k.confirmed_at) FILTER (WHERE k.open_time <= v.through) AS seen, max(k.confirmed_at) AS all_seen,
           count(*) FILTER (WHERE k.open_time <= v.through AND (i.through IS NULL OR k.open_time > i.through)) AS fresh
    FROM market.assets a CROSS JOIN (VALUES ('1d'), ('4h')) t(timeframe)
    JOIN market.candles k USING (pair, market, timeframe)
    LEFT JOIN market.valid_results v ON v.result = 'structure' AND (v.pair, v.market, v.timeframe) = (a.pair, a.market, t.timeframe)
    LEFT JOIN market.calculations c ON c.result = 'structure' AND (c.pair, c.market, c.timeframe) = (a.pair, a.market, t.timeframe)
    LEFT JOIN market.signal_inputs i ON (i.pair, i.market, i.timeframe) = (a.pair, a.market, t.timeframe)
    WHERE a.active GROUP BY 1, 2, 3, 4, 5, 6"""


def note_inputs(q, run_id, series, unread):
    """Write down what this calculation was made of, what it treated, and since when something cannot be verified."""
    data = {(r["pair"], r["market"], r["timeframe"]): r for r in rows(q, INPUTS)}
    for s in series:
        r, day = data.get(s), data.get((*s[:2], "1d"))
        read = r is not None and s not in unread
        q.execute("INSERT INTO market.signal_work VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
                  (run_id, *s, read, r["before"] if read else None, r["through"] if read else None, r["fresh"] if read else 0))
        if not read:
            continue                                        # the inputs of the last calculation stay: that is what is in doubt
        good = s[2] == "4h" and day is not None and day["through"] is not None
        q.execute("INSERT INTO market.signal_inputs VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT (pair, market, timeframe) DO UPDATE SET "
                  "through = EXCLUDED.through, seen = EXCLUDED.seen, formulas = EXCLUDED.formulas, volume_seen = EXCLUDED.volume_seen, run_id = EXCLUDED.run_id, "
                  # while the daily series cannot be read, its marks are those of the last time that it could
                  "daily_through = COALESCE(EXCLUDED.daily_through, signal_inputs.daily_through), daily_seen = COALESCE(EXCLUDED.daily_seen, signal_inputs.daily_seen), "
                  "daily_formulas = COALESCE(EXCLUDED.daily_formulas, signal_inputs.daily_formulas)",
                  (*s, r["through"], r["seen"], r["formulas"], *((day["through"], day["seen"], day["formulas"]) if good else (None,) * 3), day["all_seen"] if day else None, run_id))


def note_validity(q, run_id):
    """A row in market.signal_validity for each series where something recorded became, or stopped being, unverifiable."""
    q.execute("""
        WITH recorded AS MATERIALIZED (SELECT * FROM market.signals_recorded('infinity')),
        checked AS MATERIALIZED (SELECT * FROM market.signal_validity_now),      -- once for each series, not for each signal
        doubt AS (
            SELECT n.pair, n.market, n.timeframe,
                   CASE WHEN bool_or(r.open_time >= n.own_from) THEN n.own_from END AS own_from,
                   CASE WHEN bool_or(r.daily_context <> 'unavailable' AND r.daily_open >= n.daily_from) THEN n.daily_from END AS daily_from,
                   ARRAY(SELECT d FROM unnest(n.volume_days) d WHERE EXISTS (SELECT 1 FROM recorded x WHERE (x.pair, x.market, x.timeframe) = (n.pair, n.market, n.timeframe)
                         AND x.volume_note IN ('little volume', 'enough volume') AND x.open_time >= d + interval '1 day' AND x.open_time < d + interval '8 days') ORDER BY d) AS volume_days
            FROM checked n JOIN recorded r ON (r.pair, r.market, r.timeframe) = (n.pair, n.market, n.timeframe)
            GROUP BY n.pair, n.market, n.timeframe, n.own_from, n.daily_from, n.volume_days),
        last AS (SELECT DISTINCT ON (pair, market, timeframe) * FROM market.signal_validity ORDER BY pair, market, timeframe, validity_id DESC)
        INSERT INTO market.signal_validity (at, pair, market, timeframe, own_from, daily_from, volume_days, run_id)
        SELECT clock_timestamp(), d.pair, d.market, d.timeframe, d.own_from, d.daily_from, d.volume_days, %s
        FROM doubt d LEFT JOIN last l USING (pair, market, timeframe)
        WHERE (d.own_from, d.daily_from, d.volume_days) IS DISTINCT FROM (l.own_from, l.daily_from, COALESCE(l.volume_days, '{}'))""", (run_id,))
    return q.rowcount


def update(db, run_id):
    """Bring the record up to date, all or nothing. Returns ({what: how many}, series that cannot be read now)."""
    db.set_session(isolation_level="REPEATABLE READ")       # one picture of the data for the whole calculation
    count = {}
    with db, db.cursor() as q:
        q.execute("INSERT INTO market.signal_start DEFAULT VALUES ON CONFLICT DO NOTHING")
        q.execute("SELECT at, clock_timestamp() FROM market.signal_start")
        start, now = q.fetchone()
        q.execute("INSERT INTO market.signal_versions VALUES (%s, %s) ON CONFLICT DO NOTHING", (VERSION, now))
        through = {(r["pair"], r["market"], r["timeframe"]): r for r in rows(q, "SELECT v.pair, v.market, v.timeframe, v.through, c.saved FROM market.valid_results v "
                   "JOIN market.calculations c USING (pair, market, timeframe, result) WHERE v.result = 'structure'")}
        treated = {(r["pair"], r["market"], r["timeframe"]): r["through"] for r in rows(q, "SELECT pair, market, timeframe, through FROM market.calculations WHERE result = 'signals'")}
        zone = ", ".join(f"s.{z}_{k}" for z in SIDES.values() for k in ("low", "high", "pivots", "touches", "reaction", "distance"))
        reactions = grouped(rows(q, f"SELECT s.pair, s.market, s.timeframe, s.open_time, s.condition, s.volume_ratio, {zone}, c.close::float8, c.volume_base::float8 AS volume "
                                    "FROM market.structure_final s JOIN market.candles c USING (pair, market, timeframe, open_time) "
                                    "WHERE s.support_reaction = 'high volume' OR s.resistance_reaction = 'high volume' ORDER BY s.open_time"))
        daily = grouped(rows(q, "SELECT pair, market, timeframe, open_time, enough_history, condition_after FROM market.structure_final WHERE timeframe = '1d'"))
        amounts = grouped(rows(q, "SELECT pair, market, timeframe, open_time, volume_usdt::float8 AS usdt, confirmed_at IS NOT NULL AS final FROM market.candles WHERE timeframe = '1d'"))
        record = {}
        for r in rows(q, f"SELECT signal_id, {', '.join(KEY)}, state, issued_at, warnings, {', '.join(VALUES)} FROM market.signals_recorded('infinity')"):
            record.setdefault((r["pair"], r["market"], r["timeframe"]), {})[r["side"], utc(r["open_time"])] = (r["signal_id"], r["state"], {k: utc(r[k]) for k in VALUES}, r["issued_at"] is not None, utc(r["issued_at"]), r["warnings"])
        q.execute("SELECT pair, market, timeframe FROM market.assets CROSS JOIN (VALUES ('1d'), ('4h')) t(timeframe) WHERE active ORDER BY timeframe, pair, market")
        series, unread, first, events, days = q.fetchall(), {}, [], [], {}               # '1d' goes before '4h'
        for s in series:
            pair, mkt, tf = s
            if s not in through:
                unread[s] = f"{pair} {tf}"
                continue
            last, day = utc(through[s]["through"]), (pair, mkt, "1d")
            final = {r["open_time"]: r["usdt"] for r in amounts.get(day, []) if r["final"]}
            valid = calculate(mkt, tf, reactions.get(s, []), final, days.get(day[:2], {}), {r["open_time"] for r in amounts.get(day, [])})
            if tf == "1d":
                issued = {}
                for (side, t), (state, _) in valid.items():
                    if state == "issued":
                        issued.setdefault(t, set()).add(side)
                days[pair, mkt] = {r["open_time"]: (r["enough_history"], r["condition_after"], issued.get(r["open_time"], set())) for r in daily.get(s, [])}
            mine = record.get(s, {})
            known = {k: v[1:4] for k, v in mine.items() if k[1] <= last}                  # later ones cannot be judged now: they stay
            for k, kind, state, values, reason in changes(known, valid):
                key, published = (*s, *k), k[1] + LENGTH[tf]
                live = published > start
                at, said = mine[k][4:] if k in mine else (None, "")                      # when it was first issued, and with what warnings
                corrected = AFTER in said or kind in ("issued", "reinstated") or kind is None and s in treated and k[1] <= treated[s]
                notes = warnings(values, state == "issued" and live and (at or now) - published > LATE, state == "issued" and corrected)
                text, content = explain(key, state, values, notes, reason), [values[x] for x in VALUES]
                if kind is None:
                    first.append([*key, RULE, published, "live" if live else "historical", state, now, *content, notes, text, run_id])
                else:
                    events.append([mine[k][0], kind, state, now, reason, *content, notes, text, run_id])
                name = f"{'live' if live else 'historical'} {kind or state}"
                count[name] = count.get(name, 0) + 1
            q.execute("INSERT INTO market.calculations (pair, market, timeframe, result, through, saved, formulas) VALUES (%s, %s, %s, 'signals', %s, %s, %s) "
                      "ON CONFLICT (pair, market, timeframe, result) DO UPDATE SET through = EXCLUDED.through, saved = EXCLUDED.saved, formulas = EXCLUDED.formulas, "
                      "calculated_at = now()", (*s, last, through[s]["saved"], VERSION))
        if first:
            execute_values(q, f"INSERT INTO market.signals ({', '.join(KEY)}, rule, published_at, origin, state, decided_at, {', '.join(VALUES)}, warnings, explanation, run_id) VALUES %s", first)
        if events:
            execute_values(q, f"INSERT INTO market.signal_events (signal_id, kind, state, decided_at, reason, {', '.join(VALUES)}, warnings, explanation, run_id) VALUES %s", events)
        if len(first) > 500:                                 # the first run writes the whole history
            q.execute("ANALYZE market.signals")
        note_inputs(q, run_id, series, unread)
        doubts = note_validity(q, run_id)
        if doubts:
            count["series whose verification changed"] = doubts
    return count, list(unread.values())


def run(db, for_run=None):
    """The step of the daily job, with its own row in market.runs. for_run: the run of the download that it follows.
    Returns (sentence, problems)."""
    with db, db.cursor() as q:
        q.execute("SELECT pg_advisory_lock(%s)", (LOCK,))   # two at once: the second waits, and finds nothing to add
    try:
        create(db)
        with db, db.cursor() as q:
            q.execute("INSERT INTO market.runs (job, for_run) VALUES ('signals', %s) RETURNING run_id", (for_run,))
            run_id = q.fetchone()[0]
        try:
            count, unread = update(db, run_id)
            text, status = ", ".join(f"{n} {what}" for what, n in sorted(count.items())) or "nothing new", "ok"
        except BaseException as e:
            db.rollback()
            count, unread, text, status = {}, [], f"{type(e).__name__}: {e}", "failed"
            raise
        finally:
            with db, db.cursor() as q:
                q.execute("UPDATE market.runs SET status = %s, finished_at = clock_timestamp(), message = %s WHERE run_id = %s", (status, text[:500], run_id))
    finally:
        with db, db.cursor() as q:
            q.execute("SELECT pg_advisory_unlock(%s)", (LOCK,))
    return text, [f"signals: {s} has no definitive reading" for s in unread]


def main():
    db = market.connect()
    text, problems = run(db)
    print(f"Signals: {text}")
    for p in problems:
        print("PROBLEM:", p)
    print("RESULT:", "FAILED" if problems else "OK")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
