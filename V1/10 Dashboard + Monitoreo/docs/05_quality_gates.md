# 10 Dashboard + Monitoreo — 05 Quality Gates

- Block: 10.5
- Status: final; results recorded through 10.D (2026-12-05, `10D_closeout_review.md`). Stage 10 closed by `99_dashboard_monitoring_closure.md`.
- Execution environment for prototype checks: Linux workspace, Node 22.23.5, npm 10.9.9, Next.js 16.5.0, Chromium 158 via Playwright 1.x. Run on 2026-12-04 (America/Costa_Rica).

Result values: `pass` (check performed and passed), `pending_10D` (to be verified in architecture review), `not_performed` (not run in 10.C, with reason).

## Gate 1 — Blueprint traceability

| Check | Evidence | Result |
|---|---|---|
| Every Capa 9 checklist item mapped | `00_stage_charter_blueprint_alignment.md` §4.1 (12 items) | pass (documentary) |
| T3 items mapped | 00 §4.2 | pass (documentary) |
| Questions sourced from DOCX §8, not the unified Blueprint | 02 §1 | pass (documentary) |

## Gate 2 — Question coverage

| Check | Evidence | Result |
|---|---|---|
| 10/10 questions mapped to route, producer, evidence and V1 state | 02 §3 | pass (documentary) |
| 10/10 questions rendered verbatim (desktop and mobile) | Browser check `[desktop] 10/10 questions present`, `[mobile] 10/10 questions present` | pass |
| Window boundaries not presented as approved policy | 02 §3.3; prototype badge "Supuesto · decisión pendiente" on Q4, Q8, Q9 | pass |

## Gate 3 — Availability semantics

| Check | Evidence | Result |
|---|---|---|
| Declared zero distinct | `paper_trade_count` renders `declared_zero` | pass |
| Unverified distinct | Feed last success renders `unverified` | pass |
| Unavailable distinct | Drawdown, VaR, PnL (all periods), `confidence_score` render `unavailable` | pass |
| Blocked distinct, with authority | `paper_trading_ready`, `live_trading_ready` render `blocked` | pass |
| Unevaluated distinct; upstream `false` not shown as failed | Paper MDD criterion renders `rule` + `not_evaluated` | pass |
| No missing value becomes 0, a flat series, an empty measured list or a failed criterion | No `data-chart="measured"` on any route; rules R1–R8 at build time | pass |
| Build fails on a rule violation | Negative test: `confidence_score` set to 0 → `next build` exit 1, `confidence_score [R1]` | pass |

## Gate 4 — Upstream authority and blocked states

| Check | Evidence | Result |
|---|---|---|
| All flags in 00 §6 shown with raw value and owning reference | `prototype/src/fixtures/governance.ts`; registry 01 §3 | pass (by inspection) |
| Stage 10 changes no upstream flag | Fixtures copy raw values; no file outside Stage 10 alters flags | pass_documentary_only |
| Paper and live both shown blocked (Q10) | Browser check: both modes visible in the first viewport; semáforo rojo | pass |
| Risk Engine veto pinned above the trace chain | `trace: veto header pinned and present` | pass |
| Vocabulary differences preserved (`promotion_status` / `strategy_promotion_status`) | 01 §3; 04 §5.3 | pass (documentary) |

## Gate 5 — Drawdown separation

| Check | Evidence | Result |
|---|---|---|
| 20% limit and 10% warning sourced and shown as rules | Memo §5.1; Blueprint §8 Q5; checks `20% system limit is a rule`, `10% warning is a rule` | pass |
| `< 15%` paper MDD shown only as an unevaluated promotion criterion | Memo §7.2; `paper MDD criterion rule + not_evaluated` | pass |
| Never on the same panel | 02 §3.2; `/portfolio` links to `/#promocion-paper` | pass (by inspection) |

## Gate 6 — Audit, replay and trace contract

| Check | Evidence | Result |
|---|---|---|
| Hop 2 link field verified with citations | 04 §3.1 | pass |
| Snapshot namespace verified with citations | 04 §3.2 | pass |
| Unresolved link shown as visible gap | `trace: snapshot gap visible` | pass |
| Only evidenced statuses rendered on nodes | `trace: rendered node statuses are evidenced ones only` | pass |
| Synthetic origin separate from link status | `trace: synthetic badge separate from link status` | pass |
| No clickable unresolved artifact IDs | `trace: no clickable artifact IDs in detail` | pass |
| Execution terminal state `not_produced` | `trace: execution terminal not_produced` | pass |
| Historical replay marked unavailable | Trace page "Replay histórico no disponible" | pass (by inspection) |
| 07 and 08 replay statuses mapped with raw values kept | 04 §5 (11 + 17 values, 6 prohibited) | pass (documentary) |

## Gate 7 — Observability and alerting contract

| Check | Evidence | Result |
|---|---|---|
| Blueprint metrics, alerts and commands catalogued with `not_implemented` | 03 §2–§4 | pass (documentary) |
| Control commands deferred and subordinate to Risk Engine | 03 §4 | pass (documentary) |
| Pre-paper vs paper-populated split | 03 §2, §3 | pass (documentary) |

## Gate 8 — Prototype is non-operational and local

| Check | Evidence | Result |
|---|---|---|
| Browser requests only the local server | Playwright request log across all routes, both viewports: 0 external requests | pass |
| No fetch, external URL, environment variable, WebSocket or API route in source | `grep` over `src/`: none; 0 `route.ts` files | pass (10.C). Amended 2026-12-05: one same-origin `fetch` of `/data/ohlcv/*.json` in `src/components/ohlcv-chart.tsx`; still no external URL, environment variable, WebSocket or API route (see Gate 12) |
| Not deployed or published | No deployment configuration; README documents local launch only | pass |
| No console errors | Playwright console log | pass |

## Gate 9 — Prototype build and navigation

| Check | Command or evidence | Result |
|---|---|---|
| Type check | `npx tsc --noEmit` | pass (exit 0) |
| Production build | `npm run build` | pass (9/9 static pages; `/portfolio` and `/trace/[kind]/[id]` dynamic) |
| Clean-checkout install and build | Fresh copy without `node_modules` and `.next`; `npm ci --ignore-scripts`, then `npm run build` | pass. No dependency declares an install script, so this matches plain `npm ci`. |
| Every route returns 200 (desktop 1440×900, mobile 390×844) | Browser check | pass (7 routes × 2 viewports) |
| One active navigation item per route | Browser check | pass |
| No horizontal overflow | Browser check, both viewports | pass |
| PnL selector, back/forward, direct link | Browser check (`pnl:` checks) | pass |
| Trace node selection, back, direct link, unknown ID | Browser check (`trace:` checks) | pass |
| Screenshots | `prototype/screenshots/overview.png`, `trace-explorer.png` | pass |
| Aggregate | `browser_check.py` (Playwright), 93 checks, run three consecutive times after the final build | 93/93 each run |

Note on test stability: in two intermediate runs, back/forward checks read the
page before the server-rendered update arrived. The check was changed to wait
for the rendered element instead of the URL. Three later consecutive runs
passed 93/93. The UI behaviour did not change.

## Gate 10 — Repository verification on the owner's machine

| Check | Result |
|---|---|
| Files written to the owner's repository | pass (2026-12-05). Repository copy verified equal to the tested version: 41/41 code and text files by SHA-256; screenshots valid with a transfer-added metadata block |
| Clean-checkout build of the repository copy | pass (2026-12-05). `npm ci` + `npm run build` in a scratch copy on the owner's machine (Linux VM shell, Node 22.23.5); `/`, `/history` and the export served with HTTP 200 |
| Owner local launch on macOS | pass, owner-reported (2026-12-05). Corroborated by `prototype/.next/BUILD_ID` (15:35:33 UTC) and the owner-regenerated export (15:35:26 UTC, identical series SHA-256). Recorded separately from the authoring-workspace browser checks |
| Owner visual acceptance | accepted, owner-reported (2026-12-05); visual scope frozen |

## Gate 11 — Closure readiness (for 10.E)

Evaluated in 10.D and 10.E (2026-12-05):

| Check | Evidence | Result |
|---|---|---|
| Contracts 00–05 reviewed without blocking findings | `10D_closeout_review.md` §2 (56/56 line references, complete replay mappings) | pass |
| Closure document exists | `99_dashboard_monitoring_closure.md` | pass |
| All upstream flags preserved; Stage 10 operational flags false | `99` §Final Stage 10 V1 State | pass |
| `handoff_to_11 = documentary_only`; Stage 11 untouched and blocked | `99` §Documentary-Only Handoff; `11 Live Small + Escalamiento/` holds only `.gitkeep` | pass |
| No live activation, promotion or capital | `99` §Explicit Non-Claims | pass |
| Closure-time re-run | `tsc --noEmit` exit 0, `npm run build` exit 0, browser suite 127/127 (authoring workspace, ~15:45 UTC) | pass | Stage 10 closure is distinct from global V1
closure (which still requires Stage 11, the Stage 05 external audit, a
permanent 06 → 07 → 08 integration test and aggregate regression) and from V2
operational readiness.

## Gate 12 — Supplementary view "Precios históricos" (2026-12-05)

Environment: same authoring workspace; source analysis and export run on the
owner's machine (Linux VM shell over the connected repository folder) with
Python 3, pandas 2.3.3 and pyarrow 25.0.1 in a temporary virtual environment
outside the repository.

| Check | Evidence | Result |
|---|---|---|
| Source contract inspected | `02 Data Platform/schemas/ohlcv_contract.md` (fields, unique key, validation rules); flow `save_curated_parquet` writes one file per run; `ohlcv_curated` upsert `ON CONFLICT … DO UPDATE` | pass |
| Usable combinations | BTCUSDT and ETHUSDT in 4h and 1d: 4 of 4 usable (02 §6 table) | pass |
| Contract validation | 0 invalid rows, 0 symbol/timeframe mismatches in 62,196 rows read | pass |
| Duplicates and conflicts | 3,668 duplicate rows per combination; 2 conflicting candles per combination, all resolved by latest `ingested_at`; 0 unresolved | pass |
| Gaps reported, not filled | 4h: 8 gaps, 16 missing candles per pair; 1d: none. Gap rendered as an empty slot with an amber band (`screenshots/history-gap-2018-02.png`) | pass |
| Parquet untouched | No file under `data/curated/ohlcv/` newer than the 10.C delivery zip after export | pass |
| Export outside the bundle | No exported value found in `.next/static`; series served from `public/data/ohlcv/` | pass |
| Pair and interval selectors | Pairs and per-pair intervals built from the manifest; unknown values fall back to a verified series | pass |
| Chart, volume and coverage change together | Browser check, 4 combinations: selection, chart series, coverage and gap list agree | pass |
| Tooltip with UTC time and OHLCV | Browser check, 4 combinations | pass |
| Plotted candle equals curated source | Latest candle per combination read from the tooltip and compared with the Parquet rows (latest write): BTCUSDT 4h 2026-12-04 16:00, BTCUSDT 1d 2026-12-04, ETHUSDT 4h 2026-12-04 16:00, ETHUSDT 1d 2026-12-04: all exact matches. Conflict-resolved candles BTCUSDT 1d 2026-05-10 (close 82,210.07) and ETHUSDT 4h 2026-05-11 16:00 (close 2,340.43) match the resolved value | pass |
| Empty states | Missing series file → client "Serie no disponible" with reason; missing manifest → server "Serie no disponible" with export command | pass |
| Paper/live blocks and Stage 10 flag preserved | Sidebar chips and overview unchanged; "Paper y live siguen bloqueados" on the view; overview checks still pass | pass |
| Type check and production build | `npx tsc --noEmit`, `npm run build` | pass (10 static pages; `/history` dynamic) |
| Full browser suite | `qa/browser_check.py`, 127 checks (93 previous + 34 new), three consecutive runs, plus one run after the volume-colour fix | 127/127 each run |
| Review preview | Republished private artifact; pair and interval are pre-rendered views; chart, zoom and tooltip run live on the exported files; tooltip values match the prototype for all 4 combinations | pass |
