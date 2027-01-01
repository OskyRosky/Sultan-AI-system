# Phase 6 — Volume: proposal

- Claude (Web), 2026-12-31, brought up to date on 2027-01-01 with the real prices of [R-1](../R1_REAL_PRICES_MARKET_ASSET/01_IMPLEMENTATION_AND_EVIDENCE.md). Reviewed and approved by ChatGPT. **Authorized by the owner on 2027-01-01, at 09:13, and built that day: [implementation and evidence](01_IMPLEMENTATION_AND_EVIDENCE.md).** What follows is the proposal as it was written.
- Question that it answers: *was there more activity than usual, and when?*

## What there is already, with real data

| Place | What |
| --- | --- |
| Precios and asset page | Bars in coins under the candles, the mean of the 20 candles before, and the two volumes of each candle with their unit |
| Asset page and Market | Volume of 24 hours, exact, in USDT. In Market, with its order |

## What is missing

| # | Today | Proposal | Where |
| --- | --- | --- | --- |
| 1 | The bars are only in coins | **Choose coins or USDT.** In years of history, USDT is the one that can be compared | Precios, asset page |
| 2 | High volume has to be found by eye | **Mark the candles that reach 1.50 times their mean.** The number is read from the document of rule 1.0 | The same |
| 3 | The mean is there, but not how far each candle is from it | **A third view: times its mean,** with the line of 1.50 | The same |
| 4 | It is not known whether today is much for this asset | **Place in its own history:** "más alto que el 92 % de las velas de un año". It describes the past | Asset page |
| 5 | The days with most volume are not together | **The ten candles with most volume** of the period in sight. One click goes to each | Precios, asset page |
| 6 | Market only has 24 hours | **Two columns more: 7 and 30 days,** in USDT | Market |
| 7 | The number of trades arrives and is not shown | **Trades,** in the line | Precios, asset page |

No new section, and nothing new is asked of Build.

## Rules

| Matter | Rule |
| --- | --- |
| Mean | The one of Build, `volume_mean`, in coins. The page does not calculate another one. Where it is empty, it is said, and there is neither "times" nor mark. So the bars in USDT have no line of the mean |
| Which candles count | Only confirmed ones. **The candle in progress is never marked, ranked, added up nor compared:** it has only part of its volume |
| Sums | With every candle of the period. If one is missing, it is said, and there is no figure |
| Place in the history | Against the candles **before** it, of the same asset, market and timeframe. Never later ones |
| Units | Coins and USDT are never added nor mixed. Spot and Perpetuo are always told apart |
| What it does not say | Who bought, who sold, nor where the price goes. A mark is not a signal: "1.50 veces su media", and never "señal", "confirmada" nor "válida" |

Not included: volume by price, buyers against sellers (Build does not keep it), new indicators (phase 7), anything of signals (phase 8).

## Cost

| What | How much |
| --- | --- |
| Market, 7 and 30 days | Nothing more is asked: its 181 candles of 4h and 31 of 1D are already there |
| A year, for the place in the history | 2,190 candles of 4h: three pages of the ones that the chart already asks for, and only on the asset page |
| Binance | Nothing |

## How it is known to be done

| # | Criterion |
| --- | --- |
| 1 | Coins, USDT, mean and times equal the source in the 58 series |
| 2 | The marked candles are exactly those that reach the minimum of the document. If it cannot be read, none is marked |
| 3 | The place in its history equals another calculation, and does not change when later candles are added |
| 4 | The ten candles and the sums of 7 and 30 days equal another calculation. With one candle missing there is no sum |
| 5 | The candle in progress enters nothing |
| 6 | Unit always in sight, and no word of advice nor of signals |
| 7 | Mouse, keyboard, finger, phone width, dark and light, with the whole history |
| 8 | Phases 1 to 5, M-4 and R-1 still pass |

## For the owner to decide

**Answered on 2027-01-01:** "Implement all seven proposed capabilities." "Default volume unit: base currency (coins). USDT available through the volume selector. Display the 1.50x volume threshold as a descriptive comparison, never as a trading signal." And more: "Define percentile ties and insufficient historical coverage. Label sums relative to the last confirmed candle."

1. Does he authorize phase 6 with this scope?
2. **Which one is seen first, coins or USDT?** Recommended: coins, as now, because the mean of Build is in coins. USDT, one click away.
3. **The mark of 1.50 in the operational view, yes or no?** It comes from rule 1.0, and signals are not authorized there. Recommended: yes, as a comparison with its mean and without the word signal. If not, phase 6 is the same without numbers 2 and the line of 3.
