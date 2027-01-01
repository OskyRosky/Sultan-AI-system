# M-4 — Price of now and candle in progress

- Claude (Web), 2026-12-31. Chosen by the owner that day, at 20:06, before phase 6. It follows [the contract of Build](../../MARKET_DATA/PRICE_CONTRACT.md), approved by ChatGPT (M-6).
- **What follows is what Claude tested on its own work. It is not an audit.**

## What the owner sees

| Place | What there is |
| --- | --- |
| Precios, real | The last confirmed close, of PostgreSQL. Beside it, and apart, the price of now of Binance: "Provisional · vela en formación", Spot or Perpetuo, and the hour with seconds |
| The chart | The candle in progress, hollow and blue, after the last closed one. In 4h and in 1D |
| The line and the box over it | Its figures, with the word "Provisional" |
| Asset page | The same, **only in the demonstration**. Next part |

[BTC, real](screenshots/1_mac_btc_real.jpg), [XMR, real](screenshots/2_mac_xmr_real.jpg), [a real gap of 2018](screenshots/3_mac_gap_2018_real.jpg), [the candle in progress, near, invented](screenshots/4_demo_forming_candle.jpg), [asset page, invented](screenshots/5_demo_asset_light.jpg), [without connection](screenshots/6_lost_connection.jpg), [phone](screenshots/7_phone.jpg).

## Nothing is mixed

| Page | In the operational view |
| --- | --- |
| Precios históricos | **Real.** Only prices, volume, coverage and gaps. Neither condition, zones nor signals |
| General and Market, asset page, Señales, Salud | **No figure.** They say that they have no real data, with a way to Precios. [Picture](screenshots/8_not_mixed.jpg) |

- An answer that is marked as synthetic is refused in the operational view, and a real one in the demonstration.
- **Pending, only with prices:** the asset page with its two real charts, and Market with close and changes of price. Both need `web.prices` and `web.price_candles`, that are already there, and a design without condition, zones nor signals. Not authorized, and not begun.

## How each rule is met

| Rule of the contract | How |
| --- | --- |
| Two addresses, by the market of each asset | In one file, `src/server/live.ts`. No spare, no redirection |
| Ten seconds for everybody, and one question shared | Also when it fails |
| 3 seconds, 5 at once, 300 in a minute | Counted in the server |
| 429 or 418 | Nobody asks for any asset until `Retry-After` has passed, and 60 seconds at least. 403 and 451 are treated the same |
| Only what is on the screen | The page asks every 10 seconds. Hidden, it does not |
| More than 30 seconds; more than 60 | Dimmed; "Precio actual no disponible" |
| Close of the candle | It goes at that moment. It is not turned into a closed one |
| Never written nor calculated with | It stays in the memory of the server. No mean, zone nor signal reads it |
| Only with the real prices connected | Without the installation of Build, Binance is not asked either |

## The ten tests of the contract

| # | On the owner's Mac, with his PostgreSQL and Binance | Disposable server and false Binance |
| --- | --- | --- |
| 1. The figures are the same | **Passed.** 525,517 candles of 58 series equal to the files. And 116, two of each series, last one included: Binance = PostgreSQL = backend = page, in the six figures; the trades, up to the backend, because the page does not show them | Passed |
| 2. Looked at on the page | **Passed.** BTC 4h and 1D, XMR as Perpetuo, and the gap of 8 February 2018 | Passed |
| 3. Database off, wrong key, no file | **Not done there.** His database and his key are not touched | Passed |
| 4. Old, `waiting`, clock behind | **Not seen there.** Today the 58 are up to date | Passed |
| 5. Binance fails | **Not done there.** It cannot be provoked | Passed: 500, 429, 418, not JSON, the candle before, without network, without answer. Another symbol cannot be noticed, because the answer of Binance does not say it: only one of the 29 is asked for |
| 6. Ten pages for a minute | **Passed.** Ten at once in one tab: 598 requests, 7 answers of Binance in 4h and 6 in 1D | Passed, with ten pages |
| 7. Change of candle at 00:00 UTC | **Not seen there.** | Passed |
| 8. No price of the demonstration | **Passed,** in the five sections | Passed, also with everything failing |
| 9. The key, the address and the errors | **Passed.** Neither in the answers, the pages, the code of the browser nor its window of Terminal | Passed |
| 10. The tables of `market` | **In part.** The 525,517 candles, the same at the beginning and at the end. Web has no permission to look at the other tables, and Build verified that it cannot write | Passed |

**So 6 pass on his Mac, one in part, and 3, 4, 5 and 7 only with a disposable server.** Number 4 will be seen by itself at 22:00, when a candle closes and the job has not run.

How number 1 was done: the 58 series were read by the backend in his Chrome, and their fingerprint is the one of the public files, SHA-256 `7d28374f29db8ae6257872cf2da402abae0a70eaa53a628e5aa44d41be62ab65`, at 20:59 and at 21:08. The 116 were asked to Binance from his Chrome at 21:00, with 116 questions. Then the page went through the 58 series, one by one.

## Tests

The same table as [the corrections of phase 5](../05_CANDLE_CHARTS/05_AUDIT_AND_CORRECTIONS.md), because they were made together.

## Limits

- The countdown after a 429 is in the memory: if V2 is closed and opened, it asks once more.
- In the demonstration the price of now is invented, and its hour goes round inside of one candle.
- Not tested: Safari, a real phone and a screen reader.

## For ChatGPT

- Judge: `src/server/live.ts` against the contract. Can Binance be asked more than it says? Can a provisional price be taken for a closed one?
- Repeat: `npm test` has 8 tests of it, without reaching Binance. `python3 -B scripts/check_live.py` does the whole, in about ten minutes. `scripts/fake_binance.cjs` is only of the tests: the code of the web has no switch for it.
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
ok 44 - Price of now: without a new answer it grows old, and after 60 seconds there is none
ok 45 - Price of now: when its candle closes it stops at once, at 00:00 UTC in 4h and in 1D
ok 46 - Price of now: with 429 or 418 nobody asks for anything until the time has passed, and 60 seconds at least
ok 47 - Price of now: five questions at once, 300 in a minute, and 3 seconds for each one
ok 48 - Price of now, in the demonstration: invented, inside of its candle, and one only for 4h and 1D
# tests 48
# pass 48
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
ok   5. 500, 429, 418, something that is not JSON, the candle before, without network and without answer: 'Precio actual no disponible', and the closed prices stay
       [(500, True, 59), (429, True, 0), ('429, rest', True, 12), (418, True, 50), ('418, rest', True, 12), ('html', True, 50), ('before', True, 10), ('down', True, 10), ('silence', True, 13)]
ok   5. without a new answer: dimmed from 30 s on, and gone at 60 s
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

ok   174 hidden signals in 29 assets: the 91 answers are the same, byte by byte
ok   and the 29 asset pages say the same
```
