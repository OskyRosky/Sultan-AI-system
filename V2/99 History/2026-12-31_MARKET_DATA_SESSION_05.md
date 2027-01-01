# V2 — Market data: approval, and what is left. Session 05 (2026-12-31)

**Author: Claude (Build), implementer.** Verdicts of ChatGPT, relayed by the owner at 20:26. Build stays at **43 of 56**. No commit, no push, no cost.

## 1. Verdicts

| Id | What | State |
| --- | --- | --- |
| M-1 | The data and its 127 gaps | **Approved** |
| M-2 | The functions of prices | **Approved** |
| M-3 | Putting them in the owner's database | **Authorized by Oscar. Not done yet** |
| M-4 | Price of now, provisional | **Authorized by Oscar. Built by Web, not yet** |
| M-5 | The installer: ownership, cuts and daily job | **Approved,** the three parts |
| M-6 | The contract for the web | **Approved** |

ChatGPT looked at the code and its fingerprints, and reproduced the defect of before: 9 of 9 tests of its own. Those 9 are in its report and were not seen here. The 18 of 18 are in [Claude's output](MARKET_DATA/INSTALL_TEST_RUN.txt).

## 2. Approved is not verified in production

| Approved: code, and tests on disposable servers | Pending: only the real installation shows it |
| --- | --- |
| The installer and its way back | That one of the users of the Mac can make roles |
| The four functions, and their permissions | The same permissions on his server |
| The files equal to Binance, whole | His PostgreSQL equal to both, looked at apart from the job |
| The contract of the web | That the page shows the same figures |

## 3. Ready to install

Looked at on 2026-12-31 after 20:26: the fingerprints of `install_prices.py`, `reconcile.py`, `roles.sql` and `prices.sql` are the approved ones, `INSTALL_PRICES.command` can be executed, and there is neither a receipt nor a `database.env`.

| When, Costa Rica | |
| --- | --- |
| **Best** | **The night of 31 December, until 6:50 in the morning** |
| On other hours | 7:20 to 8:45, 10:20 to 13:50, 14:20 to 17:50, and after 18:20 |
| On 1 January | Not from 10:20 to 11:30: window 3 is judged from 10:42. It would not spoil it; it is so as not to do two things at once |
| If the hour is wrong | It stops by itself and nothing changes |

## 4. Evidence that the installation has to leave

| What | Where | Right if |
| --- | --- | --- |
| PostgreSQL = files = Binance | `POSTGRES_RECONCILIATION.md` | Title "OK"; 58 of 58; 0 different, 0 only in one side |
| Assets and series | `PRICES_INSTALLED.md` | "29 / 58" |
| Exact figures, received as `sultan_web` | The same | As many candles as the other page says, "digit by digit"; 525,517 or more |
| Gaps | The same | 127 |
| Only reading | The same | 15 forbidden things refused; 0 tables and 4 functions |
| Last confirmed data | The same | State of the 58 last prices, and "Clock: right" |
| Automatic update | The two | Hour of the last good download, and the last 12 runs |
| Nothing else changed | The same | `market` and the permissions of the others, the same |
| Receipt | The same, and `_local/web/price_installation.json` | 2 roles, 1 schema, 5 functions, "installed and verified" |

If the title of `PRICES_INSTALLED.md` is not **"installed and verified"**, it is not installed, and nothing is handed to Web.

## 5. Handoff to the Web chat

**To be sent only after part 4 is right.**

```text
SULTAN AI TRADING SYSTEM - V2.7 WEB
CONNECT THE REAL PRICES

First read V2/99 History/MARKET_DATA/PRICES_INSTALLED.md.
Go on only if its title says "installed and verified".
Otherwise stop and say so. Do not install anything.

The rules are in V2/99 History/MARKET_DATA/PRICE_CONTRACT.md,
approved by ChatGPT (M-2, M-6) and authorized by Oscar (M-3, M-4).
If this message and the contract differ, the contract rules.

OBJECTIVE
Oscar sees on his page the real prices and volumes of his
29 assets, in 4h and 1D, and not one invented figure.

DO
1. Backend: read _local/web/database.env only in the server.
   User sultan_web, READ ONLY transactions, parameters, a pool of 3.
   Only web.prices, web.price_candles, web.price_coverage and
   web.price_status.
2. Separate price and signal in the contract of the page: a price
   must not need a signal.
3. Confirmed candles: figures as text up to the page, earlier ones
   by pages of 1,000, gaps shown empty with their number.
4. Freshness: current, waiting, old, no data, clock, and the hour
   of the last good download in Costa Rica time.
5. Price of now and candle in progress: asked for to Binance by the
   server only, kept 10 seconds, with the limits of the contract for
   429 and 418. Labelled "Provisional · vela en formación". One price
   of now for each asset, from its 4h candle. Never stored, never
   used in a calculation.
6. Spot or Perpetuo beside each price. XMRUSDT is the perpetual one.
7. Zero synthetic data in the operational view. Without database:
   "Sin conexión". Without Binance: "Precio actual no disponible".
   Condition, zones and signals: "no conectado".
8. Pass the ten tests of "When Web may say that it is ready",
   and save their output.

DO NOT
Change PostgreSQL, the daily job, the signals, rule 1.0 nor the
files of MARKET_DATA. Show signals or results. Write the key or the
address of the database in the page, a log, an error or Git. Open the
first connection from 15 minutes before to 5 after 7:10, 9:30, 10:10,
14:10 and 18:10. Commit or push.

REPORT, in Spanish
The ten tests, one by one, with their evidence. What was not proved.
For BTCUSDT 4h and 1D, XMRUSDT and one asset with gaps: the same
candle in Binance, PostgreSQL, backend and page.
```

## 6. What comes next

| # | Who | What |
| --- | --- | --- |
| 1 | Oscar | Double click on `MARKET_DATA/INSTALL_PRICES.command` |
| 2 | Claude (Build) | Reads the two pages against part 4 |
| 3 | Oscar | Sends part 5 to the Web chat |
| 4 | ChatGPT | Judges the evidence of the installation, and later the ten tests of Web |
