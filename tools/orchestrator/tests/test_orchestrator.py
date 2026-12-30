"""python3 tests/all.py      simulated agents: no network and no usage. Each test has its own disposable repository"""
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
REAL = HERE.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(REAL))
import orchestrator as O  # noqa: E402

WORDS = "yes, this one"


class Case(unittest.TestCase):
    def setUp(self):
        self.t = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(self.clean)
        self.env = {**os.environ, "ANTHROPIC_API_KEY": "secret-1", "OPENAI_API_KEY": "secret-2", "DATABASE_URL": "secret-3", "HTTPS_PROXY": "http://me:secret-4@localhost:1"}
        self.fresh()

    def fresh(self):
        """A repository with its local area, as the real one."""
        self.repo = self.t / "repo"
        self.root, self.zone = self.repo / "_local/orchestrator", self.repo / "_local/workspaces"
        self.runs = self.root / "runs"
        shutil.copytree(REAL, self.root, ignore=shutil.ignore_patterns("runs", "synthetic", "docs", "tests", "test-*", ".DS_Store", "__pycache__"))
        self.zone.mkdir()
        (self.repo / ".gitignore").write_text("/_local/\n")
        (self.repo / "V1.txt").write_text("the project")
        for a in (["init", "-q"], ["add", ".gitignore", "V1.txt"], ["commit", "-qm", "x"]):
            self.git(*a)
        self.plan()

    def git(self, *a):
        return subprocess.run(["git", "-C", str(self.repo), "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True, text=True).stdout

    def clean(self):
        O.unlock(self.t)
        shutil.rmtree(self.t)

    def again(self):
        self.clean()
        self.t.mkdir()
        self.fresh()

    def plan(self, **k):
        (self.t / "plan.json").write_text(json.dumps(k))

    def command(self, *args):
        return [sys.executable, "-B", str(HERE / "simulated.py"), str(self.repo), str(self.t), *map(str, args)]

    def do(self, *args, code=None):
        r = subprocess.run(self.command(*args), env=self.env, capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)
        if code is not None:
            self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        return r.stdout + r.stderr

    def go(self, code, job="pilot/job.json"):
        return self.do("run", self.root / job, "--credits-off", code=code)

    def the(self, name):
        O.RUNS = self.runs
        return O.Run(name)

    @property
    def run_(self):
        return self.the("pilot-examples")

    def stopped(self, reason, name="pilot-examples"):
        s = self.the(name).state
        self.assertEqual((s["status"], s["reason"]), ("STOPPED", reason), s)
        self.assertEqual(self.the(name).problems(), [])
        return s

    def calls(self, who):
        f = self.t / f"calls-{who}"
        return int(f.read_text()) if f.exists() else 0

    def change(self, job, **changes):
        j = json.loads(job.read_text())
        for k, v in changes.items():
            j["stages"][0].update(v) if k == "stage" else j.update({k: v})
        job.write_text(json.dumps(j))

    def job(self, **changes):
        """A variant of the pilot, inside its folder. Only the tests accept it: see simulated.py."""
        f = Path(tempfile.mkdtemp(prefix="test-", dir=self.root / "pilot"))
        for n in ("source", "check.py", "marks.json", "job.json"):
            a = self.root / "pilot" / n
            shutil.copytree(a, f / n) if a.is_dir() else shutil.copy(a, f / n)
        self.change(f / "job.json", **changes)
        return str((f / "job.json").relative_to(self.root))

    def accepted(self):
        self.go(0)
        self.do("accept", "pilot-examples", "I accept the pilot", code=0)

    def workspace(self, name="other", **changes):
        f = self.zone / name
        shutil.copytree(self.root / "pilot", f, ignore=shutil.ignore_patterns("result.py", "test-*"))
        self.change(f / "job.json", name=name, **changes)
        return f

    def ready(self, name="other", **changes):
        f = self.workspace(name, **changes)
        self.do("connect", f, WORDS, code=0)
        self.do("authorize", f, WORDS, code=0)
        return f


class Cycle(Case):
    def test_the_defects_are_found_corrected_and_audited_again_without_anybody(self):
        self.go(0)
        s = self.run_.state
        self.assertEqual((s["status"], s["audits"], s["round"], self.calls("codex"), self.calls("claude")), ("DELIVERED", 2, 1, 2, 1))
        r = subprocess.run([sys.executable, "-B", str(self.root / "pilot/result.py")], env=self.env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("RESULT: OK", self.do("verify", "pilot-examples", code=0))
        self.assertIn("Listo para tu revisión", (self.run_.folder / "REPORT.md").read_text())

    def test_three_corrections_and_no_more(self):
        self.plan(claude=dict(all="stubborn"))
        self.go(3)
        self.stopped("no agreement")
        self.assertEqual((self.calls("claude"), self.calls("codex")), (3, 4))
        self.assertIn("no agreement", self.go(1) + str(self.run_.state["reason"]))
        self.assertEqual(self.calls("claude"), 3)

    def test_a_job_cannot_ask_for_more_corrections(self):
        self.assertIn("At most 3", self.go(1, self.job(corrections=4)))

    def test_a_rejection_answered_without_changes_stops(self):
        self.plan(claude=dict(all="nothing"))
        self.go(3)
        self.stopped("no change")

    def test_a_dispute_goes_back_to_the_auditor(self):
        self.plan(claude={"1": "dispute"})
        self.go(0)
        self.assertIn("it is right", (self.t / "text-codex-2").read_text())

    def test_what_could_not_be_checked_does_not_pass(self):
        self.plan(codex=dict(all="cannot check"), claude=dict(all="stubborn"))
        self.go(3)
        self.stopped("no agreement")

    def test_a_stage_that_starts_implementing(self):
        self.go(0, self.job(stage=dict(start="implement")))
        self.assertEqual(self.run_.state["audits"], 2)


class Usage(Case):
    def test_when_the_usage_ends_it_stops_without_trying_again_and_goes_on_later(self):
        for who, calls in (("claude", (1, 1)), ("codex", (1, 2))):
            with self.subTest(who):
                self.again()
                self.plan(**{who: {"1" if who == "claude" else "2": "limit"}})
                self.go(3)
                self.stopped("allowance")
                self.assertEqual((self.calls("claude"), self.calls("codex")), calls)
                self.go(0)

    def test_extra_usage_on_or_unknown_calls_nobody(self):
        for value in (True, None):
            self.plan(extra_usage=value)
            self.assertIn("extra usage is off", self.do("check", "--live", "--credits-off", code=1))
            self.go(3)
            self.stopped("billing") if value else None
            self.assertEqual(self.calls("claude") + self.calls("codex"), 0)
            self.again()
        self.assertIn("--credits-off", self.do("check", "--live", code=1))
        self.assertEqual(self.calls("claude"), 0)

    def test_extra_usage_stops_it_at_once(self):
        self.plan(claude={"1": "extra and hang"})
        self.go(3)
        self.stopped("allowance")

    def test_without_room_in_the_included_usage_nobody_is_called(self):
        for plan, reason in ((dict(usage="85%"), "allowance"), (dict(usage="100%"), "allowance"), (dict(usage_text="You are using an API key"), "billing"), (dict(usage_text="Current session: 3% used"), "billing"), (dict(usage_text="You are using an API key\n\nCurrent session: 3% used\nCurrent week (all models): 3% used"), "billing"), (dict(usage_text=""), "billing")):
            with self.subTest(plan):
                self.again()
                self.plan(**plan)
                self.go(3)
                self.stopped(reason)
                self.assertEqual(self.calls("claude") + self.calls("codex"), 0)

    def test_the_provider_has_to_refuse_extra_usage(self):
        for do, reason in (("possible", "allowance"), ("no statement", "billing")):
            with self.subTest(do):
                self.again()
                self.plan(claude={"1": do})
                self.go(3)
                self.stopped(reason)

    def test_without_saying_how_it_signed_in_it_is_not_taken(self):
        self.plan(claude={"1": "silent"})
        self.go(3)
        self.stopped("billing")

    def test_extra_usage_stops_it(self):
        self.plan(claude={"1": "extra"})
        self.go(3)
        self.stopped("allowance")

    def test_never_with_a_key(self):
        self.plan(claude={"1": "key"})
        self.go(3)
        self.stopped("billing")

    def test_only_with_the_subscriptions(self):
        for k in (dict(auth=dict(loggedIn=True, authMethod="api_key", apiProvider="firstParty")), dict(auth=dict(loggedIn=False, authMethod="none", apiProvider="firstParty")),
                  dict(auth=dict(loggedIn=True, authMethod="claude.ai", apiProvider="bedrock")), dict(login="Logged in using an API key - sk-***"), dict(login="Not logged in")):
            with self.subTest(k):
                self.plan(**k)
                self.assertIn("STOP", self.do("check", code=1))
                self.assertEqual(self.calls("claude") + self.calls("codex"), 0)

    def test_the_owner_has_to_say_that_credits_are_off(self):
        self.assertIn("credits", self.do("run", self.root / "pilot/job.json", code=1))

    def test_no_key_token_nor_address_reaches_an_agent(self):
        self.go(0)
        for who in ("claude", "codex"):
            self.assertNotIn("secret-", (self.t / f"env-{who}.json").read_text())
        everything = "".join(p.read_text(errors="replace") for p in self.runs.rglob("*") if p.is_file())
        self.assertNotIn("secret-", everything)
        self.assertNotIn("person@example.com", everything + self.do("check", code=0))


class Failures(Case):
    def test_a_failure_that_repeats_stops_and_one_that_does_not_goes_on(self):
        self.plan(codex={"1": "crash"}, claude={"1": "bad form"})
        self.go(0)
        self.assertEqual((self.calls("codex"), self.calls("claude")), (3, 2))

    def test_it_stops_after_two(self):
        for do in ("crash", "bad form", "wrong version", "forgets one"):
            with self.subTest(do):
                self.again()
                self.plan(codex=dict(all=do))
                self.go(3)
                self.stopped("failure")
                self.assertEqual(self.calls("codex"), 2)

    def wait_for(self, name):
        for _ in range(200):
            if (self.t / name).exists():
                return
            time.sleep(0.1)
        self.fail(f"no {name}")

    def start(self):
        p = subprocess.Popen(self.command("run", self.root / "pilot/job.json", "--credits-off"), env=self.env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        self.addCleanup(lambda: p.poll() is None and p.kill())
        return p

    def test_killed_in_the_middle_it_goes_on_from_the_last_version(self):
        self.plan(claude={"1": "half"})
        p = self.start()
        self.wait_for("calls-claude")
        time.sleep(0.5)
        p.kill()
        p.wait()
        self.nobody()
        self.assertEqual(self.run_.state["status"], "RUNNING")
        self.go(0)
        self.assertEqual((self.calls("codex"), self.run_.problems()), (2, []))          # the first audit is not repeated
        self.assertIn("interrupted", "".join(self.run_.lines()))

    def nobody(self):
        """Killed without warning, nothing that it started stays alive."""
        for _ in range(60):
            if subprocess.run(["pgrep", "-f", f"fake_agent.py claude {self.t}"], capture_output=True).returncode:
                return
            time.sleep(0.1)
        self.fail("an agent is still alive")

    def test_what_stays_behind_when_the_program_ends_is_ended(self):
        O.call(["/bin/sh", "-c", f"python3 -c 'import os,time; os.setsid(); time.sleep(300)' fake_agent.py claude {self.t} & sleep 1"], "", str(self.t), 30)
        self.nobody()

    def test_the_lock_is_kept_until_nothing_is_left(self):
        code = f"import sys; sys.path.insert(0, {str(REAL)!r}); import orchestrator as O; O.RUNS = O.Path({str(self.runs)!r})\nwith O.Run('x').alone(): O.call([sys.executable, '-c', 'import signal,time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(300)', 'fake_agent.py claude {self.t}'], '', {str(self.t)!r}, 300)"
        self.runs.mkdir(exist_ok=True)
        p = subprocess.Popen([sys.executable, "-B", "-c", code])
        for _ in range(100):
            if subprocess.run(["pgrep", "-f", f"SIG_IGN.*fake_agent.py claude {self.t}"], capture_output=True).returncode == 0:
                break
            time.sleep(0.1)
        time.sleep(0.6)
        p.kill()
        p.wait()
        import fcntl
        with open(self.runs / "x/lock") as f:
            with self.assertRaises(BlockingIOError):
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with self.the("x").alone():                                                           # it waits for it
            self.assertNotEqual(subprocess.run(["pgrep", "-f", f"SIG_IGN.*{self.t}"], capture_output=True).returncode, 0)

    def test_killed_nothing_below_stays_alive(self):
        p = subprocess.Popen([sys.executable, "-B", "-c", f"import sys; sys.path.insert(0, {str(REAL)!r}); import orchestrator as O; O.call(['/bin/sh', '-c', 'python3 -c \"import os,time; os.setsid(); time.sleep(300)\" fake_agent.py claude {self.t}; true'], '', {str(self.t)!r}, 300)"])
        for _ in range(100):
            if subprocess.run(["pgrep", "-f", f"setsid.*{self.t}"], capture_output=True).returncode == 0:
                break
            time.sleep(0.1)
        time.sleep(0.5)
        p.kill()
        p.wait()
        self.nobody()

    def test_ctrl_c_and_stop_leave_no_agent_alive(self):
        for how in ("ctrl-c", "stop"):
            with self.subTest(how):
                self.again()
                self.plan(claude={"1": "hang"})
                p = self.start()
                self.wait_for("calls-claude")
                p.send_signal(signal.SIGINT) if how == "ctrl-c" else self.do("stop", "pilot-examples", code=0)
                self.assertEqual(p.wait(20), 3)
                self.stopped("interrupted" if how == "ctrl-c" else "manual")
                self.assertNotEqual(subprocess.run(["pgrep", "-f", f"fake_agent.py claude {self.t}"], capture_output=True).returncode, 0)
                self.go(0)

    def test_stop_is_heard_before_the_first_agent(self):
        self.plan(usage_hangs=True)
        p = self.start()
        self.wait_for("usage")
        self.do("stop", "pilot-examples", code=0)
        self.assertEqual(p.wait(20), 3)
        self.stopped("manual")
        self.assertEqual(self.calls("claude") + self.calls("codex"), 0)

    def test_an_orphan_of_the_group_is_ended(self):
        """Its parent ends at once, before anybody looks."""
        O.call(["/bin/sh", "-c", f"(python3 -c 'import time; time.sleep(300)' fake_agent.py claude {self.t} &) ; exit 0"], "", str(self.t), 30)
        self.nobody()

    def test_one_at_a_time(self):
        self.plan(claude={"1": "hang"})
        p = self.start()
        self.wait_for("calls-claude")
        self.assertIn("already running", self.go(1))
        self.do("stop", "pilot-examples", code=0)
        p.wait(20)

    def test_no_answer_is_a_failure(self):
        with self.assertRaises(O.Failed):
            O.call([sys.executable, "-c", "import time; time.sleep(60)"], "", str(self.t), 1)


class Limits(Case):
    def test_claude_cannot_change_other_files_nor_leave_its_copy(self):
        for do in ("touch the rule", "link", "look outside"):
            with self.subTest(do):
                self.again()
                self.plan(claude={"1": do})
                self.go(3)
                self.stopped("violation")

    def test_the_auditor_cannot_change_anything(self):
        self.plan(codex={"1": "writes"})
        self.go(3)
        self.stopped("violation")

    def test_without_isolation_it_does_not_start(self):
        self.plan(leaks=True)
        self.go(3)
        self.stopped("failure")
        self.assertEqual(self.calls("codex"), 0)

    def test_the_arguments_that_protect(self):
        self.go(0)
        c, x = (json.loads((self.t / f"args-{w}.json").read_text()) for w in ("claude", "codex"))
        self.assertEqual(c[c.index("--tools") + 1], "Read,Edit,Write")
        for flag in ("--safe-mode", "--strict-mcp-config", "--disable-slash-commands"):
            self.assertIn(flag, c)
        for flag in ("--ignore-user-config", "--ephemeral", "--strict-config", 'forced_login_method="chatgpt"', 'default_permissions="audit"', "permissions.audit.network.enabled=false"):
            self.assertIn(flag, x)
        self.assertFalse([a for a in c + x if "dangerous" in a or "bypass" in a or "full-access" in a])

    def test_without_isolation_of_claude_it_does_not_start(self):
        self.plan(leaks="claude")
        self.assertIn("isolation of Claude", self.do("check", code=1))

    def test_claude_works_outside_the_repository(self):
        self.go(0)
        self.assertTrue((self.t / "bench/pilot-examples/copy/EXAMPLES.csv").is_file())
        self.assertFalse((self.runs / "pilot-examples/implementer").exists())

    def test_without_isolation_of_the_checks_it_does_not_start(self):
        self.plan(leaks="checks")
        self.assertIn("isolation of the checks", self.do("check", code=1))

    def test_the_source_never_changes(self):
        before = O.manifest(self.root / "pilot/source")
        self.go(0)
        self.assertEqual(O.manifest(self.root / "pilot/source"), before)

    def test_an_old_program_is_refused(self):
        self.plan(codex_version="codex-cli 0.90.0")
        self.assertIn("older", self.do("check", code=1))


class Owner(Case):
    def test_a_gate_waits_for_his_words(self):
        job = self.job(stage=dict(gate="look before starting"))
        self.go(3, job)
        self.stopped("gate")
        self.assertEqual(self.calls("codex"), 0)
        self.assertIn("needs the owner", self.go(1, job))
        self.do("approve", "pilot-examples", "go ahead", code=0)
        self.go(0, job)
        self.assertIn("go ahead", "".join(self.run_.lines()))

    def test_a_question_waits_for_his_answer(self):
        for who in ("claude", "codex"):
            with self.subTest(who):
                self.again()
                self.plan(**{who: {"1": "ask"}})
                self.go(3)
                self.stopped("question")
                self.do("approve", "pilot-examples", "no, never", code=0)
                self.go(0)
                self.assertIn("no, never", "".join(p.read_text() for p in self.t.glob("text-claude-*")))

    def test_only_he_accepts_and_only_what_was_delivered(self):
        self.plan(claude=dict(all="stubborn"))
        self.go(3)
        self.assertIn("nothing to accept", self.do("accept", "pilot-examples", "yes", code=1))
        self.again()
        self.go(0)
        self.assertNotIn("accepted", "".join(self.run_.lines()))
        self.plan(keyboard=False)
        self.assertIn("person", self.do("accept", "pilot-examples", "yes", code=1))
        self.plan()
        self.do("accept", "pilot-examples", "yes", code=0)
        self.assertEqual(self.run_.state["status"], "ACCEPTED")


    def test_a_question_spends_one_of_the_three(self):
        self.plan(claude=dict(all="ask"))
        for _ in range(2):
            self.go(3)
            self.stopped("question")
            self.do("approve", "pilot-examples", "think again", code=0)
        self.go(3)
        self.stopped("no agreement")
        self.assertEqual(self.calls("claude"), 3)
        self.assertIn("not waiting", self.do("approve", "pilot-examples", "again", code=1))

    def test_a_question_of_the_auditor_after_the_last_one(self):
        self.plan(claude=dict(all="stubborn"), codex={"4": "ask"})
        self.go(3)
        self.stopped("no agreement")


class Evidence(Case):
    def cut(self, k, do):
        """`do`, interrupted at the k-th change of the disk. True if it ended."""
        names, left = ("replace", "fsync", "rename", "unlink", "chmod", "truncate", "rmdir"), [k]
        real = {x: getattr(O.os, x) for x in names}

        def wrap(f):
            def g(*a, **b):
                left[0] -= 1
                if left[0] == 0:
                    raise KeyboardInterrupt
                return f(*a, **b)
            return g
        for x in names:
            setattr(O.os, x, wrap(real[x]))
        try:
            do()
            return True
        except KeyboardInterrupt:
            return False
        finally:
            for x in names:
                setattr(O.os, x, real[x])

    def test_an_interruption_at_any_point_is_taken_back(self):
        """Also if the taking back is interrupted at any point."""
        self.plan(claude={"1": "limit"})
        self.go(3)
        r, good, half = self.run_, self.t / "good", self.t / "half"
        shutil.copytree(r.folder, good)
        n = len(r.lines())

        def back(place):
            O.unlock(r.folder)
            shutil.rmtree(r.folder)
            shutil.copytree(place, r.folder)

        def piece():
            r.keep("codex", "x.txt", "hello", changes=dict(text="t"))

        def version():
            v = O.new_version(r, {"a/b.txt": b"x"})
            r.note("orchestrator", "new version", publish=f"versions/{v}", version=v, changes=dict(text="t"))
        for do in (piece, version):
            for k in range(1, 40):
                back(good)
                ended = self.cut(k, do)
                if half.exists():
                    O.unlock(half)
                    shutil.rmtree(half)
                shutil.copytree(r.folder, half)
                for again in range(0, 40):
                    back(half)
                    done = self.cut(again, r.recover) if again else True
                    with self.subTest(f"{do.__name__} {k} {again}"):
                        with r.alone():
                            pass
                        self.assertEqual((r.problems(), len(r.lines()), r.state["text"] == "t"), ([], n + ended, ended))
                    if again and done:
                        break
                if ended:
                    break
            self.assertTrue(ended and k > 5, k)

    def pending(self, r, publish=None, piece=None, **row):
        lines = r.lines()
        row = dict(dict(n=len(lines) + 1, at="x", actor="codex", event="x", previous=O.sha(lines[-1])), **row)
        (r.folder / "pending.json").write_text(json.dumps(dict(size=(r.folder / "journal.jsonl").stat().st_size, line=json.dumps(row), publish=publish)))
        if piece:
            r.stage(piece).write_text("other")

    def test_nothing_that_is_pending_is_taken_as_good(self):
        """Neither of the owner, nor of anybody: not a word, a step, nor a piece."""
        self.go(0)
        r, lines = self.run_, self.run_.lines()
        for k in (dict(actor="owner", event="accepted", words="yes", version=r.delivered(), changes=dict(status="ACCEPTED")), dict(event="state", changes=dict(step="next")), dict(previous="x"),
                  dict(event="audit", file="0099-x.txt", sha256=O.sha("other"), publish="evidence/0099-x.txt", piece="0099-x.txt")):
            with self.subTest(k):
                self.pending(r, **k)
                self.do("verify", "pilot-examples", code=1)
                with r.alone():
                    pass
                self.assertEqual((r.lines(), r.problems(), r.state["status"]), (lines, [], "DELIVERED"))
                self.assertFalse((r.evidence / "0099-x.txt").exists())

    def test_what_is_pending_cannot_touch_what_was_there(self):
        self.go(0)
        r, good = self.run_, self.t / "good"
        first = next(p.name for p in sorted(r.evidence.iterdir()))
        (self.runs / "0099-x.txt").write_text("of another")
        shutil.copytree(r.folder, good)
        j = r.folder / "journal.jsonl"
        for name, do in dict(outside=lambda: self.pending(r, publish="../0099-x.txt"), deep=lambda: self.pending(r, publish="evidence/../../0099-x.txt"), piece=lambda: self.pending(r, publish=f"evidence/{first}"),
                             journal=lambda: (self.pending(r), j.write_text(j.read_text().replace("Rejected", "Verified"))), more=lambda: (self.pending(r), j.write_text(j.read_text() + "x")),
                             state=lambda: (self.pending(r), (r.folder / "state.json").write_text("{}"))).items():
            with self.subTest(name):
                O.unlock(r.folder)
                shutil.rmtree(r.folder)
                shutil.copytree(good, r.folder)
                do()
                self.assertIn("altered", self.do("accept", "pilot-examples", "yes", code=1))
                self.do("verify", "pilot-examples", code=1)
                self.assertTrue((r.evidence / first).exists() and (self.runs / "0099-x.txt").exists())

    def test_links_in_the_places_where_it_writes(self):
        self.plan(claude={"1": "limit"})
        self.go(3)
        canary = self.t / "canary"
        for name in ("staging", "lock", "STOP", "state.json.part", "journal.head.part", "pending.json.part"):
            with self.subTest(name):
                shutil.rmtree(canary, ignore_errors=True)
                canary.mkdir()
                (canary / "secret").write_text("x")
                f = self.run_.folder / name
                shutil.rmtree(f) if f.is_dir() else f.unlink(missing_ok=True)
                f.symlink_to(canary if name == "staging" else canary / "secret")
                self.assertTrue(self.run_.problems())
                self.assertIn("altered", self.go(1))
                self.assertIn("altered", self.do("stop", "pilot-examples", code=1))
                self.assertEqual([(p.name, p.read_text()) for p in canary.iterdir()], [("secret", "x")])
                f.unlink()
        (self.run_.evidence / ".DS_Store").symlink_to(canary)
        self.assertTrue(self.run_.problems())
        (self.run_.evidence / ".DS_Store").unlink()
        (self.run_.evidence / ".DS_Store").write_text("Finder")
        self.assertEqual(self.run_.problems(), [])

    def test_a_strange_line_does_not_break_the_journal(self):
        self.go(0)
        r = self.run_
        r.note("codex", "x", text="one\u2028two\x85three")
        self.assertEqual(r.problems(), [])

    def test_every_alteration_is_noticed(self):
        self.go(0)
        good = self.t / "good"
        shutil.copytree(self.run_.folder, good)

        def journal(change):
            f = self.run_.folder / "journal.jsonl"
            f.write_text("".join(x + "\n" for x in change(f.read_text().splitlines())))

        def piece(kind, text):
            f = next(self.run_.evidence.glob(f"*{kind}"))
            f.chmod(0o644)
            f.write_text(text) if text is not None else f.unlink()

        def version():
            f = next(self.run_.versions.glob("002-*")) / "EXAMPLES.csv"
            f.chmod(0o644)
            f.write_text("x")

        def linked():
            f = next(self.run_.evidence.glob("*audit.json"))
            f.rename(self.t / "same")
            f.symlink_to(self.t / "same")

        def empty():
            f = next(self.run_.versions.glob("001-*"))
            f.chmod(0o755)
            (f / "nothing").mkdir()

        def gone(n):
            f = next(self.run_.versions.glob(n))
            O.unlock(f)
            shutil.rmtree(f)
        for name, do in dict(version_missing=lambda: gone("001-*"), last_missing=lambda: gone("002-*"), version_added=lambda: shutil.copytree(next(self.run_.versions.glob("001-*")), self.run_.versions / ("003-" + next(self.run_.versions.glob("001-*")).name[4:])),
                             state=lambda: (self.run_.folder / "state.json").write_text("{}"), first=lambda: journal(lambda x: x[1:]), middle=lambda: journal(lambda x: x[:3] + x[4:]), last=lambda: journal(lambda x: x[:-1]), changed=lambda: journal(lambda x: [x[0].replace("RUNNING", "OTHER"), *x[1:]]),
                             link=lambda: linked(), empty_folder=lambda: empty(), next_version=lambda: (self.run_.versions / "003-x").mkdir(), next_piece=lambda: (self.run_.evidence / f"{len(list(self.run_.evidence.iterdir())) + 1:04d}-x.txt").write_text("x"),
                             audit=lambda: piece("audit.json", "{}"), missing=lambda: piece("audit.json", None), added=lambda: (self.run_.evidence / "0099-audit.json").write_text("{}"), version=version).items():
            with self.subTest(name):
                O.unlock(self.run_.folder)
                shutil.rmtree(self.run_.folder)
                shutil.copytree(good, self.run_.folder)
                self.assertEqual(self.run_.problems(), [])
                do()
                self.assertTrue(self.run_.problems())
                self.do("verify", "pilot-examples", code=1)

    def test_an_altered_run_does_not_go_on_nor_is_accepted(self):
        self.plan(claude={"1": "limit"})
        self.go(3)
        f = next(self.run_.evidence.glob("*audit.json"))
        f.chmod(0o644)
        f.write_text("{}")
        self.assertIn("altered", self.go(1))

    def test_a_job_that_changes_is_another_job(self):
        job = self.job()
        self.plan(claude={"1": "limit"})
        self.go(3, job)
        f = self.root / job
        f.write_text(f.read_text().replace("Some answers may be wrong", "All is well"))
        self.assertIn("changed since it started", self.go(1, job))



class Zone(Case):
    """The seven controls: the only place inside the repository from which work is taken."""

    def setUp(self):
        super().setUp()
        self.accepted()

    def test_another_python_has_to_be_authorized_again(self):
        f = self.ready()
        O.RUNS = self.runs
        run = self.the("_connections")
        row = run.rows()[-1]
        other = O.seal(O.prints(O.clean(f)), dict(O.tools({}), fingerprints=["another"]))
        run.note("owner", "authorized", folder=row["folder"], words=WORDS, job="other", seal=other)
        self.assertIn("the Python of its checks, changed", self.go_there(f, 1))
        run.note("owner", "authorized", folder=row["folder"], words=WORDS, job="other", seal=O.seal(O.prints(O.clean(f)), O.tools({})))
        self.go_there(f, 0)

    def test_the_python_is_compared_before_each_use(self):
        job = {}
        job["_tools"] = dict(O.tools(job), fingerprints=["another"])
        for use in (lambda: O.python_starts(job), lambda: O.trusted(job)):
            with self.assertRaises(O.Stop) as e:
                use()
            self.assertEqual(e.exception.reason, "violation")

    def test_everything_that_a_python_has_counts(self):
        f = self.t / "python"
        (f / "lib/__pycache__").mkdir(parents=True)
        (f / "lib/a.py").write_text("1")
        seen = [O.runtime(f)]
        (f / "lib/__pycache__/a.cpython-311.pyc").write_text("compiled")
        self.assertEqual(O.runtime(f), seen[0])
        for do in (lambda: (f / "lib/__pycache__/other.cpython-311.pyc").write_text("of no file"), lambda: (f / "lib/start.pth").write_text("import x"), lambda: (f / "lib/a.py").write_text("2"), lambda: (f / "lib/__pycache__/notes.txt").write_text("x"), lambda: (f / "lib/link").symlink_to("/etc"), lambda: (f / "lib/a.py").chmod(0o755)):
            do()
            self.assertNotIn(O.runtime(f), seen)
            seen.append(O.runtime(f))

    def test_only_a_python_of_a_known_place(self):
        f = self.t / "x/bin/python"
        f.parent.mkdir(parents=True)
        shutil.copy("/usr/bin/true", f)
        with self.assertRaises(O.Stop):
            O.python_places(str(f))

    def test_the_two_jobs_of_the_program_only_as_they_came(self):
        self.plan(strict=True)
        self.assertIn("nothing left to do", self.do("run", self.root / "pilot/job.json", "--credits-off", code=1))    # it knows it, and it is accepted already
        inner = self.root / self.job()
        self.assertIn("Only the pilot is authorized", self.do("run", inner, "--credits-off", code=1))
        shutil.rmtree(inner.parent)
        self.change(self.root / "pilot/job.json", name="more")
        self.assertIn("not as it came", self.do("run", self.root / "pilot/job.json", "--credits-off", code=1))
        (self.repo / ".gitignore").write_text("")
        self.assertIn("Git", self.do("run", self.root / "pilot/job.json", "--credits-off", code=1))      # Git is asked for these two as well

    def test_their_words_are_not_noted_as_of_the_owner(self):
        self.assertNotIn("owner", {r["actor"] for r in self.run_.rows() if r["event"] != "accepted"})

    def refused(self, folder, text):
        self.assertIn(text, self.do("connect", folder, WORDS, code=1))
        self.assertEqual(self.the("_connections").lines(), [])

    def go_there(self, f, code):
        return self.do("run", f / "job.json", "--credits-off", code=code)

    def test_connected_authorized_and_as_it_was(self):
        f = self.workspace()
        self.assertIn("has not connected", self.go_there(f, 1))
        self.assertIn("First connect it", self.do("authorize", f, WORDS, code=1))
        self.do("connect", f, " ", code=1)
        self.do("connect", f, WORDS, code=0)
        self.assertIn("not authorized this job", self.go_there(f, 1))
        self.do("authorize", f, " ", code=1)
        self.do("authorize", f, WORDS, code=0)
        self.go_there(f, 0)
        self.assertIn(WORDS, "".join(self.the("other").lines()))
        args = json.loads((self.t / "args-check.json").read_text())
        self.assertIn("permissions.checks.network.enabled=false", args)
        self.assertFalse([a for a in args if str(self.repo) in a])                          # the checks do not even hear of the repository
        self.assertEqual(self.the("other").problems() + self.run_.problems(), [])

    def test_what_changes_has_to_be_authorized_again(self):
        for name, do in dict(check=lambda f: (f / "check.py").write_text("print('good')"), job=lambda f: self.change(f / "job.json", stage=dict(task="something else")), material=lambda f: (f / "source/RULE.md").write_text("x"),
                             added=lambda f: (f / "source/new.txt").write_text("x")).items():
            with self.subTest(name):
                f = self.ready(name)
                do(f)
                self.assertIn("changed after the owner authorized it", self.go_there(f, 1))
                self.do("authorize", f, WORDS, code=0)
        (f / "source/.DS_Store").write_text("Finder")                                       # looking at it with Finder is not a change
        self.go_there(f, 3 if name == "check" else 0)

    def test_only_the_zone(self):
        f = self.workspace()
        inner = f / "source"
        away = self.t / "elsewhere/other"                                                    # with the name of one that is in the zone
        shutil.copytree(f, away)
        for p in (self.repo, self.repo / "_local", self.zone, self.root, self.root / "pilot", self.runs, inner, away, "/", "~", "~/.ssh", self.zone / "nothing", f"{self.zone}/other/../../orchestrator", f"{self.zone}/../../V1"):
            with self.subTest(str(p)):
                self.do("connect", p, WORDS, code=1)
        self.do("connect", f"{self.zone}/x/../other", WORDS, code=0)                         # it is that folder, written in another way
        self.assertEqual([r["folder"] for r in self.the("_connections").rows()], [str(f)])

    def test_links_do_not_lead_out(self):
        f, away = self.workspace(), self.t / "away"
        shutil.copytree(f, away)
        (self.zone / "link").symlink_to(away)
        self.refused(self.zone / "link", "real one")
        (f / "source/link").symlink_to("/etc/hosts")
        self.refused(f, "is a link")
        (f / "source/link").unlink()
        os.link(self.repo / "V1.txt", f / "source/hard")
        self.refused(f, "plain file")
        (f / "source/hard").unlink()
        (f / "source/.DS_Store").mkdir()
        (f / "source/.DS_Store/notes.txt").write_text("x")
        self.refused(f, "plain file")
        shutil.rmtree(f / "source/.DS_Store")
        os.mkfifo(f / "source/.DS_Store")
        self.refused(f, "plain file")
        (f / "source/.DS_Store").unlink()
        os.mkfifo(f / "source/pipe")
        self.refused(f, "plain file")
        (f / "source/pipe").unlink()
        shutil.move(self.zone, self.t / "moved")
        self.zone.symlink_to(self.t / "moved")
        self.refused(f, "real folder")

    def test_a_link_that_appears_later(self):
        f = self.ready()
        shutil.move(f / "source", self.t / "moved")
        (f / "source").symlink_to(self.t / "moved")
        self.assertIn("is a link", self.go_there(f, 1))

    def test_no_repository_key_nor_credential(self):
        f = self.workspace()
        for name in (".git", ".env", ".env.local", ".ENV", ".npmrc", "server.pem", "credentials.json", "id_rsa", "settings.ini", "app.toml", "config.yml", "x.git"):
            (f / "source" / name).write_text("x")
            self.refused(f, "it has")
            (f / "source" / name).unlink()
        for text in ("-----BEGIN RSA " + "PRIVATE KEY-----", "sk-ant-" + "a" * 30, "AKIA" + "A" * 16, "password = 'hunter2hunter2'", "password = 'abc123'", "password=1234", "password: 12345678,", "db_password: hunter", '{"db_password": "hunter2hunter2"}', "POSTGRES_PASSWORD=hunter2hunter2", "postgres://me:hunter2@localhost/x", "_authToken: abcdefghijkl"):
            (f / "source/notes.md").write_text("hello\n" + text)
            out = self.do("connect", f, WORDS, code=1)
            self.assertIn("seems to have a key", out)
            self.assertNotIn(text, out)
            (f / "source/notes.md").unlink()
        (f / "source/notes.py").write_text("password=os.getenv('PASSWORD')")                    # the name of the variable, and not its value
        self.do("connect", f, WORDS, code=0)
        self.do("authorize", f, WORDS, code=0)
        (f / "source/.env").write_text("x")
        self.assertIn("it has", self.go_there(f, 1))

    def test_git_has_to_say_that_it_does_not_see_it(self):
        f = self.workspace()
        (self.repo / ".gitignore").write_text("")
        self.refused(f, "Git ")
        (self.repo / ".gitignore").write_text("/_local/\n!/_local/workspaces/\n")
        (self.repo / ".gitignore").write_text("/_local/*\n!/_local/workspaces/\n")
        self.refused(f, "Git ")
        (self.repo / ".gitignore").write_text("/_local/*\n")                                 # today nothing is in sight, but the folder is not closed
        self.refused(f, "does not ignore")
        (self.repo / ".gitignore").write_text("/_local/workspaces/any/\n/_local/orchestrator/\n")  # enough for one invented path, and not for the real one
        self.refused(f, "Git")
        (self.repo / ".gitignore").write_text("/_local/\n")
        self.git("add", "-f", str(f / "check.py"))
        self.refused(f, "registered")
        self.git("rm", "-q", "--cached", str(f / "check.py"))
        (self.repo / ".git/HEAD").write_text("broken")
        self.refused(f, "Git does not answer")

    def test_another_repository_above_or_inside(self):
        f = self.workspace()
        for p in (self.t, self.repo / "_local", self.zone, self.root):
            (p / ".git").mkdir()
            self.refused(f, "another repository")
            (p / ".git").rmdir()
        (self.root / "pilot/.git").mkdir()
        self.refused(f, "another repository")
        (self.root / "pilot/.git").rmdir()
        for p, text in ((self.t, "another repository"), (f / "source", "a repository")):         # without `.git`: a bare one
            for n in ("objects", "refs"):
                (p / n).mkdir()
            (p / "HEAD").symlink_to("x") if p == self.t else (p / "HEAD").mkdir()
            self.refused(f, text)
            for n in ("objects", "refs"):
                (p / n).rmdir()
            (p / "HEAD").unlink() if p == self.t else (p / "HEAD").rmdir()

    def test_the_register_cannot_be_written_by_hand(self):
        f = self.workspace()
        (self.runs / "projects.json").write_text(json.dumps([dict(folder=str(f))]))          # the one of the former version
        self.assertIn("has not connected", self.go_there(f, 1))
        self.do("connect", f, WORDS, code=0)
        self.do("authorize", f, WORDS, code=0)
        j = self.runs / "_connections/journal.jsonl"
        good = j.read_text()
        for bad in (good.replace(WORDS, "all of them"), good.splitlines()[1] + "\n", good + good.splitlines()[0] + "\n"):
            j.write_text(bad)
            self.assertIn("has not connected", self.go_there(f, 1))
            self.assertIn("altered", self.do("connect", f, WORDS, code=1))
        j.write_text(good)
        self.go_there(f, 0)

    def test_without_the_pilot_nothing_is_connected(self):
        f = self.ready()
        p = next(self.run_.evidence.glob("*audit.json"))
        p.chmod(0o644)
        p.write_text("{}")
        self.assertIn("has not connected", self.go_there(f, 1))
        self.assertIn("First the pilot", self.do("connect", f, WORDS, code=1))

    def test_the_project_changes_while_it_works(self):
        for how in ("file", "commit"):
            with self.subTest(how):
                f = self.ready(how)
                self.plan(claude={str(self.calls("claude") + 1): "touch " + str(self.repo / "V1.txt")})
                if how == "commit":
                    (self.repo / ".DS_Store").write_text("Finder")                          # this one does not count
                self.go_there(f, 3)
                self.stopped("repository", how)
                self.go_there(f, 1)
                self.do("approve", how, "it was me", code=0)
                self.go_there(f, 0)

    def test_everything_that_git_knows_is_compared(self):
        O.REPOSITORY, old = self.repo, O.REPOSITORY
        self.addCleanup(setattr, O, "REPOSITORY", old)
        f = self.repo / "V1.txt"
        f.write_text("prepared 1")
        self.git("add", "V1.txt")
        f.write_text("in the folder")
        (self.repo / "new.txt").write_text("1")
        seen = [O.repository()]
        self.assertEqual(O.repository(), seen[0])

        def index():
            f.write_text("prepared 2")
            self.git("add", "V1.txt")
            f.write_text("in the folder")

        def hidden():
            self.git("update-index", "--assume-unchanged", "V1.txt")
            O.repository() in seen or seen.append(O.repository())
            f.write_text("hidden from Git")

        def include():
            (self.t / "more").write_text("[a]\nb = 1\n")
            self.git("config", "include.path", str(self.t / "more"))
            seen.append(O.repository())
            (self.t / "more").write_text("[a]\nb = 2\n")

        def detached():
            self.git("commit", "-qm", "two")
            self.git("commit", "-qm", "three", "--allow-empty")
            self.git("checkout", "-q", "--detach")
            seen.append(O.repository())
            self.git("update-ref", "--no-deref", "HEAD", "HEAD~1")
        for do in (index, hidden, include, detached, lambda: self.git("update-ref", "refs/remotes/origin/main", "HEAD"), lambda: (self.repo / "new.txt").write_text("2"), lambda: self.git("branch", "other"), lambda: self.git("symbolic-ref", "HEAD", "refs/heads/other"), lambda: (self.repo / ".git/hooks/pre-commit").write_text("x"), lambda: (self.repo / ".git/hooks/pre-commit").chmod(0o755), lambda: self.git("config", "x.y", "z")):
            do()
            self.assertNotIn(O.repository(), seen)
            seen.append(O.repository())

    def test_looking_at_the_project_starts_no_program_of_its_configuration(self):
        O.REPOSITORY, old = self.repo, O.REPOSITORY
        self.addCleanup(setattr, O, "REPOSITORY", old)
        for k in ("filter.x.clean", "filter.x.smudge", "filter.x.process", "diff.x.textconv", "diff.x.command", "core.fsmonitor", "diff.external"):
            self.git("config", k, f"touch {self.t}/started; cat")
        (self.repo / ".gitattributes").write_text("* filter=x diff=x\n")
        (self.repo / "V1.txt").write_text("changed")
        O.repository()
        self.assertFalse((self.t / "started").exists())

    def test_a_change_during_a_call_that_fails_stops_the_second_try(self):
        for name, target in dict(project=self.repo / "V1.txt", evidence=self.runs / "evidence/evidence/0099-x").items():
            f = self.ready(name)
            self.plan(claude={str(self.calls("claude") + 1): f"crash and touch {target}"})
            before = self.calls("claude")
            self.go_there(f, 3)
            self.assertEqual((self.the(name).state["reason"], self.calls("claude")), ("repository" if name == "project" else "altered", before + 1))
        f = self.ready("last")
        n = self.calls("claude")
        self.plan(claude={str(n + 1): "crash", str(n + 2): f"crash and touch {self.repo / 'V1.txt'}"})
        self.go_there(f, 3)
        self.assertEqual(self.the("last").state["reason"], "repository")

    def test_what_a_version_cannot_have(self):
        for do in ("leaves a repository", "leaves a hidden file", "leaves a program"):
            with self.subTest(do):
                f = self.ready(do.replace(" ", "-"), stage=dict(may_change=["*"]))
                self.plan(claude={str(self.calls("claude") + 1): do})
                n = self.calls("codex")
                self.go_there(f, 3)
                self.stopped("violation", f.name)
                self.assertEqual((self.calls("codex"), len(list(self.the(f.name).versions.iterdir()))), (n + 1, 1))

    def test_a_hook_that_is_a_link(self):
        O.REPOSITORY, old = self.repo, O.REPOSITORY
        self.addCleanup(setattr, O, "REPOSITORY", old)
        (self.t / "hook").write_text("1")
        (self.repo / ".git/hooks/pre-commit").symlink_to(self.t / "hook")
        before = O.repository()
        (self.t / "hook").write_text("2")
        self.assertNotEqual(O.repository(), before)

    def test_the_project_changes_while_it_is_stopped(self):
        f = self.ready()
        self.plan(claude={"2": "limit"})
        self.go_there(f, 3)
        self.stopped("allowance", "other")
        (self.repo / "V1.txt").write_text("another")
        before = self.calls("claude") + self.calls("codex")
        self.go_there(f, 3)
        self.stopped("repository", "other")
        self.assertEqual(self.calls("claude") + self.calls("codex"), before)               # and nobody was called
        self.go_there(f, 1)
        self.do("approve", "other", "it was me", code=0)
        self.go_there(f, 0)

    def test_what_is_looked_at_is_what_is_opened(self):
        f = self.workspace()
        real = O.os.fstat

        def change(fd):                                                                     # it becomes a second name just after being listed
            if not (f / "source/again.md").exists():
                os.link(f / "source/RULE.md", f / "source/again.md")
            return real(fd)
        O.os.fstat = change
        self.addCleanup(setattr, O.os, "fstat", real)
        with self.assertRaises(SystemExit):
            O.clean(f)

    def test_the_temporary_folder_is_not_the_one_of_a_variable(self):
        (self.repo / "tmp").mkdir()
        self.env["TMPDIR"] = str(self.repo / "tmp")
        f = self.ready()
        self.go_there(f, 0)
        self.assertNotIn(str(self.repo), (self.t / "args-check.json").read_text() + (self.t / "args-codex.json").read_text() + (self.t / "env-codex.json").read_text())
        with self.assertRaises(O.Stop):
            O.call(["/usr/bin/true"], "", str(self.repo / "tmp"), 10)

    def test_a_job_does_not_choose_paths(self):
        for text, changes in {"can only name its Python": dict(python="/usr/bin/python3"), "what its checks read": dict(reads=["/Users"]), "in its folder `source`": dict(source="../../.."), "a check is a program": dict(stage=dict(checks=[["../other/check.py"]])),
                              "needs at least one check": dict(stage=dict(checks=[])), "its own folder": dict(stage=dict(may_change=["../*"])), "something unknown": dict(environment="x"), "At most 3": dict(corrections=9)}.items():
            with self.subTest(text):
                f = self.zone / "other"
                shutil.rmtree(f, ignore_errors=True)
                self.workspace(**changes)
                self.do("connect", f, WORDS, code=0)
                self.assertIn(text, self.do("authorize", f, WORDS, code=1))

    def test_no_variable_opens_anything(self):
        f = self.workspace()
        self.env |= {"ORCHESTRATOR_TEST": "1", "ORCHESTRATOR_RUNS": str(self.t / "x"), "ORCHESTRATOR_CLAUDE": "[\"true\"]", "GIT_DIR": str(self.t)}
        self.plan(keyboard=False)
        self.assertIn("Only a person", self.do("connect", f, WORDS, code=1))
        self.assertNotIn("ORCHESTRATOR_", (REAL / "orchestrator.py").read_text())


class Integrity(Case):
    def checks(self, body):
        job = self.job()
        (self.root / job).with_name("check.py").write_text(body)
        return job

    def test_a_failing_check_stops_the_stage_although_everything_is_verified(self):
        self.plan(claude=dict(all="fix and move"))
        self.go(3, self.checks("import sys; print('it fails'); sys.exit(1)"))
        self.assertIn("the checks", self.stopped("no agreement")["text"])
        self.assertEqual((self.calls("claude"), self.calls("codex")), (3, 4))
        self.assertIn('"Verified"', self.run_.state["audit"])
        self.assertNotIn("Rejected", self.run_.state["audit"])
        self.assertNotIn("delivered", [r["event"] for r in self.run_.rows()])
        self.assertIn("They are mandatory", (self.t / f"text-claude-{self.calls('claude')}").read_text())

    def test_a_check_that_never_ends_or_breaks_is_a_failure(self):
        O.RUNS = self.runs
        self.go(3, self.checks("raise SystemExit('broken')"))
        self.assertFalse(self.run_.state["checks_ok"])

    def test_the_final_version_passes_the_checks_of_every_stage(self):
        job = self.job()
        f = self.root / job
        j = json.loads(f.read_text())
        f.with_name("first.py").write_text("import sys, pathlib; sys.exit('attempt' in (pathlib.Path(sys.argv[1]) / 'EXAMPLES.csv').read_text())")
        a = j["stages"][0] | dict(checks=[["first.py"]])
        b = j["stages"][0] | dict(id="second", start="implement")
        f.write_text(json.dumps(j | dict(stages=[a, b])))
        self.plan(claude={"2": "stubborn"})                                                 # the second stage breaks what the first one had
        self.go(3, job)
        self.stopped("checks")

    def test_state_json_decides_nothing(self):
        job = self.job(stage=dict(gate="look first"))
        self.go(3, job)
        s = json.loads((self.run_.folder / "state.json").read_text())
        (self.run_.folder / "state.json").write_text(json.dumps(s | dict(status="DELIVERED", reason=None, step="next", gates=dict(examples="yes"))))
        self.assertIn("altered", self.go(1, job))
        self.assertIn("altered", self.do("accept", "pilot-examples", "yes", code=1))
        self.assertFalse(O.pilot_accepted())

    def test_a_gate_needs_the_words_and_not_a_value(self):
        job = self.job(stage=dict(gate="look first"))
        self.go(3, job)
        self.run_.save(status="STOPPED", reason="manual", gates=dict(examples="yes"))       # the program itself, by mistake
        self.go(3, job)
        self.stopped("gate")
        self.assertEqual(self.calls("codex"), 0)

    def test_a_step_is_not_a_proof(self):
        """The state says that it passed, and the journal has neither the gate nor the audit."""
        for name, k in dict(gate=dict(gate="look first"), audit={}).items():
            with self.subTest(name):
                self.again()
                self.plan(codex={"1": "limit"})
                job = self.job(stage=k)
                self.go(3, job)
                if k:
                    self.stopped("gate")
                self.run_.save(status="STOPPED", reason="manual", step="next")
                self.go(3, job)
                self.stopped("gate" if k else "altered")

    def test_accepted_is_what_the_owner_wrote(self):
        self.go(0)
        self.run_.save(status="ACCEPTED")
        self.assertFalse(O.pilot_accepted())

    def test_the_accepted_pilot_of_the_former_version_is_still_valid(self):
        if not (REAL / "runs/pilot-examples").is_dir():
            self.skipTest("there is no real pilot here")
        shutil.copytree(REAL / "runs/pilot-examples", self.runs / "pilot-examples")
        self.run_
        self.assertTrue(O.pilot_accepted())
        self.assertIn("another version", self.go(1))
        v = next(self.run_.versions.glob("001-*"))
        O.unlock(v)
        shutil.rmtree(v)
        self.assertFalse(O.pilot_accepted())

    def test_what_is_only_prepared_is_not_evidence(self):
        self.plan(claude={"1": "limit"})
        self.go(3)
        r = self.run_
        r.stage("0099-half.txt").write_text("half")
        r.stage("002-half").mkdir()
        self.assertEqual(r.problems(), [])
        self.go(0)
        self.assertFalse((r.folder / "staging").exists() and list((r.folder / "staging").iterdir()))
        self.assertEqual(r.problems(), [])

    def test_the_first_check_waits_for_the_evidence(self):
        self.plan(leaks=True)
        self.go(3)
        (self.run_.evidence).mkdir(exist_ok=True)
        (self.run_.evidence / "0001-x.txt").write_text("x")
        self.plan()
        self.assertIn("altered", self.go(1))
        self.assertFalse((self.t / "args-check.json").exists() and "check.py" in (self.t / "args-check.json").read_text())

    def test_the_last_stage_is_checked_again_at_the_end(self):
        self.go(0)
        self.assertEqual(len(list(self.run_.evidence.glob("*final-checks.txt"))), 1)

    def test_an_alteration_in_the_middle_of_a_run(self):
        self.plan(claude={"1": "touch " + str(self.runs / "pilot-examples/versions/new")})
        self.go(3)
        self.assertEqual((self.run_.state["reason"], self.calls("codex")), ("altered", 1))     # it stops there, and not at the end


if __name__ == "__main__":
    unittest.main()
