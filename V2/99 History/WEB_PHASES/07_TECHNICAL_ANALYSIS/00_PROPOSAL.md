# Phase 7 — Technical analysis: proposal

- Claude (Web), 2027-01-01. Reviewed by ChatGPT. **Authorized by the owner on 2027-01-01, at 12:49, and built that day: [implementation and evidence](01_IMPLEMENTATION_AND_EVIDENCE.md). Its function is not installed: [handoff for Build](02_HANDOFF_FOR_BUILD.md).** What follows is the proposal as it was written.
- Question that it answers: *how is the price moving, said with the usual measures?* It describes. It does not say what to do.

## What there is already

| Where | What |
| --- | --- |
| In the PostgreSQL of Build | The indicators of every confirmed candle, calculated by its own code: means of 20 and 50, simple and exponential; RSI of 14; MACD with its signal line; ATR of 14; distance to the highest of 52 weeks; highest and lowest of 20 |
| In the web | Only the mean of the volume. **The user of the web cannot read the others:** its four functions do not give them |

## What is proposed

| # | Capability | Where | How it is said |
| --- | --- | --- | --- |
| 1 | **Means over the price:** 20 and 50, simple or exponential, to put on and take off | Precios, asset page | Two lines with their name and their value in the candle that is pointed at |
| 2 | **RSI of 14,** in a pane under the volume, to put on and take off | The same | Its value, from 0 to 100, with the usual lines of 30 and 70. Never "sobrecompra, vende" |
| 3 | **MACD,** in the same place. One of the two at a time, so that the chart stays big | The same | The two lines and their difference |
| 4 | **ATR of 14** as a share of the price: how much it usually moves in one candle | Line over the chart | "Movimiento habitual: 2.1 % por vela" |
| 5 | **Reading of the last confirmed candle,** in words, in 4h and in 1D | Asset page | "Cierre por encima de su media de 50. RSI 58. A 24 % de su máximo de 52 semanas". Facts, without a verdict |
| 6 | **Comparing the 29:** RSI, distance to the mean of 50 and to the highest of 52 weeks | Market, a third view of the table | Three columns that order, and recommend nothing |
| 7 | **What each one means,** its formula and its limits, in Spanish | A panel from each name | Read from the version of `indicators.py` that calculated it |

Not included: a new indicator or another length, drawings of trend by hand, patterns of candles, supports and resistances (they are of the rule), condition, zones, signals, results of V2.4 or notices.

## What it needs of Build

One more function, only for reading, and nothing else changes in the database:

| | |
| --- | --- |
| Name | `web.price_indicators(pair, timeframe, before, count)`, with the same pages as `web.price_candles` |
| Gives | Opening, `sma_20`, `sma_50`, `ema_20`, `ema_50`, `rsi_14`, `macd`, `macd_signal`, `atr_14`, `close_vs_high_52w` and the version of the formulas, from `market.indicators_final` |
| Does not give | **The pivots `pivot_high_known` and `pivot_low_known`, nor the volume of the rule.** They are pieces of a signal, and could tell one that is hidden |
| Why not calculate them in the page | There would be two figures with the same name, and the day that they differ nobody would know which one is right |

It is written and tested by Claude on a disposable database, and installed by Build in its own window, as with M-3. **Until it is installed, the operational view says "No disponible", and nothing takes its place.**

## Rules

| Matter | Rule |
| --- | --- |
| Source | Only Build. The page does not calculate any |
| Candles | Only confirmed ones. The candle in progress has none: the lines end in the last confirmed one |
| Not enough history | It is empty, as Build leaves it, and it is said how many candles are missing. Never a zero |
| Rule 1.0 | It uses none of these, except the ATR. **It is said beside them:** "La regla 1.0 no usa estas medidas" |
| Words | No "compra", "vende", "sobrecompra", "sobreventa", "alcista" nor "bajista". A crossing of lines is not marked nor announced |
| Colour | Not green nor red: they are for what went up and went down |

## How it is known to be done

| # | Criterion |
| --- | --- |
| 1 | The nine measures equal the source in the 58 series, and equal another calculation |
| 2 | With a later candle added, none of the former ones changes |
| 3 | Where there is not enough history, it is empty and it is said. Where there is a gap, the line is cut |
| 4 | The candle in progress has none |
| 5 | The function gives neither pivots nor anything of signals, and its user can do nothing else |
| 6 | No word of advice, and the sentence about rule 1.0 always in sight |
| 7 | Mouse, keyboard, finger, phone, dark and light, with the whole history. The price keeps at least half of the chart |
| 8 | Phases 1 to 6, M-4 and R-1 still pass |

## For the owner to decide

**Answered on 2027-01-01, at 12:49:** "SMA 20 and 50 visible by default. EMA available through a selector. RSI 14 with discreet 30 and 70 reference lines. MACD available on demand. ATR 14 and descriptive technical information. No recommendations or trading signals." And for Build: "Do not install the new function in production until Build-side audit and separate installation authorization."

1. Does he authorize phase 7 with this scope?
2. **Does he authorize the new function,** and Build to install it in one of its windows? Without it, only the demonstration can be built.
3. **What is seen on opening?** Recommended: the two means, and RSI and MACD one click away. So the chart opens as clean as today.
4. **Simple or exponential means first?** Recommended: simple, which are the easiest to explain.
5. **The lines of 30 and 70 of the RSI, yes or no?** They are a custom, and not a result of V2. Recommended: yes, thin and without a name.
