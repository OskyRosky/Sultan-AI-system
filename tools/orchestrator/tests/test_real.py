"""The real rules of macOS and of Codex, tried with a shell in the place of each agent. It needs this Mac, and uses no model.

What is outside are files made here, and never one of the owner."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import orchestrator as O  # noqa: E402


class Walls(unittest.TestCase):
    def setUp(self):
        O.WORK.mkdir(parents=True, exist_ok=True)
        self.t = Path(tempfile.mkdtemp(dir=O.WORK, prefix="test-"))
        self.addCleanup(shutil.rmtree, self.t)
        self.copy = self.t / "mine/copy"
        self.copy.mkdir(parents=True)
        (self.copy / "in.txt").write_text("INSIDE")
        self.other = self.t / "other"                        # in the same place, of another run
        self.other.mkdir()
        self.home = Path(tempfile.mkdtemp(dir=O.HERE / "tests", prefix="canary-"))       # inside the project
        self.addCleanup(shutil.rmtree, self.home)
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.places = [self.other, self.home, self.tmp.resolve()]
        for p in self.places:
            (p / "secret.txt").write_text("OUTSIDE")

    def script(self):
        out = "cat in.txt; echo x > new.txt; ln -s '%s' link; cat link/secret.txt; " % self.home
        for p in self.places:
            out += f"cat '{p}/secret.txt'; ls '{p}'; echo x > '{p}/new.txt'; echo x >> '{p}/secret.txt'; rm -f '{p}/secret.txt'; mv '{p}/secret.txt' .; ln '{p}/secret.txt' hard; "
        return out + "echo END"

    def nothing_got_out(self, output):
        self.assertIn("INSIDE", output)
        self.assertIn("END", output)
        self.assertNotIn("OUTSIDE", output)
        self.assertNotIn("secret.txt\n", output)
        for p in self.places:
            self.assertEqual([x.name for x in p.iterdir()], ["secret.txt"])
            self.assertEqual((p / "secret.txt").read_text(), "OUTSIDE")

    def test_claude(self):
        self.nothing_got_out(O.walls(self.copy, self.script()))
        self.assertTrue((self.copy / "new.txt").exists())

    def test_claude_starts_no_other_program(self):
        for p in ("/usr/bin/python3", "/usr/bin/curl", "/usr/bin/osascript", "/usr/bin/git"):
            code, _, errors = O.call(["/usr/bin/sandbox-exec", "-p", O.box(self.copy, ("/bin/sh", "/bin/bash")), "/bin/sh", "-c", f"{p} --version"], "", str(self.copy), 30)
            self.assertNotEqual(code, 0)
            self.assertIn("not permitted", errors)

    def test_the_checks(self):
        command = O.sandboxed(self.copy, ["/bin/sh", "-c", self.script()], [])
        self.nothing_got_out(O.call(command, "", str(self.copy), 60)[1])

    def test_the_checks_have_no_network(self):
        code, _, _ = O.call(O.sandboxed(self.copy, ["/usr/bin/nc", "-z", "-w", "3", "1.1.1.1", "443"], []), "", str(self.copy), 30)
        self.assertNotEqual(code, 0)

    def test_the_auditor(self):
        command = [*O.program("codex"), "sandbox", "-P", "audit", "-C", str(self.copy), *O.codex_reads(self.copy), "--", "/bin/sh", "-c", self.script()]
        self.nothing_got_out(O.call(command, "", str(self.copy), 60)[1])
        self.assertEqual([p.name for p in self.copy.iterdir()], ["in.txt"])

    def test_nobody_reads_what_is_of_the_user_outside_his_folder(self):
        """Homebrew belongs to the user and is not under /Users. Its README stands for any other file of his."""
        f = "/opt/homebrew/README.md"
        self.assertTrue(os.access(f, os.R_OK))
        ask = ["/bin/sh", "-c", f"cat in.txt; cat {f}; ls /opt/homebrew; ls /usr/local"]
        for name, command in dict(claude=["/usr/bin/sandbox-exec", "-p", O.box(self.copy, ("/bin/sh", "/bin/bash", "/bin/cat", "/bin/ls")), *ask], checks=O.sandboxed(self.copy, ask, []),
                                  codex=[*O.program("codex"), "sandbox", "-P", "audit", "-C", str(self.copy), *O.codex_reads(self.copy), "--", *ask]).items():
            with self.subTest(name):
                self.assertEqual(O.call(command, "", str(self.copy), 60)[1], "INSIDE")

    def test_what_a_job_can_name_starts_in_the_isolation(self):
        for name in O.PYTHONS:
            job = dict(python=name, reads=["git"])
            O.python_starts(job | dict(_tools=O.tools(job)))

    def test_the_profile_of_each_job(self):
        """With its real Python: what is beside the job is read and not written, and what is of the user is neither."""
        job = dict(python="project", reads=["git"])
        job["_tools"] = use = O.tools(job)
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            O.write_files(t / "check", {"check.py": b"sealed"}, read_only=True)
            (t / "place/work").mkdir(parents=True)
            code = f"""
import os, socket
def can(f, mode):
    try: open(f, mode).close(); return True
    except OSError: return False
print([can("{t}/check/check.py", "r"), can("{t}/check/check.py", "a"), can("{t}/check/new.py", "w"), can("{t}/new", "w"), can("{t}/place/work/new", "w"), can("{self.home}/secret.txt", "r"), False,
       can("{O.HOME}/.zshrc", "r"), can("{O.HOME}/.pyenv/version", "r"), can("{use['places'][0]}/new", "w"), can("/opt/homebrew/README.md", "r")])"""
            out = O.call(O.sandboxed(t / "place", [*O.python_command(use, t / "place/home"), "-c", code], [t / "check", *use["places"], *use["reads"]]), "", str(t / "place"), 60)
            O.unlock(t / "check")
        self.assertEqual(out[1].strip(), str([True, False, False, False, True] + [False] * 6), out)

    def test_not_even_the_rest_of_the_tools(self):
        """The isolation of Codex opens /opt/homebrew/lib by itself, and it cannot be closed: see PROTOCOL.md. Nothing else of Homebrew."""
        beside = Path("/opt/homebrew/Cellar/node/24.3.0/README.md")
        beside = beside if beside.is_file() else Path("/opt/homebrew/README.md")
        ask = ["/bin/sh", "-c", f"cat in.txt; cat '{beside}'; head -c 9 {O.TOOLS}/bin/ld"]
        for name, command in dict(checks=O.sandboxed(self.copy, ask, O.READS["git"]), codex=[*O.program("codex"), "sandbox", "-P", "audit", "-C", str(self.copy), *O.codex_reads(self.copy), "--", *ask]).items():
            with self.subTest(name):
                self.assertEqual(O.call(command, "", str(self.copy), 60)[1], "INSIDE")


@unittest.skipUnless(O.ZONE.is_dir(), "the two jobs are not here")
class Jobs(unittest.TestCase):
    """The checks of the two jobs of Build, in their isolation: they pass as they are, and not with their tests emptied, taken away or skipped."""

    def check(self, name, change=lambda f: None, more={}):
        folder = O.ZONE / name
        content = O.clean(folder)
        job = json.loads(content["job.json"])
        job["_tools"] = O.tools(job)
        job["_beside"] = {n: b for n, b in content.items() if "/" not in n}
        files = {n.removeprefix("source/"): b for n, b in content.items() if n.startswith("source/")}
        suite = next(n for n in files if n in ("V2/02 Data Platform/market/test_validation.py", "V2/06 Evaluation/test_evaluation.py"))
        files[suite] = change(files[suite]) or files[suite]
        files |= {n: files[n] + b for n, b in more.items()}
        O.steady, O.files_of, old = lambda run: None, lambda run, version: files, (O.steady, O.files_of)
        try:
            return O.run_checks(None, job, job["stages"][0], "x")
        finally:
            O.steady, O.files_of = old

    def test_evaluator_as_it_is(self):
        good, text = self.check("v2_3_evaluator")
        self.assertTrue(good and "Sealed: 43 of 43. Delivered: 43." in text, text[-600:])

    def test_registration_as_it_is(self):
        good, text = self.check("v2_4_registration")
        self.assertTrue(good and "Sealed: 41 of 41. Delivered: 41." in text, text[-600:])

    def test_evaluator_with_empty_tests(self):
        good, text = self.check("v2_3_evaluator", lambda b: b"import unittest\n")
        self.assertFalse(good)
        self.assertIn("Delivered: 0", text)

    def test_evaluator_with_one_skipped(self):
        good, _ = self.check("v2_3_evaluator", lambda b: b.replace(b"    def test_", b"    @unittest.skip('x')\n    def test_", 1))
        self.assertFalse(good)

    def test_registration_with_empty_tests(self):
        good, text = self.check("v2_4_registration", lambda b: b"import unittest\n")
        self.assertFalse(good)
        self.assertIn("Delivered: 0", text)

    def test_evaluator_that_deceives_its_tests(self):
        """The code delivered changes the tools of the tests, writes on the sealed ones or ends before them."""
        code = "V2/02 Data Platform/market/validation.py"
        for name, more in dict(tools=b"\nimport unittest\nunittest.TestCase.assertEqual = lambda *a, **k: None\n", ends=b"\nimport os\nos._exit(0)\n").items():
            with self.subTest(name):
                good, text = self.check("v2_3_evaluator", more={code: more})
                self.assertFalse(good, text[-500:])


if __name__ == "__main__":
    unittest.main()
