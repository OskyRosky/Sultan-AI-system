# V2 — Market data: corrections of the installer, M-5. Session 03 (2026-12-31)

**Author: Claude (Build), implementer. M-5.2 and M-5.3: APPROVED by ChatGPT. M-5.1, ownership: one more correction, made in [session 04](2026-12-31_MARKET_DATA_SESSION_04.md), not judged yet. M-6: APPROVED by ChatGPT,** relayed by the owner at 20:05. M-1 to M-4 are not reopened. Build stays at 43 of 56. **Nothing is installed.** No commit, no push, no cost.

## 1. The three corrections

| # | What was wrong | What it does now |
| --- | --- | --- |
| 1. Ownership | The way back recognized its objects **by their names**. Roles of somebody else with the same names would have been taken away | A receipt, `_local/web/price_installation.json`, on the disk before the COMMIT: server, database, and the 2 roles, the schema and the 5 functions by their internal number. The roles and the schema carry the mark of that installation. If the receipt is missing, or one number, one mark, the server or the database differ, **it stops and touches nothing**. The same if somebody has put something on top. It drops nothing in cascade |
| 2. Cut in the middle | With PostgreSQL stopped it said **"Nothing was changed"**, which could be false, and what was put in could be left | Everything goes in with one COMMIT: all of it or nothing. After a fault it closes its old connection, asks again with a new one and believes only what it sees. If PostgreSQL does not answer, it says that something **may be left**, and keeps the receipt. `ROLLBACK_PRICES.command` finds out, takes away what is of it, and can be repeated. Without that, it does not install again |
| 3. At once with the daily job | It only looked whether the lock was free, and let it go: a download could begin afterwards | It **holds the same lock as the job** from beginning to end, also in the way back. It does not begin from 15 minutes before a run to 5 after. At 8 minutes it stops and takes it away; at 10 the process ends whatever happens. So it lets go at least 5 minutes before any run. The Mac is kept awake meanwhile |

The receipt has no key. When everything is taken away it is kept with the number of the installation, as evidence.

## 2. Tests

[Output, 14 of 14](MARKET_DATA/INSTALL_TEST_RUN.txt), with the fingerprints of the code. Disposable PostgreSQL 16, real candles. The 4 of session 02 and 10 new ones:

| Scenario | What was tried |
| --- | --- |
| 1. Ownership | 7 things of somebody else on top: table, function and type in `web`, a table of the role, a member, a view, another mark. 4 bad receipts: none, of another server, without objects, with other numbers. Roles and schema that were there before. A `database.env` of somebody else. **Nothing was touched in any of them** |
| 2. Cut | The server really stopped: before the COMMIT, after it without its answer, while verifying, and in the way back. Only the connection cut. The process killed with the transaction open, and when it was in. The window closed. **After the way back, everything as it was before**; and after a cut, a new installation goes in |
| 3. The daily job | Its own `main`, called in the middle of the installation and of the way back: it does not begin to work. With the job working, neither of the two begins. The 1,440 minutes of the day: it never holds the lock at the hour of a run. One that hangs: it lets go |

One of the tests of session 02 changed: a strange table in the schema `web` is no longer taken away with the rest; it is left, and said. Session 02 said the opposite in its part 4.

## 3. What is left

- **If the daily job is started by hand, or by logging in, in those minutes,** it ends without working, as it does when there are two. The next run brings everything. The hours of the schedule are not touched.
- **If the Mac sleeps in the middle** with its lid closed, the process ends by itself on waking, in less than a second, and the way back tidies up.
- His server has not been looked at yet: it is done by the installer, before putting anything in.
- The contract of M-6 only gains the name of one more field in `database.env`, `WEB_DB_INSTALLATION`, that the web ignores. **Its ten tests are the same.**

## 4. Decision

| Id | Who | Decision |
| --- | --- | --- |
| M-5 | ChatGPT | Are the three corrections right? |

Afterwards, and only then, Oscar's double click on `INSTALL_PRICES.command`.

## 5. Files

Changed: `install_prices.py`, `test_install_prices.py`, `INSTALL_TEST_RUN.txt`, the two `.command`, one line of `PRICE_CONTRACT.md`, `V2_CHATGPT_AUDIT.md`, `V2_DECISION_LOG.md`, `MASTER_STATUS.md`, the heading of session 02 and the board. Not touched: `roles.sql`, `prices.sql`, `reconcile.py`, market data, signals, the daily job and launchd.
