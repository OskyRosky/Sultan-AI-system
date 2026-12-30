"""V2.4, step 6: the recorded results, into the database, and their publication. It calculates nothing.

A result goes in only if it is in the register of runs, whole. It goes in as `calculated`, and nobody sees it until the owner publishes it.
"""
import json
from pathlib import Path

import gate
import report

SQL = Path(__file__).resolve().parent / "results.sql"


def create(db):
    with db, db.cursor() as q:
        q.execute("SET LOCAL lock_timeout = '10s'")
        q.execute(SQL.read_text(encoding="utf-8"))


def insert(q, table, rows):
    for r in rows:
        q.execute(f"INSERT INTO evaluation.{table} ({', '.join(chr(34) + k + chr(34) for k in r)}) VALUES ({', '.join(['%s'] * len(r))})", [json.dumps(v) if isinstance(v, dict) else v for v in r.values()])


def comparison(version, name, c):
    tf, side = name.split()
    return dict(version=version, timeframe=tf, side=side, **{k: c.get(k) for k in ("cases_high", "cases_ordinary", "estimate", "low", "high", "verdict", "conclusion", "label", "reason")},
                detail={k: c.get(k) for k in ("cells", "bands", "weights", "lost_draws", "distance_left", "mean_distance")})


def cell(version, kind, c):
    told = c["hit"] is not None
    return dict(version=version, kind=kind, value=str(c.get("group" if kind == "similar" else kind, "")), timeframe=c["timeframe"], side=c["side"], volume=c.get("volume", "high"), band=c.get("band", ""), total=c["total"], open=c["open"],
                excluded=c["excluded"], complete=c["cases"], months=c["months"], first_day=c["first"], last_day=c["last"], enough=c["enough"], **{k: c[k]["count"] if told else None for k in ("hit", "miss", "unresolved")},
                detail={k: {x: c[k][x] for x in ("share", "low", "high")} for k in ("hit", "miss", "unresolved")} if told else {})


def load(db, root):
    """The results of the register that are not in the database yet. Returns their versions."""
    out, rows = [], gate.register(root)
    for r in gate.results(rows):
        value = json.loads(gate.read_result(root, r))
        with db, db.cursor() as q:
            q.execute("SELECT version FROM evaluation.versions WHERE result_sha = %s", (r["result_sha"],))
            if q.fetchone():
                continue
            p, fix = value["provenance"], value["provenance"].get("corrects")
            if (p["registration_sha"], p["snapshot_sha"], p["cases_sha"], p["code_sha"]) != tuple(r[k] for k in ("registration_sha", "snapshot_sha", "cases_sha", "code_sha")):
                raise gate.Closed("a result whose origin is not the one of the register")
            q.execute("SELECT version FROM evaluation.versions WHERE period = %s ORDER BY version DESC LIMIT 1", (r["period"],))
            former = (q.fetchone() or [None])[0]
            q.execute("INSERT INTO evaluation.versions (period, rule, first_moment, last_moment, run, commit, registration_sha, code_sha, snapshot_sha, cases_sha, result_sha, calculated_at, replaces, reason, left_out_cases, left_out_issued) "
                      "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING version",
                      (r["period"], p["rule"], p["first"], p["last"], int(r["run"]), r["commit"], r["registration_sha"], r["code_sha"], r["snapshot_sha"], r["cases_sha"], r["result_sha"], r["at_utc"], former, fix["reason"] if former and fix else "a later run" if former else None, value["left_out_between_periods"]["cases"], value["left_out_between_periods"]["issued"]))
            v = q.fetchone()[0]
            insert(q, "comparisons", [comparison(v, n, c) for n, c in value["comparisons"].items()])
            insert(q, "sensitivity", [{"version": v, "check": k, "timeframe": n.split()[0], "side": n.split()[1]} | {x: c[x] for x in ("cases_high", "cases_ordinary", "estimate", "low", "high", "reason")} for k, x4 in value["sensitivity"].items() for n, c in x4.items()])
            insert(q, "shares", [cell(v, kind, c) for kind, cells in value["cases"].items() for c in cells] + [cell(v, "similar", c) for c in value["similar"]])
            insert(q, "limits", [dict(version=v, n=i, text=t) for i, t in enumerate(report.LIMITS, 1)])
            if r["period"] == "2026":
                q.execute("SELECT version FROM evaluation.versions WHERE result_sha = %s", (value["read_with"],))
                d = q.fetchone()[0]
                insert(q, "readings", [dict(development_version=d, reserve_version=v, timeframe=n.split()[0], side=n.split()[1], reading=x) for n, x in value["readings"].items()])
            insert(q, "publication", [dict(version=v, state="calculated", by="the run", words="")])
        out.append(v)
    return out


def move(db, version, state, words):
    """The owner takes a version to another state, with his words. The database refuses a step that does not exist."""
    with db, db.cursor() as q:
        insert(q, "publication", [dict(version=version, state=state, by="Owner", words=words)])
