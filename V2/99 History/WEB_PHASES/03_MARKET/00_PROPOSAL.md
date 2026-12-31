# Phase 3 — Market: proposal

- Claude (Web), 2026-12-31. **A proposal. Nothing is built, and it needs the owner's authorization.**
- Question that it answers: *how are my 29 assets now, and which ones do I want to look at?*

## Where

In **General**, without a new section. The map of the market that he already likes stays, and gets a second way of being seen: a table. The menu keeps its five sections.

```
General
+--------------------------------------------------------------------------+
| Mercado   [Mapa | Tabla]   [4 horas | 1 día]   Buscar   Filtros   29 de 29 |
+--------------------------------------------------------------------------+
| Activo | Precio | 24 h | 7 d | 30 d | Condición | Volumen | Zona | Señal  |
| BTC    |        |      |     |      | Al alza   | 3.24x   | ...  | Alcista|
+--------------------------------------------------------------------------+
```

## What it would have

| Part | Detail |
| --- | --- |
| Table of the 29 | Price, change, condition, volume against its mean, nearest support and resistance, signal in force and state of the data |
| 4h and 1D | One or the other, and both conditions side by side in each row |
| Order | By any column |
| Filters | Condition, signal, high volume, state of the data. A click on "Condición del mercado" filters too |
| Search | By name |
| Map | The one of today, with the colour by change, condition or volume |
| From here | To Precios or Señales, with the same asset and timeframe |
| The address | Keeps the view, filters and order |

## Rules

- Only synthetic data, labelled. The operational view, without data.
- Figures that are not up to date are dimmed, and say so. A series that is too old gives only its date. It is what [V2_7_CONTRACT.md](../../V2_7_CONTRACT.md) says.
- "Sin señal confirmada nueva" with the same words for all, and never the reason of the engine.
- An order is not a recommendation. No score, ranking of opportunities, probability nor advice.
- Not included: news, Fear & Greed, positions, market capitalization, alerts, and anything of phases 4 to 12.

## How it is known to be done

| # | Criterion |
| --- | --- |
| 1 | The 29 assets are in the map and in the table, in 4h and 1D |
| 2 | Each figure of the table is the one of its series |
| 3 | Order, filters and search, alone and together, give what they should |
| 4 | Old, waiting and not definitive data are told apart and never look current |
| 5 | A signal of the reserve gives no trace: neither in counts, filters nor order |
| 6 | It works on his Mac, on a phone and with the keyboard, in dark and light |
| 7 | The operational view gives no figure |

## For the owner to decide

1. Does he authorize phase 3 with this scope?
2. Which view opens first? Recommended: the map, as today, and the table one click away.

**What the real connection will need:** the changes of 24 hours, 7 and 30 days are not in `web.market`. They can come from `web.candles`, or from one more field. It is decided in the connection, and not now.
