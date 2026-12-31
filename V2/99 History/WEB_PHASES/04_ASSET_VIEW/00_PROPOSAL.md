# Phase 4 — Asset view: proposal

- Claude (Web), 2026-12-31. **A proposal. Nothing is built, and it needs the owner's authorization.**
- Question that it answers: *what is happening with this asset, all in one place?*
- Today it is in three places: its price in Precios, its signals in Señales and its data in Salud.

## Where

One page for each asset, without a new section in the menu. It is opened from Market, and from the name of the asset in any section.

```
BTC / USDT   60,000.00   +0.4% 24 h   -0.4% 7 d   -6.3% 30 d      Al día, 30 dic 18:00
+---------------------------------+---------------------------------+
| 4 horas   Al alza               | 1 día   Al alza                 |
| candles, volume and zones       | candles, volume and zones       |
+---------------------------------+---------------------------------+
| Señal vigente, and why          | Zonas, volumen y contexto diario|
+---------------------------------+---------------------------------+
| Its past signals that can be seen          | State of its data    |
+---------------------------------+---------------------------------+
```

## What it would have

| Part | Detail |
| --- | --- |
| Head | Close, changes, condition in 4h and 1D, and state of the data |
| Two charts | 4h and 1D side by side, with the daily candle that belongs to each 4h one marked when passing over it |
| Signal in force | The explanation that Señales has, and its daily context |
| Zones and volume | Both timeframes together |
| Past signals | Only those that can be seen, with their state and verification |
| Data | A summary of Salud, and the way there |
| Going from one to another | Before, next and search. Coming from Market, in the order that it had |

## Rules

- The same components, data and states of phases 1 to 3. Synthetic and labelled; the operational view, without data.
- The reserve and `on_chart` as today. Nothing says how a past signal ended.
- Precios and Señales stay, for the detailed work.
- Not included: anything new in the charts (phase 5), in volume (6), in technical analysis (7), or in signals (8).

## How it is known to be done

| # | Criterion |
| --- | --- |
| 1 | Each of the 29 opens its page, from Market and by its address |
| 2 | Its figures are those of Market, Precios, Señales and Salud |
| 3 | 4h and 1D are side by side, and the daily candle is the right one |
| 4 | Each part shows the state of its own data |
| 5 | A signal of the reserve gives no trace, and with `on_chart` false nothing is drawn |
| 6 | It works on his Mac, on a phone and with the keyboard, in dark and light |
| 7 | The operational view gives no figure |

## For the owner to decide

1. Does he authorize phase 4 with this scope?
2. When pressing an asset in Market, what opens? Recommended: its new page, and from there Precios or Señales. Today it opens Precios.
