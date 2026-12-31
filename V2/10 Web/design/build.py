"""V2.7, step 2: two designs of Market and Asset, as pictures. INVENTED DATA, from data.json. They are pictures and not the pages.

  python3 -B build.py      writes pictures/*.png. Needs Playwright with its own Chromium, and nothing of the internet
The words of the rule are read from V2_D2_RULE_1_0.md: they are not written here.
"""
import hashlib
import html
import json
import math
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
RULE = HERE.parents[1] / "99 History/V2_D2_RULE_1_0.md"
DATA = json.loads((HERE / "data.json").read_text(encoding="utf-8"))
if DATA.get("invented") is not True:
    sys.exit("only invented data can be drawn here")
MONTHS = "ene feb mar abr may jun jul ago sep oct nov dic".split()
CONDITION = {"rising": "Al alza", "falling": "A la baja", "ranging": "Lateral", "indeterminate": "Indeterminada"}
SIDE = {"bullish": "Alcista", "bearish": "Bajista"}
STATE = {"issued": "Emitida", "silenced": "Silenciada", "withdrawn": "Retirada", "not verified now": "Registrada, sin confirmar"}
VERIFIED = {"verified": "Verificada", "verified in part": "Verificada en parte", "not verified now": "No verificada ahora"}
CONTEXT = {"agree": "de acuerdo", "disagree": "en desacuerdo", "no daily direction": "sin dirección diaria", "unavailable": "no disponible"}
NOTHING = "Sin señal confirmada nueva en esta vela"
e = html.escape


def t(x):
    return datetime.fromisoformat(x.replace("Z", "+00:00"))


def when(x, utc=False):
    c = t(x) - timedelta(hours=6)
    return f"{c.day} {MONTHS[c.month - 1]}, {c:%H:%M}" + (f" Costa Rica ({t(x).day} {MONTHS[t(x).month - 1]}, {t(x):%H:%M} UTC)" if utc else "")


def price(x):
    """The rounding of the contract: two decimals from 1,000 on, five significant figures below."""
    if x is None:
        return ""
    if abs(x) >= 1000:
        return f"{x:,.2f}"
    return f"{x:.{max(0, 4 - math.floor(math.log10(abs(x))))}f}"


def times(x):
    """Cut and never rounded up: 1.499 must not be read as 1.50, which is the limit of the rule."""
    return "" if x is None else f"{math.floor(x * 100) / 100:.2f}"


def amount(x):
    for n, word in ((1e12, "billones"), (1e6, "millones"), (1e3, "mil")):
        if x >= n:
            return f"{x / n:,.1f} {word}"
    return f"{x:,.1f}"


def rule():
    text = RULE.read_text(encoding="utf-8")
    body = text.split("\n---\n", 1)[1].lstrip("\n")
    said = re.search(r"Fingerprint \(SHA-256\) of the copy: `([0-9a-f]{64})`", text)[1]
    rows = dict(re.findall(r"^\| (Reaction|High volume|Invalidation, target|Zone|Allowed) \| (.*?) \|$", body, re.M))
    return said, hashlib.sha256(body.encode()).hexdigest() == said, rows


PRINT, SAME, WORDS = rule()
MARKET = {}
for r in DATA["market"]:
    MARKET.setdefault(r["pair"], {})[r["timeframe"]] = r
SIGNALS = DATA["signals"]
UP, DOWN = '<svg class="g" viewBox="0 0 12 12" aria-hidden="true"><path d="M6 1 11 10H1Z"/></svg>', '<svg class="g" viewBox="0 0 12 12" aria-hidden="true"><path d="M6 11 1 2h10Z" fill="none" stroke-width="1.8"/></svg>'
GLYPH = {"bullish": UP, "bearish": DOWN}
LINES = {"rising": "M1 11 11 3", "falling": "M1 3 11 11", "ranging": "M1 5H11M1 9H11", "indeterminate": "M1 7h2M5 7h2M9 7h2"}
mark = lambda c: f'<svg class="c" viewBox="0 0 12 14" aria-hidden="true"><path d="{LINES[c]}"/></svg>'  # noqa: E731
name = lambda p: p.removesuffix("USDT")  # noqa: E731


def tags(s, short=False):
    """State and verification: always two labels, always in words."""
    v = s["verification"]
    part = {"daily context": "falta el contexto diario", "volume": "falta el volumen diario"}
    doubt = ": " + ", ".join(part[x] for x in (s["doubt"] or "").split(",") if x in part) if v == "verified in part" and not short else ""
    return f'<span class="tag state">{STATE[s["state"]]}</span><span class="tag v{list(VERIFIED).index(v)}">{VERIFIED[v]}{doubt}</span>'


def last(pair, tf):
    """The last one that is not silenced: a silenced one does not count as a signal in force."""
    return next((s for s in SIGNALS if (s["pair"], s["timeframe"]) == (pair, tf) and s["state"] != "silenced"), None)


def data_words(r):
    """(short, long) of the state of the data; empty when it is current."""
    s = r["data_state"]
    n = r["behind"]
    if s == "waiting":
        return "En espera", f'Cerró una vela nueva el {when(r["last_closed_at"])} y aún no se ha leído. Lo que ves es de la anterior.'
    if s == "old":
        return "Datos viejos", f'Datos viejos: faltan {n} velas por leer. Lo que ves es del {when(r["closed_at"])}.'
    if s == "old, only its date":
        return "Datos viejos", f'Datos viejos: la última vela leída cerró el {when(r["closed_at"])}.'
    if s == "no definitive reading":
        why = {"second read": f'{r["waiting"]} vela espera su segunda lectura' if r["waiting"] == 1 else f'{r["waiting"]} velas esperan su segunda lectura', "structure": "la estructura no está calculada con las velas actuales", "signals": "las señales no están calculadas con las velas actuales", "clock": "el reloj no coincide con la última corrida"}[r["unread_reason"]]
        return "Sin lectura definitiva", f"Sin lectura definitiva: {why}."
    return "", ""


# ------------------------------------------------------------------ the chart
def chart(tf, n, w, h, right=74, future=11, size=12):
    """Candles, volume with its mean of 20, the gap, and the zones of the last closed candle, that begin where they were known and never before."""
    c = DATA["candles"][tf][-n:]
    step = 4 if tf == "4h" else 24
    r = MARKET["BTCUSDT"][tf]
    slot = lambda x: int((t(x) - t(c[0]["candle"])) / timedelta(hours=step))  # noqa: E731
    total = slot(c[-1]["candle"]) + 1
    dx = (w - right) / (total + future)
    top, body, vol = 26, h * 0.68, h * 0.18
    zones = [(k, r[f"{k}_low"], r[f"{k}_high"]) for k in ("support", "resistance") if r[f"{k}_low"] is not None]
    lo, hi = min([x["low"] for x in c] + [z[1] for z in zones]), max([x["high"] for x in c] + [z[2] for z in zones])
    y = lambda p: top + (hi - p) / (hi - lo) * (body - top)  # noqa: E731
    base, big = h - 24, max(max(x["volume"], x["volume_mean"] or 0) for x in c)
    v = lambda q: base - q / big * vol  # noqa: E731
    out = [f'<svg class="chart" viewBox="0 0 {w} {h}" role="img" aria-label="Velas de BTC, datos inventados">']
    for k in range(5):
        p = lo + (hi - lo) * (k + 0.5) / 5
        near = abs(y(p) - y(c[-1]["close"])) < 20
        out.append(f'<line class="grid" x1="0" x2="{w - right}" y1="{y(p):.1f}" y2="{y(p):.1f}"/>' + "" if near else f'<line class="grid" x1="0" x2="{w - right}" y1="{y(p):.1f}" y2="{y(p):.1f}"/><text class="axis" x="{w - right + 8}" y="{y(p) + 4:.1f}">{p:,.0f}</text>')
    now = (total) * dx
    for k, a, b in zones:
        word = "Soporte" if k == "support" else "Resistencia"
        out.append(f'<rect class="zone {k}" x="{now:.1f}" y="{y(b):.1f}" width="{w - right - now:.1f}" height="{max(3, y(a) - y(b)):.1f}"/><text class="zlabel" x="{w - right - 6}" y="{(y(b) - 6) if k == "resistance" else (y(a) + size + 3):.1f}" text-anchor="end">{word}</text>')
    out.append(f'<line class="now" x1="{now:.1f}" x2="{now:.1f}" y1="{top - 12}" y2="{base}"/>')
    days = None
    for x in c:
        i = slot(x["candle"])
        at, wide = i * dx + dx / 2, max(1.6, dx * 0.62)
        if x["missing_before"] and x is not c[0]:
            m = x["missing_before"]
            out.append(f'<rect class="gap" x="{(i - m) * dx:.1f}" y="{top - 12}" width="{m * dx:.1f}" height="{base - top + 12:.1f}"/><text class="gaplabel" x="{(i - m / 2) * dx:.1f}" y="{top - 16}" text-anchor="middle">Faltan {m} velas en Binance</text>')
        kind = "up" if x["close"] >= x["open"] else "down"
        a, b = y(max(x["open"], x["close"])), y(min(x["open"], x["close"]))
        out.append(f'<g class="{kind}"><path class="wick" d="M{at:.1f} {y(x["high"]):.1f}V{a:.1f}M{at:.1f} {b:.1f}V{y(x["low"]):.1f}"/><rect x="{at - wide / 2:.1f}" y="{a:.1f}" width="{wide:.1f}" height="{max(1, b - a):.1f}"/></g>'
                   f'<rect class="vol" x="{at - wide / 2:.1f}" y="{v(x["volume"]):.1f}" width="{wide:.1f}" height="{base - v(x["volume"]):.1f}"/>')
        local = t(x["candle"]) - timedelta(hours=6)
        key = (local.month, local.day)
        if key != days and (tf == "4h" and local.day % (3 if n > 60 else 2) == 0 and local.hour < 4 or tf == "1d" and local.day == 1):
            out.append(f'<text class="axis" x="{at:.1f}" y="{h - 6}" text-anchor="middle">{local.day} {MONTHS[local.month - 1]}</text>')
            days = key
    pieces, pen = [], False
    for x in c:                                                          # the mean is not joined over the gap
        if x["missing_before"] and x is not c[0] or x["volume_mean"] is None:
            pen = False
        if x["volume_mean"] is not None:
            pieces.append(f'{"L" if pen else "M"}{slot(x["candle"]) * dx + dx / 2:.1f} {v(x["volume_mean"]):.1f}')
            pen = True
    out.append(f'<path class="mean" d="{"".join(pieces)}"/><text class="axis" x="{w - right + 8}" y="{v(c[-1]["volume_mean"]) + 4:.1f}">Media 20</text>')
    close = c[-1]["close"]
    out.append(f'<g class="price"><line x1="{now:.1f}" x2="{w - right}" y1="{y(close):.1f}" y2="{y(close):.1f}"/><rect x="{w - right}" y="{y(close) - 11:.1f}" width="{right}" height="22"/><text x="{w - right + 8}" y="{y(close) + 4.5:.1f}">{close:,.0f}</text></g>')
    mid = (body + base - vol) / 2
    out.append(f'<text class="water" x="{(w - right) * 0.42:.0f}" y="{mid + 4:.0f}" text-anchor="middle">DATOS INVENTADOS</text></svg>')
    return "".join(out)


RESERVE = "Las señales pasadas de 2026 están reservadas hasta la apertura. Las de años anteriores se verán cuando la evaluación quede registrada."
NOT_DRAWN = "La señal vigente se explica aquí y no se dibuja en el gráfico mientras 2026 esté reservado."
BAND = '<div class="invented" role="note"><b>DATOS INVENTADOS</b><span>Propuesta de diseño. Ningún precio ni señal es real.</span></div>'
AT = when(DATA["status"]["at"], True)


def shell(css, content, title):
    fonts = "".join(f"@font-face{{font-family:'{n}';src:url('{(HERE / 'fonts' / f).as_uri()}') format('woff2');font-weight:{w};{x}}}" for n, f, w, x in (
        ("Archivo", "archivo-latin-wdth-normal.woff2", "100 900", "font-stretch:62% 125%"), ("Bricolage", "bricolage-grotesque-latin-wght-normal.woff2", "200 800", ""),
        ("Atkinson", "atkinson-hyperlegible-latin-400-normal.woff2", "400", ""), ("Atkinson", "atkinson-hyperlegible-latin-700-normal.woff2", "700", "")))
    return f'<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><style>{fonts}{COMMON}{css}</style></head><body>{BAND}{content}</body></html>'


COMMON = """*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);-webkit-font-smoothing:antialiased}h1,h2,h3,p,dl,dd,ul,ol{margin:0;padding:0}ul,ol{list-style:none}a{color:inherit}
.invented{position:sticky;top:0;z-index:5;display:flex;gap:14px;align-items:baseline;padding:7px 28px;background:var(--inv);color:var(--invink);font-size:14px}.invented b{letter-spacing:.02em}
svg.g{width:.72em;height:.72em;fill:currentColor;stroke:currentColor;margin-right:.35em}svg.c{width:.95em;height:1.1em;vertical-align:-.16em;margin-right:.5em;fill:none;stroke:currentColor;stroke-width:1.9;stroke-linecap:round}
.bullish{color:var(--up)}.bearish{color:var(--down)}.tag{display:inline-block;white-space:nowrap}
.chart{display:block;width:100%;height:auto}.chart text{font-family:inherit;font-variant-numeric:tabular-nums}.grid{stroke:var(--line);stroke-width:1}.axis{fill:var(--mut);font-size:12px}
.up rect{fill:var(--bg2);stroke:var(--up);stroke-width:1.4}.down rect{fill:var(--down);stroke:var(--down);stroke-width:1.4}.up .wick{stroke:var(--up);stroke-width:1.4}.down .wick{stroke:var(--down);stroke-width:1.4}
.vol{fill:var(--vol)}.mean{fill:none;stroke:var(--ink);stroke-width:1.6}.now{stroke:var(--ink);stroke-width:1;stroke-dasharray:2 4}
.zone{stroke-width:1.2}.zone.support{fill:var(--upsoft);stroke:var(--up)}.zone.resistance{fill:var(--downsoft);stroke:var(--down)}.zlabel{fill:var(--ink);font-size:12px;font-weight:600}
.gap{fill:url(#none);fill:var(--gap);stroke:var(--warn);stroke-width:1;stroke-dasharray:3 3}.gaplabel{fill:var(--warn);font-size:12px;font-weight:600}.water{fill:var(--mut);font-size:13px;font-weight:700;opacity:.75}
.price line{stroke:var(--ink);stroke-width:1}.price rect{fill:var(--ink)}.price text{fill:var(--bg2);font-size:12.5px;font-weight:700}.phone{display:none}
@media(max-width:700px){.phone{display:block}.wide{display:none!important}.invented{padding:7px 16px;flex-direction:column;gap:0}}
"""

# ------------------------------------------------------------------ design A: the board
A = """:root{--bg:#e9eef0;--bg2:#fbfdfd;--ink:#10242e;--mut:#4d626c;--line:#c9d4d8;--up:#00695f;--down:#a3341b;--upsoft:#bfe0da;--downsoft:#f1cfc5;--vol:#a9bac1;--warn:#7a5200;--gap:#f6e6bd;--inv:#f4c430;--invink:#201a00;--sel:#10242e}
@media(prefers-color-scheme:dark){:root{--bg:#0f1f27;--bg2:#162a34;--ink:#e6eef1;--mut:#a0b3bc;--line:#2c434e;--up:#5fd0be;--down:#ff9b80;--upsoft:#1c4f4b;--downsoft:#5b3027;--vol:#48616d;--warn:#f0c469;--gap:#3e3a24;--sel:#e6eef1}}
body{font:15px/1.4 Archivo,sans-serif;font-stretch:92%;font-variant-numeric:tabular-nums}
.top{display:flex;align-items:baseline;gap:28px;padding:18px 28px 14px;border-bottom:2px solid var(--ink)}.top b{font-size:19px;font-stretch:112%;font-weight:750}.top nav{display:flex;gap:20px;color:var(--mut)}.top nav b{font-size:15px;font-weight:650;font-stretch:92%;color:var(--ink);border-bottom:3px solid var(--ink);padding-bottom:3px}.top time{margin-left:auto;color:var(--mut)}
.notes{padding:10px 28px;color:var(--mut);font-size:14px;border-bottom:1px solid var(--line)}
.board{padding:0 28px 32px}.head,.row{display:grid;grid-template-columns:74px 1fr 1fr;column-gap:26px}.head{padding:14px 0 7px;font-weight:650;border-bottom:1px solid var(--ink)}.row{border-bottom:1px solid var(--line);padding:7px 0}
.row h2{font-size:17px;font-weight:720;font-stretch:104%;line-height:1.35}.row h2 small{display:block;font-size:11.5px;font-weight:400;color:var(--mut);font-stretch:88%}
.cell{display:grid;grid-template-columns:128px 150px 62px 1fr;column-gap:12px;align-items:center;min-height:38px}.cell .cond{font-weight:600}.cell .x{color:var(--mut)}.none{color:var(--mut);font-size:13.5px}
.rail{position:relative;height:16px}.rail i{position:absolute;top:4px;height:8px}.rail i.s{background:var(--up)}.rail i.r{background:none;border:1.6px solid var(--down)}.rail::before{content:"";position:absolute;left:0;right:0;top:7.5px;border-top:1px solid var(--mut)}.rail b{position:absolute;top:0;width:3px;height:16px;background:var(--ink)}
.tag{border:1px solid currentColor;padding:0 6px;font-size:12.5px;line-height:19px;margin:1px 5px 1px 0;font-stretch:86%}.v0{background:var(--ink);color:var(--bg2);border-color:var(--ink)}.v1,.v2{color:var(--warn);border-style:dashed}.sig{font-weight:680;margin-right:7px}.say{grid-column:1/-1;color:var(--warn);font-weight:560;font-size:13.5px}.late .cond,.late .rail,.late .x{opacity:.62}
.asset{display:grid;grid-template-columns:minmax(0,1fr) 372px;gap:0 30px;padding:20px 28px 36px}.title{grid-column:1/-1;display:flex;gap:30px;align-items:flex-end;margin-bottom:14px}.title h1{font-size:40px;line-height:1;font-stretch:116%;font-weight:760}.title h1 small{font-size:22px;font-weight:500;margin-left:12px}
.pick{display:flex}.pick span{border:1.5px solid var(--ink);padding:7px 20px;font-weight:650}.pick span+span{border-left:0}.pick .on{background:var(--ink);color:var(--bg2)}.pair{margin-left:auto;display:flex;gap:26px}.pair p{line-height:1.3}.pair small{display:block;color:var(--mut)}
.paper{background:var(--bg2);padding:12px 0 6px 12px;border-top:2px solid var(--ink)}.cap{color:var(--mut);font-size:13.5px;margin-top:9px;max-width:86ch}
.side{border-top:2px solid var(--ink)}.side h2{font-size:21px;font-weight:720;font-stretch:104%;margin:12px 0 6px}.side section{border-bottom:1px solid var(--line);padding:12px 0}.side h3{font-size:15px;font-weight:680}.side p{margin-top:3px}.side q{display:block;quotes:none;color:var(--mut);font-size:13px;margin-top:6px;border-left:3px solid var(--line);padding-left:9px}
.lv{display:grid;grid-template-columns:auto auto;justify-content:space-between;gap:3px 16px;margin-top:6px}.lv dd{text-align:right;font-weight:650}
@media(max-width:700px){.top{flex-wrap:wrap;padding:14px 16px 10px;gap:8px 18px}.top nav{gap:14px;overflow:hidden;width:100%}.top time{margin:0;font-size:13px}.notes{padding:9px 16px}.board{padding:0 16px 24px}.head{display:none}.row{display:block;padding:12px 0}.row h2{font-size:20px;margin-bottom:4px}.row h2 small{display:inline;margin-left:8px;font-size:13px}.cell{grid-template-columns:30px 118px 1fr 46px;padding:5px 0;column-gap:8px;min-height:0}.cell::before{content:attr(data-tf);font-weight:700}.cell .last,.cell .say{grid-column:2/-1}
.asset{display:block;padding:16px}.title{flex-wrap:wrap;gap:12px 18px}.title h1{font-size:32px;width:100%}.pair{margin:0;width:100%;gap:18px}.side{margin-top:20px}.paper{padding-left:4px}}"""
nav = lambda on: f'<header class="top"><b>Sultan</b><nav>{"".join(f"<b>{x}</b>" if x == on else f"<span>{x}</span>" for x in ("Mercado", "Señales", "Método", "Resultados", "Datos"))}</nav><time>{AT}</time></header>'  # noqa: E731


def rail(r):
    known = [r[k] for k in ("support_low", "support_high", "resistance_low", "resistance_high") if r[k] is not None]
    if not known or r["close"] is None:
        return '<span class="none">Sin zona cerca</span>'
    a, b = min(known + [r["close"]]), max(known + [r["close"]])
    pad = (b - a) * 0.04
    at = lambda x: (x - a + pad) / (b - a + 2 * pad) * 100  # noqa: E731
    bits = "".join(f'<i class="{c}" style="left:{at(r[k + "_low"]):.1f}%;width:{max(3, at(r[k + "_high"]) - at(r[k + "_low"])):.1f}%"></i>' for k, c in (("support", "s"), ("resistance", "r")) if r[k + "_low"] is not None)
    return f'<span class="rail" role="img" aria-label="Precio entre soporte y resistencia">{bits}<b style="left:calc({at(r["close"]):.1f}% - 1px)"></b></span>'


def a_cell(p, tf):
    r, s = MARKET[p][tf], last(p, tf)
    short, long = data_words(r)
    signal = f'<span class="last"><span class="sig {s["side"]}">{GLYPH[s["side"]]}{SIDE[s["side"]]}</span>{tags(s, True)}<small class="none">{when(s["published_at"])}</small></span>' if s else ""
    both = [x for x in SIGNALS if (x["pair"], x["timeframe"], x["candle"]) == (p, tf, s["candle"] if s else "")]
    if len(both) > 1:
        signal = "".join(f'<span class="last"><span class="sig {x["side"]}">{GLYPH[x["side"]]}{SIDE[x["side"]]}</span>{tags(x, True)}</span>' for x in both)
    if r["condition"] is None:
        return f'<div class="cell" data-tf="{tf.upper()}"><span class="say">{long}</span>{f"""<span class="last" style="grid-column:1/-1">{signal}</span>""" if signal else ""}</div>'
    return (f'<div class="cell{" late" if short else ""}" data-tf="{tf.upper()}"><span class="cond">{mark(r["condition"])}{CONDITION[r["condition"]]}</span>{rail(r)}<span class="x">{times(r["volume_ratio"])}×</span>'
            f'{signal or """<span class="last none">Sin señal confirmada en 5 días</span>"""}{f"""<span class="say">{long}</span>""" if short else ""}</div>')


def a_market():
    rows = "".join(f'<div class="row"><h2>{name(p)}<small>{price((m["4h"]["close"] or m["1d"]["close"]))}</small></h2>{a_cell(p, "4h")}{a_cell(p, "1d")}</div>' for p, m in sorted(MARKET.items()))
    return shell(A, f'{nav("Mercado")}<p class="notes">{RESERVE}</p><main class="board"><div class="head"><span>Activo</span><span>4 horas: condición, precio entre zonas, volumen contra su media, última señal</span><span>1 día</span></div>{rows}</main>', "A, Mercado")


HEROS = last("BTCUSDT", "4h")
QUOTE = {k: f'<q lang="en">{e(WORDS[k].replace("`", ""))}.</q>' for k in ("Reaction", "High volume", "Invalidation, target")}
FOOT = f'Regla 1.0, archivo congelado {"comprobado" if SAME else "CON HUELLA DISTINTA"}, huella {PRINT[:12]}. El texto en inglés se lee del archivo.'


def a_asset():
    s, r4, r1 = HEROS, MARKET["BTCUSDT"]["4h"], MARKET["BTCUSDT"]["1d"]
    return shell(A, f"""{nav("Mercado")}<main class="asset"><div class="title"><h1>BTC<small>{price(r4["close"])}</small></h1><div class="pick" role="tablist"><span class="on">4 horas</span><span>1 día</span></div>
<div class="pair"><p><small>4 horas</small><b>{mark(r4["condition"])}{CONDITION[r4["condition"]]}</b></p><p><small>1 día</small><b>{mark(r1["condition"])}{CONDITION[r1["condition"]]}</b>, sin señal nueva</p><p><small>Contexto</small><b>De acuerdo</b></p></div></div>
<div><div class="paper"><div class="wide">{chart("4h", 87, 880, 520)}</div><div class="phone">{chart("4h", 42, 380, 400, right=62, future=7)}</div></div>
<p class="cap">Última vela: cerró el {when(s["published_at"], True)}. Las zonas son las de esa vela y empiezan donde se conocieron. {NOT_DRAWN}</p><p class="cap">{RESERVE}</p></div>
<aside class="side"><h2><span class="{s["side"]}">{GLYPH[s["side"]]}</span>Señal {SIDE[s["side"]].lower()}</h2>{tags(s)}<p>Publicada el {when(s["published_at"])}. Describe el mercado; no abre ninguna orden.</p>
<section><h3>El precio reaccionó en el soporte</h3><p>Llegó a la zona de {price(s["zone_low"])} a {price(s["zone_high"])} y cerró encima, en {price(s["close"])}. La zona tiene {s["zone_pivots"]} pivotes y {s["zone_touches"]} toques separados.</p>{QUOTE["Reaction"]}</section>
<section><h3>El volumen lo confirmó</h3><p>{times(s["volume_ratio"])} veces la media de las 20 velas anteriores. La regla pide 1.50.</p>{QUOTE["High volume"]}</section>
<section><h3>Niveles de su emisión</h3><dl class="lv"><dt>Objetivo de la regla</dt><dd>{price(s["target"])}</dd><dt>Cierre</dt><dd>{price(s["close"])}</dd><dt>Invalidación</dt><dd>{price(s["invalidation"])}</dd></dl>{QUOTE["Invalidation, target"]}</section>
<section><h3>Probabilidad aún no estimada</h3><p>{FOOT}</p></section></aside></main>""", "A, Activo")


# ------------------------------------------------------------------ design B: the reading
B = """:root{--bg:#ffffff;--bg2:#ffffff;--ink:#23204d;--mut:#5d5a82;--line:#dcdbe8;--up:#0b5fa5;--down:#a02c6d;--upsoft:#cfe3f5;--downsoft:#f4d3e4;--vol:#bdbbd6;--warn:#8a4b00;--gap:#fbe9cf;--inv:#23204d;--invink:#ffffff;--field:#f0f0f7}
@media(prefers-color-scheme:dark){:root{--bg:#1a1838;--bg2:#1a1838;--ink:#f0effa;--mut:#b3b0d3;--line:#3b3866;--up:#86c5ff;--down:#ff9fcb;--upsoft:#234a75;--downsoft:#6b2f55;--vol:#565284;--warn:#ffc27a;--gap:#443655;--inv:#f0effa;--invink:#1a1838;--field:#252248}}
body{font:17px/1.5 Atkinson,sans-serif}h1,h2,h3,.brand{font-family:Bricolage,sans-serif;letter-spacing:-.012em}
.top{display:flex;gap:30px;align-items:baseline;max-width:1180px;margin:0 auto;padding:26px 28px 0;color:var(--mut);font-size:16px}.top b{color:var(--ink)}.top>b{font:700 21px Bricolage}.top nav{display:flex;gap:22px}.top nav b{text-decoration:underline;text-underline-offset:6px;text-decoration-thickness:2px}.top time{margin-left:auto}
main{max-width:1180px;margin:0 auto;padding:34px 28px 48px}h1{font-size:44px;line-height:1.08;font-weight:650;max-width:21ch}.sub{color:var(--mut);max-width:70ch;margin-top:12px}
h2{font-size:26px;font-weight:650;margin:46px 0 14px}
.sigs{display:grid;grid-template-columns:repeat(3,1fr);gap:26px 34px}.sigs li{border-top:3px solid var(--ink);padding-top:11px}.sigs h3{font-size:22px;font-weight:650;line-height:1.2}.sigs p{font-size:16px;color:var(--mut);margin-top:5px}
.tag{font-size:14.5px;font-weight:700;padding:1px 9px;margin:7px 7px 0 0;border-radius:3px;background:var(--field)}.v0{background:var(--ink);color:var(--bg)}.v1{background:none;box-shadow:inset 0 0 0 2px var(--warn);color:var(--warn)}.v2{background:var(--gap);color:var(--warn);text-decoration:underline dashed;text-underline-offset:3px}
.map{display:grid;grid-template-columns:128px repeat(4,1fr);gap:4px}.map>*{padding:10px 12px;background:var(--field);min-height:74px}.map .h{background:none;font-weight:700;min-height:0;padding:6px 12px}.map .v{background:none;font-weight:700;padding:10px 0}.map .same{background:var(--upsoft)}.map .same.d{background:var(--downsoft)}.map span{display:inline-block;margin-right:13px;font-weight:700;font-size:18px;white-space:nowrap}.map .axis1{grid-column:1/-1;background:none;min-height:0;padding:0 0 2px 140px;color:var(--mut)}
.un{border-top:1px solid var(--line)}.un li{display:grid;grid-template-columns:140px 1fr;border-bottom:1px solid var(--line);padding:9px 0}.un b{font-size:18px}
.phonemap h3{font-size:18px;margin-top:16px}.phonemap p{font-weight:700;font-size:18px}.phonemap span{margin-right:12px}
.split{display:flex;gap:34px;align-items:flex-end;justify-content:space-between}.pick{display:flex;gap:4px;background:var(--field);padding:4px;border-radius:5px}.pick span{padding:7px 20px;font-weight:700;border-radius:3px}.pick .on{background:var(--ink);color:var(--bg)}
.fig{margin-top:26px}.cap{font-size:15px;color:var(--mut);margin-top:10px;max-width:92ch}
.steps{display:grid;grid-template-columns:repeat(3,1fr);gap:0 38px;margin-top:6px}.steps li{border-top:3px solid var(--ink);padding-top:12px}.steps h3{font-size:20px;font-weight:650}.steps p{margin-top:5px}.steps q{display:block;quotes:none;font-size:14.5px;line-height:1.45;color:var(--mut);margin-top:9px}
.meter{height:12px;background:var(--field);position:relative;margin:12px 0 4px}.meter i{position:absolute;inset:0 auto 0 0;background:var(--up)}.meter b{position:absolute;top:-5px;bottom:-5px;width:2px;background:var(--ink)}
.ctx{display:grid;grid-template-columns:1fr 1fr;gap:38px;margin-top:40px}.ctx div{background:var(--field);padding:16px 20px}.ctx h3{font-size:19px;font-weight:650}
@media(max-width:700px){body{font-size:16.5px}.top{padding:18px 16px 0;flex-wrap:wrap;gap:6px 18px}.top nav{width:100%;gap:14px;overflow:hidden}.top time{margin:0;font-size:14px}main{padding:22px 16px 36px}h1{font-size:32px}h2{font-size:23px;margin-top:34px}.sigs,.steps,.ctx{grid-template-columns:1fr;gap:22px}.un li{grid-template-columns:96px 1fr}.split{display:block}.pick{margin-top:16px;display:inline-flex}}"""


def daily(s):
    if s["daily_context"] == "unavailable":
        return "El contexto diario no está disponible."
    reason = CONDITION[s["daily_reason"].split(",")[0]].lower() + ", sin señal nueva" if s["daily_reason"] else ""
    return f'1 día: {reason}. {CONTEXT[s["daily_context"]].capitalize()}.'


def b_market():
    fresh = [s for s in SIGNALS if s["state"] != "silenced"]
    good, doubt, quiet = sum(s["state"] == "issued" for s in fresh), sum(s["state"] == "not verified now" for s in fresh), len(SIGNALS) - len(fresh)
    items = "".join(f'<li><h3><span class="{s["side"]}">{GLYPH[s["side"]]}</span>{name(s["pair"])}, {SIDE[s["side"]].lower()} en {"4 horas" if s["timeframe"] == "4h" else "1 día"}</h3>{tags(s)}<p>{when(s["published_at"])}. {daily(s)}{" Emitida tarde." if s["late"] else ""}{" Niveles corregidos después." if s["revised_at"] else ""}</p></li>' for s in fresh)
    order = ("rising", "ranging", "indeterminate", "falling")
    ok = {p: m for p, m in MARKET.items() if all(m[k]["condition"] and m[k]["data_state"] == "current" for k in m)}
    cell = lambda d, h: [name(p) for p, m in sorted(ok.items()) if (m["1d"]["condition"], m["4h"]["condition"]) == (d, h)]  # noqa: E731
    grid = '<span class="axis1">Condición en 4 horas</span><b class="h">En 1 día</b>' + "".join(f'<b class="h">{mark(h)}{CONDITION[h]}</b>' for h in order)
    small = ""
    for d in order:
        grid += f'<b class="v">{mark(d)}{CONDITION[d]}</b>'
        for h in order:
            names = "".join(f"<span>{x}</span>" for x in cell(d, h))
            grid += f'<div class="{"same" + (" d" if d == "falling" else "") if d == h and d in ("rising", "falling") else ""}">{names}</div>'
            small += f'<h3>{CONDITION[h]} en 4 horas, {CONDITION[d].lower()} en 1 día</h3><p>{names}</p>' if names else ""
    bad = "".join(f'<li><b>{name(p)}, {tf.upper()}</b><span>{data_words(m[tf])[1]}</span></li>' for p, m in sorted(MARKET.items()) for tf in ("4h", "1d") if m[tf]["data_state"] != "current")
    return shell(B, f"""{nav("Mercado")}<main><h1>{good} señales vigentes y {doubt} sin confirmar</h1><p class="sub">Son de los últimos cinco días. Hubo {quiet} silenciadas, que no cuentan. En los demás activos no hay señal confirmada. {RESERVE}</p><h2 style="margin-top:30px">Qué señales hay</h2><ul class="sigs">{items}</ul>
<h2>Cómo están los activos en 4 horas y en 1 día</h2><div class="map wide">{grid}</div><div class="phonemap phone">{small}</div><p class="cap">Los cuadros con fondo de color son los activos cuyas dos lecturas van en la misma dirección.</p>
<h2>Lecturas que hoy no están al día</h2><ul class="un">{bad}</ul></main>""", "B, Mercado")


def b_asset():
    s, r1 = HEROS, MARKET["BTCUSDT"]["1d"]
    full = max(4.0, s["volume_ratio"] * 1.1)
    return shell(B, f"""{nav("Mercado")}<main><div class="split"><div><h1>BTC reaccionó en su soporte con volumen alto</h1><p class="sub"><b class="{s["side"]}">{GLYPH[s["side"]]}Señal {SIDE[s["side"]].lower()} de 4 horas</b>, publicada el {when(s["published_at"], True)}. Describe el mercado; no abre ninguna orden.</p>{tags(s)}</div><div class="pick"><span class="on">4 horas</span><span>1 día</span></div></div>
<div class="fig"><div class="wide">{chart("4h", 87, 1124, 470)}</div><div class="phone">{chart("4h", 42, 358, 390, right=60, future=7)}</div><p class="cap">Las zonas son las de la última vela cerrada y empiezan donde se conocieron. {NOT_DRAWN} {RESERVE}</p></div>
<h2>Por qué se emitió</h2><ul class="steps"><li><h3>El precio llegó a la zona y cerró encima</h3><p>Zona de {price(s["zone_low"])} a {price(s["zone_high"])}, con {s["zone_pivots"]} pivotes y {s["zone_touches"]} toques separados. Cerró en {price(s["close"])}.</p>{QUOTE["Reaction"]}</li>
<li><h3>El volumen fue {times(s["volume_ratio"])} veces su media</h3><div class="meter" role="img" aria-label="Volumen contra el mínimo de la regla"><i style="width:{s["volume_ratio"] / full * 100:.1f}%"></i><b style="left:{1.5 / full * 100:.1f}%"></b></div><p>La marca es el mínimo de la regla, 1.50. Volumen: {amount(s["volume"])} BTC; media de 20 velas: {amount(s["volume_mean"])}.</p>{QUOTE["High volume"]}</li>
<li><h3>Qué la invalidaría</h3><p>Un cierre por debajo de <b>{price(s["invalidation"])}</b>. El objetivo de la regla está a la misma distancia hacia arriba, en <b>{price(s["target"])}</b>.</p>{QUOTE["Invalidation, target"]}</li></ul>
<div class="ctx"><div><h3>En 1 día: {CONDITION[r1["condition"]].lower()}, sin señal nueva</h3><p>Las dos lecturas están de acuerdo. Se usa la última vela diaria cerrada cuando se publicó la señal.</p></div><div><h3>Probabilidad aún no estimada</h3><p>{FOOT}</p></div></div></main>""", "B, Activo")


def main():
    from playwright.sync_api import sync_playwright
    pages = {"A_market": a_market(), "A_asset": a_asset(), "B_market": b_market(), "B_asset": b_asset()}
    out, bad = HERE / "pictures", []
    out.mkdir(exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for n, text in pages.items():
            page_file = out / f"{n}.html"
            page_file.write_text(text, encoding="utf-8")
            for size, (w, h) in {"computer": (1280, 860), "phone": (390, 844)}.items():
                for scheme in ("light", "dark"):
                    page = browser.new_page(viewport=dict(width=w, height=h), color_scheme=scheme, device_scale_factor=2 if size == "phone" else 1.5)
                    asked = []
                    page.on("request", lambda r: asked.append(r.url) if not r.url.startswith("file:") else None)
                    page.goto(page_file.as_uri())
                    page.evaluate("document.fonts.ready")
                    wide = page.evaluate("document.documentElement.scrollWidth")
                    if wide > w or asked:
                        bad.append((n, size, scheme, wide, asked))
                    page.screenshot(path=out / f"{n}_{size}_{scheme}.png", full_page=True)
                    page.close()
            page_file.unlink()
        browser.close()
    from PIL import Image
    for n in pages:                                                      # the four of each page together, to be looked at once
        four = [Image.open(out / f"{n}_{a}_{b}.png").convert("RGB") for a, b in (("computer", "light"), ("computer", "dark"), ("phone", "light"), ("phone", "dark"))]
        four = [i.resize((round(i.width * (0.66 if i.width == 1920 else 0.6)), round(i.height * (0.66 if i.width == 1920 else 0.6)))) for i in four]
        tall = max(i.height for i in four[:2])
        cut = [i.crop((0, 0, i.width, min(i.height, tall))) for i in four]
        sheet, x = Image.new("RGB", (sum(i.width for i in cut) + 5 * 36, tall + 72), "#8d9499"), 36
        for i in cut:
            sheet.paste(i, (x, 36))
            x += i.width + 36
        sheet.save(out / f"{n}.png", optimize=True)
    print("fingerprint of the rule:", "the same" if SAME else "DIFFERENT")
    print("wider than the screen, or asking the internet:", bad or "none")


if __name__ == "__main__":
    main()
