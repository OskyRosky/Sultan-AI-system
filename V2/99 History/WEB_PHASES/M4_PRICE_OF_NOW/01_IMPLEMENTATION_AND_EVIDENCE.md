# M-4 — Price of now and candle in progress

- Claude (Web), 2026-12-31. Chosen by the owner that day, at 20:06, before phase 6. It follows [the contract of Build](../../MARKET_DATA/PRICE_CONTRACT.md), approved by ChatGPT (M-6).
- **What follows is what Claude tested on its own work. It is not an audit.** The one of ChatGPT, with three corrections, made and confirmed, is in [02_AUDIT_AND_CORRECTION.md](02_AUDIT_AND_CORRECTION.md), [03_SHARED_REST.md](03_SHARED_REST.md) and [04_KEPT_PRICE.md](04_KEPT_PRICE.md). **Formally accepted by the owner on 2027-01-01, at 12:49: "I formally accept M-4."** This page is brought up to date with them.

## What the owner sees

| Place | What there is |
| --- | --- |
| Precios, real | The last confirmed close, of PostgreSQL. Beside it, and apart, the price of now of Binance: "Provisional · vela en formación", Spot or Perpetuo, and the hour with seconds |
| The chart | The candle in progress, hollow and blue, after the last closed one. In 4h and in 1D |
| The line and the box over it | Its figures, with the word "Provisional" |
| Asset page | The same. Real since 2027-01-01, with R-1 |

[BTC, real](screenshots/1_mac_btc_real.jpg), [XMR, real](screenshots/2_mac_xmr_real.jpg), [a real gap of 2018](screenshots/3_mac_gap_2018_real.jpg), [the candle in progress, near, invented](screenshots/4_demo_forming_candle.jpg), [asset page, invented](screenshots/5_demo_asset_light.jpg), [without connection](screenshots/6_lost_connection.jpg), [phone](screenshots/7_phone.jpg).

## Nothing is mixed

| Page | In the operational view |
| --- | --- |
| Precios históricos | **Real.** Only prices, volume, coverage and gaps. Neither condition, zones nor signals |
| General and Market, asset page | **Real since 2027-01-01,** only prices: [R-1](../R1_REAL_PRICES_MARKET_ASSET/01_IMPLEMENTATION_AND_EVIDENCE.md). On 2026-12-31 they had no figure: [picture](screenshots/8_not_mixed.jpg) |
| Señales, Salud | **No figure.** They say that they have no real data, with a way to Precios |

- An answer that is marked as synthetic is refused in the operational view, and a real one in the demonstration.

## How each rule is met

| Rule of the contract | How |
| --- | --- |
| Two addresses, by the market of each asset | In one file, `src/server/live.ts`. No spare, no redirection |
| Ten seconds for everybody, and one question shared | Also when it fails |
| 3 seconds, 5 at once, 300 in a minute | Counted in the server |
| A question that fails | "Precio actual no disponible", at once, for whatever reason. The one that was there is thrown away. The closed price stays |
| 429 or 418 | Nobody asks for any asset until `Retry-After` has passed, and 60 seconds at least. Meanwhile there is no price of now of any of them. Closing and opening the web does not skip it, and with several webs the longest one rules. 403 and 451 are treated the same |
| Only what is on the screen | The page asks every 10 seconds. Hidden, it does not |
| More than 30 seconds; more than 60, when it could not be asked again | Dimmed; "Precio actual no disponible" |
| Close of the candle | It goes at that moment. It is not turned into a closed one |
| Never written nor calculated with | It stays in the memory of the server. No mean, zone nor signal reads it. Only the hours until which Binance asked not to be asked are written |
| Only with the real prices connected | Without the installation of Build, Binance is not asked either |

## The ten tests of the contract

| # | On the owner's Mac, with his PostgreSQL and Binance | Disposable server and false Binance |
| --- | --- | --- |
| 1. The figures are the same | **Passed.** 525,517 candles of 58 series equal to the files. And 116, two of each series, last one included: Binance = PostgreSQL = backend = page, in the six figures; the trades, up to the backend, because the page does not show them | Passed |
| 2. Looked at on the page | **Passed.** BTC 4h and 1D, XMR as Perpetuo, and the gap of 8 February 2018 | Passed |
| 3. Database off, wrong key, no file | **Not done there.** His database and his key are not touched | Passed |
| 4. Old, `waiting`, clock behind | **In part.** `waiting`, by itself, at 22:09: "Falta confirmar la vela que cerró el 31 dic, 22:00". [Picture](screenshots/9_mac_waiting_real.jpg), 22:22. An old one and a clock behind, not seen | Passed |
| 5. Binance fails | **Not done there,** and it must not be provoked | Passed, each one after a good answer: 500, 429, 418, not JSON, the candle before, without network, without answer. Another symbol cannot be noticed, because the answer of Binance does not say it: only one of the 29 is asked for |
| 6. Ten pages for a minute | On 2026-12-31, ten at once in one tab: 598 requests, 7 answers of Binance in 4h and 6 in 1D. **That is not ten pages.** On 2027-01-01, **passed** with ten independent tabs of his Chrome: [detail](../R1_REAL_PRICES_MARKET_ASSET/01_IMPLEMENTATION_AND_EVIDENCE.md) | Passed, with ten pages |
| 7. Change of candle at 00:00 UTC | **In part.** On 2027-01-01 his Chrome had the page of BTC in 1D open since 17:50, and nobody touched it. At 18:02:39: "Falta confirmar la vela que cerró el 01 ene, 18:00", the closed price as it was, 49,382.95, and the provisional one of the new candle, 47,327.82. At 18:14:18, after the download of 18:12: "Al día", 47,381.01 and one candle more, 3,425, without loading it again. [Before](screenshots/10_mac_day_waiting.jpg) and [after](screenshots/11_mac_day_current.jpg). **The instant itself, 18:00:00, was not seen:** the tab was hidden from 17:51 to 18:02, and a hidden page asks for nothing | Passed |
| 8. No price of the demonstration | **Passed,** in the five sections | Passed, also with everything failing |
| 9. The key, the address and the errors | **Passed.** Neither in the answers, the pages, the code of the browser nor its window of Terminal | Passed |
| 10. The tables of `market` | **In part.** The 525,517 candles, the same at the beginning and at the end. Web has no permission to look at the other tables, and Build verified that it cannot write | Passed |

**So 5 pass on his Mac: 1, 2, 6, 8 and 9. Three in part: 4, 7 and 10, the 7 since 2027-01-01. And 3 and 5, only with a disposable server.** When ChatGPT audited it they were 5, 1 and 4, and this page said 6 by mistake; number 4 was seen in part afterwards, at 22:09.

**Pending, to be seen when it happens, without provoking anything:** the instant of 00:00 UTC, with the page in sight. What comes before and after it was seen on 2027-01-01: number 7. That the page comes back to "Al día" by itself after a download of Build is no longer pending. Seen on his Mac on 2027-01-01, with two tabs that were open since 07:48 and were not touched: at 10:00:59, "Falta confirmar", with the closed price as it was, 49,468.14; and at 10:11:59, after the download of Build of 10:10, "Al día" by itself, with the new close, 49,102.20.

How number 1 was done: the 58 series were read by the backend in his Chrome, and their fingerprint is the one of the public files, SHA-256 `7d28374f29db8ae6257872cf2da402abae0a70eaa53a628e5aa44d41be62ab65`, at 20:59 and at 21:08. The 116 were asked to Binance from his Chrome at 21:00, with 116 questions. Then the page went through the 58 series, one by one.

## Tests

The same table as [the corrections of phase 5](../05_CANDLE_CHARTS/05_AUDIT_AND_CORRECTIONS.md), because they were made together.

## Limits

- After a failure of Binance, the page takes between 10 and 20 seconds to notice it: it is the time between two questions.
- In the demonstration the price of now is invented, and its hour goes round inside of one candle.
- Not tested: Safari, a real phone and a screen reader.

## For ChatGPT

- Judge: `src/server/live.ts` against the contract. Can Binance be asked more than it says? Can a provisional price be taken for a closed one?
- Repeat: `npm test` has 12 tests of it, without reaching Binance. `python3 -B scripts/check_live.py` does the whole, in about ten minutes. `scripts/fake_binance.cjs` is only of the tests: the code of the web has no switch for it.
- Git: no commit nor push by Claude. To publish: `V2/10 Web/platform`, `WEB_PHASES`, `MASTER_STATUS.md`, `V2_7_WEB.md`, `V2_DECISION_LOG.md` and `STATUS_BOARD.html`. Not `.claude/` nor `_local/`.

## Output

Of the version with the correction: [02_AUDIT_AND_CORRECTION.md](02_AUDIT_AND_CORRECTION.md).
