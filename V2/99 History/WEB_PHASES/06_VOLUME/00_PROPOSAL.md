# Phase 6 — Volume: proposal

- Claude (Web), 2026-12-31. **A proposal. Nothing is built, and it needs the owner's authorization.**
- Question that it answers: *was there more activity than usual, and when?*

## What there is already

Bars in coins under the candles, the mean of the 20 candles before, the two volumes of each candle with their unit, "contra su media" in the box, and the order by volume in Market.

## What is missing

| # | Today | Proposal |
| --- | --- | --- |
| 1 | The bars are only in coins | **Choose coins or USDT.** In years of history, USDT is the one that can be compared |
| 2 | High volume has to be found by eye | **Mark the candles of high volume,** with the minimum of rule 1.0, read from its document: 1.50 times its mean |
| 3 | The mean is there, but not how far each candle is from it | **A third view: times its mean,** with the line of 1.50 |
| 4 | It is not known whether today is much for this asset | **Place in its own history:** "más alto que el 92 % de las velas de un año". It describes the past |
| 5 | The days with most volume are not together | **The ten candles with most volume** of the period in sight. One click goes to each |
| 6 | The volume of two assets cannot be compared | **Table of the 29,** in USDT, for the last closed candle and for 30 days |
| 7 | The number of trades arrives and is not shown | **Trades,** in the line |

In Precios and in the asset page. The table goes in Market. No new section.

## Rules

- The mean is the one of Build, `volume_mean`. The page does not calculate another one. Where it is empty, it is said.
- Coins and USDT are never added nor mixed. Spot and perpetual are not put in one order without saying so.
- High volume says that there was activity. It does not say who bought, who sold nor where the price goes.
- Gaps, candles that are not confirmed, old series and the reserve: as in phase 5.

Not included: volume by price, buyers against sellers (Build does not keep it), new indicators (phase 7), anything new in signals (phase 8).

## How it is known to be done

| # | Criterion |
| --- | --- |
| 1 | Coins, USDT, mean and times equal the source in the 58 series |
| 2 | The candles that are marked are exactly those that pass the minimum of the document. If the document cannot be read, none is marked |
| 3 | The place in its history equals another calculation, and only uses candles of before |
| 4 | The ten candles and the table of the 29 equal the source |
| 5 | Nothing of volume is taken for advice. Unit always in sight |
| 6 | Mouse, keyboard, finger, phone, dark and light, with the whole history |
| 7 | Phases 1 to 5 still pass |

## For the owner to decide

1. Does he authorize phase 6 with this scope?
2. **Which one is seen first, coins or USDT?** Recommended: USDT in the history, because a coin that cost 1 and now costs 100 moves other amounts; the rule goes on with coins, as it is.
3. **What goes first: phase 6, or the price of now of Binance** (M-4, authorized to Build and not built by Web)? Recommended: the price of now, if the real prices are already connected.
