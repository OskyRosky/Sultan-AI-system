# Phase 5 — Candle charts: proposal

- Claude (Web), 2026-12-31. **Authorized by the owner that day at 18:12, with its seven points, and delivered:** [validation](03_VALIDATION_AND_EVIDENCE.md). The page stays as it was proposed; what changed is in [the design](01_DESIGN.md).
- Question that it answers: *what did the price do, exactly, on any date?*

## What there is already

From phases 1, 2 and 4: candles with volume, zoom by box, wheel, trackpad and fingers, moving, periods of 1, 3 and 6 months, keyboard, the box with the values of a candle, and 4h and 1D side by side.

## What is missing

| # | Today | Proposal |
| --- | --- | --- |
| 1 | In 4h only the last 1,100 candles are there, from 30 June 2026. SOL has 3,468 | **The whole history.** Going back brings the earlier ones, up to the first |
| 2 | To see a date one has to look for it by hand | **Go to a date** |
| 3 | The values of a candle are in a box that covers part of the chart | **A fixed line** above, with date, open, high, low, close, change and volume. The box can be hidden |
| 4 | With the keyboard the chart moves, but no candle can be read | **Candle by candle** with the arrows, and the fixed line says it. In the asset page it moves the marks of the days too |
| 5 | Comparing two moments is done by head | **Measure** between two candles: change in price, in percentage, candles and time |
| 6 | The scale is only linear | **Linear or logarithmic**, for long periods |
| 7 | The chart has the height of its page | **Full screen**, and Escape to go back |

The same in Precios, Señales and the asset page, because it is the same component. The design does not change.

## Rules

- Only synthetic data, labelled. The operational view, without data.
- A missing candle keeps its place, empty. It is never filled, joined nor counted as a price. A measure over it says so.
- Going back in time brings only prices and volume. Signals and zones follow the rules that they have: the reserve, `on_chart`, and no zone drawn over candles from before it was known.
- A measure describes the past. It is neither a result, a forecast nor advice.
- `web.candles` already gives earlier candles, up to 500 at a time. **It asks nothing new of Build.** The demonstration needs its invented candles in full, made again in its disposable database.

Not included: anything new in volume (phase 6); averages, indicators or drawing lines (phase 7); anything new in signals (phase 8); comparing two assets; TradingView.

## How it is known to be done

| # | Criterion |
| --- | --- |
| 1 | From the last candle to the first one, in 4h and 1D of the 29, without repeating nor losing any, and with the gaps in their place |
| 2 | A date leads to its candle. If it is not there, or is a gap, it says so |
| 3 | The fixed line, the box and the measure say the figures of the backend, exactly |
| 4 | Everything can be done with the mouse, with the keyboard and with a finger |
| 5 | A signal of the reserve gives no trace when going back, measuring nor changing the scale |
| 6 | With the whole history the chart still moves smoothly on his Mac, with the time measured |
| 7 | Phases 1 to 4 still pass, and the operational view gives no figure |

## For the owner to decide

1. Does he authorize phase 5 with this scope?
2. **A series that is very old, as SUSHI.** Precios shows its past candles with a notice, and the asset page only its date. Recommended: leave it so. Precios is history, and the asset page tells what is happening now. The other way is to hide them in both.
