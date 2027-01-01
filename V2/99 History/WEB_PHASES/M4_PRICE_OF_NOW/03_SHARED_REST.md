# M-4 — Second correction: the rest of Binance, with two webs

- Found by ChatGPT, relayed by the owner on 2027-01-01, 05:14 Costa Rica, with the former correction confirmed and 11 of 11 of its own tests passed. Corrected by Claude (Web) the same day. **ChatGPT confirms it, relayed that day at 09:13, with 16 of 16 of its own tests: "Shared Binance cooldown correction confirmed. Concurrent persistence confirmed." It found one more case: [04_KEPT_PRICE.md](04_KEPT_PRICE.md). M-4 is not formally accepted.**

## The fault

Two webs are open. Binance asks the first one for 300 seconds, and the other one for 60. Both wrote in the same file, and the last one took the place of the former one. A web that was opened again read 60, and asked at 60 seconds. Reproduced by Claude with the rule as it was: a question at 60 seconds, that should not exist.

## The correction

| | Before | Now |
| --- | --- | --- |
| What is written | One file, `binance_rest.json`, written over each time | A folder, `_local/web_live/binance_rest/`. **Each rest is its own empty file, and its name is its two hours** |
| Two at the same moment | The last one stayed | Both stay. Nobody reads one to write it again, so there is nothing to lose between reading and writing, and no lock that could be left closed |
| Which one rules | The last one | The one that ends last, of all of them |
| Closing and opening | It read the last one | It reads all of them, before its first question |
| A web that is already open | It looked at the file before each question | The same, with all of them |
| Old ones | Written over | Taken away a day after they end |
| A name that cannot be understood | 60 seconds | The same. What Finder leaves is not counted |

- In the folder there are only hours: no price, no asset and no key. It is outside Git and only for its user.
- There was no file of the former kind on his Mac: Binance has never asked it for a rest. Nothing had to be moved.
- One web has one cache, one limit of five at once, one of 300 in a minute and one rest, for General, Market, the asset page and Precios. Now it hangs from the process, and not from each route.

Files: `src/server/live-rest.ts`, `src/server/live.ts`, `src/server/live-source.ts`.

## Tests

Nobody asked Binance for any of this.

| What | Result |
| --- | --- |
| The case of ChatGPT, 300 and 60 seconds: the long one first, the short one first, and both at once. At 0, 60, 150 and 299.999 seconds, the two webs and one that was closed and opened | Passed: nobody asks. At 300 it comes back |
| Forty processes that write their rest at the same moment | Passed: the 40 are there, and the longest one rules |
| **Two whole webs,** with a disposable PostgreSQL and a false Binance: 130 seconds for one and, a second later, 60 for the other. Both closed and opened | Passed: neither asks for 126 s, in 64 tries, and then both come back |
| The clock goes back, a name that says nothing, and what Finder leaves | Passed |

| All of it again | Result |
| --- | --- |
| Backend, `npm test` | 59 of 59, two of them new |
| Price of now and refresh, `check_live.py` | 32 of 32 |
| General, Market and asset page, `check_real.py` | 37 of 37 |
| PostgreSQL = backend = page, `check_prices.py` | 16 of 16, and 16 of 16 |
| Chart; phases 1 to 3; phase 4; reserve | 43 of 43; 142 of 142; 36 of 36; 2 of 2 |

Open on his Mac since 2027-01-01, 07:44. There, only that the price of now works as before: Binance has not asked it for a rest, and it is not provoked. The folder does not exist yet.

## For ChatGPT

- Judge: `src/server/live-rest.ts`. Is there any order of two webs in which a shorter rest hides a longer one, or in which a web that is opened asks before it ends?
- Repeat: `npm test`, and `python3 -B scripts/check_live.py`, in `V2/10 Web/platform`.
- Limit: a question that is already on its way when another web is told to rest cannot be called back. They are five at most for each web.
