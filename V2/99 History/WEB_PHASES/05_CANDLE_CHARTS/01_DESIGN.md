# Phase 5 — Design

- Claude (Web), 2026-12-31. Authorized by the owner that day, at 18:12, following [the proposal](00_PROPOSAL.md) and with a new direction: the chart has to be ready for the real candles of PostgreSQL.
- Question that it answers: *what did the price do, exactly, on any date?*
- Precios, Señales and the asset page share one chart, so they have the same things. The five sections, the colours and the way of moving do not change.

## The seven things

| # | What | How it is used |
| --- | --- | --- |
| 1 | The whole history | Going back brings the earlier candles in pages of 1,000. "Todo" brings them all. What is being looked at does not move when a page arrives |
| 2 | Go to a date | Button with the calendar. In 4h, the first candle of that day in Costa Rica. In 1D, the day in UTC. The candle stays in the middle and pointed at |
| 3 | Fixed line | Always above the chart: date in Costa Rica and UTC, open, high, low, close, change and the two volumes. The box over the chart can be taken away |
| 4 | Candle by candle | Left and right arrows. With Shift, the window moves. Inicio and Fin: the first one and the last one. In the asset page the marks of the days follow |
| 5 | Measure | Button with the ruler, or M. Two clicks, dragging, two touches on a phone or the keyboard: change in percentage and USDT, candles and time, from close to close |
| 6 | Linear or logarithmic | Button "Log". Same period and same figures |
| 7 | Full screen | Button, or F. With the asset, the timeframe and "DATOS SINTÉTICOS" in sight. Escape goes back |

## Figures

| Where | What is shown |
| --- | --- |
| Line, box and measure | All the digits of the source, with commas to read them. 0.00000712 is not 0.0000071 |
| Axes, and the summaries of the asset page | Rounded |
| Volume | Two, each with its unit: in coins, "BTC", and in "USDT". The bars are in coins, and say so |
| Calculated by the page | Change of a candle and the measure. With whole numbers and not with decimals of the computer, so that no digit is invented |

## What is not there, and what is old

| Case | What is seen |
| --- | --- |
| Binance does not have a candle | Its place, empty and marked with its number. The line says "Esta vela no está en los datos. No se rellena." |
| A date that is a gap | It says so, without a figure |
| A date before the first one, or after the last one | It says which one is the first or the last, and goes to it |
| A measure over a gap | The number of candles that are missing. It does not begin nor end in a gap |
| A page does not arrive, or does not touch the one that is there | "No se pudo traer la historia anterior" and "Reintentar". It is not joined |
| The last candle is not confirmed | "Sin confirmar", and the price is the one of the last confirmed |
| A series that is behind | "Atrasado: faltan N velas. No es el precio de ahora", the price dimmed, **and its history stays** |

**SUSHI:** the proposal asked whether an old series keeps its history. The owner answered yes, for the ones that are old indeed. In the demonstration its state is invented, and the page says so: "no dice nada de SUSHI". Build found that the real one is up to date.

## Rules that stay

- Going back brings only prices and volume. Signals, zones and the condition follow their own rules: the reserve of 2026, `on_chart`, and no zone over candles from before it was known.
- A measure describes the past. It is not a result, a forecast nor advice.
- Nothing new in volume, in technical analysis nor in signals.
