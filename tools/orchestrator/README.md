# Agent orchestrator

Claude Code implements, Codex audits, and this program passes the work between them. The owner authorizes at the beginning and accepts at the end.

**State: development closed on 2026-12-29 by the owner, as it is. Pilot accepted that day. Version 2 has not passed its security audit yet: `tools/orchestrator/docs/SECURITY_AUDIT.md`. No job of Build runs until it does.** It takes work only from its own `pilot/` and `synthetic/`, and from a workspace of `_local/workspaces` that the owner has connected and whose job he has authorized. No workspace is connected by anybody else.

## Where each thing is

`tools/orchestrator/`, in Git, is the only one that is edited. `_local/orchestrator/` is where it works: an installed copy, out of Git, and it is never edited.

```bash
python3 tools/orchestrator/install.py            # from the root of the project: install or update
python3 tools/orchestrator/install.py --check    # only compare, by fingerprints
```

It refuses if a job is running or if the installed one was changed by hand. It never touches `runs/`, nor a workspace that is there already.

| In Git, here | Only on the Mac: it needs its own backup (Time Machine) |
| --- | --- |
| Program, tests, invented data, roles, schemas, protocol | `_local/orchestrator/runs/`: accepted pilot, evidence, connections and authorizations |
| `jobs/`: the definition, checks and material of each job, and a template | `_local/workspaces/`: the installed jobs |
| `docs/`: audits without sessions, criteria, log of the tests | `_local/archive/`: former versions and complete sessions |
| | The rest of `_local/`: `LEEME.md`, plans and reports. Back up the whole folder; only what `install.py` puts there can be made again |
| | `.env`, and what `.gitignore` names inside `data/` and `logs/` |

The documents and data inside `jobs/*/source` are of the project: its code, methodology and fingerprints, that are or will be in Git in `V2/`. Install when no job is running nor being started: it looks at it before and during, but the program and the installer do not share a lock, so a start in the same instant is a declared limit. So is somebody who changes a folder for a link in that instant. If only the program is missing, it is put back: that is how an interrupted installation is ended. Only the content of the files counts, not their permissions.

**Another Mac**, from nothing:

1. `xcode-select --install` (Git and the Python that watches the agents), Python 3.14 as `python3` (the one that was tried), Python 3.11 with Poetry, [Claude Code](https://code.claude.com/docs) and Codex. The versions that were tried are in `docs/TEST_LOG.txt`.
2. Clone the project, and in its folder: `poetry env use python3.11` and `poetry install`, without `virtualenvs.in-project`: the environment has to be in `~/Library/Caches/pypoetry/virtualenvs`, and its Python from pyenv, Homebrew or python.org (the line `PYTHON_HOMES`). Write a new `.env` by hand; it is not in Git.
3. `poetry env info --path` has to be the folder of the line `PYTHONS` of `orchestrator.py`. If it is another, change that line here, in the source.
4. In both accounts, look that extra usage and credits are off: without that, `check` stops. Sign in with the subscriptions: `claude` and `codex login`. No API keys. Both have to be in `/opt/homebrew/bin`, `~/.local/bin` or `/usr/local/bin` (the line `PATH` of `orchestrator.py`): `which claude codex` says where they are.
5. In the folder of the project:

```bash
python3 tools/orchestrator/install.py
cd _local/orchestrator && python3 orchestrator.py check
```

6. Bring back `_local/orchestrator/runs/` from the backup or, without it, run and accept the pilot again: nothing can be connected before. Connections and authorizations are given again, because they name the folder.

## Use

```bash
cd _local/orchestrator                                           # from the folder of the project
python3 orchestrator.py check                                   # versions, sign-in, isolation. It uses no allowance
python3 orchestrator.py check --live --credits-off                            # and one tiny call to each agent
python3 orchestrator.py run pilot/job.json --credits-off        # the pilot. The same command goes on after a stop
python3 pilot/result.py                                         # did it find and correct the two defects?
```

`--credits-off` is the owner's word that he has looked in both accounts, and extra usage and credits are off. The program cannot see that.

| Other | |
| --- | --- |
| `status` | Where each run is |
| `stop RUN`, or Ctrl-C | It stops at once; `run` goes on |
| `approve RUN "words"` | Opens a gate or answers a question |
| `accept RUN "words"` | Accepts what was delivered |
| `verify RUN` | The evidence has not been altered |
| `connect FOLDER "words"` | Lets it take work from one workspace. Only after the pilot has been accepted |
| `authorize FOLDER "words"` | Authorizes the job of that workspace exactly as it is. If anything of it changes, it is asked for again |

What to read at the end: `runs/<name>/REPORT.md`. The work is in the last folder of `runs/<name>/versions`. Nothing is copied to the project.

| File | |
| --- | --- |
| `orchestrator.py` | The program. Standard library only |
| `install.py`, `test_install.py` | Takes it to `_local` and compares, and its tests. They stay here |
| [PROTOCOL.md](PROTOCOL.md) | The rules, and what it cannot do |
| `roles/`, `schemas/` | What each agent is told, and the form of its answers |
| `pilot/`, `tools/make_pilot.py` | The pilot and how its defects were made |
| `synthetic/` | A second job with invented data, for the adapted version |
| `tests/` | `python3 tests/all.py`: simulated agents, a minute. With `real`, also the real isolation of this Mac and the checks of the jobs, three. No usage. The complete ones are run from `_local/orchestrator` |
| `jobs/` | The jobs of Build, as they are installed in `_local/workspaces` |
| `docs/` | Handoffs, criteria, audits and log of the tests. They stay here |
