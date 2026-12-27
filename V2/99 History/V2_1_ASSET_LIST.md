# V2.1 — Asset list

- Chosen by the owner on 2026-12-27, from his own TradingView list. Decision: [log](V2_DECISION_LOG.md) of that day.
- Reason, in his words: "Tenemos que meter ya todos [...] vamos con lo que tenemos." He did not want the collection
  to wait for a historical ranking that needs payment or permissions.
- In code: `SPOT` and `PERPETUAL` in `V2/02 Data Platform/candles/collect_candles.py`. In the database:
  `market.assets`. The seven-day test has its own frozen copy.

| Market | Pairs |
| --- | --- |
| Binance spot, 28 | BTC, ETH, ADA, SOL, BNB, TRX, SHIB, DOGE, HBAR, FET, XLM, TWT, RUNE, FIL, NEAR, DOT, UNI, XRP, ETC, AVAX, LINK, DASH, LTC, BCH, WOO, PEPE, SUSHI and TAO, all against USDT |
| Binance perpetual contract, 1 | XMR against USDT, because Binance withdrew it from spot on 2024-02-20. Its volume is not spot volume |

His list had SHIB as the contract `1000SHIBUSDT.P`; its spot pair is used. SPX, BTC.D and TOTAL2 were in it and
are not here: they are indices, not Binance pairs.

**What the list means for results.** It was chosen in 2026 and keeps only assets known to have survived. Every
result on past data carries survivorship bias, says so, and supports no mandate-level claim. D1's monthly
universe is paused, not replaced as a method.

**When Binance stops a pair.** The download fails for that asset, the others go on, the run is marked as failed
and the Mac shows a notice every time until somebody acts. The stored candles stay. Taking the asset off the list,
or giving it another pair, is the owner's decision, with its date in the decision log. Nothing is joined or
replaced automatically.
