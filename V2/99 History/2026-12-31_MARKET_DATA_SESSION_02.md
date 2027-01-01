# V2 — Market data: installation of the prices. Session 02 (2026-12-31)

**Author: Claude (Build), implementer. M-6: APPROVED by ChatGPT. M-5: three corrections asked for, made in [session 03](2026-12-31_MARKET_DATA_SESSION_03.md), that rules over this page where they differ. M-5 was approved the same day: [session 05](2026-12-31_MARKET_DATA_SESSION_05.md).** Build stays at **43 of 56**. No commit, no push, no cost.

## 1. Answer

- **Registered:** M-1 and M-2 approved by ChatGPT; M-3 and M-4 authorized by Oscar, 18:36.
- **The installation is ready and tested, and NOT run on his Mac.** PostgreSQL in his Mac has not been read nor changed.
- **Exact blocker:** Claude's programs run in a separate machine that does not reach the PostgreSQL of the Mac, and cannot start programs on it. ChatGPT could not connect either. **What is missing is a double click on `MARKET_DATA/INSTALL_PRICES.command`.**
- **The contract for the web is complete,** with the connection, the price of now and ten tests to say that it is ready.

## 2. The seven steps asked for

| # | Step | State |
| --- | --- | --- |
| 1 | Register the approvals | **Done** |
| 2 | Reconciliation on the owner's Mac | **Blocked.** First part of the double click |
| 3 | Installation and way back, prepared and tested | **Done,** on a disposable server: 4 of 4 tests |
| 4 | Permissions of his database, and isolation of the roles | The checks are made and tested. **On his server, blocked.** Second part of the double click |
| 5 | Installation outside the runs | **Blocked.** Third part, only if the two before pass |
| 6 | The 29 assets and 58 series through the installed functions | Done on the disposable server. **On his, blocked.** Fourth part |
| 7 | Contract for Web | **Done:** [contract](MARKET_DATA/PRICE_CONTRACT.md) |

## 3. What the double click does

| Part | What it does | If it is not right |
| --- | --- | --- |
| 1 | Compares PostgreSQL with the files, the seven figures of every candle, and with Binance. It only reads | It stops. Nothing was installed |
| 2 | Hour and lock of the daily job; fingerprints of the two approved files; version; nothing of this already there; no table open to everybody, no schema where everybody can create, no function of another with its rights open to everybody | It stops. Nothing was installed |
| 3 | Puts in `roles.sql` and `prices.sql`, as approved, and a key made at random | It takes everything away by itself |
| 4 | As `sultan_web`: the 58 series digit by digit, the last price, the coverage and the state; 15 forbidden things, that must be refused; attributes of the roles. And that `market` and the permissions of the others are the same as before | It takes everything away by itself |

- **The key:** neither on the screen, in the evidence, in the log of PostgreSQL nor in Git. Only in `_local/web/database.env`, mode 600.
- **Who installs:** the user of the daily job if it is an administrator; otherwise the one of the Mac, if PostgreSQL lets it in without a key. If neither, it stops and says so. It asks nobody for a key.
- **When:** never from 15 minutes before to 5 after 7:10, 9:05, 9:30, 10:10, 14:10 and 18:10.
- **Evidence:** `POSTGRES_RECONCILIATION.md` and `PRICES_INSTALLED.md`, in `MARKET_DATA/`.
- **Way back:** `ROLLBACK_PRICES.command`. It takes away the two roles, the schema `web` and the key, and nothing else.

## 4. Tests

Disposable PostgreSQL 16, with the 525,517 real candles, the schema of the signals empty, and a user of the job that is not an administrator. [Output](MARKET_DATA/INSTALL_TEST_RUN.txt), [code](MARKET_DATA/test_install_prices.py): **4 of 4.**

| Test | What was seen |
| --- | --- |
| There and back | Installed, verified again, a second time refused without breaking anything. The `schema.sql` of the daily job, of now and with S7, runs after it as its own user and the web goes on |
| Way back | Tables, permissions and roles, the same as before |
| 9 faults made on purpose | Error halfway, permission in excess, one missing, a role that can too much, a table in `web`, a function without its rights, an interruption, and a change in `market`. **In all of them it was taken away by itself** |
| 9 reasons not to start | Table or schema open to everybody, function with the rights of another, role already there, a download working, one candle different by 0.00000001 USDT, file not approved, no administrator, and the hour before a run. **In all of them nothing was touched** |

**Found and corrected by the tests:** the way back by itself refused to act if the fault had left a strange object in the schema `web`. Inside an installation that fails, now everything of `web` goes; `ROLLBACK_PRICES.command`, used later, still refuses.

**The price of now,** asked for to Binance at 18:46 from Chrome on his Mac: 58 of 58 series gave the candle that was open. Its rules are in the contract; the code is of Web.

## 5. Not verified

| What | How it will be known |
| --- | --- |
| His database against the files and Binance | `POSTGRES_RECONCILIATION.md` |
| That one of the two users can make roles | The double click says so |
| **Whether his server asks for the key from the same Mac** | `PRICES_INSTALLED.md` says so. If it does not, any program of his Mac could come in as `sultan_web`, or as another user, as it can today. Asking for it needs a line in `pg_hba.conf`, **that is not authorized and was not touched** |
| That the page shows the same figure | The ten tests of the contract, by Web |

The windows: nothing of the job, its schedule, the signals nor the evaluators changes. Window 3 is judged on 2027-01-01 from 10:42, as it was.

## 6. Decisions

| Id | Who | Decision |
| --- | --- | --- |
| M-5 | ChatGPT | The installer and its way back. It can be before or after the double click |
| M-6 | ChatGPT | The contract: connection, price of now and the ten tests |

## 7. Files

New: `MARKET_DATA/install_prices.py`, `INSTALL_PRICES.command`, `ROLLBACK_PRICES.command`, `test_install_prices.py`, `INSTALL_TEST_RUN.txt`, and this page. Changed: `PRICE_CONTRACT.md`, session 01 (its heading), `V2_DECISION_LOG.md`, `V2_CHATGPT_AUDIT.md`, `V2_7_WEB.md`, `MASTER_STATUS.md` and the board. Not touched: `roles.sql`, `prices.sql`, the pages of the web and everything of production.
