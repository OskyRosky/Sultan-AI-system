# V2.7 — Web: market, signals and methodology

- Chat: Web
- Type: Implementation
- Status: decisions W-1 to W-5 approved by the owner on 2026-12-29. **Steps 1 to 5 authorized on 2026-12-30, only with invented data and disposable databases.** From 2026-12-31 the owner divides the work in [phases](WEB_PHASES/): 0, analysis of V1; 1, general design; 2, navigation and interaction; 3, Market; and 4, Asset view: the five accepted by him that day, in design and functionality. 5, Candle charts: accepted by him on 2027-01-01. M-4, price of now of Binance: delivered, and favorable, with its three corrections confirmed; accepted by him on 2027-01-01. R-1, real prices in General, Market and the asset page: authorized, delivered and accepted by him on 2027-01-01, "within its real market data integration scope". 6, Volume: authorized and delivered on 2027-01-01; accepted by him that day. 7, Technical analysis: authorized and delivered on 2027-01-01, without its real data: its function, `web.price_indicators`, is prepared and not installed, and the operational view says "No disponible"; two corrections of ChatGPT made and favorable, and a last one, of 2027-01-02, made and not reviewed yet; not accepted yet. [State of the phases](WEB_PHASES/PHASE_STATUS.md). **Precios shows his real public prices since 2026-12-31, 20:57, and General, Market and the asset page since 2027-01-01, 00:30,** with the functions of M-3 installed and verified. Real signals and the results of V2.4 are not authorized
- Phase: see `MASTER_STATUS.md` §9 (the only place where the phase is recorded)
- Brief of the chat: [V2 Web](chat_prompts/V2_WEB_CHAT_PROMPT.md). Requirements of the owner: `MASTER_STATUS.md` §5

## Purpose

Let the owner open one page and see, for his 29 assets: how the market is, where the zones are, which signals there are, **why**, and how far each
figure can be trusted. The methodology is part of the product and not a help page.

**Out of scope:** orders, buttons that change anything, portfolio, paper trading, risk, LLM, users and passwords, publishing it on the internet, exports, and
TradingView.

## Pages

| Page | What it answers | Source |
| --- | --- | --- |
| Market | How are the 58 charts now? State, condition, last signal and warnings, for 4h and 1D side by side | `market.signals_now`, and `market.signals_today` for the verification of the signals of that candle |
| Asset | Candles, volume with its mean of 20, zones, signals, invalidation and target. Selector of 4h and 1D | `market.candles`, `market.structure_final`, `market.signals_at` |
| Signal | One signal in words: what happened, what confirms it, what would invalidate it, daily context, warnings, and its history if it changed | `market.signals_today`, `market.signals`, `market.signal_events` |
| Signals | The list, with filters by asset, timeframe, side, volume and origin. Live and historical never mixed | `market.signals_today` |
| Methodology | The rule in force, its version and why, with its examples | Read from `V2_D2_RULE_1_0.md`, never copied |
| Results | The four answers of V2.4, with cases, interval and limits. Until then: "probability not yet estimated" | [Contract of V2.4](V2_4_WEB_CONTRACT.md) |
| Data | Last update, missing candles, series that cannot be read now, state of the tests | `market.coverage`, `market.signals_now`, `market.runs` |

The sources are what each page needs to know. The page never reads them directly: see "Access to the data".

## State and verification are two things

Each signal carries two labels, always both, in words and not only in colour. **The word "verified" is written only when `verification = 'verified'`.**

| State | Verification | What the screen says | Does it count as a signal in force? |
| --- | --- | --- | --- |
| `issued` | `verified` | Issued · Verified | Yes |
| `issued` | `verified in part` | Issued · **Verified in part**, and which part is not: daily context or volume | Yes, with the warning beside it, never inside a menu |
| `not verified now` | `not verified now` | **Not verified now.** What was recorded, marked as recorded | No |
| `silenced` | any | Silenced, by which signal, and its verification | No |
| `withdrawn` | any | Withdrawn, when and why | No |
| Any other value, or none, in either column | | "This signal cannot be shown", without side, date nor levels, and a warning on the Data page | No |

**Found while checking this:** `signals_now` says "bullish signal" when it is issued, also if it is verified only in part, and it gives the verification of the last signal only. With signals
on both sides, one would be without its label. The Market page takes it for each side from `signals_today`. The engine does not change.

The list of accepted values is written in the function of the web, and not in the page. A value that the engine adds one day stays hidden until somebody adds it there.

## Levels and zones of the past

| What is drawn | From where |
| --- | --- |
| A signal | Zone, invalidation, target and close **of its first issuance**: `signals_at(issued_at)` |
| A signal revised later | The first levels, and the revised ones beside them with their date. Never replaced in silence |
| A signal of origin `historical` | The same, with the words "calculated on 2026-12-27 with past candles; nobody saw it on its day" |
| The zones without a signal | Those of the last closed candle, with its date |

No zone of today is drawn as if it had been known on an earlier candle.

## Is the data of now?

It is measured with the clock of the server, for each series, and the hour of the last candle is always written.

| State | When | What is shown |
| --- | --- | --- |
| Current | The last candle calculated is the last one that has closed, and `signals_now.up_to_date` is true | The figures |
| Waiting | One candle has closed and is not calculated yet | The former figures, "a new candle closed at …, not read yet". It is not called current |
| Old | Two or more | The same, and how long. The page does not guess that the Mac was off: it says when the last run was |
| No definitive reading | A candle waits for its second read, or its structure is not calculated | The reason that the engine gives. No condition nor signal |
| Missing | A candle does not exist in Binance | A gap in the chart, and the number. The line does not join it |
| Not available | The database does not answer, or in more than 5 seconds | "No connection", and nothing else. What was on the screen loses its label of current |
| Not applicable | A figure that does not exist for that case, as the daily context of a 1D signal | "Does not apply", different from missing |

A last run that failed is a warning on every page. Zero, empty, missing and not available are never written alike.

## The reserve of 2026

**Reserved signal:** published before 2027-01-01 00:00 UTC, with a window that ends after 2026-01-01 00:00 UTC, while V2.4 has not recorded its opening.

**Current signal:** its window has not ended: now is before its publication + 120 hours, by the clock of the database. It is the only reserved signal that is shown, because it is what the product is for.

**The rule, in one sentence: while 2026 is closed, every answer is the same as if the reserved signals that are not current did not exist.** Neither what is shown, nor a number, a notice, an error or an empty space may depend on them.

### The order in which each row is decided

One function of the database decides, for all the pages. **Whatever is not clearly allowed is hidden.**

| # | Question | If the answer is no, is missing or cannot be read |
| --- | --- | --- |
| 1 | Is there one valid record of the opening, with the fingerprints of V2.4? | 2026 is closed. The same with two records, or with one that does not match |
| 2 | Does it have publication, and does its window end by 2026-01-01? Or was it published from 2027 on? | It is reserved. Only question 3 can show it |
| 3 | Is it current? Is the clock not behind the last run? | Hidden, as if it did not exist |
| 4 | Are its state and its verification in the accepted list? | "This signal cannot be shown" |
| 5 | Does its text name another signal, as the one that silences it or the daily one of its context? Is that one visible? | If it is silenced by a hidden one, it is hidden too. If it is the daily context, the label stays and the reason is removed |

### Each way in

| Way in | While 2026 is closed |
| --- | --- |
| List, filters and dates | Only visible rows. **No count of what is hidden, not even a total.** Counts and pages are made with visible rows. The notice "past signals of 2026 are reserved until the opening" is always there, the same for any filter, date and asset, also when nothing is hidden |
| Detail by its address | The address is made of asset, timeframe, side and candle; the internal number is never delivered, because its jumps would count the hidden ones. Reserved, not existing and badly written: the same code, the same words and the same bytes |
| Market, state of the candle | "Bullish signal" or "bearish signal" only if that signal is visible. In any other case, the same words for the 58 series: "no new signal on this candle", with condition and volume, and **without the reason of the engine**, which can say "silenced" |
| Market, series not updated | If its last candle closed 120 hours ago or more, only "old data" and its date, with or without a signal behind it. Neither state nor zones |
| Market, last signal | The last current one. Without it: "no signal in the last five days", the same for all. No date nor side of the former one |
| Warnings and doubts | Counted again with visible rows. The column `signals_in_doubt` of the engine is not used: it counts the hidden ones |
| Chart | All the prices and volumes, at any date. No reserved signal, reaction, zone or level is marked, not even the current one. Zones only of the last closed candle, also when moving to another date |
| Data page | Dates, results and candles of the runs. Neither the number of signals of each run nor the text of its log |
| Error, or a function that fails | "Not available". Never the detail of the database |
| What stays in the browser | Each answer is delivered with `no-store`, and the page asks again every minute. A current signal disappears when its window ends |
| Exports | There are none. If there were one day, they would use the same function |

Past signals of up to 2025 are shown only when V2.4 has its registration committed (step 3 of its sequence). Before, they are hidden in the same way: to look at how they ended would be the same mistake, one step earlier.

The opening is one record that V2.4 writes and this function reads. Nothing is opened with a setting of the web.

### What this protection does not do

- **It is not secrecy, and prices are public.** The owner administers the database, and with the candles and the rule anybody can calculate those signals and how they ended.
- It avoids seeing it by accident and choosing something because of it. The person's care does the rest.
- Someone who writes down a current signal and comes back five days later knows how it ended. That happens with every product that shows signals.
- PostgreSQL lets any user see the approximate size of any table, so the total of signals can be guessed by asking the database directly. Not from the page.
- What was seen before this block exists was already seen, and the report of V2.4 says it.

## Access to the data

`Browser → server of Next.js on this Mac → user that only reads → functions of the web → tables`

| Matter | Rule |
| --- | --- |
| Who asks the database | Only the server. The browser receives finished answers: neither the address, the user nor a query |
| `sultan_web`, the user | With login, and no special attribute: not superuser, no roles, no databases, no replication, no exemption from row security. It belongs to no other role, and inherits nothing. 5 connections, 5 seconds for each query |
| What it can do | Use the schema `web` and execute its functions. **Nothing of `market`, of V1 nor of `public`**: tables, views, functions **and sequences** |
| `sultan_web_owner`, owner of those functions | Without login. It reads the views and tables of `market` that they need, and nothing else. It cannot write |
| Each function | `SECURITY DEFINER`; `search_path = pg_catalog, pg_temp`, **with `pg_temp` written and last**; every name with its schema; no query built from text. In the same transaction that creates it, `REVOKE ALL ... FROM PUBLIC` and permission only for `sultan_web` |
| The filter | Inside the function. Not in a view: a user can put a function of its own in the query and see the rows before the filter |
| Its password | In a file outside Git, read by the server only |
| Queries | With parameters. Asset, timeframe, side and dates are checked against closed lists before asking. Each one inside a transaction opened as `READ ONLY` |
| Who can open the page | Only this Mac: it listens on 127.0.0.1 and refuses a request for another host name |

**What protects is the permission, not the setting.** The user has `default_transaction_read_only = on` against mistakes, and it can turn it off by itself: PostgreSQL never refuses that. With it off, it still cannot write on any table.

**Sequences are looked at apart,** because the permission on a table says nothing of the sequence that numbers it. None of the three is given to `sultan_web`, on any sequence:

| Permission | What it would allow |
| --- | --- |
| `SELECT` | Reading the last number, which tells how many signals there are, the hidden ones included |
| `USAGE` | `nextval`: moving the counter and leaving gaps in the numbers of the engine. It is a write, and it is not undone with the transaction |
| `UPDATE` | `setval`: putting the counter back, so that the next signal fails with a repeated number |

`sultan_web_owner` has none either: the functions of the web number nothing.

### What PostgreSQL gives to every user

To take it away it would have to be taken from `PUBLIC`, that is, from everybody, V1 included. **It is not done.** It is left written:

| What | Risk | What is done |
| --- | --- | --- |
| Temporary tables and functions | Private to its session, and they vanish with it. They could deceive a function with a careless `search_path` | `pg_temp` last, and names with their schema |
| Large objects (`lo_create`) | With the setting off it could leave one in the database. They touch no table | Transactions `READ ONLY`, where it is refused. The test looks for them |
| Advisory locks | It could take the lock of the daily job and make it wait or skip a run | The server never uses them; a session that is idle for a minute is closed. Criterion 11 looks for them |
| Using the schema `public` (`USAGE`) | It sees the names of what is there. Neither reading, writing nor numbering | The test looks at each object of `public`, sequences included |
| Connecting to other databases of the server | It would only see what they give to everybody | A line for this user in `pg_hba.conf`: only `sultan_ai`, only from this Mac, with password. The lines of the others are not touched |

The first four need somebody who controls the server of the web, and he would already be inside the Mac.

**Existing permissions.** Nothing is taken from `PUBLIC` nor from any role. The list of permissions of everybody, before and after, must be the same but for the two new roles. If `PUBLIC` already has something on V1's tables, the test finds it, and the owner decides: it is not removed in this block.

**Checked on 2026-12-29** with [diagnostic_v2_7_permissions.py](diagnostic_v2_7_permissions.py), on a disposable PostgreSQL 16 with invented schemas:

- With the setting off, 22 attempts were refused by permission: writing, creating, changing role, reading outside its schema, and `nextval`, `setval`, reading, changing and creating sequences. No sequence moved.
- A sequence opened to `PUBLIC` on purpose was found by the catalogue. The role that imitates V1 still read, wrote and numbered at the end.
- A view of the web over the views of the engine does not work: they call functions, and those run with the rights of whoever asks. That was the first proposal.
- With a simple view, a function of the user saw the hidden row. With a careless `search_path`, a temporary table deceived the function. With this design, neither.
- Of the permissions that existed, none changed.

It proves the design, not the owner's database, which has not been touched. His version and his `pg_hba.conf` are looked at in step 1.

## What is reused from V1

`V1/10 Dashboard + Monitoreo/prototype` is copied to `V2/10 Web`, and V1 stays as it is.

| | |
| --- | --- |
| Reused | Next.js and ECharts with their fixed versions, the frame, the chart, the evidence labels |
| Not copied | `node_modules`, `.next`, the invented data of `src/fixtures`, and **`public/data/ohlcv`: whatever is in `public` is delivered without passing through any filter** |
| New | The reading of the database, and every state of this document |

## Decisions of the owner, approved on 2026-12-29

| ID | Question | Decision | Why |
| --- | --- | --- | --- |
| W-1 | How the web reads the data | From PostgreSQL, only the server, with a new user that can only execute the functions of the schema `web` | Always up to date, and it cannot change anything even by mistake |
| W-2 | Where it runs | On the owner's Mac, only there: `http://localhost`. Phone and home network when he has the Mac Mini, with its own review | No cost and nothing exposed |
| W-3 | What it is built from | V1's prototype, copied without touching V1 | It already has the chart and the evidence labels |
| W-4 | First thing to show | Market and Asset, with real data, before the rest | He sees it soon and corrects the direction early |
| W-5 | What is hidden of 2026 | The reserved signals that are not current, on every page, as if they did not exist. Prices and current signals are seen | The cost: until the opening there are no past signals of this year, nor the reason why a candle gives none. And no past signal at all until V2.4 is registered |

## Implementation sequence

| Step | Result | Check before going on |
| --- | --- | --- |
| 1. Contract | Fields of each page, their meaning, and what is shown when they are missing. The schema `web` and its user | The permissions of criterion 9 and the reserve of criterion 8, proved in a disposable database before any page exists |
| 2. Design | Market and Asset as pictures with real values, for the owner to choose | **His approval** |
| 3. Market and Asset | Working on his Mac | He uses it |
| 4. Signal, Signals and Data | The same | Tests of every state, with invented ones for those that have not happened |
| 5. Methodology | Read from the documents | A change in the document changes the page |
| 6. Results | Empty at first; filled when V2.4 is accepted | The figures equal those of V2.4 |
| 7. Audit | ChatGPT, then the owner's acceptance | — |

**Exception of the owner, 2026-12-30:** steps 1 to 5 may start before V2.3 is accepted, with invented data and disposable databases only. What follows stays for real data.

**Real prices and volume, decision of the owner, 2026-12-31:** they do not wait for V2.3 nor V2.4. Contract: [MARKET_DATA/PRICE_CONTRACT.md](MARKET_DATA/PRICE_CONTRACT.md). Both things were authorized by him the same day, with the price of now labelled provisional: [session 02](2026-12-31_MARKET_DATA_SESSION_02.md). They are in his database only if `MARKET_DATA/PRICES_INSTALLED.md` says so. The line for `pg_hba.conf` of step 1 is not authorized and was not made.

**Dependencies, of everything else:** steps 1 to 5 need V2.3 accepted; step 6 needs V2.4. Showing the signals of up to 2025 needs its registration, and those of 2026 its opening.

## Gates

Dated entries only. `By` names who gave the gate, not who typed it.

| Gate | Date | By | Statement |
| --- | --- | --- | --- |
| Scoped | 2026-12-29 | Claude (Build) | Drafted at the owner's request. Corrected the same day after round 12; reviewed in rounds 12 to 14 |
| Authorized | 2026-12-30 | Owner | "I authorize the implementation of V2.7, steps 1 to 5 of its sequence, at zero cost, only with invented data and disposable databases. As an exception to its dependencies, it may start before V2.3 is accepted, and the design of step 2 may use invented values instead of real ones." Until that day: not given. Not included, and each needs new words: any connection to his real database, roles or functions on his server, real signals or results, step 6 beyond its empty state, acceptance, spending, publication, commit or push. **By phases, 2026-12-31:** Phase 0, analysis of V1. Phase 1, general design of the platform in five sections: "Oscar autoriza la implementación completa de la Fase 1." Only invented data; "No conectar la base real, exchanges ni credenciales." Phase 2, navigation and interaction: "Completar toda la fase en una sola entrega, sin gates internos. No hacer commit ni push." "Continuar exclusivamente con datos sintéticos etiquetados." Phase 3, Market: "I authorize the complete implementation of Phase 3, Market, following your proposal". "Synthetic data only, clearly labelled." Phase 4, Asset view: "Proceed with Phase 4 after resolving these findings, following your proposal". "Synthetic data only. Do not connect real PostgreSQL or exchanges." Phase 5, Candle charts: "Oscar authorizes the complete implementation of Phase 5", with seven points, and "Phase 5 must be designed to consume historical data from our official PostgreSQL source through the agreed read-only backend contract." M-4, by him at 20:06: "Oscar selects M-4, the current Binance price and forming candle, as the next implementation priority." R-1, by him on 2027-01-01 at 00:03: "Oscar must see real prices and volumes across the applicable areas of the Web for all 29 assets and both timeframes: 4h and 1D." "Only the four approved PostgreSQL functions." "Signals, conditions, zones and evaluation results remain unavailable until independently authorized." Phase 6, Volume, by him on 2027-01-01 at 09:13: "Implement all seven proposed capabilities." "Display the 1.50x volume threshold as a descriptive comparison, never as a trading signal." "Do not activate signals or evaluation results. Do not start Phase 7." Phase 7, Technical analysis, by him on 2027-01-01 at 12:49: "No recommendations or trading signals." "Do not install the new function in production until Build-side audit and separate installation authorization." "Do not start Phase 8." The designs A and B of 2026-12-30 were rejected by him. It changes neither the scope of the real data, nor the 12 criteria, nor the reserve of 2026 |
| Delivered | — | — | Not given |
| Accepted | — | — | Not given |

## Acceptance criteria

`Delivery` is Open or Done; Done needs a link to an existing evidence file. `Audit` is Pending, Verified
or Rejected and must match the audit record. All are mandatory. How each one is judged is in the next section.

| # | Criterion | Evidence | Delivery | Audit |
| --- | --- | --- | --- | --- |
| 1 | Every figure on the screen is the one of the database | — | Open | Pending |
| 2 | The Asset page is complete, and draws each signal with the levels of its issuance | — | Open | Pending |
| 3 | 4h and 1D side by side, with the right daily candle | — | Open | Pending |
| 4 | State and verification are shown apart, and none can be taken for another | — | Open | Pending |
| 5 | The page knows when its data is not current, is missing or is not available | — | Open | Pending |
| 6 | Each signal can be followed back to its origin | — | Open | Pending |
| 7 | Methodology is read from the governing documents | — | Open | Pending |
| 8 | No outcome before its time: no probabilities before V2.4, and while 2026 is closed every answer is the same as if its reserved signals did not exist | — | Open | Pending |
| 9 | Its database user cannot write, because it has no permission to, and nobody else gains or loses one. The page opens only on the owner's Mac | — | Open | Pending |
| 10 | It can be used in his browser, on a phone's width and without colour | — | Open | Pending |
| 11 | It does not disturb the daily job | — | Open | Pending |
| 12 | The owner understands it, and nothing outside the block changes | — | Open | Pending |

## How each criterion is judged

"Not verified" is for missing evidence: it is neither a pass nor a rejection, and the block cannot be accepted with one.

| # | Expected result | How it is verified | Evidence | Rejected if; otherwise |
| --- | --- | --- | --- | --- |
| 1 | The 29 assets and 58 series, and each value equal to the database at the same moment, with the rounding written in the contract | An automatic comparison of the 58 series, and by eye of 6 fixed beforehand: BTC, ETH, SOL, ADA, PEPE and XMR | Table of comparisons; screens | One different value, or a series that is not there |
| 2 | Candles, volume and its mean, zones, side, hour with its zone, version, invalidation and target. In a revised signal, the first levels and the new ones | Tests with a normal signal, a revised one and a historical one; recalculation from `signals_at(issued_at)` | Tests; screens | Levels of today drawn on a past signal, or a historical one without its label |
| 3 | The two timeframes with their agreement. The daily one is the last closed when the 4h signal was published | Tests at the change of day, 00:00 UTC, before and after | Tests | A daily candle still open, or later than the signal |
| 4 | Each row of "State and verification", in every page where a signal appears. "Verified" only with `verified` | One invented signal for each row, both sides included; search for the word in each page delivered | Table of states by page; screens | An issued signal verified in part that is seen as verified, or a page without one of the labels |
| 5 | Each row of "Is the data of now?" | Changing the clock and the data in a disposable database; turning it off with the page open | Tests; screens | Something old, missing or not available that looks current, or a figure filled in |
| 6 | From the signal to its candle, zone, run, versions and events, in one click. A withdrawn one keeps its history | A normal signal, a revised one and a withdrawn one | Screens; tests | A change without a trace. Not verified, and said, if none has been corrected with real data: invented ones are enough for the test |
| 7 | Text, version and fingerprint of the approved file | A test that changes a copy of the document and looks at the page; search for copied text | Test | The page has its own copy, or does not say the version |
| 8 | **Same bytes with and without the reserved signals.** Each question and each way in of "The reserve of 2026". Results empty until V2.4 is accepted, and then with the words of its E-4 | Two disposable databases with the same candles and current signals: one with reserved signals and one without. Every page and address, each filter, and ranges of one hour, one day and one year; addresses of a reserved signal, of one that does not exist and badly written; moving the chart; a series stopped for 119 and for 121 hours; a signal one second before and after its 120 hours; a silenced one whose silencer is hidden; the same as `sultan_web`, directly. Then each failure: opening absent, double, or with another fingerprint; dates, state or verification empty or unknown; clock behind. And the same with a valid opening, where they do appear | Comparison of all the answers; table of failures | One byte that differs, apart from the hour of the answer, or one failure that shows more instead of less. The limits written above do not reject it |
| 9 | **Effective privileges:** no `INSERT`, `UPDATE`, `DELETE`, `TRUNCATE`, `REFERENCES`, `TRIGGER` nor `CREATE` on any object, schema or database, **no `SELECT`, `USAGE` nor `UPDATE` on any sequence, in any schema,** no reading outside `web`, no other `SECURITY DEFINER` function within reach, no membership. With its read-only setting off, writing is still refused. Permissions of everybody else unchanged, and V1 works as before. The browser receives no address, user or password | The catalogue of PostgreSQL, over every object, and not a list by hand. Then as `sultan_web`: **turn off the read-only setting, which PostgreSQL allows,** and try to write, create, alter, drop, change role and read each table. **On each sequence, those of the engine, of V1 and of `public`: `nextval`, `setval` and reading it, and its value before and after.** Each function: owner, `search_path`, `PUBLIC`; a temporary table with the same name, and a function of the user in the query. The permissions of all, before and after. A connection to another database, and a request from another device. Search for secrets in what the browser receives and in Git | Privileges by object; attempts with the code of the error: `42501`, lack of permission; difference of permissions | An attempt that writes on a table, a sequence that can be read or that moves, or that is refused only by the read-only setting (`25006`) and not by lack of permission; a function open to `PUBLIC` or without `pg_temp` at the end; a permission of others that changes; a secret outside. **That the setting can be turned off does not reject it,** nor what "What PostgreSQL gives to every user" declares |
| 10 | Everything can be read and used at 390 pixels wide, in light and dark, with the keyboard, and in greys. Interface in Spanish | List of checks in his browser, with contrast of at least 4.5 to 1 | Screens; list | A label known only by its colour, or a control that the keyboard does not reach |
| 11 | With the page open and asking, the daily job ends well and in its usual time | Three runs with the page in use against the three before; no query waits for another nor lasts more than 5 seconds, and the user of the web holds no advisory lock | Log of the runs; list of queries | A failed run or one stopped by the web. Not verified if the Mac slept in one of them |
| 12 | Before six screens fixed beforehand, he says without help what each one tells him and what it does not. No order, spending or TradingView | His answers, written down. `git diff` of V1, the rule, the engine and the flags | Answers; differences | He takes a doubtful signal for a verified one, or a result for a promise. Then the screen is corrected, not the owner |

## Audit of the scope

| Round | Date | Commit | Result |
| --- | --- | --- | --- |
| 12 | 2026-12-29 | `910f3d6` | Corrections asked for in access, verification, freshness, levels of the past, the reserve of 2026 and the 12 criteria. All answered here; the matrix is in [V2_CHATGPT_AUDIT.md](V2_CHATGPT_AUDIT.md) |
| 13 | 2026-12-29 | Files not committed yet, over `910f3d6` | Criterion 9 asked PostgreSQL to refuse something that it always allows, and the reserve could be seen through counts, old states and summaries. Both corrected; the permissions tried in a disposable database |
| 14 | 2026-12-29 | Not told to Claude; the last commit is `910f3d6` | One minor adjustment here: sequences, in Access to the data and criterion 9. Done, and its design and the code of the diagnostic verified in the follow-up of the same day; its 45 checks are reported by Claude only. No other round is needed for the scope. What was verified by whom is in [V2_CHATGPT_AUDIT.md](V2_CHATGPT_AUDIT.md) |

## Audit record

One row per verdict. `Criteria` is a number, a list (1, 3) or All. `Verdict` is Verified or Rejected. The
latest row for a criterion applies.

| Date | Auditor | Criteria | Verdict | Notes |
| --- | --- | --- | --- | --- |

## Owner acceptance

Not given.
