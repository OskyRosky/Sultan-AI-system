# Phase 3 — Implementation

All in `V2/10 Web/platform`. No new package, and nothing of Build changes.

| Part | Files |
| --- | --- |
| Market | `src/components/market/market.tsx` (bar, filters, address), `map.tsx`, `table.tsx` |
| Filters, order and address, without screen | `src/lib/market.ts` |
| What each asset gives | `side` in `src/server/calculate.ts`; `src/server/demo/source.ts`, `source.ts` |
| Types | `MarketAsset`, `MarketSide`, `Move`, `Zone` and `MarketSignal` in `src/lib/contract.ts` |
| Route | `/api/v1/overview`, the one that there was. It gives the 29 assets in 4h and 1D |
| General | `src/components/pages/general.tsx` |
| Small changes | `bits.tsx`, `format.ts`, `methodology/topics.tsx` |
| Tests | `tests/api.test.mts`, `tests/browser_check.py` |

## Decisions

| Matter | What was done |
| --- | --- |
| Changes of price | The last close of the series against the close of exactly 24 hours, 7 or 30 days before, **of the same timeframe**. If that candle is not there: no figure, and "Sin referencia" or "Sin historia". No neighbour, no zero |
| Where it is decided what a state shows | In the server. What the state does not allow does not reach the browser |
| Conditions, zones and signals | As the engine gives them. The only things calculated are the changes and the distance of a zone |
| High volume | The server compares the ratio of the engine with the minimum that it reads from rule 1.0. If it cannot read it, there is no filter of volume |
| The reserve | Only current signals go into Market. A signal that is not current changes neither the answer, nor the counts, filters nor order. The filter of `web.sql` is not touched |
| Silenced signals | They are not shown here, as the contract says for Market |
| Address | Each value is checked against its closed list |

Corrected on the way, from phase 1: the 1D map used the 4h closes. Now each timeframe uses its own.

**For the real connection:** `web.market` does not give the changes. They need candles up to 30 days back, 180 of 4h for each asset, from `web.candles`; or one more field. It is not decided here.
