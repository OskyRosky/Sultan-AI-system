# V2.7 Web — Status of the 13 phases

- Claude (Web), 2027-01-02, 08:36 Costa Rica. The phases are the way of working that the owner chose. **They do not replace the 12 official criteria of [V2_7_WEB.md](../V2_7_WEB.md), which stay at 0 of 12.**
- Three different things, never one for another: what was **tested or audited**, what the owner **thinks** of it, and what he **formally accepts**, in his words and with a date.

| Phase | Delivered | Audit of ChatGPT | The owner's opinion | Formal acceptance |
| --- | --- | --- | --- | --- |
| 0. Analysis of V1 | 2026-12-31 | 6 of 6 confirmed | — | **Accepted**, 2026-12-31 |
| 1. General design | 2026-12-31 | Favorable | Very satisfied | **Accepted**, 2026-12-31 |
| 2. Navigation and interaction | 2026-12-31 | Favorable, and its two corrections confirmed | Very satisfied | **Accepted**, 2026-12-31 |
| 3. Market | [2026-12-31](03_MARKET/03_VALIDATION_AND_EVIDENCE.md) | Favorable. [Its three findings](03_MARKET/04_AUDIT_AND_CORRECTIONS.md), corrected and confirmed | Satisfied | **Accepted**, 2026-12-31 |
| 4. Asset view | [2026-12-31](04_ASSET_VIEW/03_VALIDATION_AND_EVIDENCE.md) | Favorable. [One minor correction](04_ASSET_VIEW/04_AUDIT_AND_CORRECTIONS.md), made and confirmed | Satisfied | **Accepted**, 2026-12-31 |
| 5. Candle charts | [2026-12-31](05_CANDLE_CHARTS/03_VALIDATION_AND_EVIDENCE.md). Open on his Mac | Favorable. [Its three corrections](05_CANDLE_CHARTS/05_AUDIT_AND_CORRECTIONS.md), made and confirmed | — | **Accepted**, 2027-01-01 |
| M-4. Price of now of Binance, across the phases | [2026-12-31](M4_PRICE_OF_NOW/01_IMPLEMENTATION_AND_EVIDENCE.md). Open on his Mac | Favorable. [One correction](M4_PRICE_OF_NOW/02_AUDIT_AND_CORRECTION.md), and [another one](M4_PRICE_OF_NOW/03_SHARED_REST.md), confirmed, and [a last one](M4_PRICE_OF_NOW/04_KEPT_PRICE.md), all confirmed | — | **Accepted**, 2027-01-01 |
| R-1. Real prices in Market and in the asset page | [2027-01-01](R1_REAL_PRICES_MARKET_ASSET/01_IMPLEMENTATION_AND_EVIDENCE.md). Open on his Mac | Favorable. Its two corrections, number 6 of the contract and its evidence, made and reviewed | — | **Accepted**, 2027-01-01, "within its real market data integration scope" |
| 6. Volume | [2027-01-01](06_VOLUME/01_IMPLEMENTATION_AND_EVIDENCE.md). Open on his Mac | Favorable. [One minor correction](06_VOLUME/02_AUDIT_AND_CORRECTION.md), made and confirmed | — | **Accepted**, 2027-01-01 |
| 7. Technical analysis | [2027-01-01](07_TECHNICAL_ANALYSIS/01_IMPLEMENTATION_AND_EVIDENCE.md). Open on his Mac. In the operational view, "No disponible": [its function](07_TECHNICAL_ANALYSIS/02_HANDOFF_FOR_BUILD.md) is not installed | [Two corrections](07_TECHNICAL_ANALYSIS/03_AUDIT_AND_CORRECTIONS.md), favorable, and [a last one](07_TECHNICAL_ANALYSIS/04_HISTORICAL_PRICES.md), made and not reviewed yet | — | Not given |
| 8. Signals | Not started | — | — | — |
| 9. Methodology | Not started | — | — | — |
| 10. Monitoring | Not started | — | — | — |
| 11. Results | Not started | — | — | — |
| 12. Integration and audit | Not started | — | — | — |

Delivered: 8 of 13, the last one without its real data. Formally accepted: 7 of 13. R-1 and M-4 are not among the 13.

**Acceptance of the five, 2026-12-31, 18:12.** His words: "Oscar formally accepts the following five phases", 0 to 4. "Oscar is satisfied with the design, navigation, interaction and functionality delivered so far." **"This acceptance covers design and functionality. It does not certify real market data or any of the 12 official V2.7 criteria."**

That day, before, for the first three: "I accept Phases 0, 1 and 2, subject only to that pending verification of the corrected application on my Mac." 2026-12-31. Condition met at 14:42. Phases 8, 9 and 10 already have a first version, made in phases 1 and 2.

## Phase 0: the 5 of 6

It was counted as 5 of 6 on that day, and the sixth was not named. The six criteria are those that ChatGPT wrote at the end of the assignment of the phase, on 2026-12-31. Each one has its evidence in the repository.

| # | Criterion | Evidence | State |
| --- | --- | --- | --- |
| 1 | V1 working in Chrome | [Page](00_V1_ANALYSIS/04_DELIVERY_AND_EVIDENCE.md) and [picture from his Mac](00_V1_ANALYSIS/screenshots/10_mac_chrome_history_4h.jpg). Open again on his Mac the same day at 14:02 | Delivered |
| 2 | Complete visual analysis | [8 of 8 pages, desktop and phone](00_V1_ANALYSIS/01_V1_VISUAL_ANALYSIS.md) | Delivered |
| 3 | Complete technical analysis | [Technologies, data, chart and measures](00_V1_ANALYSIS/02_V1_TECHNICAL_ANALYSIS.md) | Delivered |
| 4 | Reusable components identified | [Table with a decision for each one](00_V1_ANALYSIS/02_V1_TECHNICAL_ANALYSIS.md) | Delivered |
| 5 | Design proposal for V2 | [Direction, and what to retain, improve, expand and replace](00_V1_ANALYSIS/03_V2_RECOMMENDATIONS.md) | Delivered |
| 6 | Documents and evidence in History | Four pages and 18 pictures in [00_V1_ANALYSIS](00_V1_ANALYSIS/) | Delivered |

- No outstanding criterion was found, and none was invented. **Closed the same day: ChatGPT confirms 6 of 6 with this evidence.**

## Phase 1: what was asked for

| # | Asked for | Evidence |
| --- | --- | --- |
| 1 | A real application in Chrome, on port 3001, with V1 intact | [Validation](01_GENERAL_DESIGN/04_VALIDATION_AND_EVIDENCE.md) |
| 2 | Five sections, dark and light, phone, in Spanish | 19 pictures, and the checks of the browser |
| 3 | Synthetic data labelled; operational view without data | Checks of both views |
| 4 | Read-only backend, ready for PostgreSQL and without connecting it | [Architecture](01_GENERAL_DESIGN/02_ARCHITECTURE.md) |
| 5 | Methodology from the official documents | Fingerprint of rule 1.0 checked each time |
| 6 | Four pages, status and board | [01_GENERAL_DESIGN](01_GENERAL_DESIGN/) |

Delivered 6 of 6. The adjustments of its audit were made in phase 2.

## Phase 2: what was asked for

| # | Asked for | Evidence |
| --- | --- | --- |
| 1 | Interactive charts in two pages | [Validation](02_NAVIGATION_AND_INTERACTION/03_VALIDATION_AND_EVIDENCE.md) |
| 2 | Health of the 29 assets, in 4h and 1D | The same, and correction 2 |
| 3 | Methodology of the whole system, with diagrams | The same, and correction 1 |
| 4 | Pivots, cut of the data and `on_chart` | The drawing, judged by the engine of Build |
| 5 | Only synthetic data | Checks of both views |
| 6 | Open on his Mac, documents, status and board | [Picture from his Mac](02_NAVIGATION_AND_INTERACTION/screenshots/8_mac_chrome.jpg) |

Delivered 6 of 6. The lists of phases 1 and 2 were made by Claude from the assignments, which had no numbered criteria.

## Phase 3

Its seven criteria, with the evidence of each one, are in [03_VALIDATION_AND_EVIDENCE.md](03_MARKET/03_VALIDATION_AND_EVIDENCE.md).

ChatGPT, that day: "The design and functionality are satisfactory", with three findings: signals that are not verified now, which part is not verified, and the date of the last candle. They are in [04_AUDIT_AND_CORRECTIONS.md](03_MARKET/04_AUDIT_AND_CORRECTIONS.md), and that day at 17:46 it confirms them.

## Phase 4

Its seven criteria, with the evidence of each one, are in [03_VALIDATION_AND_EVIDENCE.md](04_ASSET_VIEW/03_VALIDATION_AND_EVIDENCE.md).

ChatGPT, that day at 17:46: favorable, with one minor correction. That a daily candle had closed does not mean that it was available nor verified: [04_AUDIT_AND_CORRECTIONS.md](04_ASSET_VIEW/04_AUDIT_AND_CORRECTIONS.md). That day at 18:12 it confirms the correction, with 31,900 invented candles of 4h and 283 visible signals.

## Phase 5

Its seven criteria, with the evidence of each one, are in [03_VALIDATION_AND_EVIDENCE.md](05_CANDLE_CHARTS/03_VALIDATION_AND_EVIDENCE.md). What Build has to know is in [its note](05_CANDLE_CHARTS/04_NOTE_FOR_BUILD.md).

ChatGPT, that day at 20:06: "The overall implementation is favorable", with three corrections: that the page keeps itself up to date, that Spot and Perpetuo are never joined, and his Mac. They are in [05_AUDIT_AND_CORRECTIONS.md](05_CANDLE_CHARTS/05_AUDIT_AND_CORRECTIONS.md). That day at 22:08 it confirms them.

**Accepted by the owner on 2027-01-01, 05:14.** His words: "Oscar formally accepts Phase 5: Candle Charts." "I formally accept Phase 5 — Candle Charts within its approved functional scope. Phases 0 through 5 are now formally accepted. This acceptance does not certify all production market-data contract tests." It accepts none of the 12 official criteria.

## M-4

It is not one of the 13 phases. The owner put it before phase 6. **Since that day at 20:57, Precios shows his real prices in the operational view,** from his PostgreSQL, and the price of now of Binance, provisional. Of the ten tests of the contract, 5 pass on his Mac, three in part, 4, 7 and 10, and 3 and 5 only on a disposable server: [evidence](M4_PRICE_OF_NOW/01_IMPLEMENTATION_AND_EVIDENCE.md).

ChatGPT, that day at 22:08: favorable, with one correction: when a question to Binance fails after a good one, the former price cannot stay. Made, and confirmed on 2027-01-01: [02_AUDIT_AND_CORRECTION.md](M4_PRICE_OF_NOW/02_AUDIT_AND_CORRECTION.md). That day it found another one: with two webs, a short rest of Binance took the place of a longer one. Made, and confirmed that day at 09:13, with one more case: a price that was kept could be given while another web rested. Made, and confirmed that day at 12:49: [04_KEPT_PRICE.md](M4_PRICE_OF_NOW/04_KEPT_PRICE.md).

**Accepted by the owner that day, at 12:49.** His words: "I formally accept M-4." The tests of the contract that are not certified in production stay as they are, and it accepts none of the 12 official criteria.

## R-1

It is not one of the 13 phases either. Authorized by the owner on 2027-01-01, at 00:03, and at 05:14 with his decisions: "Oscar must see real prices and volumes across the applicable areas of the Web for all 29 assets and both timeframes: 4h and 1D. Zero synthetic data in operational mode."

**Since that day at 00:30, General, Market and the asset page show his real prices in the operational view,** as Precios does. Señales and Salud have no real data, and say so. Of the ten tests of the contract, 5 pass on his Mac, three in part, 4, 7 and 10, and 3 and 5 only on a disposable server: [evidence](R1_REAL_PRICES_MARKET_ASSET/01_IMPLEMENTATION_AND_EVIDENCE.md). ChatGPT, relayed that day with 10 of 10 of its own tests: favorable, with two things to correct, and both are done: number 6 with ten independent pages, and this evidence, complete.

**Accepted by the owner that day, at 09:13.** His words: "I formally accept R-1 within its real market data integration scope. Phases 0 through 5 remain formally accepted. Production certification of all contractual tests remains separate." So tests 3, 4, 5, 7 and 10 of the contract stay as they are, and it accepts none of the 12 official criteria.

## Phase 6

Authorized by the owner on 2027-01-01, at 09:13, with the seven capabilities and three decisions: coins on opening, USDT in the selector, and 1.50 "as a descriptive comparison, never as a trading signal". Its eight criteria, with the evidence of each one, are in [01_IMPLEMENTATION_AND_EVIDENCE.md](06_VOLUME/01_IMPLEMENTATION_AND_EVIDENCE.md).

ChatGPT, that day at 12:49, with 26 of 26 of its own tests and 232 of 232 sums and rankings: "favorable audit", with one minor correction, the order by volume digit by digit. Made, and confirmed that day at 16:36: [02_AUDIT_AND_CORRECTION.md](06_VOLUME/02_AUDIT_AND_CORRECTION.md).

**Accepted by the owner that day, at 16:36.** His words: "I formally accept Phase 6 — Volume." It accepts none of the 12 official criteria.

## Phase 7

Authorized by the owner on 2027-01-01, at 12:49, with [the proposal](07_TECHNICAL_ANALYSIS/00_PROPOSAL.md) and his decisions. Its eight criteria, with the evidence of each one, are in [01_IMPLEMENTATION_AND_EVIDENCE.md](07_TECHNICAL_ANALYSIS/01_IMPLEMENTATION_AND_EVIDENCE.md): passed on a disposable server, and none certified in his database.

**Its function of reading, `web.price_indicators`, is prepared and not installed.** It needs the audit of Build and other words of the owner: [02_HANDOFF_FOR_BUILD.md](07_TECHNICAL_ANALYSIS/02_HANDOFF_FOR_BUILD.md). Until then the operational view says "No disponible".

ChatGPT, that day at 16:36: two corrections. An open page has to know by itself that the function was installed, taken away or changed; and a correction of long ago has to be seen although the last candles do not change. Made in the page, with the function as it was approved, and favorable on 2027-01-02, at 06:58: [03_AUDIT_AND_CORRECTIONS.md](07_TECHNICAL_ANALYSIS/03_AUDIT_AND_CORRECTIONS.md). That day, one defect more: the prices, the USDT and the trades of long ago stayed as they were in an open page, if no indicator changed. Made, and not reviewed yet: [04_HISTORICAL_PRICES.md](07_TECHNICAL_ANALYSIS/04_HISTORICAL_PRICES.md). The owner, that day: "Keep RSI 14 visible by default, with discreet 30 and 70 reference lines. Preserve candle and volume chart height. MACD remains available on demand."
