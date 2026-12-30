"""python3 tests/all.py [real]      every test in its own process, eight at a time. `real` adds test_real.py: macOS and Codex, no usage"""
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
files = ["test_orchestrator"] + (["test_real"] if "real" in sys.argv else [])
names = []
for f in files:
    group = None
    for c, t in re.findall(r"^class (\w+)\(|^    def (test_\w+)\(", (HERE / f"{f}.py").read_text(), re.M):
        group = c or group
        names += [f"{f}.{group}.{t}"] if t else []


def one(name):
    r = subprocess.run([sys.executable, "-B", "-m", "unittest", name], cwd=HERE, capture_output=True, text=True)
    return name, r.returncode, r.stderr


total, bad = 0, 0
with ThreadPoolExecutor(8) as pool:
    for name, code, text in pool.map(one, names):
        n = int((re.search(r"Ran (\d+) test", text) or [0, 0])[1])
        total, bad = total + n, bad + (code != 0 or n == 0)
        print(f"{'OK    ' if not code and n else 'FAILED'} {name}" + (f"\n{text}" if code else ""))
print(f"{total} tests. RESULT: {'FAILED' if bad else 'OK'}")
sys.exit(bool(bad))
