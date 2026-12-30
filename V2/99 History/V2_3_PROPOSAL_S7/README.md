# V2.3 — Proposal for criteria 7 and 15: two gaps of the engine

Not in the engine. The daily job uses the files of `V2/02 Data Platform/market`, so putting it there is a change of production and the owner decides it.

## Criterion 7: one warning that could be missing

| | |
| --- | --- |
| What happens | Three things in this order: a candle is corrected and has no second read, so the series is calculated only up to the one before; the read arrives; and with it a signal appears in a candle that had already been treated. It is issued without the warning "issued after a correction of the candles" |
| Why | The engine looks at how far the last calculation went, and that one was cut short |
| How serious | The signal, its levels and its state are right. Only that warning is missing. It has never happened: Binance has corrected 0 candles since the start |
| The change | It looks at how far the series was ever treated, in `market.signal_work` |

## Criterion 15: what was shown between two corrections

| | |
| --- | --- |
| What happens | A correction hides a signal at once. If another one arrives before the signals are calculated again, `signals_at` cannot say what was shown between the two: it gives the signal as verified |
| Why | What can be verified is written down only when the signals are calculated |
| How serious | What is shown at each moment is right. Only looking at the past fails, and only between two loads without signals in the middle. It has never happened |
| The change | A trigger writes it down when the load ends, once for each load, with corrections or with candles that were missing, with the same calculation as before, that is now the function `market.note_validity`. If it fails, the candles are kept, and the next time that it can it writes what was shown then, from all that the load wrote. `market.candle_loads` keeps each load and the moment when it could be seen, the last one before its transaction ends, some thousandths of a second; `market.loads_noted` says which ones are done. Only for a correction made before this change, and never calculated with, the beginning of its load is what is known |
| Putting it there | The daily job creates it before it loads the candles, so the first load after the change has it already. If that step fails, it is told as a problem of the signals, the candles go on, and what they corrected is recovered when it can be put there |

## With them, two small additions

| | |
| --- | --- |
| For criterion 6 | `signals_now` tells the signals in doubt of each origin apart, `live_in_doubt` and `historical_in_doubt`, beside the sum |
| For the follow-up of Block 4 | `candle_changes` keeps the second read that the replaced values had, `confirmed_at` |

## All of it

| | |
| --- | --- |
| The file | `signals.patch`: `signals.py`, from version 2 to 3, `signals.sql`, `schema.sql`, `load_market.py` and `update_market.py` |
| Tests | `test_proposal.py`, twelve: the two defects, three failures in a row recovered, the change over a database of version 2, the same when it fails the first time, corrections of before, a load read by another session before it ends, only a missing candle, how long that moment is from the end of the load, another session that keeps the tables, the evidence of a window with a correction at its end, and the two additions. The two of the defects fail without the patch, each for its reason, and pass with it, together with the 27 tests of the record and the 14 of the daily job. `block_tests.py` runs both on copies |
| Its cost | Another version of `signals.py` starts another count for the 48 hours: `signals_evidence.py` only accepts runs of the version in use. Putting it in during window 3 would spoil that window |
