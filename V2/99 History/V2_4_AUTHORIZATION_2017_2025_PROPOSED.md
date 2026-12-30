# V2.4 — Authorization of the run of 2017 to 2025

> **Given by Oscar on 2026-12-30:** "I also authorize one historical evaluation run for 2017–2025, with registration `f6d8e59199935144` and audited commit `8215973`, subject to the existing integrity and owner-commit requirements." It is in [V2_4_AUTHORIZATIONS.json](V2_4_AUTHORIZATIONS.json), and counts from his commit. What follows is the proposal that he had before him, for the record.

- Prepared by Claude on 2026-12-30. **It authorizes nothing.** The program does not read this page, and `V2_4_AUTHORIZATIONS.json` does not exist.
- Only Oscar can authorize, with his own words. Until then, `evaluate.py development` answers CLOSED.

## What he would authorize

| | |
| --- | --- |
| What | One run, on 7,147 cases of 2017 to 2025, 7,111 of them complete. It says whether high volume does better than ordinary volume, for each of the four comparisons |
| With what | Registration `f6d8e59199935144b68744bc73a93497ce2288e81547a265e657ce4f197d947e`, audited by ChatGPT at commit `821597357a48c2892877a49a719bf0153b594d54` |
| What it does not open | 2026, the follow-up of new signals, any change of the engine, orders or money |
| What cannot be undone | The outcomes are seen. After that no group, band, window nor threshold can be changed for these cases |
| If the result is not good | It is written as it comes out. Unfavorable and inconclusive are valid results |

## Words, as an example. His own are what counts

> I authorize one historical evaluation run of V2.4 for 2017 to 2025, with registration f6d8e59199935144 and audited commit 8215973. 2026 stays closed.

## What is written after his words, and not before

`V2/99 History/V2_4_AUTHORIZATIONS.json`:

```json
{
 "authorizations": [
  {
   "audited_commit": "821597357a48c2892877a49a719bf0153b594d54",
   "cases_sha": "5fe9bf616c158644a046627d78032a881bd7fb8f79cea205ae6c5fafb0504404",
   "date": "<day of his words, YYYY-MM-DD>",
   "owner": "Oscar",
   "period": "development",
   "registration_sha": "f6d8e59199935144b68744bc73a93497ce2288e81547a265e657ce4f197d947e",
   "snapshot_sha": "0f98adeb67825a815a55bd6e2048cfb98bfb8b5df9e6fb3f0663fa2b700d57c7",
   "status": "authorized",
   "words": "<his words>"
  }
 ],
 "contract": "V2.4 authorizations, 1"
}
```

And a row of the decision log with the same date and words.

## Steps

| # | Step | Who |
| --- | --- | --- |
| 1 | His words | Oscar |
| 2 | The file and the row above | Claude |
| 3 | One commit, with `V2_4_REGISTRATION_AUDIT.json` and the authorization | Oscar |
| 4 | `poetry run python -B "V2/06 Evaluation/evaluate.py" development`, on his Mac: it compares the candles with his database before any outcome. It writes the result and says only its fingerprint | Oscar decides who runs it. Claude cannot from this chat: it does not reach that database |
| 5 | Commit of the result and of the register of runs, as they come out | Oscar |
| 6 | Audit of the result | ChatGPT |

**The file is checked on a disposable copy before the commit of step 3.** If a version that names this registration and does not follow the contract is committed, the lock closes for good and another registration is needed. This page can be committed: the program does not read it.

To revoke it before the run: `V2_4_PLAN.md`, part 3.
