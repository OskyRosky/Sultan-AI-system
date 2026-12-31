# Phase 0 — V1 visual analysis

- Claude (Web), 2026-12-31. V1 was running and every page was opened at 1440 × 900 and 390 × 844.
- **In one sentence: V1 has a good frame and a good chart, inside a product that mostly explains what it does not have.**

## The eight pages

| Page | What it does well | What fails | Pictures |
| --- | --- | --- | --- |
| Overview | The state is understood in one look | 702 words. 28 state labels. It speaks of paper and live, which V2 Web does not have | [desktop](screenshots/01_overview_desktop.jpg), [phone](screenshots/01_overview_phone.jpg) |
| Market context | Clean order | No market data at all: two unanswered questions | [desktop](screenshots/02_context_desktop.jpg), [phone](screenshots/02_context_phone.jpg) |
| **Price history** | **The best page: real candles, volume, zoom, visible gaps** | Only BTC and ETH. Below the chart, too much text about how it was prepared | [desktop](screenshots/03_history_desktop.jpg), [phone](screenshots/03_history_phone.jpg), [4h with tooltip](screenshots/09_chart_4h_zoom_tooltip.jpg) |
| Signals and engines | Says honestly that there is nothing | No signal, no list, no chart | [desktop](screenshots/04_signals_desktop.jpg), [phone](screenshots/04_signals_phone.jpg) |
| Risk and performance | Rules and measurements are kept apart | The longest: 961 words, 4.4 screens. Outside V2.7 | [desktop](screenshots/05_portfolio_desktop.jpg), [phone](screenshots/05_portfolio_phone.jpg) |
| Pipelines and feeds | One block for each feed is a good idea | 13 empty values | [desktop](screenshots/06_data_health_desktop.jpg), [phone](screenshots/06_data_health_phone.jpg) |
| Daily changes | — | Nothing can be calculated. 12 "not available" in one page | [desktop](screenshots/07_changes_desktop.jpg), [phone](screenshots/07_changes_phone.jpg) |
| Trace explorer | Step by step on the left, detail on the right: a good way to explain one signal | Written for engineers: internal names everywhere | [desktop](screenshots/08_trace_desktop.jpg), [phone](screenshots/08_trace_phone.jpg) |

**Only one page of eight shows market data.**

## Identity and layout

| Matter | Finding | For V2 |
| --- | --- | --- |
| Colour | Dark graphite, few colours, each one with a meaning, always with a word and an icon | Retain |
| Frame | Menu fixed on the left, content on the right | Retain |
| Type size | Almost everything is 11.5 to 13 px | Enlarge: 14 to 16 px |
| Contrast | Main text 14.6:1 and secondary 9.1:1, good. **The faintest grey is 3.0:1, below the 4.5:1 of WCAG AA**, and it is used for hints and sources | Fix |
| Boxes | A box inside a box inside a box; everything weighs the same | Fewer boxes; the chart is the largest thing |
| Width | Content stops at 1200 px, also on a large screen | The chart uses the whole width |
| Words | Internal names such as `framework_only` and `stage_10_operational_start_allowed` | Plain Spanish. The technical name, only in the detail |

## Navigation

| Finding | For V2 |
| --- | --- |
| Eight sections, organised by the ten questions of the Blueprint and marked P1 to P10 | Organise by what the owner wants to see: market, asset, signals |
| The menu shows where you are | Retain |
| There is no way to look for an asset | A search and a list of the 29 |
| On the phone, the menu slides sideways, only two of the eight are entirely visible, and it does not move to the active one | A menu that opens |

## Phone

No page is wider than the screen. The pages are long: 3.3 to 8.5 screens. The chart opens, but its text is small. **The phone was simulated: no real phone was used, and the chart was not tried with a finger.**

## Evidence labels and methodology

- Retain: each figure says if it is measured, declared, a rule, not verified or not available, with its source one click away. An empty value is never a zero.
- Improve: when every row has a label, none is seen. The label is for what is different.
- **There is no methodology page.** The rules appear as loose notes. V2 has to make it.
