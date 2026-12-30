# V2.4 — Contract of the database, as it is built

- Written by Claude (Build) on 2026-12-29 from the code: `results.sql`, `store.py` and `followup.py`, in `V2/06 Evaluation`. If this page and the code differ, it is an error of this page.
- [V2_4_WEB_CONTRACT.md](V2_4_WEB_CONTRACT.md) is the approved design. What was built in another way is at the end.
- **None of it exists in the owner's database.** It has only been created on disposable servers, with invented prices. Creating it there is a step of its own, after the gates of V2.3 and V2.4.

## What it is

One schema, `evaluation`, apart from `market`. No foreign key joins them, and nothing of `market` depends on it. `followup.py` reads `market.signals`, `market.signal_events`, `market.candles`, `market.candle_changes` and `market.candle_loads`, and writes only in `evaluation.followup`. It needs `candle_changes.confirmed_at` and `candle_loads`, that come with [the correction proposed for the engine](V2_3_PROPOSAL_S7/README.md).

| Table | One row for | Key | Written by |
| --- | --- | --- | --- |
| `versions` | Each recorded result: period, rule, first and last moment, run, commit, fingerprints of registration, code, snapshot, cases and result, which version it replaces and why, and how many cases and issued signals fall between periods | `version`; `result_sha` is unique | `store.load` |
| `publication` | Each change of state of a version, with moment, who and words | `n` | `store.load` writes `calculated`; `store.move`, the owner's |
| `comparisons` | Each of the four questions: cases, estimate, interval, `verdict`, `conclusion`, `label`, `reason`. `detail`: cells, bands, weights, lost draws, `distance_left` (`C`), mean distances | version, timeframe, side | `store.load` |
| `readings` | Development with 2026: `same direction`, `not consistent`, `not assessable`, `described` | Both versions, timeframe, side | `store.load` |
| `shares` | Each cell: `kind` (all, group, year, band, asset, similar), total, open, excluded, complete, months, dates, hit, miss, unresolved. `detail`: share and interval of each | version, kind, value, timeframe, side, volume, band | `store.load` |
| `sensitivity` | Each check that was fixed: estimate and interval, **without a column for a verdict** | version, check, timeframe, side | `store.load` |
| `limits` | Each limit to be read with the results | version, n | `store.load` |
| `followup` | Each change of what is known of a new signal, from 2027-01-01, with its moment, `known_at` (what it tells: now, or just before a correction that came between two follow-ups), rule, reason, whether it is `withdrawn` now, its `marks` (each withdrawal, revision and reinstatement, with its moment and whether it was before or after the decision, and each correction of a candle of its window, also if it changes nothing), the `change` that wrote the row, and `run`, the last one of `market.runs` when it was written. The last row is in force | `n` | `followup.update` |

Moments are `timestamptz`; the program works in UTC. Estimates are points with all their decimals.

## What the database refuses by itself

| Rule | How |
| --- | --- |
| Editing, deleting or emptying any table | Trigger `only_add`, on the eight |
| A state out of order. The only ways: nothing → calculated → audited → published ↔ withdrawn. The first state can only be `calculated` | Trigger `next_state`, with the row of the version locked |
| Any state but `calculated` without `Owner` and at least 10 characters of his words | `CHECK` |
| A sum that does not close: total = open + excluded + complete, and complete = hit + miss + unresolved | `CHECK` |
| `similar` with fewer than 30 complete signals or 12 months, and a share: E-4 | `CHECK`: the three shares are empty, and `detail` too |
| A conclusion that is not "none" with a label of E-6 | `CHECK` |
| Issuance before publication, a window that is not of 120 hours from the publication, publication before 2027, a decision outside the window, a result without being complete | `CHECK` |
| Rule, publication, issuance or first levels of a signal different from those already written | Trigger `same_signal` |

**Its limit:** the owner of the tables could remove the triggers. `by = 'Owner'` is a word that the program writes, not a proof of who ran it.

## What may be read

Only the views. The tables have results that are not published.

| View | Gives |
| --- | --- |
| `in_force` | For each period, its last published version, if it has not been withdrawn. **2026, only while the development version that it was read with is in force too** |
| `results_shown`, `shares_shown`, `sensitivity_shown`, `limits_shown` | The rows of the versions in force |
| `readings_shown` | The readings with both versions in force. With a label of E-6 on either side, always `described` |
| `followup_now` | The last row of each new signal |
| `left_out_shown` | Cases and issued signals between periods, that enter in neither |
| `followup_sums` | The sums of E-5, by asset, timeframe, side and month |
| `followup_sums_without_withdrawn` | The same sums without the signals that are withdrawn now. E-5 asks for both, side by side |

- A correction does not hide the former version until it is published. If it is withdrawn afterwards, the former one does not come back.
- `REVOKE ALL ... FROM PUBLIC` on schema, tables and functions: nobody but their owner reads them. The permission of the role of the web is given in V2.7.
- `followup_now` and `followup_sums` are not published by anybody: they are facts and not an evaluation. Whether the web shows them is decided in V2.7.

## How it is used

```
store.create(db)                         creates what is missing; safe to run again
store.load(db, root)                     the results of the register that are not there yet, each in one transaction. Returns their versions
store.move(db, version, state, words)    the owner's step
followup.step(connect)                   last step of the daily job. Not connected. An error of its own is only told, never raised
```

`store.load` refuses a result whose file does not have the fingerprint of the register, or whose origin is not the one written there.

## Where it is not the design of the web contract

| Design | Built | Why |
| --- | --- | --- |
| `from_utc`, `to_utc`, `limits.order` | `first_moment`, `last_moment`, `limits.n` | Names |
| A signal without a candle, open while the series has no later one | Excluded as soon as its window ends, unless another candle of the window waits for its second read | E-5, as it is written; Codex, round 17 |
| `followup` with its own `version` | Consecutive rows of each signal, with `n` and `at`; the last one is in force | A signal is corrected alone, and not the whole table |
| `readings` with its `sentence` | Only the reading | The words of E-3 are in `report.py`, once |
| Intervals of the shares as columns | In `detail` | — |
| Functions of the schema `web` | None | They belong to V2.7 |

## Tests

`test_database.py`, 25, on PostgreSQL 16 with `schema.sql` and `signals.sql` of the engine and its proposed correction: [raw output](V2_4_TEST_RUN.txt). Repeat them with [block_tests.py](block_tests.py), which makes its own server.
