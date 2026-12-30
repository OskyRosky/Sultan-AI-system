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
| The change | A trigger on `market.candle_changes` writes it down when the load ends, once for each load, with the same calculation as before, that is now the function `market.note_validity`. If it fails, the candles are kept, the failure is written in `market.signal_validity_missed`, and the next time that it can it writes what was shown then, from the corrections themselves |
| Putting it there | The daily job creates it before it loads the candles, so the first load after the change has it already. If that step fails, it is told as a problem of the signals and the candles go on |

## Both

| | |
| --- | --- |
| The file | `signals.patch`: `signals.py`, from version 2 to 3, `signals.sql` and `update_market.py` |
| Tests | `test_proposal.py`, five: the two defects, three failures in a row recovered, the change over a database of version 2, and a failure when it is put there. The two of the defects fail without the patch, each for its reason, and pass with it, together with the 27 tests of the record and the 14 of the daily job. `block_tests.py` runs both on copies |
| Its cost | Another version of `signals.py` starts another count for the 48 hours: `signals_evidence.py` only accepts runs of the version in use. Putting it in during window 3 would spoil that window |
