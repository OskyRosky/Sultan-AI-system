# V2 — Block 4, Stage 06: Historical Evaluation. Implementation 02 (2026-12-30)

**Author: Claude, implementer.** Audited by ChatGPT on 2026-12-30; **the correction of part 10 too, Verified the same day.** Nothing that Claude says here is a verdict.

Verified criteria of the block: **4 of 14 (28.6%)**. Parts 1 to 9 are of the first delivery: its registration, `e084d97d…`, its fingerprint of `gate.py` and its 121 tests are replaced by those of part 10.

No real outcome was calculated. No commit, no push, no other agent, no cost. Paths are relative to the repository.

## 1. Root causes

| Id | Cause |
| --- | --- |
| P5 | A run needed the structured record **and** a row of `V2_DECISION_LOG.md` read by the program. Markdown can say the same thing in endless ways, so each correction left another one |
| P10 | `gate.git` gave `None` both when a file was not in the commit and when Git failed. An unreadable register looked like an empty one |
| P7 | `followup.py` was in the registration, although no historical file uses it. Each finding on new signals made the historical registration invalid |

## 2. Decisions of design

1. **One source of authorization:** `V2/99 History/V2_4_AUTHORIZATIONS.json`, which already existed in the design. The program no longer reads the decision log. The contract, the way to revoke and the relation between both are in `V2/99 History/V2_4_PLAN.md`, part 3, "The authorization".
2. **All or nothing:** the whole file follows the contract exactly, or nothing in it counts. There is one entry for each period and registration.
3. **A revocation closes when it is saved, and does not go back.** That period needs another registration.
4. **Three answers of Git:** the file is there; Git read well and it is not there; anything else closes.
5. **The history counts, and not only the last commit:** each version of the register that was ever committed has to be the beginning of the present one.
6. **The registration has the ten files that can change a historical result, its lock or its report.** The other three wait for their stage.

## 3. What changed

| File | Functions |
| --- | --- |
| `V2/06 Evaluation/gate.py` | New: `authorizations`, `authorized`, `history`, `LATER`. Written again: `git`, `committed`. Changed: `head_commit`, `permit`, `register`, `PRODUCT`. **Removed:** `reference`, `decision`, `decisions`, `words_in_log`, `TABLE`, `LOG` |
| `V2/06 Evaluation/test_evaluation.py` | Nine tests new, two of the Markdown rows removed with their mechanism, others adapted |
| `V2/99 History/evaluation_replay.py` | Option `--cases`, for H1. It writes nothing |
| `V2/99 History/block_tests.py` | Option `--block 4` |
| Documents in `V2/99 History/` | `V2_4_PLAN.md`, `V2_DECISION_LOG.md`, `V2_4_REGISTRATION_HANDOFF.md`, `V2_CHATGPT_AUDIT.md`, `MASTER_STATUS.md`; and `V2/STATUS_BOARD.html` |
| Generated | `V2_4_REGISTRATION.json`, `V2_4_REGISTRATION_EVIDENCE.md`, `V2_4_TEST_RUN.txt` |

**Of the ten registered files only `gate.py` changed.** The other nine have the same fingerprint as in the registration before.

## 4. Tests

| What | Result, reported by Claude |
| --- | --- |
| `block_tests.py --block 4`, raw output in `V2/99 History/V2_4_TEST_RUN.txt` | 121 of 121, none skipped: 89 without database and 32 on a disposable PostgreSQL |
| Defects put in on purpose in `gate.py`, one at a time, on copies | 18 of 18 caught |
| Every call to Git failing alone, in four ways, with and without a former run | All close, and the register does not change |
| Fingerprint of the calculation of the simulation | `1f1354a893c7b9ff`, the same. The simulation was not repeated |

| Property | Test |
| --- | --- |
| Contract of the authorization | `Lock.test_the_contract_of_the_authorizations_whole_or_nothing` |
| Revocation | `Lock.test_a_revocation_closes_at_once_and_for_good`, `Lock.test_a_revoked_run_is_not_reproduced_either` |
| No text for people opens or closes | `Lock.test_no_text_for_people_authorizes_nor_revokes` |
| Failures of Git, and its three answers | `Register.test_a_failure_of_git_is_never_an_empty_register`, `Register.test_what_git_answers_is_looked_at` |
| Committed history | `Register.test_a_register_that_was_ever_committed_does_not_begin_again`, `Register.test_a_cut_history_closes` |
| Independence of the follow-up | `Lock.test_the_historical_run_does_not_need_the_follow_up`: by the imports, by what is loaded, and with a whole run where the three files do not exist |
| Interruption and repetition | `Register.test_killed_*`, `Lock.test_with_everything_it_runs_once_and_is_reproduced_with_the_same_bytes` |

## 5. Registration

- `V2/99 History/V2_4_REGISTRATION.json`, SHA-256 `e084d97d09c5914381f4fbf82c93954b643be33873296e32c861fb6865096d41`.
- `gate.py`, SHA-256 `5688d5cfb02ba843e8624af50f7e06267329c6b42773fff07de60958027bc317`.
- Against the one before, only `code` and `made_utc` changed. Same 58 series, 9,577 rows, 8,434 cases, periods and versions.
- **It is not committed.** `evaluate.py development`, `opening` and `reproduce` were asked for real, and refused.

## 6. For the audit of ChatGPT

From the root of the repository. The first three write nothing in it.

| # | Command | Expected |
| --- | --- | --- |
| 1 | `git diff HEAD -- "V2/06 Evaluation"` | Only `gate.py` and `test_evaluation.py` |
| 2, **H1** | `poetry run python -B "V2/99 History/evaluation_replay.py" --cases` | 58 series, `registered yes`, `different 0`; 8,434 cases; list `246dcaa6734d1298…`, `the same bytes`; `RESULT: OK`. Less than a minute |
| 3 | In `V2/06 Evaluation`: `poetry run python -B -m unittest test_evaluation` | 89 tests, `OK`. About two minutes |
| 4 | `poetry run python -B "V2/99 History/block_tests.py" --block 4` | `RESULT: OK`. It writes `V2_4_TEST_RUN.txt` again, with its own times |
| 5 | `shasum -a 256 "V2/99 History/V2_4_REGISTRATION.json"` | The fingerprint of part 5 |

**H1** needs the candles in `data/curated/`, on the owner's Mac. It uses `diagnostic_v2_4_cases.py`, that ChatGPT ran in round 13, and the frozen reference. It says fingerprints, counts and hours of opening, and never a price nor an outcome. Claude ran it with `RESULT: OK`; **the verdict on H1 is not his.**

Asked for: a verdict on P1, P2, P3, P4, P5, P6, P9, P10 and H1.

## 7. Conditions of acceptance of the delivery

| # | Condition | State, by Claude |
| --- | --- | --- |
| 1 | Deterministic authorization and revocation | Met |
| 2 | A failure of Git is not an empty register | Met |
| 3 | History and fingerprints protected | Met |
| 4 | Evaluation independent of the follow-up | Met |
| 5 | P7 pending in writing | Met: `V2_4_PLAN.md`, part 6, criterion 13 |
| 6 | H1 can be checked without outcomes | Met |
| 7 | Tests pass | Met, 121 of 121 |
| 8 | The registration is of what is delivered | Met |
| 9 | Real outcomes closed | Met |
| 10 | Other blocks and production without changes | Met |

## 8. Limits

- **The program does not know who wrote a file.** The owner's commit makes an entry his. Whoever can commit could write one, or take a revoked one away. The audit looks at that.
- The decision log and the record may say different things, and the program does not notice. The auditor compares them before a run.
- The tests and the registration were made on Linux, with the same Python 3.11.9, NumPy 2.4.4 and pandas 3.0.2 of the owner's Mac. On the Mac they have not been repeated: commands 3 and 4.
- The snapshot was not compared with `market.candles` in this session, because the owner's database cannot be reached from here. The comparison before, of the same day, gave 0 differences; and the run makes it by itself before opening any window.
- `load_market.py`, of Block 1, is used for that comparison and is not in the registration, as before. It cannot change a result: the candles have their own fingerprints.
- **P7 is still rejected.** Its two findings of round 26 were not touched. P8 waits with it.

## 9. Time and resources

About 12 minutes of 30. No other agent. Additional cost: 0 USD. The use of Claude's allowance cannot be measured from here.

**Stopped here, at the gate of the independent audit.**

## 10. Audit of ChatGPT, and the correction that it asked for

Verdicts of ChatGPT, relayed by the owner on 2026-12-30:

| Point | Verdict |
| --- | --- |
| H1, criterion 1 | **Verified.** Its own blind replay on the owner's Mac: 8,434 cases, 58 series, zero differences |
| Fingerprints | 10 of 10 of the registration, 58 of 58 of the snapshot, 20 of 20 of the tests. Six tests run by itself: 6 of 6 |
| Failures of Git | Verified |
| Separation of the follow-up | Accepted as a change of design. P7 and criterion 13 stay pending |
| P5 and P10 | Pending, only for the defect below |

**Defect.** A revocation that was committed stopped counting if a later commit put the first entry back. The program looked at the present file and not at its history.

**Correction, in `gate.py`.** `never_revoked` reads every version of `V2_4_AUTHORIZATIONS.json` that was ever committed, with the same `history` and the same reading of Git of the register. One revocation of that period and registration closes for good. A failure of Git closes, and so does a former version that names the registration and cannot be read. What a commit said is judged without the clock of today: `is_day`.

| Evidence, reported by Claude | Result |
| --- | --- |
| `Lock.test_a_committed_revocation_stays_whatever_a_later_commit_says`: the sequence of ChatGPT; and also with the entry taken away in between, with the file taken away, and with the revocation in a merged branch | OK |
| `Lock.test_a_former_version_that_cannot_be_read`, `Lock.test_what_a_commit_said_does_not_depend_on_today` | OK |
| The whole block, `block_tests.py --block 4` | 124 of 124 |
| Defects put in on purpose in the correction | 4 of 4 caught |
| H1 again, `evaluation_replay.py --cases` | `RESULT: OK` |

| Fingerprint, SHA-256 | |
| --- | --- |
| **`V2_4_REGISTRATION.json`** | `f6d8e59199935144b68744bc73a93497ce2288e81547a265e657ce4f197d947e` |
| `gate.py` | `c1dc1bc38a9f3b90cf53b953dfd16d824219b868426cd1ca35e7c093cb098689` |

Against the registration of commit `60632e4`, only `gate.py` and the hour changed. The method of the simulation is the same and it was not repeated. No real outcome was calculated.

```bash
cd "V2/06 Evaluation"
poetry run python -B -m unittest test_evaluation.Lock.test_a_committed_revocation_stays_whatever_a_later_commit_says
```

**Limit:** whoever rewrites the history of Git, and not only adds commits, could take a revocation out of it.

## 11. Final focused review of ChatGPT, 2026-12-30

**P5, P9, P10 and H1 Verified. The registration is approved.** Commit `821597357a48c2892877a49a719bf0153b594d54`, registration `f6d8e59199935144…`. By itself: 5 of 5 targeted tests on the owner's Mac, 10 of 10 fingerprints of the code and 20 of 20 of the tests. P7 stays pending.

**Stopped at the gate of the owner's authorization:** [proposal](V2_4_AUTHORIZATION_2017_2025_PROPOSED.md). No real outcome was calculated.
