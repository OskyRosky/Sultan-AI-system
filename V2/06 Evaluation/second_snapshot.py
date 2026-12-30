"""V2.4, steps 2 and 3 of E-2: the second snapshot, and the page that the owner needs to open 2026. It calculates no outcome and opens nothing.

  second_snapshot.py make             from 2027-01-01 00:00 UTC on, when every candle that closed by then has its second read. It writes the
                                      candles and the list outside Git, and V2_4_SECOND_SNAPSHOT.json
  second_snapshot.py opening "WORDS" DATE     V2_4_OPENING.json and the entry of 2026 in V2_4_AUTHORIZATIONS.json, with the owner's own words,
                                      after the audit of development. They count only with his commit

It is not part of the registered product: it chooses nothing, and what it writes is checked by gate.py and snapshot.py before any window.
Which assets there are, and the market of each one, come from the manifest of the commit that ChatGPT audited, and not from the copy on
disk: the lock cannot see that a list of cases lacks an asset, so it is looked at here, when the list is made and again before the opening.
"""
import csv
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import gate                                                            # the first one: it loads the others

import cases
import evaluate
import snapshot
from outcomes import LENGTH

LEVELS = f"{evaluate.DATA}/v2_4_levels_2026.csv"
END = gate.PERIODS["2026"][1]


def today():
    return datetime.now().strftime("%Y-%m-%d")


def moment():
    return datetime.now(timezone.utc)


def closed(root, name):
    """The lines of the file of the download whose candle had closed by the end of 2026, byte by byte."""
    lines = (Path(root) / "data/curated/v2_candles" / f"{name}.csv").read_bytes().splitlines(keepends=True)
    step = LENGTH[name.rsplit("_", 1)[1]]
    return b"".join(lines[:1] + [x for x in lines[1:] if snapshot.when(x[:16].decode()) + step <= END])


def values(data):
    return {r["open_time_utc"]: tuple(r[k] for k in snapshot.VALUES) for r in csv.DictReader(data.decode("utf-8").splitlines())}


def said(data):
    """{series: (market, fingerprint)} of the whole series of a manifest."""
    out = {}
    for r in csv.DictReader(data.decode("utf-8").splitlines()):
        if r["part"] == "whole":
            name = f"{r['asset']}_{r['timeframe']}"
            if name in out:
                raise gate.Closed("the manifest says a series twice")
            out[name] = r["market"], r["sha256"]
    return out


def universe(root):
    """({asset: market}, the audited commit, the fingerprint of the manifest). From the audited commit, and only if the copy of now is the same one."""
    now = gate.head_commit(root)
    (reg, mark), (audit, _) = gate.sealed_json(root, gate.REGISTRATION, now), gate.sealed_json(root, gate.AUDIT, now)
    commit = str(audit.get("commit") or "")
    if audit.get("auditor") != "ChatGPT" or audit.get("verdict") != "Verified" or audit.get("registration_sha") != mark or not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise gate.Closed("the registration has no favorable audit of ChatGPT")
    if gate.git(root, "merge-base", "--is-ancestor", commit, now, codes=(0, 1))[0] or gate.sha(gate.committed(root, gate.REGISTRATION, commit) or b"") != mark:
        raise gate.Closed("the audited commit is not in this history, or has another registration")
    kept, path = gate.committed(root, evaluate.MARKS, commit), root / evaluate.MARKS
    if kept is None or not path.is_file():
        raise gate.Closed("there is no manifest, in the audited commit or on disk")
    audited, mine = said(kept), said(path.read_bytes())
    if set(audited) != gate.SERIES or {k: v[1] for k, v in audited.items()} != reg["snapshot"]:
        raise gate.Closed("the audited manifest does not have the registered series")
    markets = {k.rsplit("_", 1)[0]: v[0] for k, v in audited.items()}
    if any(markets[k.rsplit("_", 1)[0]] != v[0] or v[0] not in ("spot", "perpetual") for k, v in audited.items()):
        raise gate.Closed("the audited manifest gives an asset two markets, or an unknown one")
    if mine.keys() != audited.keys():
        raise gate.Closed(f"the manifest on disk is not the audited one: {len(audited.keys() - mine.keys())} series omitted, {len(mine.keys() - audited.keys())} unexpected")
    if any(mine[k][0] != audited[k][0] for k in audited):
        raise gate.Closed("the manifest on disk is not the audited one: another market")
    if path.read_bytes() != kept or gate.committed(root, evaluate.MARKS, now) != kept:
        raise gate.Closed("the manifest is not the audited one, on disk or in the commit of now")
    return markets, commit, gate.sha(kept)


def make(root):
    root = Path(root)
    if moment() < END:
        raise gate.Closed("2026 has not ended")
    if today() < END.strftime("%Y-%m-%d"):                             # the lock refuses one with a day of 2026, and it is made only once
        raise gate.Closed("it is made from 1 January 2027 on, by the date of this computer")
    if (root / gate.SECOND).exists():
        raise gate.Closed("the second snapshot is made once: there is one already")
    reg = json.loads((root / gate.REGISTRATION).read_bytes())
    markets, commit, manifest = universe(root)
    absent = [n for n in reg["snapshot"] if not (root / "data/curated/v2_candles" / f"{n}.csv").is_file()]
    if absent:
        raise gate.Closed(f"{len(absent)} registered series are not in the download")
    files = {name: closed(root, name) for name in sorted(reg["snapshot"])}
    short = [n for n, d in files.items() if max(map(snapshot.when, values(d))) + LENGTH[n.rsplit("_", 1)[1]] < END]
    if short:
        raise gate.Closed(f"{len(short)} series do not reach the end of 2026 yet")
    with snapshot.market() as read:                                    # the same values in the owner's database, and each one with its second read
        wrong = {k: n for k, n in snapshot.differences(files, read).items() if n}
    if wrong:
        raise gate.Closed(f"{sum(wrong.values())} candles of {len(wrong)} series are not those of market.candles, or wait for their second read")
    folder, former = root / snapshot.FOLDER["2026"], root / snapshot.FOLDER["development"]
    if snapshot.prints(former) != reg["snapshot"]:
        raise gate.Closed("the first snapshot is not the registered one")
    folder.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        (folder / f"{name}.csv").write_bytes(data)
    marks = snapshot.prints(folder)
    if set(marks) != set(files):
        raise gate.Closed("the folder of the second snapshot has something else")
    changed = []                                                       # which candles, and not their values
    for name, data in files.items():
        old, new = values((former / f"{name}.csv").read_bytes()), values(data)
        changed += [dict(series=name, open_time_utc=t, what="taken away" if t not in new else "corrected") for t in sorted(old) if new.get(t) != old[t]]
        last = max(old)
        changed += [dict(series=name, open_time_utc=t, what="was missing") for t in sorted(new) if t < last and t not in old]
    rows = cases.build(root, folder, sorted(markets.items()))
    text = cases.write(rows)
    (root / LEVELS).write_text(text, encoding="utf-8")
    snap = snapshot.Snapshot(folder, marks, text)
    mine = [c for c in snap.rows if c["period"] == "2026"]
    counts = lambda k: dict(total=sum(c[k] for c in mine), complete=sum(c[k] and not snap.missing(c) for c in mine), excluded=sum(c[k] and snap.missing(c) > 0 for c in mine))  # noqa: E731
    out = dict(date=today(), registration_sha=gate.sha((root / gate.REGISTRATION).read_bytes()), snapshot=marks, snapshot_sha=snapshot.fingerprint(marks), cases_sha=gate.sha(text), levels=LEVELS, differences=changed, audited_commit=commit, manifest_sha=manifest, universe=markets, cases_by_series={n: sum(c["case"] and f"{c['asset']}_{c['timeframe']}" == n for c in mine) for n in sorted(marks)},
               cases=counts("case"), issued=counts("issued"), by_comparison=dict(Counter(f"{c['timeframe']} {c['side']}, {c['volume']}" for c in mine if c["case"] and c["group"] == "primary")))
    gate.replace(root / gate.SECOND, gate.dump(out))
    return out


def opening(root, words, date):
    """The two files, tried whole before they are left there: with one that is not right, nothing is written."""
    root = Path(root)
    second, reg = json.loads((root / gate.SECOND).read_bytes()), gate.sha((root / gate.REGISTRATION).read_bytes())
    judged = json.loads((root / gate.DEVELOPMENT_AUDIT).read_bytes())
    done = gate.results(gate.register(root), "development")
    if not done or judged.get("verdict") != "Verified" or judged.get("development_result_sha") != done[-1]["result_sha"] or judged.get("registration_sha") != reg or second["registration_sha"] != reg:
        raise gate.Closed("the development result has no favorable audit, or the second snapshot is of another registration")
    markets, commit, manifest = universe(root)
    if (second.get("universe"), second.get("audited_commit"), second.get("manifest_sha")) != (markets, commit, manifest):
        raise gate.Closed("the second snapshot was not made with the audited assets and markets")
    folder = root / snapshot.FOLDER["2026"]
    if snapshot.prints(folder) != second["snapshot"] or gate.sha(cases.write(cases.build(root, folder, sorted(markets.items())))) != second["cases_sha"]:
        raise gate.Closed("the list of cases is not the one that all the audited assets give")
    given = json.loads((root / gate.AUTHORIZATION).read_bytes())
    first = next((a for a in given["authorizations"] if (a["period"], a["registration_sha"]) == ("development", reg)), None)
    if first is None or any((a["period"], a["registration_sha"]) == ("2026", reg) for a in given["authorizations"]):
        raise gate.Closed("development was not authorized with this registration, or 2026 has an entry already")
    entry = {k: first[k] for k in ("registration_sha", "audited_commit", "owner")} | dict(period="2026", snapshot_sha=second["snapshot_sha"], cases_sha=second["cases_sha"], date=date, words=words, status="authorized")
    given["authorizations"].append(entry)
    gate.authorizations(given)
    value = dict(registration_sha=reg, development_result_sha=done[-1]["result_sha"], development_audit_sha=gate.sha((root / gate.DEVELOPMENT_AUDIT).read_bytes()), second_snapshot_sha=gate.sha((root / gate.SECOND).read_bytes()),
                 snapshot=second["snapshot"], snapshot_sha=second["snapshot_sha"], cases_sha=second["cases_sha"], levels=second["levels"], words=words, date=date, code_sha=gate.sha(gate.dump(gate.code(root))))
    gate.replace(root / gate.OPENING, gate.dump(value))
    gate.replace(root / gate.AUTHORIZATION, gate.dump(given))
    return value


def main(args, root=gate.ROOT):
    try:
        if args == ["make"]:
            r = make(root)
            print(f"Made: {len(r['snapshot'])} series, {len(r['differences'])} candles different from the first snapshot, {r['cases']['total']} cases of 2026. No outcome was calculated. It opens nothing.")
        elif len(args) == 3 and args[0] == "opening":
            opening(root, *args[1:])
            print("Written. It counts only with the owner's commit.")
        else:
            print(__doc__)
            return 2
    except gate.Closed as e:
        print("CLOSED:", e)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
