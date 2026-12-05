"""Stage 10.C browser verification for the local prototype (Playwright, Chromium).

Usage: python3 -I browser_check.py <base_url> <screenshot_dir>
"""
import json
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = sys.argv[1].rstrip("/")
SHOTS = Path(sys.argv[2])
SHOTS.mkdir(parents=True, exist_ok=True)

TRACE = "/trace/risk-handoff/risk-handoff-package-72f4d1ee28e33fee"
ROUTES = ["/", "/context", "/history", "/signals", "/portfolio", "/data-health", "/changes", TRACE]
VIEWPORTS = {"desktop": (1440, 900), "mobile": (390, 844)}

results = []
external_requests = []
console_errors = []


def check(name, ok, detail=""):
    results.append({"check": name, "ok": bool(ok), "detail": detail})


with sync_playwright() as p:
    browser = p.chromium.launch()
    for vp_name, (w, h) in VIEWPORTS.items():
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1 if vp_name == "desktop" else 2)
        page = ctx.new_page()
        page.on("request", lambda r: external_requests.append(r.url) if not r.url.startswith(BASE) and not r.url.startswith("data:") else None)
        page.on("console", lambda m: console_errors.append(f"{m.type}: {m.text}") if m.type == "error" else None)
        questions = set()
        for route in ROUTES:
            resp = page.goto(BASE + route, wait_until="networkidle")
            check(f"[{vp_name}] {route} status 200", resp and resp.status == 200, str(resp.status if resp else None))
            overflow = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            check(f"[{vp_name}] {route} no horizontal overflow", overflow <= 0, f"overflow={overflow}px")
            active = page.locator('nav a[aria-current="page"]').all_inner_texts()
            check(f"[{vp_name}] {route} one active nav item", len(active) == 1, " | ".join(a.replace("\n", " ") for a in active))
            for q in page.locator("[data-question]").evaluate_all("els => els.map(e => e.dataset.question)"):
                questions.add(int(q))
            measured = page.locator('[data-chart="measured"]').count()
            check(f"[{vp_name}] {route} no measured chart rendered", measured == 0, f"measured={measured}")
            page.screenshot(path=str(SHOTS / f"_qa_{vp_name}_{route.strip('/').split('/')[0] or 'overview'}.png"), full_page=False)
        check(f"[{vp_name}] 10/10 questions present", questions == set(range(1, 11)), str(sorted(questions)))

        if vp_name == "desktop":

            # Precios historicos: selectors, chart, volume, coverage, tooltip
            combos = {}
            page.goto(BASE + "/history", wait_until="networkidle")
            check("history: label Datos historicos locales", page.locator('[data-label="datos-historicos-locales"]').count() == 1, "")
            check("history: default selection BTCUSDT_1d", page.locator("[data-selection]").get_attribute("data-selection") == "BTCUSDT_1d", "")
            pairs = page.locator('[data-selector="par"] [role=tab]').all_inner_texts()
            check("history: pair selector BTCUSDT, ETHUSDT", pairs == ["BTCUSDT", "ETHUSDT"], str(pairs))
            for pair in ["BTCUSDT", "ETHUSDT"]:
                for tf in ["4h", "1d"]:
                    page.locator(f'[data-selector="par"] [role=tab]:text-is("{pair}")').click()
                    page.wait_for_url(f"**par={pair}**")
                    page.locator(f'[data-selector="intervalo"] [role=tab]:text-is("{tf}")').click()
                    page.wait_for_url(f"**intervalo={tf}**")
                    page.wait_for_selector(f'[data-selection="{pair}_{tf}"]', timeout=5000)
                    page.wait_for_selector(f'[data-chart="ohlcv"][data-series="{pair}_{tf}"]', timeout=15000)
                    page.wait_for_timeout(600)
                    ints = page.locator('[data-selector="intervalo"] [role=tab]').all_inner_texts()
                    cov = page.locator("[data-coverage]").get_attribute("data-coverage")
                    cov_text = page.locator("[data-coverage]").inner_text()
                    canvas = page.locator(f'[data-series="{pair}_{tf}"] canvas').count()
                    check(f"history: {pair} {tf} chart, coverage and selection agree", cov == f"{pair}_{tf}" and canvas >= 1, f"cov={cov} canvas={canvas}")
                    check(f"history: {pair} intervals 4h,1d", ints == ["4h", "1d"], str(ints))
                    check(f"history: {pair} {tf} coverage shows source path", f"data/curated/ohlcv/{pair}/{tf}/" in cov_text, "")
                    gaps = page.locator("[data-gaps]").get_attribute("data-gaps") if page.locator("[data-gaps]").count() else "0"
                    check(f"history: {pair} {tf} gap list", gaps == ("8" if tf == "4h" else "0"), gaps)
                    # tooltip on the most recent candle (right edge of the price grid)
                    box = page.locator(f'[data-series="{pair}_{tf}"]').bounding_box()
                    page.mouse.move(box["x"] + box["width"] - 27, box["y"] + box["height"] * 0.35)
                    page.wait_for_timeout(400)
                    tip = page.evaluate("""() => { const t=[...document.querySelectorAll('div')].filter(d=>d.style && d.style.position==='absolute' && /Apertura:/.test(d.innerText)); return t.length? t[t.length-1].innerText : '' }""")
                    combos[f"{pair}_{tf}"] = tip
                    check(f"history: {pair} {tf} tooltip has UTC + OHLCV", all(k in tip for k in ["UTC", "Apertura:", "Máximo:", "Mínimo:", "Cierre:", "Volumen:"]), tip.replace(chr(10), " | "))
            page.goto(BASE + "/history?par=ETHUSDT&intervalo=4h", wait_until="networkidle")
            check("history: direct link ETHUSDT_4h", page.locator("[data-selection]").get_attribute("data-selection") == "ETHUSDT_4h", "")
            page.wait_for_selector('[data-chart="ohlcv"]', timeout=15000)
            page.screenshot(path=str(SHOTS / "history.png"), full_page=False)
            page.go_back()
            page.wait_for_selector('[data-selection="ETHUSDT_1d"]', timeout=5000)
            check("history: back navigation returns to previous selection", page.locator("[data-selection]").get_attribute("data-selection") == "ETHUSDT_1d", page.url)
            page.goto(BASE + "/history?par=XRPUSDT&intervalo=15m", wait_until="networkidle")
            check("history: unknown pair/interval falls back to verified", page.locator("[data-selection]").get_attribute("data-selection") == "BTCUSDT_1d", "")
            Path(SHOTS / "_qa_tooltips.json").write_text(json.dumps(combos, indent=2, ensure_ascii=False))
            # Evidence cases on the overview
            page.goto(BASE + "/", wait_until="networkidle")
            kinds = page.locator("[data-kind]").evaluate_all("els => els.map(e => [e.dataset.field, e.dataset.kind])")
            kd = dict(kinds)
            check("overview: paper_trade_count is declared_zero", kd.get("paper_trade_count") == "declared_zero", kd.get("paper_trade_count"))
            check("overview: paper_trading_ready is blocked", kd.get("paper_trading_ready") == "blocked", kd.get("paper_trading_ready"))
            check("overview: live_trading_ready is blocked", kd.get("live_trading_ready") == "blocked", kd.get("live_trading_ready"))
            check("overview: confidence_score is unavailable", kd.get("confidence_score") == "unavailable", kd.get("confidence_score"))
            crit = page.locator('[data-criterion="paper_mdd_lt_15"] [data-state]').evaluate_all("els => els.map(e => e.dataset.state)")
            check("overview: paper MDD criterion rule + not_evaluated", crit == ["rule", "not_evaluated"], str(crit))
            check("overview: both modes visible in first viewport",
                  page.locator('[data-mode="paper"]').bounding_box()["y"] < 900 and page.locator('[data-mode="live"]').bounding_box()["y"] < 900, "")
            check("overview: semaforo rojo", page.locator('[data-semaforo="rojo"]').count() == 1, "")
            page.screenshot(path=str(SHOTS / "overview.png"), full_page=False)

            page.goto(BASE + "/data-health", wait_until="networkidle")
            k = page.locator('[data-field="binance_btcusdt_1d_last_success"]').get_attribute("data-kind")
            check("data-health: feed last success is unverified", k == "unverified", k)

            page.goto(BASE + "/portfolio", wait_until="networkidle")
            k = page.locator('[data-field="current_drawdown_pct"]').get_attribute("data-kind")
            check("portfolio: current drawdown unavailable", k == "unavailable", k)
            k = page.locator('[data-field="system_dd_limit"]').get_attribute("data-kind")
            check("portfolio: 20% system limit is a rule", k == "rule", k)
            k = page.locator('[data-field="system_dd_warning"]').get_attribute("data-kind")
            check("portfolio: 10% warning is a rule", k == "rule", k)
            k = page.locator('[data-field="var_estimate"]').get_attribute("data-kind")
            check("portfolio: VaR unavailable", k == "unavailable", k)

            # PnL selector, history
            check("pnl: default period dia", page.locator("[data-period]").get_attribute("data-period") == "dia", "")
            page.get_by_role("tab", name="Esta semana").click()
            page.wait_for_url("**periodo=semana**")
            page.wait_for_selector('[data-period="semana"]', timeout=5000)
            check("pnl: click semana", page.locator("[data-period]").get_attribute("data-period") == "semana", page.url)
            check("pnl: week fields unavailable", page.locator('[data-field="pnl_semana_total"]').get_attribute("data-kind") == "unavailable", "")
            page.get_by_role("tab", name="Este mes").click()
            page.wait_for_url("**periodo=mes**")
            page.wait_for_selector('[data-period="mes"]', timeout=5000)
            check("pnl: click mes", page.locator("[data-period]").get_attribute("data-period") == "mes", page.url)
            page.go_back()
            page.wait_for_url("**periodo=semana**")
            page.wait_for_selector('[data-period="semana"]', timeout=5000)
            check("pnl: back returns to semana", page.locator("[data-period]").get_attribute("data-period") == "semana", page.url)
            page.go_forward()
            page.wait_for_url("**periodo=mes**")
            page.wait_for_selector('[data-period="mes"]', timeout=5000)
            check("pnl: forward returns to mes", page.locator("[data-period]").get_attribute("data-period") == "mes", page.url)
            page.goto(BASE + "/portfolio?periodo=mes", wait_until="networkidle")
            check("pnl: direct link periodo=mes", page.locator("[data-period]").get_attribute("data-period") == "mes", "")

            # Trace explorer
            page.goto(BASE + TRACE, wait_until="networkidle")
            check("trace: veto header pinned and present", page.locator('[data-veto="pinned"]').count() == 1, "")
            check("trace: default node", page.locator("[data-selected-node]").get_attribute("data-selected-node") == "signal-risk-handoff", "")
            page.screenshot(path=str(SHOTS / "trace-explorer.png"), full_page=False)
            page.locator('[data-node="snapshot"]').click()
            page.wait_for_url("**nodo=snapshot**")
            page.wait_for_selector('[data-selected-node="snapshot"]', timeout=5000)
            check("trace: select snapshot", page.locator("[data-selected-node]").get_attribute("data-selected-node") == "snapshot", page.url)
            gap = page.locator("[data-selected-node]").inner_text()
            check("trace: snapshot gap visible", "not_persisted:value_not_recorded" in gap, "")
            page.locator('[data-node="execution"]').click()
            page.wait_for_url("**nodo=execution**")
            page.wait_for_selector('[data-selected-node="execution"]', timeout=5000)
            sel = page.locator("[data-selected-node]")
            check("trace: execution terminal not_produced", sel.locator('[data-link-status="not_produced"]').count() >= 1, "")
            page.go_back()
            page.wait_for_url("**nodo=snapshot**")
            page.wait_for_selector('[data-selected-node="snapshot"]', timeout=5000)
            check("trace: back returns to snapshot", page.locator("[data-selected-node]").get_attribute("data-selected-node") == "snapshot", page.url)
            statuses = set(page.locator("[data-node] [data-link-status]").evaluate_all("els => els.map(e => e.dataset.linkStatus)"))
            check("trace: rendered node statuses are evidenced ones only", statuses <= {"not_persisted", "not_produced"}, str(statuses))
            synth = page.locator('[data-node] [data-state="synthetic"]').count()
            check("trace: synthetic badge separate from link status", synth >= 5, f"synthetic badges={synth}")
            hrefs = page.locator("[data-selected-node] a").count()
            check("trace: no clickable artifact IDs in detail", hrefs == 0, f"links={hrefs}")
            page.goto(BASE + TRACE + "?nodo=risk-decision", wait_until="networkidle")
            check("trace: direct link nodo=risk-decision", page.locator("[data-selected-node]").get_attribute("data-selected-node") == "risk-decision", "")
            reason = page.locator("[data-selected-node]").inner_text()
            check("trace: decision reason shown", "risk_decision_status" in reason and "blocked" in reason, "")
            page.goto(BASE + "/trace/risk-handoff/unknown-id", wait_until="networkidle")
            check("trace: unknown id shows not documented", "Traza no documentada" in page.content(), "")

            # Nav link to trace from signals
            page.goto(BASE + "/signals", wait_until="networkidle")
            page.get_by_role("link", name="Abrir el ejemplo documental de traza (origen sintético)").click()
            page.wait_for_url("**/trace/**")
            check("signals: trace example link works", "/trace/risk-handoff/" in page.url, page.url)
            page.go_back()
            page.wait_for_url(BASE + "/signals")
            check("signals: back to signals", page.url.endswith("/signals"), page.url)

        if vp_name == "mobile":
            page.goto(BASE + "/", wait_until="networkidle")
            page.screenshot(path=str(SHOTS / "_qa_mobile_overview_full.png"), full_page=True)
            page.goto(BASE + TRACE, wait_until="networkidle")
            page.screenshot(path=str(SHOTS / "_qa_mobile_trace_full.png"), full_page=True)
        ctx.close()
    browser.close()

check("browser made no requests outside the local server", len(external_requests) == 0, json.dumps(sorted(set(external_requests))[:10]))
check("no console errors", len(console_errors) == 0, json.dumps(console_errors[:5]))

passed = sum(r["ok"] for r in results)
for r in results:
    print(("PASS " if r["ok"] else "FAIL ") + r["check"] + (f"  ({r['detail']})" if r["detail"] and not r["ok"] else ""))
print(f"\n{passed}/{len(results)} checks passed")
Path(SHOTS / "_qa_results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False))
