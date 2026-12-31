# Phase 3 — Market: design

- Claude (Web), 2026-12-31. Authorized by the owner that day, with the scope of [00_PROPOSAL.md](00_PROPOSAL.md) and the detail of his assignment. **Not audited and not accepted.**
- It answers: *how are my 29 assets now, and which ones do I want to look at?*

## Where

In **General**. The menu keeps its five sections and the look does not change. The map opens first, and the table is one click away. With the table, the panels of the right go below, so that it has the whole width.

## The map

| Matter | Now |
| --- | --- |
| Colour | Change in 24 hours, 7 or 30 days, condition, or volume. The legend changes with it |
| Each tile | The figure of its colour, the close, the shape of its condition and the line of its closes. Where a candle is missing the line is cut |
| Not up to date | Striped, with its state in words and without a figure of today |
| Two ways out | The tile opens Precios históricos. Its corner opens Señales y motores; with a signal in force, it has its shape |

## The table

| Group | Columns |
| --- | --- |
| Asset | Symbol, pair and common name |
| Movement of the price | Close, and change in 24 hours, 7 and 30 days |
| Technical condition | 4h and 1D, side by side. Each one with the state of its own data |
| Volume | Against the mean of the 20 candles before. "Alto", from the minimum of rule 1.0, which is read from the rule |
| Nearest zones | Support and resistance, and how far they are from the close |
| Signal in force | Side, state and verification, always apart |
| Data | State and date of the last candle |

**Movement and condition are two groups with their own title**, because they can say opposite things: ADA goes up 3.9% in 24 hours and its 1D condition is falling.

## Order, filters and search

- Every column orders, in the two directions. **What is not up to date goes always at the end**, because it cannot compete with a figure of now. The only exceptions are the columns of the name, the signal and the data.
- The table opens by name, and says that an order does not recommend anything.
- Filters by condition, signal, volume and data, one or several together, and search by symbol, pair or name. A part of "Condición del mercado" filters too.
- View, timeframe, colour, filters and order are in the address: reloading, or coming back from an asset, finds everything as it was.

## What each state shows

It is what [V2_7_CONTRACT.md](../../V2_7_CONTRACT.md) says.

| State | What is seen |
| --- | --- |
| Up to date | The figures |
| One candle not read | The former ones, dimmed, and the hour of the one that is missing |
| Late | The same, and how many |
| 120 hours or more | Its state and its date. Nothing else |
| Not definitive | The reason of the producer. No price, condition nor zone |
| No signal in force | "Sin señal confirmada en 5 días", the same for all |
