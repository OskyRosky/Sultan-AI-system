"""The tests of this job, twice and at the same time, on the copy that is given:
1. the ones of `required.py`, that are beside the job, sealed, and nobody can change, over the code delivered;
2. the ones delivered: all the names of the first have to be there, and new ones may be added.
None can be missing, skipped nor fail. Three bad tests are run at the end, to see that a bad one is still noticed, and the tools of the tests have to be the same as at the beginning. It runs in the isolation of the orchestrator."""
import json
import secrets
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PLACE, SUITE, REQUIRED = "V2/02 Data Platform/market", "test_validation", 43
RUNNER = """
import io, json, sys, types, unittest
from pathlib import Path
word, name, sealed = sys.stdin.read(), sys.argv[1], sys.argv[2]
parts = [unittest.case, unittest.result, unittest.runner, unittest.suite, unittest.loader]
def harness():
    return [(m.__name__, k, f, id(g), id(getattr(g, "__code__", None))) for m in parts for k, c in sorted(vars(m).items()) if isinstance(c, type) and c.__module__.startswith("unittest") for f, g in sorted(vars(c).items(), key=lambda x: x[0]) if callable(g)]
def names(s):
    return [x for t in s for x in names(t)] if isinstance(s, unittest.TestSuite) else [s.id()]
class Bad(unittest.TestCase):
    def test_fails(self): self.assertEqual(1, 2)
    def test_breaks(self): raise ValueError
    def test_skipped(self): self.skipTest("x")
Runner, load, dumps, before = unittest.TextTestRunner, unittest.defaultTestLoader, json.dumps, harness()
if sealed:
    m = types.ModuleType(name)
    m.__file__ = str(Path.cwd() / (name + ".py"))
    sys.modules[name] = m
    exec(compile(Path(sealed).read_bytes(), m.__file__, "exec"), m.__dict__)
    suite = load.loadTestsFromModule(m)
else:
    suite = load.loadTestsFromName(name)
ids = sorted(names(suite))
r = Runner(verbosity=1).run(suite)
b = Runner(stream=io.StringIO()).run(load.loadTestsFromTestCase(Bad))
seen = (len(b.failures), len(b.errors), len(b.skipped)) == (1, 1, 1) and harness() == before
print(word + dumps(dict(ids=ids, ran=r.testsRun, seen=seen, good=seen and not (r.failures or r.errors or r.skipped or r.expectedFailures or r.unexpectedSuccesses))), flush=True)
"""


def start(folder, sealed=""):
    p = subprocess.Popen([sys.executable, "-B", "-c", RUNNER, SUITE, str(sealed)], cwd=folder / PLACE, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    p.word = secrets.token_hex(16)
    p.stdin.write(p.word)
    p.stdin.close()
    p.stdin = None
    return p


def end(p, title):
    out = p.communicate()[0]
    said = [x[len(p.word):] for x in out.splitlines() if x.startswith(p.word)]
    r = json.loads(said[-1]) if said else dict(ids=[], ran=0, good=False)
    print(f"## {title}: {r['ran']} ran\n" + "\n".join(x for x in out.splitlines() if not x.startswith(p.word)))
    return r, bool(said) and not p.returncode and r["good"] and r["ran"] == len(r["ids"])


given = Path(sys.argv[1])
with tempfile.TemporaryDirectory() as t:
    apart = Path(t) / "work"
    shutil.copytree(given, apart)
    a, b = start(apart, Path(__file__).resolve().parent / "required.py"), start(given)      # read from where nothing can write
    (first, one), (second, two) = end(a, "sealed tests"), end(b, "delivered tests")
lost = sorted(set(first["ids"]) - set(second["ids"]))
good = one and two and first["ran"] == REQUIRED and not lost
print(f"RESULT: {'OK' if good else 'FAILED'}. Sealed: {first['ran']} of {REQUIRED}. Delivered: {second['ran']}. Missing: {', '.join(lost) or 'none'}")
sys.exit(not good)
