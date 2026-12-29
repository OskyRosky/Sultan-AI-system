# V2.7 — Web: market, signals and methodology

- Chat: Web
- Type: Implementation
- Status: scope for review by ChatGPT and the owner. **Not authorized. Nothing is built**
- Phase: see `MASTER_STATUS.md` §9 (the only place where the phase is recorded)
- Brief of the chat: [V2 Web](chat_prompts/V2_WEB_CHAT_PROMPT.md). Requirements of the owner: `MASTER_STATUS.md` §5

## Purpose

Let the owner open one page and see, for his 29 assets: how the market is, where the zones are, which signals there are, **why**, and how far each
figure can be trusted. The methodology is part of the product and not a help page.

**Out of scope:** orders, buttons that change anything, portfolio, paper trading, risk, LLM, users and passwords, publishing it on the internet, and
TradingView.

## Pages

| Page | What it answers | Source |
| --- | --- | --- |
| Market | How are the 58 charts now? State, condition, last signal and warnings, for 4h and 1D side by side | `market.signals_now` |
| Asset | Candles, volume with its mean of 20, zones, signals, invalidation and target. Selector of 4h and 1D | `market.candles`, `market.structure_final`, `market.signals_today` |
| Signal | One signal in words: what happened, what confirms it, what would invalidate it, daily context, warnings, and its history if it changed | `market.signals_today`, `market.signals_at` |
| Signals | The list, with filters by asset, timeframe, side, volume and origin. Live and historical never mixed | `market.signals_today` |
| Methodology | The rule in force, its version and why, with its examples | Read from `V2_D2_RULE_1_0.md`, never copied |
| Results | The four answers of V2.4, with cases, interval and limits. Until then: "probability not yet estimated" | V2.4 |
| Data | Last update, missing candles, series that cannot be read now, state of the tests | `market.coverage`, `market.signals_now`, `market.runs` |

## Rules of the screen

- **A signal is valid only with `state = 'issued'`.** "Not verified now", "verified in part", withdrawn and silenced are seen at a glance, and not only by colour.
- "No confirmed signal" is a state with its reason, not an empty space.
- Every page says when its data was updated. If the Mac was off, it says so.
- A bearish signal is an exit or bearish condition, never "sell short".
- No figure is invented, rounded into another meaning or filled when it is missing.
- **2026 is closed until V2.4 opens it:** until then no signal of 2026 is marked on a chart that shows the prices after it. The last candle and its zones can be seen.
- Interface in Spanish, documents in English. It works on a phone and in light and dark.

## Decisions for the owner

| ID | Question | Proposal | Why |
| --- | --- | --- | --- |
| W-1 | How the web reads the data | Directly from PostgreSQL, with a new user that can only read those views | Always up to date, and it cannot change anything even by mistake |
| W-2 | Where it runs | On the owner's Mac, only there: `http://localhost`. Phone and home network when he has the Mac Mini | No cost and nothing exposed |
| W-3 | What it is built from | V1's prototype, copied to `V2/10 Web` without touching V1: Next.js and ECharts | It already has the chart, the evidence labels and seven pages |
| W-4 | First thing to show | Market and Asset, with real data, before the rest | He sees it soon and corrects the direction early |

## Implementation sequence

| Step | Result | Check before going on |
| --- | --- | --- |
| 1. Contract | Which fields each page uses, their meaning and what is shown when they are missing. The user that only reads | The fields exist; writing with that user fails |
| 2. Design | Market and Asset as pictures with real values, for the owner to choose | **His approval** |
| 3. Market and Asset | Working on his Mac | He uses it |
| 4. Signal, Signals and Data | The same | Tests of every state, with invented ones for those that have not happened |
| 5. Methodology | Read from the documents | A change in the document changes the page |
| 6. Results | Empty at first; filled when V2.4 is accepted | The figures equal those of V2.4 |
| 7. Audit | ChatGPT, then the owner's acceptance | — |

**Dependencies:** steps 1 to 5 need V2.3, which already gives real data; step 6 needs V2.4. Marking the signals of 2026 needs the opening of 2026.

## Gates

Dated entries only. `By` names who gave the gate, not who typed it.

| Gate | Date | By | Statement |
| --- | --- | --- | --- |
| Scoped | 2026-12-29 | Claude (Build) | Drafted at the owner's request, documentation only; pending ChatGPT's and the owner's review |
| Authorized | — | — | Not given |
| Delivered | — | — | Not given |
| Accepted | — | — | Not given |

## Acceptance criteria

`Delivery` is Open or Done; Done needs a link to an existing evidence file. `Audit` is Pending, Verified
or Rejected and must match the audit record. All are mandatory.

| # | Criterion | Evidence | Delivery | Audit |
| --- | --- | --- | --- | --- |
| 1 | The 29 assets and both timeframes are there, and every figure on the screen equals the one of the database at that moment, checked on all the series | — | Open | Pending |
| 2 | The Asset page shows candles, volume against its reference, the zones as they were when the signal was issued, side, time with its zone, rule version, invalidation and target | — | Open | Pending |
| 3 | 4h and 1D are seen side by side with their agreement, and the daily state comes from the last closed daily candle | — | Open | Pending |
| 4 | Each state is right and cannot be confused with a valid signal: not verified, verified in part, withdrawn, silenced, late, both sides, little volume, perpetual contract, no definitive reading and no confirmed signal | — | Open | Pending |
| 5 | A missing or old value says so. With the database off, or the last download failed, the page says it and shows nothing as current | — | Open | Pending |
| 6 | Each signal can be followed back to its candle, its zone, its run and its changes in one step | — | Open | Pending |
| 7 | Methodology is read from the governing documents, with version and date; a test fails if the page has its own copy | — | Open | Pending |
| 8 | No probability, hit or result appears before V2.4 is accepted, and afterwards it says what decision E-4 of V2.4 allows. The reserve of 2026 is kept until its opening | — | Open | Pending |
| 9 | It only reads: its database user cannot write, no control changes anything, and it can only be opened from the owner's Mac. No key or password reaches the browser or Git | — | Open | Pending |
| 10 | It works in the browser of the owner, on the width of a phone, in light and dark, and with the keyboard. Colour is never the only sign | — | Open | Pending |
| 11 | Opening a page does not slow down nor block the daily job, checked while it runs | — | Open | Pending |
| 12 | The owner can say, without help, what each page tells him. No order, no spending, no TradingView; V1, the rule and the governance flags unchanged | — | Open | Pending |

## Audit record

One row per verdict. `Criteria` is a number, a list (1, 3) or All. `Verdict` is Verified or Rejected. The
latest row for a criterion applies.

| Date | Auditor | Criteria | Verdict | Notes |
| --- | --- | --- | --- | --- |

## Owner acceptance

Not given.
