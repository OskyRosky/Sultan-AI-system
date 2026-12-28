# V2.3 — Tests and limits

Prepared by Claude (Build) on 2026-12-27. No verdict is given here.

## Tests, on a disposable PostgreSQL 16

| File, in `market/` | Tests | What for |
| --- | --- | --- |
| `test_signals.py` | 21 OK | New: the hand-worked [examples](V2_3_EXAMPLES.md), random charts against the frozen reference, the record, and the whole way from candles |
| `test_update.py` | 14 OK | The job, now with the signals in it; one new |
| `test_structure.py`, `test_indicators.py`, `test_market.py`, `test_condition_after.py`, `test_independent.py` | 20, 15, 9, 5 and 3 OK | Regression |
| `check_structure.py` | 0 differences | `structure.py` version 3 adds a column. `V2_2_EVIDENCE.md` came out identical, byte by byte |
| `verify_structure.py`, 524,705 candles | 0 differences | Every stored value after the change |

## Where each criterion is shown

| # | Evidence |
| --- | --- |
| 1, 11, 13, 14 | [Real candles against the reference](V2_3_EVIDENCE.md) |
| 2 | Same file; `test_silence`, `test_a_b_c` |
| 3 | Same file, levels by another formula; `test_the_words_say_what_the_fields_say` |
| 4 | Same file: 561 recomputations, none different, and three deliberate faults noticed |
| 5 | `test_the_only_source`, `test_not_confirmed_adds_nothing`, `test_correction_in_the_past` |
| 6 | `test_the_record_only_grows`, `test_two_at_once`, `test_live_late_and_historical`; and the owner's database |
| 7 | `test_both_sides_of_a_candle`, `test_volume_note`, `test_live_late_and_historical`, `test_new_after_a_correction`, `test_daily_context` |
| 8 | `test_every_state`; and the owner's database |
| 9 | The owner's database, 48 hours |
| 10 | `test_a_fault_of_the_signals_stays_theirs`; and the owner's database |
| 12 | Below |
| 14, cases without reference | `test_daily_context`, `test_daily_context_arrives_later_and_is_not_lost` |
| 15 | `test_a_b_c`, `test_a_daily_correction_revises_the_label`, `test_not_confirmed_adds_nothing`, `test_correction_in_the_past` |

## Criterion 12: limits kept

| Limit | Result |
| --- | --- |
| Outcomes | None. `target` and `invalidation` are levels of the rule; no code compares them with a later price. Every signal says "not yet estimated" |
| Orders, sizes, capital | None: no such field and no signed request |
| Spending, new sources | None. The block asks nothing of the network |
| Rule 1.0 and its reference | Unchanged: `diagnostic_d2_signal_rules.py` is `8c864c69…` |
| V1 and governance flags | Unchanged; the block does not touch V1 |
| Collection | The signals run after the data is saved, checked and marked as such, with their own connection and import |

## What was found on the way

- **Two runs at once collided** when both created the tables. They now wait for each other from the start.
- **`V2_2_EVIDENCE.md` was not repeatable after 18:00.** The daily candle of 27 December, still open at its fixed end, entered when it
  closed. `check_structure.py` and `independent.py` now cut daily candles by their close. No figure of the evidence changes.
- **One event more than in the scope, "silenced"**, for a withdrawn reaction that comes back while another signal silences it.
- **Volume warning.** The scope did not say of which moment. It uses the seven UTC days before the one on which the candle opens, as O-2
  proposes, so that a past signal never uses a later day.

## Known limits

- The database refuses to edit or delete a signal, but the owner of the tables could remove that protection.
- No real correction by Binance has been seen. That part rests on tests.
- With the Mac off, the signals of the night are issued in the morning, marked "issued late".
