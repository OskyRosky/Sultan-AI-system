# Acceptance criteria of the security audit

- I1: Control 1: inside a repository, work is taken only from `_local/workspaces`, compared as a canonical path; nothing configurable changes the place
- I2: Control 2: each workspace is connected separately by the owner; the zone, `_local`, V1, V2, V3, data and the root are refused
- I3: Control 3: before each start Git confirms that the zone is ignored and nothing of it is registered; without an answer it refuses
- I4: Control 4: `.git`, `.env`, keys, credentials, links and special files inside a workspace are refused each time
- I5: Control 5: any other repository is still refused
- I6: Control 6: agents do not work inside the repository, and the isolation of Claude, Codex and the checks prevents access to other files of the user, and does not only notice it
- I7: Control 7: a change of the project's Git state while agents work stops the run
- G1: Authorization, gates and acceptance come from the owner's lines of a verified journal; an edited state.json or register opens nothing
- G2: A missing, added or modified version or piece of evidence is noticed, and the run does not go on
- G3: A failing mandatory check prevents the stage from passing and the job from being delivered, whatever the auditor says
- G4: The interpreter, the check scripts and the paths that checks read are trusted: closed lists, sealed by the owner's authorization, compared before use
- G5: No secrets, hooks, plugins, MCP nor personal configuration reach an agent, and the program starts no paid usage that it can avoid. Declared limit: the switches of extra usage (Claude) and credits (Codex) are in the accounts; the owner looked at them, both are off
- G6: Three corrections for each stage at most; an interruption leaves a run that can go on and no agent alive
- G7: Agents cannot approve, accept, connect nor authorize; the program does not commit, push, install nor deploy in the project
- G8: It is fit to take the two jobs of `jobs_that_wait/` after the owner connects and authorizes them: nothing found makes that unsafe
