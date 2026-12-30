"""python -B "V2/99 History/evaluation_evidence.py"      writes V2_4_RESULT_EVIDENCE.md, for criteria 2, 5, 7, 10, 12 and 14 of V2.4,
and V2_4_FIRST_PAGE.md, the page for a person without statistics, with what E-7 asks to be said there.

It repeats no run and calculates no outcome. It looks at the recorded result, at the register of runs, at Git and at the list of cases, and
counts again, without the code that made the result, all that can be counted without a price: cases, states, bands, weights, distances,
months, dates, the limits of each share and which verdict the rule gives to each interval. What it cannot count again is said there.
"""
import csv
import json
import math
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "V2/06 Evaluation"))
import gate  # noqa: E402
import report  # noqa: E402

DOCS, DATA = ROOT / gate.DOCS, ROOT / "data/curated/v2_evaluation"
KINDS = [(tf, side) for tf in ("4h", "1d") for side in ("bullish", "bearish")]
RESULTS = ("hit", "miss", "unresolved")
near = lambda a, b: a is not None and b is not None and abs(a - b) < 1e-9  # noqa: E731
band = lambda d: "near" if d < 0.7 else "middle" if d < 1 else "far"  # noqa: E731


def git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], check=True, capture_output=True, env={"PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "GIT_OPTIONAL_LOCKS": "0"}).stdout


def listed():
    """The registered list, with the state of each row: whether a candle of its window exists, that Codex checked in criterion 3."""
    with open(DATA / "v2_4_states.csv", encoding="utf-8") as f:
        states = {(r["asset"], r["timeframe"], r["side"], r["published_utc"]): r["state"] for r in csv.DictReader(f)}
    data = (DATA / "v2_4_levels.csv").read_bytes()
    out = []
    for r in csv.DictReader(data.decode().splitlines()):
        out.append(r | dict(state=states[r["asset"], r["timeframe"], r["side"], r["published"]], distance=float(r["distance"]), month=int(r["opens"][:4]) * 12 + int(r["opens"][5:7]), band=band(float(r["distance"])), year=r["opens"][:4]))
    return gate.sha(data), [c for c in out if c["period"] == "development"]


def merged(cells):
    """Section 4 of the rule, written apart: a band with fewer than 10 cases of either volume joins the neighbour with fewer cases; ties, the nearer one."""
    groups = [["near"], ["middle"], ["far"]]
    n = lambda g, v: sum(cells[b][v] for b in g)  # noqa: E731
    while len(groups) > 1:
        i = next((i for i, g in enumerate(groups) if n(g, 0) < 10 or n(g, 1) < 10), None)
        if i is None:
            return groups
        j = min((j for j in (i - 1, i + 1) if 0 <= j < len(groups)), key=lambda j: (n(groups[j], 0) + n(groups[j], 1), j))
        a, b = min(i, j), max(i, j)
        groups[a:b + 1] = [groups[a] + groups[b]]
    return None


def comparison(c, rows, whole=True):
    """What is wrong in one comparison, against its cases. Everything but the hits."""
    high, ordinary = ([r for r in rows if r["volume"] == v] for v in ("high", "ordinary"))
    cells = {b: (sum(r["band"] == b for r in high), sum(r["band"] == b for r in ordinary)) for b in ("near", "middle", "far")}
    groups, wrong = merged(cells), []
    if (c["cases_high"], c["cases_ordinary"]) != (len(high), len(ordinary)):
        wrong.append("cases")
    if (groups is None) != (c["estimate"] is None):
        wrong.append("an estimate where there is none, or the contrary")
    if c.get("cells") is not None and {k: tuple(v) for k, v in c["cells"].items()} != cells:
        wrong.append("cells")
    if groups and c.get("bands") is not None:
        size = [sum(cells[b][0] for b in g) for g in groups]
        mean = lambda x: sum(x) / len(x)  # noqa: E731
        if c["bands"] != groups or not all(near(a, b / sum(size)) for a, b in zip(c["weights"], size)):
            wrong.append("bands or weights")
        if not all(near(m, mean([r["distance"] for r in side if r["band"] in g])) for g, pair in zip(groups, c["mean_distance"]) for m, side in zip(pair, (high, ordinary))):
            wrong.append("mean distances")
    if c["estimate"] is not None and c["low"] is not None and not c["low"] <= c["estimate"] <= c["high"]:
        wrong.append("the estimate is not inside its interval")
    return wrong


def verdict(c):
    """Section 5 of the rule, written apart."""
    if c["estimate"] is None or c["low"] is None:
        return "inconclusive"
    return "favorable" if c["estimate"] >= 10 and c["low"] > 0 else "unfavorable" if c["high"] < 10 else "inconclusive"


def wilson(n, k):
    p, z = k / n, 1.959963984540054
    m, h = (p + z * z / (2 * n)) / (1 + z * z / n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, m - h), min(1.0, m + h)


def cell(c, rows, hide):
    """What is wrong in one cell of the descriptions. hide: the minimum of E-4 is applied to it."""
    done, wrong = [r for r in rows if r["state"] == "complete"], []
    n, months, days = len(done), len({r["month"] for r in done}), sorted(r["opens"][:10] for r in rows)
    if (c["total"], c["open"], c["excluded"], c["cases"], c["months"], c["first"], c["last"]) != (len(rows), 0, len(rows) - n, n, months, days[0], days[-1]):
        wrong.append("counts, months or dates")
    if c["enough"] != (n >= 30 and months >= 12):
        wrong.append("minimum")
    told = [c[k] for k in RESULTS]
    if hide and not c["enough"] or not n:
        return wrong + (["it tells what it should not"] if any(x is not None for x in told) else [])
    if sum(x["count"] for x in told) != n or not all(near(x["share"], x["count"] / n) for x in told):
        wrong.append("denominator or shares")
    if not all(x["low"] <= wilson(n, x["count"])[0] + 1e-12 and x["high"] >= wilson(n, x["count"])[1] - 1e-12 and 0 <= x["low"] <= x["share"] <= x["high"] <= 1 for x in told):
        wrong.append("an interval narrower than Wilson's")
    return wrong


def sentence(c):
    p = [f"{100 * c[k]['share']:.0f}%" for k in RESULTS]
    return (f"Of {c['cases']} similar signals issued between {c['first']} and {c['last']}, {p[0]} reached the target, {p[1]} were invalidated first and {p[2]} neither. "
            "It is what happened to them, not the probability of this one. The assets were chosen in 2026.")


def first_page(value, other, span):
    """Step 7 of the scope: one page, and the technical report behind it. E-7: if the check below 1.50 ATR says something else than the result, it is said here."""
    names = {"4h bullish": "Bullish, 4 hours", "4h bearish": "Bearish, 4 hours", "1d bullish": "Bullish, 1 day", "1d bearish": "Bearish, 1 day"}
    near_ = [(k, c) for n, k, c in other if n == "below 1.50 ATR"]
    s = value["states"]["cases"]
    return "\n".join(["# V2.4 — Did high volume improve the signals? The first page", "", "Generated by `evaluation_evidence.py` from the recorded result. Behind it: [the whole report](V2_4_REPORT.md).", "",
        f"**The question.** When price reacts at a zone with high volume, does it reach its target more often than with ordinary volume, at a similar distance? {s['total']:,} cases of 2017 to 2025, {s['complete']:,} complete. The rule was fixed before looking.", "",
        "**The answer: it has not been shown for any of the four.**", "", report.table(["", "Answer"], [[names[k], report.answer(c)] for k, c in sorted(value["comparisons"].items(), key=lambda x: list(names).index(x[0]))]), "",
        "## The check of distance says something else", "" if near_ else "No.",
        *[f"- **{names[k]}.** With only the cases of less than 1.50 ATR, where both volumes are at a like distance, the difference is {span(c)} points, and not {span(value['comparisons'][k])}. So the points that high volume loses may be of distance and not of volume, and with those cases an improvement of 10 points cannot be ruled out. **The answer above does not change:** the check has no verdict and replaces nothing." for k, c in near_],
        f"- {names['1d bearish']}. Below 1.50 ATR there are too few cases to compare: {value['sensitivity']['below 1.50 ATR']['1d bearish']['cases_high']} with high volume.", "",
        "## What it does not say", "", *[f"- {x}" for x in report.LIMITS], "- 2026 has not been looked at. It has its own opening, and it cannot change these answers.", ""])


def main():
    checks, failed = [], []

    def check(criterion, what, good, found):
        checks.append([criterion, what, found, "OK" if good else "**FAILED**"])
        failed.extend([] if good else [what])
    rows = gate.register(ROOT)                                         # the chain, the head and every committed version
    first = rows[0]
    result = gate.results(rows, "development")[-1]
    value = json.loads(gate.read_result(ROOT, result))
    reg_sha, reg = gate.sha((ROOT / gate.REGISTRATION).read_bytes()), json.loads((ROOT / gate.REGISTRATION).read_text())
    audit, given = (json.loads((ROOT / n).read_text()) for n in (gate.AUDIT, gate.AUTHORIZATION))
    mark, cases = listed()
    commit, began = first["commit"], datetime.strptime(first["at_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    when = lambda c: datetime.fromtimestamp(int(git("show", "-s", "--format=%ct", c)), timezone.utc)  # noqa: E731
    at = lambda c, n: gate.sha(git("show", f"{c}:{n}"))  # noqa: E731

    # 7: what was there before
    code = {n: at(commit, f"{gate.CODE}/{n}") for n in reg["code"]}
    check(7, "The ten files of the registration, in the commit of the run", code == reg["code"], f"{sum(code[n] == reg['code'][n] for n in code)} of {len(code)}")
    check(7, "The same ten files today", gate.code(ROOT) == reg["code"], f"{sum(gate.code(ROOT)[n] == v for n, v in reg['code'].items())} of {len(code)}")
    check(7, "The run names this registration, and it is the one of that commit", first["registration_sha"] == reg_sha == at(commit, gate.REGISTRATION), f"`{reg_sha[:16]}`")
    entry = next(a for a in given["authorizations"] if a["period"] == "development")
    check(7, "The audit and the authorization are of this registration, and were in that commit", audit["registration_sha"] == entry["registration_sha"] == reg_sha and audit["commit"] == entry["audited_commit"] and at(commit, gate.AUDIT) == gate.sha((ROOT / gate.AUDIT).read_bytes())
          and gate.authorized(json.loads(git("show", f"{commit}:{gate.AUTHORIZATION}")), "development", reg_sha, audit["commit"]) == entry, f"{audit['auditor']}, {audit['verdict']}; {entry['owner']}, {entry['date']}")
    steps = [("Registered and audited commit", when(audit["commit"])), ("Commit with the audit and the authorization", when(commit)), ("First line of the register of runs", began)]
    check(7, "In this order", steps[0][1] < steps[1][1] < steps[2][1], "; ".join(f"{n} {t:%H:%M:%S}" for n, t in steps) + " UTC")
    log = git("show", f"{commit}:{gate.DOCS}/V2_DECISION_LOG.md").decode()
    check(7, "E-1 to E-7, approved in the decision log of that commit", "E-1 to E-7 of V2.4 are approved" in log and "E-1 through E-7" in log, "yes")

    # 14 and 8: the register
    ended = [r for r in rows if r["event"] == "ended"]
    check(14, "One run and one reproduction, with the same bytes", [r["purpose"] for r in rows] == ["development"] * 2 + ["reproduction"] * 2 and len({r["result_sha"] for r in ended}) == 1, f"`{result['result_sha'][:16]}`, twice")
    check(8, "Nothing of 2026: no run, no opening, no second snapshot, no result", {r["period"] for r in rows} == {"development"} and not any((ROOT / n).exists() for n in (gate.OPENING, gate.SECOND)) and len(list((ROOT / gate.RESULTS).iterdir())) == 1, "none")
    p = value["provenance"]
    check(2, "Candles, list and code of the result are the registered ones", p["cases_sha"] == mark == reg["levels_sha"] and p["snapshot_sha"] == gate.sha(gate.dump(reg["snapshot"])) and p["code_sha"] == gate.sha(gate.dump(reg["code"])), "yes")

    # 2: each case, in one state, and each complete one with one result
    for name, k in (("cases", "case"), ("issued", "issued")):
        mine = Counter(c["state"] for c in cases if c[k] == "1")
        s = value["states"][name]
        check(2, f"States of the {name}", (s["total"], s["complete"], s["excluded"], s["open"]) == (sum(mine.values()), mine["complete"], mine["excluded"], 0), f"{s['total']:,} = {s['complete']:,} + {s['excluded']}")
    total = {k: {r: sum(c[r]["count"] for c in t if c[r]) for r in RESULTS} for k, t in value["cases"].items()}
    check(2, "Hits, misses and unresolved are the same in the five tables, and add up to the complete ones", len({tuple(x.values()) for x in total.values()}) == 1 and sum(total["all"].values()) == value["states"]["cases"]["complete"], f"{sum(total['all'].values()):,}")
    wrong = []
    for k, table in value["cases"].items():
        keys = [x for x in (k,) if x != "all"] + ["timeframe", "side", "volume"]
        groups = {}
        for c in cases:
            if c["case"] == "1":
                groups.setdefault(tuple(c[x] for x in keys), []).append(c)
        if {tuple(str(c[x]) for x in keys) for c in table} != set(groups):
            wrong.append(f"{k}: other cells")
        wrong += [f"{k} {[c[x] for x in keys]}: {w}" for c in table for w in cell(c, groups[tuple(str(c[x]) for x in keys)], False)]
    check(2, "Every cell of the descriptions, against the list", not wrong, f"{sum(map(len, value['cases'].values()))} cells, {len(wrong)} wrong")

    # 5: the four comparisons
    primary = [c for c in cases if c["case"] == "1" and c["group"] == "primary" and c["state"] == "complete"]
    of = lambda rows, tf, side: [c for c in rows if (c["timeframe"], c["side"]) == (tf, side)]  # noqa: E731
    wrong = [f"{tf} {side}: {w}" for tf, side in KINDS for w in comparison(value["comparisons"][f"{tf} {side}"], of(primary, tf, side))]
    check(5, "Cases, bands, weights and distances of the four, against the list", not wrong and len(value["comparisons"]) == 4, f"{len(wrong)} wrong")
    check(5, "The verdict of the rule for each interval, written apart", all(verdict(c) == c["verdict"] == c["conclusion"] and not c["label"] for c in value["comparisons"].values()), "; ".join(f"{k}: {c['verdict']}" for k, c in value["comparisons"].items()))

    # 10: the checks that were fixed
    assets = sorted({c["asset"] for c in primary})
    day = {}
    for c in primary:
        k = (c["timeframe"], c["side"], c["opens"])
        if k not in day or (-float(c["week_usdt"]), c["asset"]) < (-float(day[k]["week_usdt"]), day[k]["asset"]):
            day[k] = c
    fixed = {"without BTC and ETH": [c for c in primary if c["asset"] not in ("BTCUSDT", "ETHUSDT")], "one case for each candle and side": list(day.values()), "below 1.50 ATR": [c for c in primary if c["distance"] < 1.5]} | {f"without {a}": [c for c in primary if c["asset"] != a] for a in assets}
    check(10, "The three that were fixed and one for each asset of the primary group, and no other", set(value["sensitivity"]) == set(fixed), f"3 + {len(assets)} = {len(value['sensitivity'])}")
    wrong = [f"{n} {tf} {side}: {w}" for n, x in fixed.items() for tf, side in KINDS for w in comparison(value["sensitivity"][n][f"{tf} {side}"], of(x, tf, side))]
    check(10, "Cases, bands, weights and distances of each one, against the list", not wrong, f"{sum(map(len, value['sensitivity'].values()))} comparisons, {len(wrong)} wrong")
    check(10, "None has a verdict nor a conclusion", not any({"verdict", "conclusion"} & set(c) for x in value["sensitivity"].values() for c in x.values()), "none")
    other = [(n, k, c) for n, x in value["sensitivity"].items() for k, c in x.items() if verdict(c) != value["comparisons"][k]["verdict"]]

    # 12: similar signals
    keys, groups = ("group", "timeframe", "side", "band"), {}
    for c in cases:
        if c["issued"] == "1":
            groups.setdefault(tuple(c[x] for x in keys), []).append(c)
    wrong = [f"{[c[x] for x in keys]}: {w}" for c in value["similar"] for w in cell(c, groups.get(tuple(c[x] for x in keys), []) or [dict(state="", month=0, opens="")], True)]
    told = [c for c in value["similar"] if c["enough"]]
    check(12, "Each cell against the list: group, denominator, months, dates, minimum, and an interval that is never narrower than Wilson's", not wrong and {tuple(c[x] for x in keys) for c in value["similar"]} == set(groups), f"{len(groups)} cells, {len(wrong)} wrong")
    check(12, "Below 30 signals or 12 months nothing is told", all(c[k] is None for c in value["similar"] if not c["enough"] for k in RESULTS), f"{len(told)} told, {len(groups) - len(told)} silent")
    check(12, "All the issued ones are in one cell", sum(c["total"] for c in value["similar"]) == value["states"]["issued"]["total"], f"{value['states']['issued']['total']:,}")

    text = (DOCS / "V2_4_REPORT.md").read_text(encoding="utf-8")
    again = report.render(value | dict(sha=result["result_sha"]), None, [(r, True) for r in gate.results(rows)])
    check(11, "The report is the one that the recorded result gives, letter by letter", text == again, "the same")
    check(11, "Its limits are the registered ones", all(f"- {x}" in text for x in report.LIMITS), f"{len(report.LIMITS)} of {len(report.LIMITS)}")

    span = lambda c: "no estimate: " + c["reason"] if c["estimate"] is None else f"{c['estimate']:.1f} ({c['low']:.1f} to {c['high']:.1f})"  # noqa: E731
    out = ["# V2.4 — Evidence of the result of 2017 to 2025", "", f"Generated by `evaluation_evidence.py`, {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC. **It repeats no run and calculates no outcome.** The counts are made again from the registered list, without the code that made the result.", "",
           f"Result `{result['result_sha']}`. Registration `{reg_sha}`.", "", f"**RESULT: {'FAILED: ' + '; '.join(failed) if failed else 'OK'}**, {len(checks)} checks.", "", report.table(["Criterion", "What", "Found", ""], checks), "",
           "## What the checks say of the result", "", "E-7 asks for it to be said when the check below 1.50 ATR says something else than the result. For each of the 116 comparisons, the rule of the verdict was tried on its interval, only to know that. **It gives them no verdict.**", "",
           report.table(["Check", "Comparison", "In the check", "In the result", "What is different"], [[n, k, span(c), span(value["comparisons"][k]), "its interval goes beyond 10 points, and the one of the result does not" if value["comparisons"][k]["verdict"] == "unfavorable" else "it would have crossed a limit of the rule"] for n, k, c in other] or [["none", "", "", "", ""]]), "",
           "## What can be told of similar signals, in the words of E-4", "", f"{value['states']['issued']['excluded']} issued signals are left out for a missing candle, and {value['left_out_between_periods']['issued']} between periods.", "", report.table(["Group", "Timeframe", "Side", "Band", "Sentence"], [[*(c[x] for x in keys), sentence(c)] for c in told]), "",
           "## What this page does not count again", "", "- **Whether each case was a hit.** That needs the prices after it. The run calculates it in two ways that share no code and stops if one case differs: `evaluate.results`; and compares the four comparisons with the frozen reference, and stops if one differs: `evaluate.evaluate`, `analysis.same_as_reference`. A result exists only if both agreed.",
           "- The estimates and intervals of the 116 checks and the part by months of the intervals of the shares. They come from the same code as the four comparisons, and from a reproduction with the same bytes.", ""]
    (DOCS / "V2_4_RESULT_EVIDENCE.md").write_text("\n".join(out), encoding="utf-8")
    (DOCS / "V2_4_FIRST_PAGE.md").write_text(first_page(value, other, span), encoding="utf-8")
    print("\n".join(out[:12]) if not failed else "\n".join(map(str, failed)))
    print(f"RESULT: {'FAILED' if failed else 'OK'}, {len(checks)} checks")
    return int(bool(failed))


if __name__ == "__main__":
    sys.exit(main())
