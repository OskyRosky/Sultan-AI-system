# M-4 — Third correction: a rest counts before a kept price is shown

- Found by ChatGPT, relayed by the owner on 2027-01-01, 09:13 Costa Rica, with the former corrections confirmed, 16 of 16 of its own tests passed and the types clean. Corrected by Claude (Web) the same day. **Confirmed by ChatGPT, relayed that day at 12:49: "Final M-4 correction: confirmed." And formally accepted by the owner: "I formally accept M-4."**

## The fault

Two webs are open. Binance asks the first one for a rest. The other one has an answer of a moment ago, less than 10 seconds old, and gives it: it looked at the shared rest before *asking* Binance, and not before *answering* with what it keeps. Reproduced by Claude with the rule as it was: the new test fails without the correction.

## The correction

| | Before | Now |
| --- | --- | --- |
| A price that is kept | It was given while it was less than 10 seconds old | **The shared rest is read first.** If any web is resting, there is no price of now |
| Where | Before the question to Binance | In the only door of the prices of now, `Live.get`: for one asset and for the 29 |
| What does not change | | The closed price, the longest rest, 10 seconds, five at once, 300 in a minute, 3 seconds of limit, and reading the rest on opening |
| Cost | | One look at a folder that is nearly always empty, for each answer |

File: `src/server/live.ts`.

## Tests

Nobody asked Binance for any of this.

| What | Result |
| --- | --- |
| Two instances, each one with its own memory, and a false Binance. The two have a good price. One is told to rest: the other one gives none at once, without asking. When the rest ends, both come back | Passed. Without the correction, it fails |
| **Two whole webs,** with a disposable PostgreSQL and a false Binance: 62 seconds for the first one. The second one, with a price of a moment ago | Passed: none for the asset nor for the 29, no question made, and its closed price stays. Then it comes back |
| The former ones: 300 and 60 seconds in any order, forty processes at once, 130 and 60 with both webs closed and opened, the clock that goes back | Passed |

| All of it again | Result |
| --- | --- |
| Backend, `npm test` | 66 of 66 |
| Price of now and refresh, `check_live.py` | 34 of 34, two of them new |
| General, Market and asset page, `check_real.py` | 37 of 37 |
| PostgreSQL = backend = page, `check_prices.py` | 16 of 16, and 16 of 16 |
| The others | In [phase 6](../06_VOLUME/01_IMPLEMENTATION_AND_EVIDENCE.md) |

Open on his Mac since 2027-01-01, 11:36. There, only that the price of now works as before: Binance has not asked it for a rest, and it is not provoked. In its window, one answer of Binance that did not come in time between 07:44 and 11:35, by itself: its moment was not seen on a page, so number 5 of the contract stays as it was.

## For ChatGPT

- Judge: `Live.get`, in `src/server/live.ts`. Is there any way in which a price of now leaves the backend without looking at the shared rest first?
- Repeat: `npm test`, and `python3 -B scripts/check_live.py --files <folder of MARKET_DATA>`, in `V2/10 Web/platform`.
- Limit: a page that already shows a price keeps it until its next question, 10 seconds at most in Precios and the asset page, and 25 in Market. Its hour is beside it, and it is dimmed at 30 seconds and taken away at 60.
