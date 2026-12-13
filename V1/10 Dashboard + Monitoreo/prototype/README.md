# Stage 10 — Dashboard prototype (V1, non-operational)

Local, navigable design reference for the future SULTAN dashboard. It answers
the layout and navigation question for the ten Blueprint operational
questions. It does **not** monitor anything.

- No connection to market feeds, databases, brokers, exchanges, FastAPI or
  monitoring services. The browser only talks to the local Next.js server.
- Governance and evidence data come from typed local fixtures in `src/fixtures/`.
  Each value cites its owning artifact in the repository.
- Historical prices come from an offline export of Stage 02 curated Parquet
  (`scripts/export_ohlcv.py`), served by the local server from `public/data/ohlcv/`.
- `stage_10_operational_start_allowed = false` is preserved. Not deployed, not published.

Contracts: `../docs/00_…` through `../docs/05_quality_gates.md`.

## Requirements

- Node.js 20.9 or later (verified with Node 22.23.5, npm 10.9.9).
- For the historical price export only: Python 3 with `pandas` and `pyarrow`.

## Setup and launch (clean checkout)

Paths updated 2026-12-12 for the V1 archive layout (stage folders under `V1/`).

1. Export the local historical prices (offline; reads Stage 02 curated Parquet, writes JSON into `public/data/ohlcv/`). Run from the **repository root**:

   ```bash
   cd /Users/sultan/Trading/Sultan-AI-system
   python3 -m venv /tmp/sultan-export-venv
   /tmp/sultan-export-venv/bin/pip install pandas pyarrow
   /tmp/sultan-export-venv/bin/python "V1/10 Dashboard + Monitoreo/prototype/scripts/export_ohlcv.py"
   ```

   `--report-only` prints coverage, duplicates, conflicts and gaps without writing anything.
   The export is git-ignored (derived market data). Without it, "Precios históricos"
   shows an explicit empty state; every other screen works.

2. Build and start the prototype:

   ```bash
   cd "/Users/sultan/Trading/Sultan-AI-system/V1/10 Dashboard + Monitoreo/prototype"
   npm ci
   npm run build
   npm run start
   ```

Open http://localhost:3000

For development with hot reload, use `npm run dev` instead of `build` + `start`.
The npm scripts set `NEXT_TELEMETRY_DISABLED=1`.

`npm ci` installs exactly what `package-lock.json` pins. No dependency runs an
install script.

## Fixture provenance

| File | Content | Main sources |
|---|---|---|
| `src/fixtures/questions.ts` | Ten questions, verbatim Spanish | Blueprint DOCX §8 |
| `src/fixtures/governance.ts` | Paper and live blockers, evidence maturity, declared zeros, paper promotion criteria | `09 Paper Trading/docs/99_paper_trading_closure.md` L99–137; Investment Memo §7.2 |
| `src/fixtures/producers.ts` | Producers and V1 states for Q1, Q2, Q6, Q7 | Stage 04, 06, 07, 08 contracts |
| `src/fixtures/portfolio.ts` | Q3–Q5 measurements (unavailable) and documented limits | Investment Memo §5.1, §5.2; Blueprint §8 Q5 |
| `src/fixtures/data-health.ts` | Q8 producers, intended fields, unverified feed status, historical log observation | `02 Data Platform/sql/002_operational_views.sql`; log folder listing during 10.C |
| `src/fixtures/changes.ts` | Q9 snapshots and deltas (unavailable) | Stage 07, 08, 09 contracts |
| `public/data/ohlcv/*.json` (generated, git-ignored) | Historical OHLCV for "Precios históricos" | `data/curated/ohlcv/` via `scripts/export_ohlcv.py` |
| `src/fixtures/trace.ts` | Documentary trace example with synthetic origin | `99 History/MASTER_STATUS.md` §8 L222–239; link fields in 06/07/08 source |

The trace example is the 2026-12-01 06 → 07 → 08 contract check. Its
artifacts were ephemeral and built from synthetic fixtures. Only the IDs and
statuses cited in MASTER_STATUS are shown as identifiers; everything else is a
visible gap.

Evidence rules R1–R8 (`src/lib/evidence.ts`) run when each fixture module
loads, so a fixture that turns a missing value into a number fails `npm run build`.

## Walkthrough

**Resumen (`/`).** The first screen states that paper and live are both
blocked, shows the red traffic light, and lists each blocker with its owning
authority. Open "Detalle y fuente" on any row to see the raw upstream value,
origin, availability, evaluation and source path. Below: evidence maturity
(`framework_only`, `confidence_score` unavailable), where to start an
investigation, what evidence exists, and the paper promotion panel. That panel
shows five documented rules, each "No evaluado", plus the declared zeros
`paper_trade_count = 0` and 0 weeks.

![Resumen](screenshots/overview.png)

**Explorador de trazas** (`/trace/risk-handoff/risk-handoff-package-72f4d1ee28e33fee`).
The Stage 08 blocked decision and its owner stay pinned above the chain. Click
any of the six nodes (snapshot, Motor B diagnostic, Stage 07 normalization,
signal and risk handoff, risk decision, execution) to see its producer,
identifier or "no registrado", version metadata, decision reason and gap. The
URL keeps the selection (`?nodo=`), so back/forward and direct links work.
Edges show the verified link fields. Historical replay is marked unavailable,
with what V2 would need.

![Explorador de trazas](screenshots/trace-explorer.png)

**Precios históricos** (`/history?par=BTCUSDT&intervalo=4h`). "Datos históricos
locales": candlesticks and volume on one UTC time axis, pair selector
(BTCUSDT, ETHUSDT) and interval selector (4h, 1d) built from the export manifest,
tooltip with UTC time, open, high, low, close and volume, wheel zoom and a range
slider. Source, coverage, last available candle, duplicates and gaps are listed
under the chart. Gaps stay as empty slots with an amber band; no candle is
invented. It is read-only and does not answer any of the ten questions in real time.

![Precios históricos](screenshots/history.png)

Other screens: `/context` (Q1, Q6), `/signals` (Q2, Q7), `/portfolio` (Q3–Q5,
with the PnL period selector `?periodo=dia|semana|mes`), `/data-health` (Q8),
`/changes` (Q9).

## Visual language

| Badge | Meaning |
|---|---|
| Bloqueado | Capability blocked by an upstream authority |
| No evaluado | Criterion never evaluated (an upstream `false` is not a failure) |
| No verificado | Current state not measured |
| No disponible | Data does not exist |
| Cero declarado | Zero declared by an owner, not measured |
| Regla documentada | Threshold or limit from the mandate; never a measurement |
| Origen sintético | Synthetic origin; independent of link status |

Every badge has text and an icon, so colour never carries meaning on its own.

## Project layout

```
src/app/            routes (App Router)
src/components/     shared display components; ui/ holds shadcn/ui-style primitives
src/fixtures/       typed local fixtures with sources
src/lib/ohlcv.ts    manifest reader for the historical export
scripts/export_ohlcv.py  offline Stage 02 Parquet → JSON export
src/lib/evidence.ts field envelope, display kinds, validity rules
screenshots/        overview and trace explorer captures
qa/browser_check.py Playwright route and interaction checks used in 10.C
```

Re-run the browser checks against a running server (requires Python Playwright with Chromium):

```bash
python3 -I qa/browser_check.py http://localhost:3000 /tmp/stage10-qa
```
