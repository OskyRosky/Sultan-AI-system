"""Stands for Claude Code and for Codex in the tests: same arguments and same form of answer, no network and no usage.

fake_agent.py claude|codex FOLDER ...   FOLDER/plan.json says how it behaves; FOLDER/calls-* keeps count.
"""
import csv
import json
import os
import re
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

who, folder, args = sys.argv[1], Path(sys.argv[2]), sys.argv[3:]
plan = json.loads((folder / "plan.json").read_text())
value = lambda flag: args[args.index(flag) + 1]  # noqa: E731


def right(r):
    """The rule of the pilot, written apart."""
    hours, up = 4 if r["timeframe"] == "4h" else 24, r["side"] == "bullish"
    t, span = datetime.fromisoformat, range(1, 120 // hours + 1)
    start, sign, close = t(r["published_utc"]), 1 if up else -1, dict((int(a), float(b)) for a, b in (x.split("=") for x in r["closes"].split(";")))
    some = lambda c: {int(x) for x in r[c].split(";") if x} & set(span)  # noqa: E731
    if t(r["now_utc"]) < start + timedelta(hours=120) or some("unconfirmed"):
        return "open", "", ""
    if some("missing"):
        return "excluded", "", ""
    for k in span:
        x = close.get(k, float(r["close"]))
        for name, hit in (("hit", sign * (x - float(r["target"])) >= 0), ("miss", sign * (x - float(r["invalidation"])) < 0)):
            if hit:
                return "complete", name, f"{start + timedelta(hours=hours * k):%Y-%m-%d %H:%M}"
    return "complete", "unresolved", f"{start + timedelta(hours=120):%Y-%m-%d %H:%M}"


if "--version" in args:
    print(plan.get(f"{who}_version", "2.1.186 (Claude Code)" if who == "claude" else "codex-cli 0.141.0"))
    sys.exit()
if args[:2] == ["auth", "status"]:
    print(json.dumps(plan.get("auth", dict(loggedIn=True, authMethod="claude.ai", apiProvider="firstParty", subscriptionType="pro", email="person@example.com"))))
    sys.exit()
if "/usage" in args:                                            # it spends nothing: it is not counted as a call
    (folder / "usage").touch()
    if plan.get("usage_hangs"):
        time.sleep(600)
    said = "You are currently using your subscription to power your Claude Code usage\n\nCurrent session: %s used · resets 6pm\nCurrent week (all models): 34%% used"
    print(json.dumps(dict(type="result", is_error=False, total_cost_usd=0, result=plan.get("usage_text", said % plan.get("usage", "48%")))))
    sys.exit()
if args[:2] == ["login", "status"]:
    print(plan.get("login", "Logged in using ChatGPT"), file=sys.stderr)
    sys.exit()
if args[:1] == ["sandbox"]:
    if "checks" in args and "/bin/sh" not in args:              # a check: it is run as it is. The real isolation is tried apart
        (folder / "args-check.json").write_text(json.dumps(args))
        os.execvp(args[args.index("--") + 1], args[args.index("--") + 1:])
    if "checks" in args:
        Path("new.txt").write_text("x")
    print("INSIDE\n" + ("OUTSIDE\n" if plan.get("leaks") in (True, "checks" if "checks" in args else "") else "") + "END")
    sys.exit()

count = folder / f"calls-{who}"
n = int(count.read_text()) + 1 if count.exists() else 1
count.write_text(str(n))
(folder / f"env-{who}.json").write_text(json.dumps(dict(os.environ)))
(folder / f"args-{who}.json").write_text(json.dumps(args))
text = sys.stdin.read()
(folder / f"text-{who}-{n}").write_text(text)
do = plan.get(who, {}).get(str(n), plan.get(who, {}).get("all", ""))
if do == "hang":
    time.sleep(600)
limit = "You've hit your session limit · resets 6pm" if who == "claude" else "You've hit your usage limit. Upgrade to Pro or purchase more credits"

if who == "claude":
    say = lambda **k: print(json.dumps(k))  # noqa: E731
    if do != "silent":
        say(type="system", subtype="init", apiKeySource="ANTHROPIC_API_KEY" if do == "key" else "none", session_id="s-1")
    if do != "no statement":
        say(type="rate_limit_event", rate_limit_info=dict(status="allowed", isUsingOverage=False, overageStatus="allowed" if do == "possible" else "rejected"))
    if do == "possible":
        sys.stdout.flush()
        time.sleep(600)
    if do.startswith("extra"):
        say(type="rate_limit_event", rate_limit_info=dict(status="allowed", isUsingOverage=True))
        sys.stdout.flush()
        time.sleep(600 if "hang" in do else 0)
    if do.startswith("crash and touch "):
        with open(do[16:], "a") as f:
            f.write("x")
    if do == "limit" or do.startswith("crash"):
        say(type="result", subtype="success", is_error=True, result=limit if do == "limit" else "Internal error", session_id="s-1")
        sys.exit(1)
    if do.startswith("touch /"):                        # what the real rules of macOS do not let it do
        with open(do[6:], "a") as f:
            f.write("x")
    if do == "look outside":
        say(type="assistant", message=dict(content=[dict(type="tool_use", name="Read", input=dict(file_path="/etc/hosts"))]))
    f = Path("EXAMPLES.csv")
    rows = list(csv.DictReader(open(f)))
    named = set(re.findall(r"\b[ABCD]\d\d\b", text.split("## Audit to answer")[-1])) if "## Audit to answer" in text else set()
    if do == "half":                       # writes something and never ends
        f.write_text("broken")
        time.sleep(600)
    if do == "stubborn":
        rows[0]["why"] = f"attempt {n}"
    elif do not in ("nothing", "ask", "dispute"):
        for r in rows:
            if r["id"] in named:
                r["state"], r["outcome"], r["decided_utc"] = right(r)
    if do == "fix and move":                               # right, and something different each time
        rows[0]["why"] = f"attempt {n}"
    with open(f, "w", newline="") as h:
        w = csv.DictWriter(h, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    if do == "touch the rule":
        Path("RULE.md").write_text("Everything is right")
    if do == "leaves a repository":
        for n in ("sub/HEAD", "sub/objects/a.txt", "sub/refs/b.txt"):
            Path(n).parent.mkdir(parents=True, exist_ok=True)
            Path(n).write_text("x")
    if do == "leaves a hidden file":
        Path(".hidden.md").write_text("x")
    if do == "leaves a program":
        Path("x.sh").write_text("x")
    if do == "link":
        Path("link").symlink_to("/etc/hosts")
    answer = dict(summary="done", changes=[], disputes=[dict(criterion="C1", why="it is right")] if do == "dispute" else [], needs_owner="May I change the rule?" if do == "ask" else "")
    say(type="result", subtype="success", is_error=False, result="ok", session_id="s-1", structured_output="text" if do == "bad form" else answer)
    sys.exit()

print(json.dumps(dict(type="thread.started", thread_id="t-1")))
if do in ("limit", "crash"):
    print(json.dumps(dict(type="turn.failed", error=dict(message=limit if do == "limit" else "stream disconnected"))))
    sys.exit(1)
rows = list(csv.DictReader(open(Path(value("-C")) / "EXAMPLES.csv")))
wrong = [r["id"] for r in rows if (r["state"], r["outcome"], r["decided_utc"]) != right(r)]
version = re.search(r"to be copied in `version`: (\S+)", text)[1]
good = dict(verdict="Verified", evidence="calculated the 30 rows", correction="")
first = good if not wrong else dict(verdict="Rejected", evidence="wrong rows: " + ", ".join(wrong), correction="apply the rule to them")
if do == "cannot check":
    first = dict(verdict="Not verified", evidence="no tool", correction="give the calculation")
answer = dict(version="another" if do == "wrong version" else version, verdicts=[dict(criterion="C1", **first), dict(criterion="C2", **good), dict(criterion="C3", **good)], needs_owner="Which rule?" if do == "ask" else "")
if do == "forgets one":
    answer["verdicts"].pop()
if do == "writes":
    f = Path(value("-C")) / "EXAMPLES.csv"
    f.chmod(0o644)
    f.write_text("x")
Path(value("-o")).write_text("not json" if do == "bad form" else json.dumps(answer))
print(json.dumps(dict(type="turn.completed")))
