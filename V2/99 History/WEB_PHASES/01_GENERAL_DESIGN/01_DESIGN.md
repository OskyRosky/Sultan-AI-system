# Phase 1 — General design

- Claude (Web), 2026-12-31. Authorized by the owner the same day. **Not audited.** Scope and official criteria: [V2_7_WEB.md](../../V2_7_WEB.md).
- Pictures with invented data, except those called `operational`.

## The five sections

| Section | What it shows | Pictures |
| --- | --- | --- |
| General | Indicators, map of the 29 assets by change in 24 hours, condition of the market, signals of five days. Fear & Greed, positions and Profit & Loss: not available | [dark](screenshots/1_general_dark.jpg), [light](screenshots/1_general_light.jpg), [phone](screenshots/1_general_phone.jpg), [wide](screenshots/1_general_wide.jpg), [operational](screenshots/1_general_operational.jpg) |
| Precios históricos | Candles, volume with its mean, range, zoom, coverage, gaps and hour of the last candle | [dark](screenshots/2_precios_dark.jpg), [light](screenshots/2_precios_light.jpg), [phone](screenshots/2_precios_phone.jpg) |
| Señales y motores | The same chart with signals, zones and condition of each candle, in layers that can be hidden. Beside it, why the signal was issued, in four steps | [dark](screenshots/3_senales_dark.jpg), [light](screenshots/3_senales_light.jpg), [phone](screenshots/3_senales_phone.jpg), [operational](screenshots/3_senales_operational.jpg) |
| Salud del sistema | Sources, the 58 series at a look, runs of 14 days, incidents, coverage | [dark](screenshots/4_salud_dark.jpg), [light](screenshots/4_salud_light.jpg), [phone](screenshots/4_salud_phone.jpg) |
| Metodología | The rule in five drawn steps, on both sides, beside its official text; what is built, what is pending, what is out of scope, and the documents | [dark](screenshots/5_metodologia_dark.jpg), [light](screenshots/5_metodologia_light.jpg), [phone](screenshots/5_metodologia_phone.jpg) |

## What was decided

| Matter | Decision |
| --- | --- |
| Identity | V1's graphite and left menu, retained. Dark first, and light |
| Colour | Green and red only for the market. Blue for what can be pressed. Violet only for "synthetic". Never colour alone: there is always a word or a shape |
| Text | 15 px, and never below 11.5 on an axis. Every text colour of the palette, at 4.5:1 or more on its background, in both modes |
| Centre | The chart. The explanation, beside it on a computer and below on the phone |
| Two views | **Demostración**, always with the band DATOS SINTÉTICOS. **Operacional**, without a single figure until a real source is authorized. Each answer says of which it is |
| Missing | "No disponible" with its reason. Never a zero |
| State and verification | Always two labels, in words |

## Differences with V2_7_WEB.md, for the owner and the auditor

| Matter | The document | Phase 1 | Why |
| --- | --- | --- | --- |
| Signals on the chart | Of 2026, none while it is reserved, not even the current one | Drawn, only in the demonstration | They are invented and reveal nothing. **In the operational view the document rules:** `on_chart` arrives with each signal, and the page of the real data will have to obey it |
| Pages | Market, Asset, Signal, Signals, Methodology, Results, Data | Five sections, as the owner asked on 2026-12-31 | Market is in General; Asset, in Precios and Señales; Signal and Signals, in Señales; Data, in Salud; Results, in Metodología, empty |
| Condition of each past candle | Not in the functions of the web | Drawn as a strip under the chart | It asks for one more function of the database. To be decided before the real data |
| Fear & Greed, positions, Profit & Loss | Out of scope | Places without data | Asked by the owner |
