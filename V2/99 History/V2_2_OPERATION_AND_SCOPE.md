# V2.2 evidence — Automatic job and limits (criteria 6 and 9)

Prepared by Claude (Build) on 2026-12-27, on the code delivered for round 3. No verdict is given here.

## Criterion 6: the job works by itself

| What is asked | Evidence | Kind |
| --- | --- | --- |
| New candles are added without anybody's help | Scheduled run of 2026-12-27 14:10 Costa Rica: 29 new candles, 29 rows of structure, 29 confirmed, `RESULT: OK` at 14:11:17. Log `logs/market_update.log` of the owner's Mac, outside Git | Real, **with the code before F-07** |
| The same, with the order confirm, calculate | Scheduled run of 2026-12-27 18:10: 58 new candles, 29 of 4h and 29 daily (18:10:17); 58 confirmed (18:11:16); 58 rows of indicators (18:11:30); 58 of structure (18:11:57); `RESULT: OK, 29 assets up to date` (18:12:02). Same log | Real, with the code delivered |
| A corrected candle: old values kept, everything that depends on it calculated again | `test_a_correction_is_seen_recorded_and_confirmed_later`, `test_structure_is_stored_and_kept_up_to_date` | Test |
| While it is corrected, its series is not shown as definitive | `test_a_correction_hides_the_series_until_it_is_confirmed_and_calculated_again`, `test_confirmed_correction_is_not_shown_with_the_old_result` | Test |
| Twice in a row changes nothing | `test_first_run_then_nothing_new`; and with 524,647 real candles on a disposable database, the second run wrote no row | Test and rehearsal |
| Missed runs, no network, one asset down, second read failed | Tests of `test_update.py`; the next run repairs each case | Test |

No real correction by Binance has been seen yet, so that part rests on tests. `database_evidence.py` lists all the
runs of the owner's database in `V2_1_STAGE_B_DATABASE.md` once he runs it.

## F-07: only definitive candles

A candle is definitive when it and **every earlier candle of its series** have a second equal read. A later candle
rests on the earlier ones, so its own confirmation is not enough.

| Protection | Where |
| --- | --- |
| The job confirms first and calculates afterwards | `update_market.py`; `test_nothing_is_calculated_before_the_second_read` |
| Indicators and structure stop at the last definitive candle | `derived.py`; `test_a_new_candle_waits_for_its_second_read` |
| `market.structure_final` and `market.indicators_final` give definitive rows only. **They are the only source allowed for signals in V2.3** | `schema.sql` |
| `market.reading` and `market.latest` show the last definitive candle and how many wait | `schema.sql` |
| A series never confirmed shows nothing | `test_a_series_never_confirmed_shows_nothing` |
| The verifier fails if a stored row rests on a candle not confirmed | `verify_structure.py` |

The tables themselves can still be read by anybody with the password. What binds V2.3 is the rule above, to be
written in its scope as a criterion.

## Criterion 9: limits kept

Checked on 2026-12-27 on the working copy. To be repeated when the block closes.

| Limit | What was checked | Result |
| --- | --- | --- |
| No hit, miss, target or return | Code of `market/` read and searched. The checks against the reference use its conditions, zones, reactions and case counts, not its evaluation | None is computed |
| No order | Hosts in the code of the daily job: `api.binance.com` and `fapi.binance.com`, only the public `klines` address. No signed request, no trading key | None |
| No paid service | Same addresses: free and without account | None |
| V1 unchanged | `git diff fa63da8 --stat -- V1`, where `fa63da8` is the commit on which V2.1 Stage A started | Empty |
| Governance flags unchanged | They live in V1, which has no change. V2 defines none | Unchanged |
| Rule 1.0 unchanged | SHA-256 of `diagnostic_d2_signal_rules.py` begins `8c864c69`; `V2_D2_RULE_1_0.md` has no change | Unchanged |

`simple_return` and similar columns of `market.indicators` are V1's indicators: they look back from each candle, not at
what came after a reaction.
