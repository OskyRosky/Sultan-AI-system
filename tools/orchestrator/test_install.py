"""python3 tools/orchestrator/test_install.py      the installer, in a disposable repository"""
import fcntl
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


class Install(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.t = Path(t.name).resolve()
        self.root = self.t / "project"
        self.source, self.local = self.root / "tools/orchestrator", self.root / "_local"
        shutil.copytree(HERE, self.source, ignore=shutil.ignore_patterns("__pycache__", ".DS_Store"))
        subprocess.run(["/usr/bin/git", "init", "-q", str(self.root)], check=True)
        self.runtime = self.local / "orchestrator"
        self.f, self.s = self.runtime / "PROTOCOL.md", self.source / "PROTOCOL.md"

    def do(self, *more, code=0):
        r = subprocess.run([sys.executable, "-B", str(self.source / "install.py"), *more], capture_output=True, text=True, cwd=self.t)
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        return r.stdout + r.stderr

    def test_from_nothing(self):
        self.do("--check", code=1)
        self.assertFalse(self.local.exists())
        self.do()
        self.do("--check")
        self.assertFalse((self.runtime / "install.py").exists() or (self.runtime / "docs").exists() or (self.local / "workspaces/TEMPLATE").exists())
        self.assertEqual((self.runtime / "orchestrator.py").read_bytes(), (self.source / "orchestrator.py").read_bytes())

    def test_an_update_and_what_the_source_does_not_have_any_more(self):
        (self.source / "roles/old.md").write_text("x")
        self.do()
        (self.source / "roles/old.md").unlink()
        self.s.write_text("new")
        self.do("--check", code=1)
        self.do()
        self.assertEqual((self.f.read_text(), (self.runtime / "roles/old.md").exists()), ("new", False))

    def test_what_was_changed_by_hand_is_not_lost(self):
        self.do()
        self.f.write_text("by hand")
        (self.runtime / "mine.md").write_text("mine")
        self.assertIn("mine.md", self.do("--check", code=1))
        self.s.write_text("new")
        self.assertIn("changed by hand", self.do(code=1))
        self.assertEqual((self.f.read_text(), (self.runtime / "mine.md").read_text()), ("by hand", "mine"))

    def test_runs_and_workspaces_are_not_touched(self):
        self.do()
        run, job = self.runtime / "runs/a", next(p for p in sorted((self.local / "workspaces").iterdir())) / "job.json"
        run.mkdir(parents=True)
        (run / "journal.jsonl").write_text("evidence")
        job.write_text("of the owner")
        self.s.write_text("new")
        self.assertIn("different: job.json", self.do(code=1))
        self.assertEqual(((run / "journal.jsonl").read_text(), job.read_text(), self.f.read_text()), ("evidence", "of the owner", "new"))

    def test_not_while_a_job_is_running(self):
        self.do()
        (self.runtime / "runs/a").mkdir(parents=True)
        before = self.f.read_text()
        gone = next(p for p in sorted((self.local / "workspaces").iterdir()))
        shutil.rmtree(gone)
        self.s.write_text("new")
        with open(self.runtime / "runs/a/lock", "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            self.assertIn("running", self.do(code=1))
        self.assertEqual(self.f.read_text(), before)
        self.assertFalse(gone.exists())

    def test_what_was_deleted_by_hand_is_said(self):
        self.do()
        self.f.unlink()
        self.assertIn("PROTOCOL.md (deleted)", self.do(code=1))
        self.assertFalse(self.f.exists())

    def test_the_note_has_to_be_there_and_of_this_version(self):
        self.do()
        note = self.runtime / "INSTALLED.json"
        good = note.read_text()
        self.assertIn('"jobs"', good)
        note.write_text(good.replace('"fingerprint": "', '"fingerprint": "0'))
        self.assertIn("another version", self.do("--check", code=1))
        self.assertIn("by hand", self.do(code=1))
        note.write_text(good.replace('"at": "2', '"at": "3'))
        self.assertIn("by hand", self.do(code=1))
        note.unlink()
        self.assertIn("missing", self.do("--check", code=1))

    def test_interrupted(self):
        """The program is what is put last: without it nothing can be started. Installing again ends it."""
        self.do()
        (self.runtime / "orchestrator.py").unlink()
        self.do("--check", code=1)
        self.do()
        self.do("--check")

    def test_nothing_is_written_if_a_workspace_has_a_link(self):
        self.do()
        job = next(p for p in sorted((self.local / "workspaces").iterdir()))
        (job / "source/link.md").symlink_to("/etc/hosts")
        before = self.f.read_text()
        self.s.write_text("new")
        self.assertIn("plain file", self.do(code=1))
        self.assertEqual(self.f.read_text(), before)

    def test_a_name_that_looks_like_a_part(self):
        (self.source / "roles/a.md").write_text("1")
        (self.source / "roles/a.md.part").write_text("other")
        self.do()
        (self.source / "roles/a.md").write_text("2")
        self.do()
        self.assertEqual([(self.runtime / "roles" / n).read_text() for n in ("a.md", "a.md.part")], ["2", "other"])

    def test_a_link_in_any_place(self):
        self.do()
        (self.runtime / "runs/a").mkdir(parents=True)
        (self.runtime / "runs/a/lock").touch()
        job = next(p.name for p in sorted((self.local / "workspaces").iterdir()))
        for p in (self.local, self.local / "workspaces", self.runtime / "INSTALLED.json", self.runtime / "runs", self.runtime / "runs/a", self.runtime / "runs/a/lock", self.local / "workspaces" / job, self.source / "jobs", self.source / "jobs" / job):
            with self.subTest(p.name):
                os.rename(p, self.t / "else")
                p.symlink_to(self.t / "else")
                for more in ([], ["--check"]):
                    self.assertIn("link", self.do(*more, code=1))
                p.unlink()
                os.rename(self.t / "else", p)
        self.do()

    def test_links(self):
        self.do()
        os.rename(self.runtime, self.t / "else")
        self.runtime.symlink_to(self.t / "else")
        self.do(code=1)
        self.runtime.unlink()
        os.rename(self.t / "else", self.runtime)
        (self.source / "roles/link.md").symlink_to("/etc/hosts")
        self.assertIn("plain file", self.do(code=1))
        (self.source / "roles/link.md").unlink()
        (self.source / "jobs/other").mkdir()
        (self.source / "jobs/other/job.json").symlink_to(self.t / "nothing")
        self.assertIn("plain file", self.do("--check", code=1))


if __name__ == "__main__":
    unittest.main()
