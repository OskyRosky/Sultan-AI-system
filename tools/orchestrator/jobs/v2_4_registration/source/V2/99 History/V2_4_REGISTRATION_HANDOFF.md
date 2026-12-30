# V2.4 — Audit of the registration, version 2

- Built by Claude on 2026-12-29 in an isolated workspace. **No real outcome has been calculated.** Version 1 stays as it was in `_local/archive/sultan-evaluation-v1`, outside this material.
- You audit; the owner commits and authorizes. Do not change files. Do not calculate what price did after a real case.
- What decides is `V2_4_EVALUATION.md`, in the repository.

## Answers to your audit of version 1

| # | Your finding | What was done | Where to look | Test |
| --- | --- | --- | --- | --- |
| 1 | A valid permit could open another snapshot or a case that is not registered | The permit carries the fingerprint of its snapshot and of its list, and cannot be changed. The snapshot measures its own files and rows, and the door compares both, also in a direct call to `Snapshot.window` | `gate.Permit.allows`, `snapshot.py` | `test_a_valid_permit_does_not_open_other_candles_nor_another_list` |
| 1b | — | The owner's authorization has to name both fingerprints, for each period | `gate.permit` | Each condition missing alone |
| 2 | Fingerprints of each period, and originals preserved | The register writes those of the snapshot really used, the second one for 2026. Each result has its own read-only file, named by its fingerprint. A correction needs a new registration that names the result it corrects and why, and another audit and authorization | `gate.run`, `gate.results`, `evaluate.py correct` | `test_the_original_is_never_written_over` |
| 3 | A comparison with a label of E-6 looked like a conclusion | `verdict` stays written and `conclusion` is "none". The report says "No conclusion". The words tell what was estimated from what is supported | `volume.conclusion`, `report.answer` | `test_a_label_reaches_the_result_and_2026_never_concludes` and the one before it |
| 4 | The minimum of E-4 was applied to every table | Only to the similar signals. Every other table gives total, open, excluded, complete, first and last date, and shares with their interval | `analysis.cells`, `analysis.similar` | `test_descriptions_give_their_counts_and_only_e4_keeps_silent` |

**The simulation was not repeated.** It is tied now to the code of the calculation only: `synthetic.method`. Versions 1 and 2 give the same fingerprint, `1f1354a893c7b9ff`. In `V2_4_SIMULATION.json`, `calculated_with` has the three files of version 1.

## New in this version: step 6 of the scope

| File | |
| --- | --- |
| `results.sql`, `store.py` | Schema `evaluation`, closed to everybody else. It keeps each result with its version, and nothing is shown until the owner publishes it. States only in order; rows are never changed nor deleted. A reading disappears if either of its two versions is withdrawn |
| `followup.py` | E-5: the new signals from 2027-01-01. A last step of the daily job that writes only in its own table. **Not connected to the job** |
| `test_database.py` | On a disposable PostgreSQL, with the real `schema.sql` and `signals.sql` |

**Found by those tests and corrected:** the reason of a waiting signal was not refreshed when only the reason changed.

A choice of the code, to be looked at: a candle that does not exist is "missing" only if its series has a later one. Until then the signal is open and waiting, because the Mac may have been off.

## Results, all reported by Claude

| What | Result |
| --- | --- |
| Tests without database | 41 of 41 |
| Tests with PostgreSQL 16 | 12 of 12 |
| Defects put in on purpose in what is new | 11 of 11 caught. One escaped at first, the label of E-6 in the result: its test was added |
| List of cases against the audited one | 8,434 of 8,434 |
| `evaluate.py development` and `opening`, asked for real | Refused |

## How to repeat it

```bash
cd "V2/06 Evaluation"
python -B -m unittest test_evaluation            # seconds. It needs git, NumPy and pandas
SULTAN_TEST_DSN="dbname=sultan_test ..." SULTAN_MARKET=".../V2/02 Data Platform/market" python -B -m unittest test_database
```

The second one **drops the schemas `market` and `evaluation`** of that database. It refuses one whose name does not contain "test". Never on the owner's.

## What is not done

| | |
| --- | --- |
| The registration itself | [V2_4_REGISTRATION.json](V2_4_REGISTRATION.json) is a **draft**. The good one is made in the repository, on the computer that will run it |
| Audit and authorization files | They do not exist. Yours and the owner's |
| Candles against `market.candles` | `snapshot.database_differences`, before the run |
| `followup.step` in the daily job, and the functions of the schema `web` | After the gates of V2.3, and with V2.7 |

## Limits

- `Snapshot._closes` is private by custom and not by force. The lock stops this program and leaves a trace; it does not stop somebody with the candles.
- Git dates and the audit file are written by people: the audited commit is what ties them.

## Form of your answer

| Point | Verdict | What you checked yourself | Correction needed |
| --- | --- | --- | --- |

Verified, Rejected or Not verified. All the findings in one round, please.
