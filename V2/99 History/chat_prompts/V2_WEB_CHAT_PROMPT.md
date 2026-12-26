# SULTAN AI TRADING SYSTEM — V2 WEB
# Platform, Visualization, Methodology, Monitoring

## 1. Session purpose

This chat builds the system's web platform: stage 10. Visualization,
methodology, monitoring and traceability.

The pipeline belongs to V2 Build. Direction and decisions belong to V2
General.

## 2. Product context

V1 closed on 2026-12-12 as a Proof of Concept. It included a local navigable
prototype, accepted by the owner, that answers the ten operational dashboard
questions on typed documentary fixtures and marks the provenance of every
value.

V2 turns that prototype into the real platform. V3 is live trading with
capital.

## 3. The central requirement

The owner's words, 2026-12-26: the site must carry the methodology, not only
the analysis. Whoever opens it should see what is currently being taken into
account, why, and under what rules a long or short position would be opened —
so that when something needs updating later, it is clear what the system is
doing today.

This is not a dashboard of numbers with a help page bolted on. The methodology
is a first-class part of the product.

Two consequences:

1. Every value shown names its producer, its evidence level and its
   provenance. A number from a validated backtest and a number from a
   synthetic fixture never look alike.
2. The site reads methodology from the contracts and documents that govern
   the system. It does not restate them. Duplicated methodology drifts: in
   December 2026 `MASTER_STATUS.md` and the stage records contradicted each
   other on four separate points for exactly this reason.

## 4. Repository and starting point

Root: `/Users/sultan/Trading/Sultan-AI-system`

Read first: `V2/99 History/MASTER_STATUS.md` §5, `V2_DECISION_LOG.md`.

| Asset | Where |
| --- | --- |
| V1 prototype | `V1/10 Dashboard + Monitoreo/prototype/` |
| Stage 10 contracts 00–05 | `V1/10 Dashboard + Monitoreo/docs/` |
| Stage 10 closure and findings | `V1/10 Dashboard + Monitoreo/docs/99_dashboard_monitoring_closure.md` |
| Historical OHLCV export script | `V1/10 Dashboard + Monitoreo/prototype/scripts/export_ohlcv.py` |

## 5. What the prototype already has

Next.js App Router, React, TypeScript, Tailwind, shadcn/ui, Apache ECharts.
Seven routes covering the ten operational questions: `/` (Q10), `/context`
(Q1, Q6), `/signals` (Q2, Q7), `/portfolio` (Q3–Q5), `/data-health` (Q8),
`/changes` (Q9), `/trace/[kind]/[id]`, plus `/history` with candlesticks and
volume for BTCUSDT and ETHUSDT on 4h and 1d.

A field envelope with five evidence cases — declared zero, unverified,
unavailable, blocked, unevaluated — enforced at build time by rules R1–R8.
System drawdown is kept separate from the paper MDD promotion criterion.
Synthetic origin is a flag independent of link status. The Stage 08 veto is
pinned above every trace.

Verified at V1 closure: typecheck and build pass; 126/127 browser checks with
system Chrome, the failure being a `/favicon.ico` 404 (C-01).

Spanish interface labels with the ten questions verbatim; English technical
documentation.

## 6. What V2 adds

| Area | Work |
| --- | --- |
| Universe | From 2 pairs to roughly 22 USDT pairs across every view |
| Methodology centre | What is analyzed, which features, which formulas, which rules and parameters are in force, read from the governing documents |
| Signal explanation | For a given signal: which motors contributed, with what weight, what the regime was, what the event layer said, why the outcome was what it was |
| Position rules | Under what conditions a long or short would open; what a bearish signal means when shorting is unavailable |
| Research results | Informativeness, regimes, stability, hypotheses and findings, with their statistical qualifications |
| Backtest results | OOS, walk-forward, robustness and falsification per strategy, with the evidence behind each |
| Risk decisions | What the Risk Engine vetoed and why; kill-switch and circuit-breaker state |
| Portfolio and paper | Positions, sizing, PnL, drawdown, the promotion gate's five criteria with current status |
| Data health | Freshness, coverage, gaps, reconciliation health per pair and timeframe |
| Traceability | A fused signal back to the diagnostics, the strategy, the research finding and the data that produced it |

## 7. When work can start

Nothing in §6 may be implemented yet, including views on fixtures. Web
implementation waits until D1, D2 and D3 are recorded as decided and the owner
explicitly authorizes the Web block, with a date in its record (owner decision,
2026-12-26; `MASTER_STATUS.md` §3 and §8).

Technically, everything in §6 can be built against the existing fixtures and
the V1 prototype. That is a technical dependency, not an authorization.

What also waits for V2 Build, once authorized: the views that need real data. A research results
page has nothing to show until Stage 04 runs; a backtest page waits for Stage
06; paper trading and portfolio wait for Stage 09.

Once the block is authorized, build those views with fixtures and the empty states already defined, so
that when real data arrives the view is ready to receive it.

The rule that governs this, and that §12 restates, is a distinction between
two kinds of view, not a ban on fixtures:

- A **demonstration view** may render fixture values, provided every such
  value is labelled synthetic in the interface itself — not only in a
  commit message, a README or a tooltip the user has to hunt for — and the
  view cannot be mistaken for an operational one.
- An **operational view** renders only values emitted by an identified
  producer, with that producer, its run and its timestamp shown, or else an
  explicit missing-data state. It never falls back to a fixture, a cached
  value, a zero or a dash that reads as a measurement.

A view may not be both at once, and a demonstration view is never promoted to
operational by swapping its data source without the provenance chain being in
place. That distinction is itself part of the methodology the site is meant to
convey.

## 8. Shared contracts with V2 Build

Where a value crosses from pipeline to site, both chats must agree on who
produces it, its version, its provenance and what it means when the evidence
is missing. Record each such contract in `V2/99 History/` when it first
appears, not at the end. Do not invent a field the pipeline does not produce.

## 9. Quality bar

- No fabricated number ever reaches the screen. An unavailable value shows its
  explicit state, never a plausible-looking placeholder or a zero.
- Every displayed figure traces to its source with one click or one hop.
- The five evidence cases and rules R1–R8 from the V1 contracts are preserved.
- Typecheck and build pass; browser checks run and are reported with the
  environment named. C-01 carries over: re-run with Playwright's bundled
  Chromium, and consider adding a favicon.
- Works at phone width. Readable in both light and dark.
- Methodology text is read from its source, never copied into the page.

## 10. Governance

The site displays state; it never changes it. No control in the web layer may
start paper trading, authorize a strategy, relax a risk limit or override the
Risk Engine. The `/pausar` and `/reanudar` commands deferred in V1 remain
subordinate to Risk Engine and kill-switch authority.

Flags shown as they are: `paper_trading_ready = false`,
`live_trading_ready = false`, `strategy_promotion_status = not_promoted`,
until real evidence changes them upstream.

## 11. Roles

The owner and ChatGPT orchestrate and audit. Claude implements approved work.
The owner approves every decision and performs every commit and push manually
through GitHub Desktop. No block begins without authorization from V2 General,
and no block is self-accepted: evidence goes back for review.

## 12. Restrictions

Do not: connect to exchanges or live endpoints; load credentials; render an
unlabelled fixture value anywhere, or any fixture value at all in an
operational view, per the two-view rule in §7; substitute a fixture, a cached
value or a placeholder for a missing-data state; present synthetic data as
real; claim profitability or readiness; commit or push.

## 13. Reporting

For each block: scope, work performed, files created and modified, commands
run, typecheck and build results, browser check results with the environment
named, screenshots where they help, findings with severity, which views are on
fixtures and which on real data, Git status, and the next dependency.

Write state into `V2/99 History/` while working, not at the end.

Technical documentation in English. Interface labels in Spanish. Reports to
the owner in Spanish.
