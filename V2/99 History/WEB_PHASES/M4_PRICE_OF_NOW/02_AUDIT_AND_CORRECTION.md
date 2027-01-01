# M-4 — Audit of ChatGPT and correction

- Audit relayed by the owner on 2026-12-31, 22:08 Costa Rica. Correction by Claude (Web) the same day. **ChatGPT confirms it, relayed on 2027-01-01 at 05:14, with 11 of 11 of its own tests. It found another one: [03_SHARED_REST.md](03_SHARED_REST.md). M-4 is not formally accepted.**

## What ChatGPT says

| Check | Result |
| --- | --- |
| Types | Passed |
| Spot and Perpetuo apart, and refresh by itself (phase 5) | Confirmed |
| Its own tests of the price of now | 7 of 7 |
| Limits of the questions, and change of candle, in a controlled environment | Verified |
| A failure of Binance after a good answer | **To correct** |
| The owner's Chrome | Not repeated: his local server did not answer at that moment |

## The correction

| | Before | Now |
| --- | --- | --- |
| Binance answers well, and ten seconds later 429, 418, 500, anything that is not the candle, or nothing | The former price stayed, dimmed at 30 seconds and gone at 60 | **"Precio actual no disponible", at once.** The former one is thrown away |
| The page does not reach its own server | The same | The same as now |
| Binance asks for a rest | The other assets kept theirs up to 60 seconds | There is none for any asset until it ends |
| The web is closed and opened during that rest | It asked once more | **It does not ask.** The hour is written outside Git and only for its user, and two webs that are open share it. How, since 2027-01-01: [03_SHARED_REST.md](03_SHARED_REST.md) |
| That file is missing, or says nothing that can be understood | — | Missing: there is no rest. Otherwise, nobody asks for 60 seconds |

- It comes back with the next good answer, by itself.
- The last confirmed close, of PostgreSQL, never changes because of this.
- The 30 and 60 seconds stay for when it could not be asked, as with the limit of 300 in a minute, or on coming back to the page.
- The file has two hours, and neither a price, an asset nor a key.

## Tests

| What was asked for | Backend | Whole, with a disposable PostgreSQL and a false Binance |
| --- | --- | --- |
| Good, and then 429 or 418 | Passed | Passed. For the other assets too |
| Good, and then 500 | Passed. Also 503 | Passed |
| Good, and then silence | Passed: 3 seconds | Passed |
| It comes back | Passed, in the seven failures | Passed |
| The confirmed price does not change | — | Passed, in the seven failures |
| The page does not reach its server | — | Passed. Also on his Mac, by stopping only the questions of that tab: gone, and back. Neither his server nor Binance was touched |
| Closing and opening the web | Passed. Also with two webs, the clock behind, and a file that is broken | Passed: 418 with 75 seconds, closed and opened, and no question until the end |

| All of it again | Result |
| --- | --- |
| Backend | 52 of 52 |
| Page left open while the data changes | 31 of 31 |
| Chart | 42 of 42 |
| Phases 1 to 3; phase 4; reserve | 142 of 142; 36 of 36; 2 of 2 |

## The count of the ten tests

This page's former version said that 6 passed on his Mac, and its own table had 5. ChatGPT counted well: 5, 1 in part, and 4 only on a disposable server. After that, at 22:09, one more was seen in part, by itself: **5, 2 and 3.** [Table](01_IMPLEMENTATION_AND_EVIDENCE.md).

What was seen: the owner came back to the tab at 22:09:01, nine minutes after a candle had closed. The page said "Comprobando", without a price of now, and 0.2 seconds later "Falta confirmar la vela que cerró el 31 dic, 22:00", with the closed price of 18:00 as it was.

**Pending, without provoking anything:** the change of candle at 00:00 UTC, which is 18:00 in Costa Rica, and that the page comes back to "Al día" by itself after the download of 18:10. Both can be seen together, any day on which the Mac is on at that hour. It does not have to stay on at night.

## For ChatGPT

- Judge: `src/server/live.ts` and `src/server/live-rest.ts`. Is there any way in which a former price is given after a failure, or in which Binance is asked during a rest?
- Repeat: `npm test`, and `python3 -B scripts/check_live.py`, in `V2/10 Web/platform`.
- Then, [the proposal of R-1](../R1_REAL_PRICES_MARKET_ASSET/00_PROPOSAL.md): real prices in Market and in the asset page.
- Git: no commit nor push by Claude. To publish: `V2/10 Web/platform`, `WEB_PHASES`, `MASTER_STATUS.md`, `V2_7_WEB.md`, `V2_DECISION_LOG.md` and `STATUS_BOARD.html`. Not `.claude/` nor `_local/`.

## Output

```text
ok 1 - the operational view gives no data, and it is the one by default
ok 2 - every answer of the demonstration says that it is synthetic, and none is kept
ok 3 - the universe is the 29 assets of Build, in two timeframes
ok 4 - the 58 series: columns of one length, gaps counted, signals on their candle
ok 5 - General adds what the series say
ok 6 - Market: exactly the 29 assets of Build, and 58 asset and timeframe
ok 7 - Market: every figure is the one of its series, and each change is between two closes at the exact hour
ok 8 - Market: each state of the data allows what the contract says, and nothing else
ok 9 - Market: a missing candle of reference gives no change, and neither a neighbour, a zero nor another timeframe takes its place
ok 10 - Market: 4h and 1D do not mix
ok 11 - Market: the reserve. With the hidden signals or without them, the same answer, order and counts
ok 12 - Market: filters, alone and together, and every order, against another way of calculating them
ok 13 - Market: only a signal that is issued is in force. One that is recorded and not verified now is another thing in counts, filters and order
ok 14 - a signal that is verified in part says which part, only with the evidence of the producer
ok 15 - Market: the address keeps the view, and only takes values of its lists
ok 16 - what is not in the closed lists is refused, always with the same answer
ok 17 - only this computer, and only reading
ok 18 - the methodology is read from the frozen rule and its fingerprint is the approved one
ok 19 - every explanation names its part of a document, and all are still the ones it was written from
ok 20 - the health of the 29 assets, in 4h and 1D, says only what a producer left
ok 21 - health tells what is observed, and gives nobody the blame nor a cause that is not recorded
ok 22 - without a record of the producer the state is `none`, and never a good one
ok 23 - an asset out of the list is refused, as any other thing
ok 24 - the cut is the moment of the data, and not the clock
ok 25 - the demonstration has signals of the reserve, to prove that they are not drawn
ok 26 - the source has no key, and only the two addresses of Binance, in one file. The only package of a database is used in another one, that is off
ok 27 - Asset: the daily candle of a 4h one. Never one that had not closed at that moment
ok 28 - Asset: that day is the one that the engine recorded in every 4h signal, and 1D signals have none
ok 29 - Asset: before and next follow Market, and the address keeps how Market was
ok 30 - Asset: closed, available and verified are three things. The last two only with the evidence of the producer
ok 31 - Prices: the page is the contract of Build, and the figures are text from the source to the page
ok 32 - Prices: the 58 series from the last candle to the first one, page by page, without losing nor repeating any
ok 33 - Prices: two pages that do not touch are not joined
ok 34 - Prices: a row that does not meet the contract stops everything. It is never corrected
ok 35 - Prices: strange questions have no answer
ok 36 - Prices: the exact value, easier to read and never another one
ok 37 - Prices: change, measure and date. Nothing is measured over what is not there
ok 38 - Prices: spot and perpetual are never one series, in no place
ok 39 - Prices: pages asked for at the same time. What they have in common enters once, and nothing is lost
ok 40 - Prices: the last candles over those that are held. New, confirmed and corrected ones enter, and the rest stays
ok 41 - Price of now: only the candle that is open now, whole and as text. Anything else is not available
ok 42 - Price of now: each asset to its market, and no other address
ok 43 - Price of now: one question for everybody every ten seconds, also if it fails
ok 44 - Price of now: if it cannot be asked, it grows old, and after 60 seconds there is none
ok 45 - Price of now: a good answer and then a failure. There is none at once, it is not the one of before, and it comes back with the next good one
ok 46 - Price of now: a good answer and then silence. After 3 seconds there is none
ok 47 - Price of now: a rest is of all the assets, also of those that had a good answer
ok 48 - Price of now: closing and opening the web does not skip a rest of Binance
ok 49 - Price of now: when its candle closes it stops at once, at 00:00 UTC in 4h and in 1D
ok 50 - Price of now: with 429 or 418 nobody asks for anything until the time has passed, and 60 seconds at least
ok 51 - Price of now: five questions at once, 300 in a minute, and 3 seconds for each one
ok 52 - Price of now, in the demonstration: invented, inside of its candle, and one only for 4h and 1D
# tests 52
# pass 52
# fail 0

ok   without the real prices connected, Binance is not asked either
ok   connected: Spot to one address and Perpetuo to the other, only reading and without following anybody
ok   two prices, apart: the last confirmed close and the provisional one
ok   a new candle arrives by itself, without reloading nor touching anything, in 57 s
ok   only the last 200 candles are asked for, once; the page is not loaded again
ok   what was being looked at, and the measure, stay as they were
ok   the new one is in the chart, digit by digit
ok   a candle that has closed and is not there: it says so, and the former one is not called current
ok   read once: in the chart, 'Sin confirmar', and it is not the price
ok   confirmed: it is the price
ok   a candle of 20 days ago that is corrected is corrected in the chart too
ok   4. two candles late: 'Atrasado', dimmed, and it is not the price of now
ok   4. a clock that is behind: no price, neither the closed one nor the one of now
ok   5. after a good answer: 500, 429, 418, something that is not JSON, the candle before, without network and without answer. 'Precio actual no disponible' at the next question, and the closed price does not change
       [(500, True, 9), (429, True, 10), ('429, rest, and for the others', True, 12), (418, True, 10), ('418, rest, and for the others', True, 12), ('html', True, 10), ('before', True, 10), ('down', True, 9), ('silence', True, 12)]
ok   5. the page cannot reach its own server: the price of now goes in 10 s, and the closed one stays
ok   and it comes back by itself
ok   closing and opening the web does not skip the rest that Binance asked for: nobody asks until it ends, and then it comes back
ok   7. at 00:00 UTC the candle in progress goes at once, the new one comes afterwards, and the closed price only changes when PostgreSQL has it
ok   7. and until the job brings it, it is said that it is missing
ok   3. the database stops answering: 'Sin conexión', no closed price, and nothing is called current
ok   and it comes back by itself in 9 s, with the chart where it was
ok   3. the installation is taken away: 'Sin conexión con los precios reales', and no figure
ok   and if it is put back, so are the prices
ok   with the page hidden nothing is asked, neither to PostgreSQL nor to Binance
ok   on coming back an hour later, until the answer arrives it is said that it is being checked, and not that it is current
ok   6. ten pages open for a minute: 7, 6 questions, never two of the same in 10 s
ok   8. with real prices connected, Market, asset, signals and health give no figure, neither real nor invented: nothing is mixed
ok   8. and Precios has neither condition, zones, signals nor the word of the demonstration
ok   9. neither the key, the address, the user nor the text of an error reach the browser or the log
ok   no page had an error
ok   10. in the tables there is only what the test put as the job: no provisional price was written
all good
```
