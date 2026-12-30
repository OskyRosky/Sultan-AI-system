# Protocol

## Who does what

| | Can | Cannot |
| --- | --- | --- |
| Owner | Authorize, open gates, answer, stop, accept | — |
| Claude Code | Read and edit the files of its copy that the stage allows | Shell, other programs, other files, verdicts |
| Codex | Read a copy of one version and run commands in it that only read | Write, network, read anything else |
| Orchestrator | Pass the work, run the checks of the job, count, stop, keep the evidence | Judge the content, commit, push, install, pay, accept |

## The cycle of a stage

1. Claude works on a copy. The result is a new version, named by its fingerprint, that is never changed.
2. The orchestrator runs the checks of the job on it and keeps their raw output.
3. Codex audits that version, in a new session that knows its former verdicts and not Claude's conversation. One verdict for each criterion.
4. All `Verified` **and every check with exit code 0**: next stage. Otherwise Claude corrects, **three times at most**. A question to the owner spends one of them, and after the last there is no question. A check that fails is not a matter of opinion: no verdict passes over it.
5. Before it says "delivered", the checks of every stage are run on the final version.

A stage may start with the audit, if the material exists already.

## When it stops

| Reason | Goes on with `run`? |
| --- | --- |
| `allowance`: the included usage has ended, or extra usage appears | Yes, when it is renewed |
| `failure`: an agent failed twice in a row; `interrupted`; `manual` | Yes. The step is done again from the last version. If this program is killed, what it started is killed too, and until then the run stays closed |
| `gate`, `question` | After the words of the owner |
| `no agreement`: three corrections and not Verified; `no change`: a rejection answered with nothing | No. The owner decides, with another job |
| `repository`: the project changed while an agent was working | After the words of the owner, if it was he |
| `violation`: somebody left what was allowed; `billing`: it was not the subscription; `altered`: the evidence changed; `checks`: the final version does not pass | No |

It never waits for the allowance by itself, and never tries again after it ends.

## Money

- Claude must be signed in with the subscription, and each session has to say that it uses no key. A charge is only possible when the included usage has ended. That is why, before each call, `/usage` is asked, which spends nothing: from 85% on, or if it does not answer, Claude is not called. Extra usage has to be off in what Claude Code has noted of the account, and the provider has to say in each session that it refuses it. Codex is called with `forced_login_method="chatgpt"`.
- Nothing of the owner's environment reaches an agent: its few variables are written in the program.
- It stops Claude at the moment that extra usage is in use, or only possible. The switch is in the account, and nothing here can change it: that is why the owner looks before. **Codex does not say it**: if there are credits in the account, it could spend them. That is why the owner looks before.

## Evidence

`runs/<name>/journal.jsonl` has one line for each thing that happens, tied to the one before; `journal.head` says how many there are. Each piece of `evidence/` and each version is prepared in `staging/` and published with its line. `pending.json` says what is being written: an interruption at any point is taken back the next time, whoever was writing, and the step is done again. Nothing that is pending is ever taken as good. `verify` checks it all, and an altered run neither goes on nor is accepted.

**The journal decides.** State, gates, acceptance, connections and authorizations are read from it. `state.json` is a copy to be read: with another value, the run counts as altered. A version or a piece that is missing, added, changed, or is a link counts too. The runs of version 1 can only be read. A stage has passed when the journal has its gate, its last audit and its checks, on that version. The connections have their own journal, `runs/_connections`, and the one of the pilot is not written any more.

## Isolation

| # | Control |
| --- | --- |
| 1 | Inside a repository, work is taken only from `_local/workspaces`, and from the two jobs that are part of the program, `pilot/` and `synthetic/`, exactly as they came: their fingerprint is in the code. The place is worked out from where the program is; no option nor variable changes it |
| 2 | Each workspace is connected by itself, by its real name. The zone, `_local`, V1, V2, V3, `data` and the root are refused |
| 3 | Before each start, of any job, Git has to say that it ignores the folder `_local` itself, and that it has nothing of it registered nor in sight. If it does not answer, closed |
| 4 | Only these kinds of file: `.py .md .sql .csv .json .txt .html`. No hidden name, link, second name of a file, special file, repository, key nor value beside the name of a credential. Each file is opened once: what is looked at is what is authorized and used. What Claude delivers has the same limits of names and kinds |
| 5 | Any other repository, above or inside, is refused, also a bare one |
| 6 | The agents do not work inside the repository. Claude has its copy in `~/Library/Caches/sultan-orchestrator`, **and macOS does not let it open any file except the system's, its own, its copy and its sign-in; nor write outside, nor start another program**. Codex and the checks have theirs in the temporary folder that macOS gives to the user, inside the isolation of Codex. Each place is looked at before each start: no repository above |
| 7 | The commit, the branches, what is prepared, the files themselves, the new ones, and the configuration and hooks of Git are compared before and after each program that is started, also when it fails, and before going on after a stop. Git gives lists and the files are read here: `git diff` could start a program. Any change stops the run until the owner says that it was he. Only the content of `.DS_Store` is left out, because Finder writes it when somebody looks |

A job does not give paths: it names its Python (`own`, `project`) and what its checks read (`git`). The checks are beside the job. The owner authorizes the job, its checks, its material, that Python with everything that it has (packages, `.pth`, libraries), and those folders; it is compared before each use, and it never starts outside the isolation. A check reads the files of the job and cannot write them. A check has to look by itself that its tests are all there: those of Build have a sealed copy, `required.py`, that is read from where nothing can write, and three bad tests to see that the tools still notice them.

## What it cannot do

- **Two agents that agree are not a proof.** They may share a mistake.
- The evidence shows an alteration by accident or by an agent. Somebody with this computer could make it all again.
- Claude has three limits: the rules of macOS, those of Claude Code, and a stop if it tries. The network stays open for its program, because the model is there; it has no tool that uses it. Its program, not its tools, can read its own sign-in: `~/.claude.json` and the keychain. The rules are those of `sandbox-exec`, which Apple keeps but calls deprecated: `check` tries them at every start.
- "A person at the keyboard" means a terminal. A program of this user that pretends to be one is not stopped.
- A later stage can spoil what an earlier audit verified. The final checks look for it; the auditor does not repeat the earlier criteria.
- All checks run **inside the isolation**: they write in their copy, read their Python and what the job names, and have no network. Nobody has reviewed the packages of that Python: what is known is that they are the same ones that the owner authorized.
- A process that a check leaves behind is found by its parent, its group, or because it was seen (four times a second). One that hides from the three goes on alone, inside its isolation: without network and without anything to read.
- Between comparing a file and using it there is an instant. Nothing that runs in an isolation can write there; another program of the owner could.
- The isolation of Codex opens `/opt/homebrew/lib` by itself (public libraries), and it has no way to close it. It was tried.
- The tests of a program run in the same process as the program. Code made on purpose to deceive them could do it: that is why there is an auditor who reads it, and the final acceptance is of the owner.
- A password without its name beside it, in a file of an allowed kind, is not recognized by any rule. The owner authorizes the material.
- It needs the Mac on and awake.

## Before it works on a project

1. The pilot is accepted by the owner, and its evidence is intact.
2. He connects the workspace: `connect FOLDER "words"`.
3. He authorizes its job: `authorize FOLDER "words"`. It covers the job, its checks and its material as they are at that moment.

Missing any of the three, it does not start. If the evidence of the pilot or the register of connections is altered, every connection closes.
