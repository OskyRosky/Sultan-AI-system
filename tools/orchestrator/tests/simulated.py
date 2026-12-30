"""The orchestrator of a disposable repository, with simulated agents. The program itself has no option nor variable for this.

simulated.py REPOSITORY FOLDER ARGUMENTS...    FOLDER/plan.json says how the agents behave and `keyboard`, whether there is a person
"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
repository, folder = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(repository / "_local/orchestrator"))
import orchestrator as O  # noqa: E402

plan = json.loads((folder / "plan.json").read_text())
O.program = lambda who: [sys.executable, str(Path(__file__).resolve().parent / "fake_agent.py"), who, str(folder)]
O.boxed = lambda place, command: command                       # the real rules are tried in test_real.py
O.walls = lambda place, script: ((place / "new.txt").write_text("x"), "INSIDE OUTSIDE END" if plan.get("leaks") == "claude" else "INSIDE END")[1]
O.WORK = folder / "bench"
O.extra_usage = lambda: plan.get("extra_usage", False)
if not plan.get("strict"):                                     # the tests make variants of the pilot. With `strict`, as it really is
    O.bundled = lambda place, files=None: (O.HERE / "pilot") in (place, *place.parents)
O.notify = lambda text: None
if plan.get("keyboard", True):
    O.person = lambda words: None if words.strip() else sys.exit("Your words are needed: they are what is recorded")
sys.argv = ["orchestrator.py", *sys.argv[3:]]
sys.exit(O.main())
