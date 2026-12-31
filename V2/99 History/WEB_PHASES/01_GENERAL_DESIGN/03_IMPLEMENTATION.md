# Phase 1 — Implementation

- Claude (Web), 2026-12-31.

## Start

| | |
| --- | --- |
| Open | Double click on `V2/10 Web/platform/START_V2.command` |
| Address | http://127.0.0.1:3001. V1 stays on 3000 |
| Close | Close its window |
| First time | Installs the exact versions of `package-lock.json` and builds. Afterwards it opens at once, and builds again only if the code changed |
| Runs of Build | It neither installs nor builds from 5 minutes before each run to 30 after. It says how long to wait |

From a terminal, inside `V2/10 Web/platform`: `npm ci`, `npm run build`, `npm run start`.

## Files

| Created | Content |
| --- | --- |
| `V2/10 Web/platform/` | The application. 40 files of code and settings, 30 of invented data (3.7 MB) and 2 of tests |
| `V2/99 History/WEB_PHASES/01_GENERAL_DESIGN/` | These four documents and 19 pictures |

| Modified | What |
| --- | --- |
| `V2/99 History/MASTER_STATUS.md` | Revision 0.71: the facts of V2.7 and nothing else. The 12 criteria stay as they were |
| `V2/99 History/V2_7_WEB.md` | Its status line and the gate of this authorization |
| `V2/99 History/V2_DECISION_LOG.md` | One row |
| `V2/STATUS_BOARD.html` | Made again by its generator |

Not touched: V1, Build, its engine and its schedule, the rule, SHARED_48H, tools, the database.

## Packages

Fixed versions, from the public registry: next, react, react-dom, echarts, lucide-react, clsx, @fontsource-variable/inter; and for building, tailwindcss, @tailwindcss/postcss, postcss, typescript and types. None of a database or an exchange. `npm audit` of production: 0 vulnerabilities.
