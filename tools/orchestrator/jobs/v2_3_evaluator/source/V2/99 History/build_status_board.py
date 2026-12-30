"""Generate V2/STATUS_BOARD.html from the V2 tracking documents.

Usage:  python3 build_status_board.py          validate and write the board
        python3 build_status_board.py --check  exit 1 unless the board is exactly
                                               what the documents produce now

Standard library only. Reads Markdown, writes one HTML file, changes no state.
It enforces MASTER_STATUS §3 and §8 on what is written. It cannot know who wrote it.
"""
import html
import re
import sys
from datetime import date
from pathlib import Path
from urllib.parse import quote, unquote

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
BOARD = HERE.parent / "STATUS_BOARD.html"
STEPS = ["Scoped", "Authorized", "In progress", "Delivered", "Audited", "Accepted"]
PHASES = {"Not started": -1, "Returned": 3}
PHASES.update({s: i for i, s in enumerate(STEPS)})
TYPES = {"Planning", "Implementation"}
DELIVERIES = {"First", "Outside"}
AUDITORS = {"Owner", "ChatGPT", "Owner and ChatGPT"}
BLOCKING = ("D1", "D2", "D3")
LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")


def fail(message):
    sys.exit(f"Board not generated: {message}")


def table(text, first, name):
    """Rows, as dicts, of the first table whose header starts with `first`."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.startswith(f"| {first} |"):
            head = [c.strip() for c in line.strip()[1:-1].split("|")]
            rows = []
            for row in lines[i + 2:]:
                if not row.startswith("|"):
                    break
                cells = [c.strip() for c in row.strip()[1:-1].split("|")]
                if len(cells) != len(head):
                    fail(f"{name}: row has {len(cells)} cells, expected {len(head)}: {row}")
                rows.append(dict(zip(head, cells)))
            return rows
    fail(f"{name}: no table starting with '{first}'")


def section(text, heading, name):
    m = re.search(rf"^{re.escape(heading)}.*?\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    return m.group(1) if m else fail(f"{name}: section '{heading}' not found")


def day(value, where):
    try:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            raise ValueError
        return date.fromisoformat(value)
    except ValueError:
        fail(f"{where}: '{value}' is not a YYYY-MM-DD date")


def target(href, where):
    """Existing file inside the repository that a relative link points to."""
    path = (HERE / unquote(href.split("#")[0])).resolve()
    if ":" in href or ROOT not in path.parents or not path.is_file():
        fail(f"{where}: link does not reach a file in the repository: {href}")
    return path


def fmt(text, where="board"):
    def link(m):
        path = target(html.unescape(m.group(2)), where)
        try:
            href = path.relative_to(BOARD.parent).as_posix()
        except ValueError:
            href = "../" + path.relative_to(ROOT).as_posix()
        return f'<a href="{quote(href)}">{m.group(1)}</a>'

    return re.sub(r"`([^`]+)`", r"<code>\1</code>", LINK.sub(link, html.escape(text)))


def load_record(b, name, text):
    """Read one block record and check it against the block's phase."""
    phase, at, planning = b["Phase"], PHASES[b["Phase"]], b["Type"] == "Planning"
    who = f"{b['Block']} ({name})"
    gates = {}
    for g in table(section(text, "## Gates", name), "Gate", name):
        if g["Gate"] in gates:
            fail(f"{who}: gate {g['Gate']} appears twice")
        if (g["Date"] == "—") != (g["By"] == "—"):
            fail(f"{who}: gate {g['Gate']} needs both a date and who gave it")
        g["given"] = None if g["Date"] == "—" else day(g["Date"], f"{who}, gate {g['Gate']}")
        gates[g["Gate"]] = g
    second = "Opened" if planning else "Authorized"
    expected = {"Scoped", second, "Delivered", "Accepted"}
    if set(gates) != expected:
        fail(f"{who}: a {b['Type'].lower()} block needs exactly these gates: {', '.join(sorted(expected))}")
    for gate, giver in (("Authorized", "Owner"), ("Accepted", "Owner"), ("Delivered", "Claude"), ("Scoped", "Claude")):
        g = gates.get(gate)
        if g and g["given"] and not (g["By"] == giver or giver == "Claude" and g["By"].startswith("Claude")):
            fail(f"{who}: gate {gate} must be given by {giver}, not '{g['By']}'")

    criteria = table(section(text, "## Acceptance criteria", name), "#", name)
    numbers = [c["#"] for c in criteria]
    if not criteria or len(set(numbers)) != len(numbers):
        fail(f"{who}: criteria are missing or repeated")
    latest, last_day = {}, None
    for v in table(section(text, "## Audit record", name), "Date", name):
        when = day(v["Date"], f"{who}, audit record")
        if last_day and when < last_day:
            fail(f"{who}: audit rows are out of date order")
        last_day = when
        if v["Auditor"] not in AUDITORS:
            fail(f"{who}: '{v['Auditor']}' cannot audit; use one of: {', '.join(sorted(AUDITORS))}")
        if v["Verdict"] not in ("Verified", "Rejected"):
            fail(f"{who}: unknown verdict '{v['Verdict']}'")
        for n in numbers if v["Criteria"] == "All" else [x.strip() for x in v["Criteria"].split(",")]:
            if n not in numbers:
                fail(f"{who}: audit row names unknown criterion '{n}'")
            latest[n] = v["Verdict"]
    for c in criteria:
        at_c = f"{who}, criterion {c['#']}"
        if c["Delivery"] not in ("Open", "Done") or c["Audit"] not in ("Pending", "Verified", "Rejected"):
            fail(f"{at_c}: unknown state")
        if c["Delivery"] == "Done" and not LINK.search(c["Evidence"]):
            fail(f"{at_c}: Done without a link to its evidence")
        if c["Audit"] == "Verified" and c["Delivery"] != "Done":
            fail(f"{at_c}: Verified but not delivered")
        recorded = latest.get(c["#"], "Pending")
        c["again"] = c["Audit"] == "Pending" and recorded == "Rejected" and phase == "Delivered"
        if c["Audit"] != recorded and not c["again"]:
            fail(f"{at_c}: shows {c['Audit']} but the audit record says {recorded}")

    rejected = [c["#"] for c in criteria if c["Audit"] == "Rejected"]
    if bool(rejected) != (phase == "Returned"):
        fail(f"{who}: phase is '{phase}' with {len(rejected)} rejected criteria; a rejection means Returned")
    need = ["Scoped"]
    if at >= 1:
        need.append(second)
    if at >= 3 and phase != "Returned":
        need.append("Delivered")
    if phase == "Accepted":
        need.append("Accepted")
    for gate in need:
        if not gates[gate]["given"]:
            fail(f"{who}: phase '{phase}' needs a dated {gate} gate")
    if phase == "Authorized" and planning:
        fail(f"{who}: a planning block is Opened, not Authorized")
    if gates["Accepted"]["given"] and phase != "Accepted":
        fail(f"{who}: acceptance is recorded but the phase is '{phase}'")
    if at >= 3 and phase != "Returned" and any(c["Delivery"] != "Done" for c in criteria):
        left = sum(c["Delivery"] != "Done" for c in criteria)
        fail(f"{who}: phase '{phase}' with {left} of {len(criteria)} criteria still open")
    if at >= 4 and any(c["Audit"] != "Verified" for c in criteria):
        fail(f"{who}: phase '{phase}' without a Verified verdict for every criterion")
    if phase == "Accepted" and gates["Accepted"]["given"] < last_day:
        fail(f"{who}: acceptance is dated before the last audit verdict")
    b["criteria"], b["gates"], b["second"] = criteria, gates, second
    b["parts"] = load_parts(b, who, text, name) if "\n## Authorization by stage" in text else []


def load_parts(b, who, text, name):
    """Stage A, spending and Stage B: each needs its own dated owner entry."""
    rows = table(section(text, "## Authorization by stage", name), "Part", name)
    if [r["Part"] for r in rows] != ["Stage A", "Spending", "Stage B"]:
        fail(f"{who}: authorization by stage needs exactly Stage A, Spending and Stage B")
    for r in rows:
        if (r["Date"] == "—") != (r["By"] == "—"):
            fail(f"{who}: {r['Part']} needs both a date and who gave it")
        r["given"] = None if r["Date"] == "—" else day(r["Date"], f"{who}, {r['Part']}")
        if r["given"] and r["By"] != "Owner":
            fail(f"{who}: {r['Part']} must be authorized by Owner, not '{r['By']}'")
    a, spending, second = (r["given"] for r in rows)
    if a != b["gates"]["Authorized"]["given"]:
        fail(f"{who}: the Authorized gate and the Stage A row must carry the same date")
    if (spending or second) and not a:
        fail(f"{who}: Spending and Stage B cannot be authorized before Stage A")
    if any(c["#"][0] not in "AB" for c in b["criteria"]):
        fail(f"{who}: every criterion must start with A or B")
    if second and any(c["#"][0] == "A" and c["Audit"] != "Verified" for c in b["criteria"]):
        fail(f"{who}: Stage B cannot be authorized until every Stage A criterion is Verified")
    if not a and any(c["Delivery"] == "Done" for c in b["criteria"]):
        fail(f"{who}: a criterion is Done and Stage A is not authorized")
    if not second and any(c["#"][0] == "B" and c["Delivery"] == "Done" for c in b["criteria"]):
        fail(f"{who}: a Stage B criterion is Done and Stage B is not authorized")
    return rows


def load():
    def read(name):
        path = HERE / name
        return path.read_text(encoding="utf-8") if path.is_file() else fail(f"{name} does not exist")

    master, log = read("MASTER_STATUS.md"), read("V2_DECISION_LOG.md")
    states = {}
    decisions = table(section(log, "## Open decisions", "Decision log"), "ID", "Decision log")
    for x in decisions:
        m = re.fullmatch(r"DECIDED (\S+)", x["State"])
        if m:
            day(m.group(1), f"Decision {x['ID']}")
        elif x["State"] != "OPEN":
            fail(f"Decision {x['ID']}: state must be OPEN or DECIDED YYYY-MM-DD")
        states[x["ID"]] = bool(m)
        papers = sorted(HERE.glob(f"V2_{x['ID'].split('-')[0]}_*_OPTIONS.md"))
        if len(papers) != 1:
            fail(f"Decision {x['ID']}: expected one options paper, found {len(papers)}")
        x["paper"] = f"[Options paper]({quote(papers[0].name)})"
    undecided = [d for d in BLOCKING if not states.get(d)]

    blocks = table(section(master, "## 9.", "MASTER_STATUS"), "Block", "MASTER_STATUS §9")
    for b in blocks:
        if b["Phase"] not in PHASES or b["Type"] not in TYPES or b["Delivery"] not in DELIVERIES:
            fail(f"{b['Block']}: unknown phase, type or delivery")
        if b["Record"] == "—":
            if b["Phase"] != "Not started":
                fail(f"{b['Block']} is '{b['Phase']}' but has no record")
            continue
        if b["Phase"] == "Not started":
            fail(f"{b['Block']} has a record, so it is at least Scoped")
        m = LINK.fullmatch(b["Record"])
        if not m:
            fail(f"{b['Block']}: the record must be one link")
        path = target(m.group(2), b["Block"])
        load_record(b, path.name, path.read_text(encoding="utf-8"))
        given = b["gates"].get("Authorized", {}).get("given")
        if b["Delivery"] == "Outside" and (given or PHASES[b["Phase"]] >= 1):
            fail(f"{b['Block']}: outside the first delivery, so it cannot be authorized")
        if undecided and b["Type"] == "Implementation" and (given or PHASES[b["Phase"]] >= 1):
            fail(f"{b['Block']}: cannot be authorized while {', '.join(undecided)} is undecided")

    flags = re.search(r"```text\n(.*?)```", section(master, "## 7.", "MASTER_STATUS"), re.S)
    revision = re.search(r"Document revision: (\S+)", master)
    if not flags or not revision:
        fail("MASTER_STATUS: flags or revision not found")
    top = table(master, "Rev", "MASTER_STATUS §11")[0]
    if top["Rev"] != revision.group(1):
        fail("MASTER_STATUS: the header revision is not the latest in the history")
    return {
        "blocks": blocks, "decisions": decisions, "undecided": undecided,
        "flags": [[p.strip() for p in f.split("=")] for f in flags.group(1).strip().splitlines()],
        "revision": f"{top['Rev']} ({top['Date']})",
    }


def track(b):
    phase, at = b["Phase"], PHASES[b["Phase"]]
    out = []
    for i, step in enumerate(STEPS):
        label = "Opened" if i == 1 and b["Type"] == "Planning" else step
        state = "todo"
        if i < at or (i == at and phase == "Accepted"):
            state = "done"
        elif i == at:
            state, label = ("back", "Returned") if phase == "Returned" else ("now", label)
        out.append(f'<li class="{state}"><span>{label}</span></li>')
    return f'<ol class="track" aria-label="Phase: {phase}">{"".join(out)}</ol>'


def permission(b):
    if b["Type"] == "Planning":
        return f"Planning opened {b['gates']['Opened']['Date']}. No implementation authorization."
    if b["Delivery"] == "Outside":
        return "Outside the first delivery. Not committed."
    gate = b.get("gates", {}).get("Authorized")
    if not (gate and gate["given"]):
        return "Not authorized."
    if not b["parts"]:
        return f"Authorized by the owner {gate['Date']}."
    given = ", ".join(f"{r['Part']} ({r['Date']})" for r in b["parts"] if r["given"])
    left = ", ".join(r["Part"] for r in b["parts"] if not r["given"])
    return f"Authorized by the owner: {given}." + (f" Not authorized: {left}." if left else "")


def render(d):
    accepted = sum(b["Phase"] == "Accepted" for b in d["blocks"])
    active = [b for b in d["blocks"] if PHASES[b["Phase"]] >= 0 and b["Phase"] != "Accepted"]
    now = "".join(
        f'<p class="next"><b>{fmt(b["Block"])}</b> {fmt(b["Waiting on"])}</p>' for b in active
    ) or '<p class="next">No block is active.</p>'
    impl = [b for b in d["blocks"] if b["Type"] == "Implementation" and b["Delivery"] == "First"]
    given = sum(bool(b.get("gates") and b["gates"]["Authorized"]["given"]) for b in impl)
    partial = [b["Block"] for b in impl if b.get("parts") and b["gates"]["Authorized"]["given"]
               and not all(r["given"] for r in b["parts"])]
    left = d["undecided"]
    gate = (
        f"First delivery: signals only. {given} of its {len(impl)} implementation blocks authorized"
        + (f" ({', '.join(partial)} only in part). " if partial else ". ")
        + (f"Still undecided: {', '.join(left)}. " if left else "D1, D2 and D3 are decided. ")
        + "Each block also needs its own dated authorization from the owner."
    )
    rows = "".join(
        f'<article class="{"idle" if b["Phase"] == "Not started" else ""}">'
        f'<div class="what"><h3>{fmt(b["Block"])}</h3><p>{fmt(b["Work"])}</p>'
        f'<small>{fmt(b["Chat"])} chat. Technical dependency: {fmt(b["Technical dependency"])}</small>'
        f'<small>{fmt(permission(b))}</small>'
        + (f'<small>Record: {fmt(b["Record"])}</small>' if b["Record"] != "—" else "")
        + f'</div><div>{track(b)}<p class="phase">{fmt(b["Phase"])}</p></div></article>'
        for b in d["blocks"]
    )
    crit = ""
    for b in active:
        cs = b["criteria"]
        done = sum(c["Delivery"] == "Done" for c in cs)
        ok = sum(c["Audit"] == "Verified" for c in cs)
        body = "".join(
            f'<tr><td>{fmt(c["#"])}</td><td>{fmt(c["Criterion"])}'
            + (f'<small>Evidence: {fmt(c["Evidence"], b["Block"])}</small>' if c["Evidence"] != "—" else "")
            + f'</td><td><i class="{c["Delivery"].lower()}">{c["Delivery"]}</i></td>'
            f'<td><i class="{c["Audit"].lower()}">{"Pending re-audit" if c["again"] else c["Audit"]}</i></td></tr>'
            for c in cs
        )
        steps = "".join(
            f'<tr><td>{g["Gate"]}</td><td>{fmt(g["Date"]) if g["given"] else "Not given"}</td>'
            f'<td>{fmt(g["By"]) if g["given"] else ""}</td><td>{fmt(g["Statement"]) if g["given"] else ""}</td></tr>'
            for g in b["gates"].values()
        )
        crit += (
            f'<section><h2>{fmt(b["Block"])} acceptance criteria</h2>'
            f'<p class="sum">Delivered by Claude: <b>{done} of {len(cs)}</b>. '
            f'Verified in audit: <b>{ok} of {len(cs)}</b>.</p>'
            f'<div class="scroll"><table><tr><th>#</th><th>Criterion and evidence</th>'
            f'<th>Delivery</th><th>Audit</th></tr>{body}</table></div></section>'
            f'<section><h2>{fmt(b["Block"])} gates</h2><div class="scroll"><table><tr><th>Gate</th>'
            f'<th>Date</th><th>By</th><th>Statement</th></tr>{steps}</table></div></section>'
        )
    decisions = "".join(
        f'<tr><td><b>{fmt(x["ID"])}</b></td><td>{fmt(x["Decision"])}<small>{fmt(x["paper"])}</small></td>'
        f'<td><i class="{"open" if x["State"] == "OPEN" else "done"}">{fmt(x["State"].capitalize())}</i></td></tr>'
        for x in d["decisions"]
    )
    flags = "".join(f"<tr><td><code>{fmt(k)}</code></td><td>{fmt(v)}</td></tr>" for k, v in d["flags"])
    sources = fmt(f"[MASTER_STATUS.md](MASTER_STATUS.md) rev {d['revision']}, [V2_DECISION_LOG.md](V2_DECISION_LOG.md)")
    return TEMPLATE.format(
        accepted=accepted, total=len(d["blocks"]), now=now, gate=gate, rows=rows, crit=crit,
        decisions=decisions, flags=flags, sources=sources,
    )


TEMPLATE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>SULTAN V2 status</title><style>
:root{{color-scheme:light dark;--bg:#f6f7f5;--fg:#19231f;--mut:#5b6863;--line:#d5dbd7;--done:#1d7354;--now:#a85a00;--bad:#b3362b}}
@media(prefers-color-scheme:dark){{:root{{--bg:#131a18;--fg:#e6ece9;--mut:#9aa8a2;--line:#2f3a36;--done:#5cc09a;--now:#eba44c;--bad:#f08a7e}}}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 -apple-system,"Segoe UI",system-ui,sans-serif}}
main{{max-width:1040px;margin:auto;padding:40px 24px 64px}}h1{{font-size:30px;line-height:1.2;margin:0}}h2{{font-size:20px;margin:0 0 12px}}h3{{font-size:16px;margin:0}}p{{margin:0}}
section{{margin-top:48px}}small{{display:block;color:var(--mut);font-size:14px;overflow-wrap:anywhere}}code{{font:14px ui-monospace,Menlo,monospace;overflow-wrap:anywhere}}
header p,.sum{{color:var(--mut);margin:4px 0 12px}}.sum b{{color:var(--fg)}}
a{{color:inherit;text-underline-offset:3px}}a:hover{{color:var(--done)}}a:focus-visible{{outline:2px solid var(--now);outline-offset:2px}}.gate{{color:var(--mut);margin-top:12px;max-width:70ch}}
.next{{font-size:20px;margin-top:4px}}.next b{{color:var(--now);margin-right:8px}}
article{{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,6fr);gap:32px;padding:18px 0;border-top:1px solid var(--line)}}
.idle .what p,.idle h3{{color:var(--mut)}}
.track{{list-style:none;margin:6px 0 0;padding:0;display:grid;grid-template-columns:repeat(6,1fr);gap:4px}}
.track li{{border-top:6px solid var(--line);padding-top:6px;font-size:13px;color:var(--mut)}}
.track .done{{border-color:var(--done)}}.track .now{{border-color:var(--now);color:var(--fg);font-weight:600}}.track .back{{border-color:var(--bad);color:var(--fg);font-weight:600}}
.phase{{display:none}}.scroll{{overflow-x:auto}}table{{border-collapse:collapse;width:100%}}
th,td{{text-align:left;vertical-align:top;padding:10px 16px 10px 0;border-top:1px solid var(--line)}}th{{font-size:14px;color:var(--mut);font-weight:500;border:0}}
i{{font-style:normal;font-weight:600;white-space:nowrap}}.done,.verified{{color:var(--done)}}.track .done{{color:var(--mut)}}.open{{color:var(--now)}}.pending{{color:var(--mut)}}.rejected{{color:var(--bad)}}
footer{{margin-top:48px;color:var(--mut);font-size:14px}}
@media(max-width:700px){{main{{padding:24px 16px 48px}}article{{grid-template-columns:1fr;gap:8px}}.track span{{display:none}}.phase{{display:block;font-size:14px;margin-top:4px}}}}
</style></head><body><main>
<header><h1>SULTAN V2 status</h1><p>{accepted} of {total} blocks accepted</p></header>
<section><h2>Waiting on</h2>{now}<p class="gate">{gate}</p></section>
<section><h2>Blocks</h2>{rows}</section>
{crit}
<section><h2>Decisions</h2><div class="scroll"><table>{decisions}</table></div></section>
<section><h2>Governance flags</h2><div class="scroll"><table>{flags}</table></div></section>
<footer>Generated from {sources} and the block records. Do not edit: run <code>build_status_board.py</code>.</footer>
</main></body></html>
"""


if __name__ == "__main__":
    board = render(load())
    if "--check" in sys.argv[1:]:
        if not BOARD.is_file() or BOARD.read_bytes() != board.encode("utf-8"):
            sys.exit("Board does not match its documents: sources changed or the board was altered.")
        print("Board matches its source documents exactly.")
    else:
        BOARD.write_bytes(board.encode("utf-8"))
        print(f"Wrote {BOARD.name}")
