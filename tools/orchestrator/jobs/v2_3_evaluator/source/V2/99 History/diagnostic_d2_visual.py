"""Draw V2_D2_SIGNAL_VISUAL.html from the synthetic examples (Spanish labels).

Called by diagnostic_d2_signal_rules.py --visual. Every label is computed from
the rule's own output; nothing on the chart is placed by hand.
"""
from datetime import timedelta
from pathlib import Path

from diagnostic_d2_signal_rules import (BREAK, CANDLE, CONFIRM, CORRECTED, DAY, FIRST, SIGNAL, WINDOW, Series,
                                         agreement, break_series, daily_context, structure, synthetic_daily)

OUT = Path(__file__).resolve().parent / "V2_D2_SIGNAL_VISUAL.html"
MONTHS = "ene feb mar abr may jun jul ago sep oct nov dic".split()


def when(ts):
    return f"{ts.day} {MONTHS[ts.month - 1]} {ts:%H:%M}"


def num(x):
    return f"{x:,.0f}"


def outcome(s, z):
    """Outcome of a synthetic example only."""
    up = z["side"] == "alcista"
    for t in range(SIGNAL + 1, len(s.c)):
        if (s.c[t] >= z["target"]) if up else (s.c[t] <= z["target"]):
            return "Acierto: cerró en el objetivo antes de invalidarse", t
        if (s.c[t] < z["stop"]) if up else (s.c[t] > z["stop"]):
            return "Fallo: cerró al otro lado de la zona antes del objetivo", t
    return "En observación", None


def chart(s, z, first, later=True, compact=False):
    up, last = z["side"] == "alcista", len(s.c) if later else SIGNAL + 1
    step, left = 17, 16
    top, bottom, vtop, vbase = (20, 190, 230, 290) if compact else (60, 360, 420, 500)
    seen = range(first, last)
    levels = [z["lo"], z["hi"]] + ([] if compact else [z["stop"], z["target"]])
    high = max([s.h[i] for i in seen] + levels)
    low = min([s.l[i] for i in seen] + levels)
    y = lambda p: top + (high - p) / (high - low) * (bottom - top)
    x = lambda i: left + (i - first) * step + step / 2
    vmax = max([s.v[i] for i in seen] + [1.6 * s.mean20[SIGNAL]])
    vy = lambda v: vbase - v / vmax * (vbase - vtop)
    end = x(last - 1) + step / 2
    e, before = [], []
    line = lambda a, b, c, d, k: e.append(f'<line x1="{a:.1f}" y1="{b:.1f}" x2="{c:.1f}" y2="{d:.1f}" class="{k}"/>')
    text = lambda a, b, t, k="", anchor="start": e.append(f'<text x="{a:.1f}" y="{b:.1f}" text-anchor="{anchor}" class="{k}">{t}</text>')
    time = s.d.timestamp

    known = z["group"][1] + CONFIRM
    zx = x(max(known, first)) + step / 2 if not compact else left
    e.append(f'<rect x="{zx:.1f}" y="{y(z["hi"]):.1f}" width="{end - zx:.1f}" height="{y(z["lo"]) - y(z["hi"]):.1f}" class="zone"/>')
    cut = x(SIGNAL) + step / 2
    if later:
        e.append('<g class="later">')
    for i in seen:
        rising = s.c[i] >= s.o[i]
        k = ("up" if rising else "down")
        after = i > SIGNAL
        g = []
        g.append(f'<line x1="{x(i):.1f}" y1="{y(s.h[i]):.1f}" x2="{x(i):.1f}" y2="{y(max(s.o[i], s.c[i])):.1f}" class="wick {k}"/>')
        g.append(f'<line x1="{x(i):.1f}" y1="{y(min(s.o[i], s.c[i])):.1f}" x2="{x(i):.1f}" y2="{y(s.l[i]):.1f}" class="wick {k}"/>')
        tall = max(1.5, abs(y(s.o[i]) - y(s.c[i])))
        g.append(f'<rect x="{x(i) - 5:.1f}" y="{y(max(s.o[i], s.c[i])):.1f}" width="10" height="{tall:.1f}" class="body {k}"/>')
        g.append(f'<rect x="{x(i) - 5:.1f}" y="{vy(s.v[i]):.1f}" width="10" height="{vbase - vy(s.v[i]):.1f}" class="vol{" key" if i == SIGNAL else ""}"/>')
        (e if after else before).extend(g)
    if later:
        label, at = outcome(s, z)
        text(cut + 10, 24, "Después de la señal", "strong")
        e.append(f'<circle cx="{x(at):.1f}" cy="{y(s.c[at]):.1f}" r="8" class="mark"/>')
        e.append("</g>")
    e.extend(before)
    if later:
        line(cut, 34, cut, vbase, "cut")

    r = end + 10
    if compact:
        text(r, y((z["lo"] + z["hi"]) / 2) + 5, "Soporte", "strong")
    else:
        line(x(SIGNAL), y(z["target"]), end, y(z["target"]), "target")
        line(x(SIGNAL), y(z["stop"]), end, y(z["stop"]), "stop")
        text(r, y(z["target"]) + 5, f"Objetivo {num(z['target'])}", "strong")
        text(r, y(z["stop"]) + (20 if up else -10), f"Invalidación {num(z['stop'])}", "strong")
        text(r, y(s.c[SIGNAL]) + 5, f"Cierre de señal {num(s.c[SIGNAL])}", "strong")
        line(x(SIGNAL) + 8, y(s.c[SIGNAL]), end, y(s.c[SIGNAL]), "close")
    e.append(f'<rect x="{x(SIGNAL) - 9:.1f}" y="{y(s.h[SIGNAL]) - 5:.1f}" width="18" height="{y(s.l[SIGNAL]) - y(s.h[SIGNAL]) + 10:.1f}" class="ring"/>')

    if not compact:
        price = s.l if up else s.h
        for n, i in enumerate(z["group"], 1):
            py = y(price[i])
            ty = 386 if up else 22
            line(x(i), py + (4 if up else -4), x(i), ty + (-14 if up else 20), "lead")
            word = "rebote" if up else "rechazo"
            text(x(i), ty, f"{n}.º {word}: {when(time[i])}", "strong", "middle")
            text(x(i), ty + 16, f"conocido al cierre: {when(time[i + CONFIRM] + timedelta(hours=4))}", "", "middle")
        text(zx + 6, y(z["hi"]) - 6 if up else y(z["lo"]) + 16,
             "Zona visible desde aquí", "zonetext")
    mean = s.mean20[SIGNAL]
    line(x(max(first, SIGNAL - 20)) - 5, vy(mean), x(SIGNAL - 1) + 5, vy(mean), "mean")
    line(x(SIGNAL) - 8, vy(1.5 * mean), x(SIGNAL) + 8, vy(1.5 * mean), "need" if s.v[SIGNAL] >= 1.5 * mean else "need missed")
    text(r, vtop + 24, f"Volumen {z['ratio']:.1f}× la media", "strong")
    text(r, vtop + 42, "de las 20 velas previas")
    text(r, vtop + 60, "Mínimo exigido: 1.5×")
    w, tall = int(r + 190), vbase + 12
    name = "Señal " + z["side"] if z["ratio"] >= 1.5 else "Sin señal confirmada"
    return (f'<svg viewBox="0 0 {w} {tall}" role="img" style="max-width:{w}px{";min-width:0" if compact else ""}"><title>{name}, velas sintéticas de 4 horas</title>{"".join(e)}</svg>')


STATE = {"alza": "en alza", "baja": "a la baja", "lateral": "lateral", "indeterminada": "indeterminada"}


def daily_chart(daily, last):
    """Closed daily candles only; the day still open is not drawn."""
    known = Series(daily.d.iloc[:last + 1])
    first = min(known.lows[-2], known.highs[-2]) - 5
    step, left, top, bottom = 17, 16, 24, 210
    seen = range(first, last + 1)
    high, low = max(daily.h[i] for i in seen), min(daily.l[i] for i in seen)
    y = lambda p: top + (high - p) / (high - low) * (bottom - top)
    x = lambda i: left + (i - first) * step + step / 2
    e = []
    for i in seen:
        k = "up" if daily.c[i] >= daily.o[i] else "down"
        a, b = max(daily.o[i], daily.c[i]), min(daily.o[i], daily.c[i])
        e.append(f'<line x1="{x(i):.1f}" y1="{y(daily.h[i]):.1f}" x2="{x(i):.1f}" y2="{y(a):.1f}" class="wick {k}"/>'
                 f'<line x1="{x(i):.1f}" y1="{y(b):.1f}" x2="{x(i):.1f}" y2="{y(daily.l[i]):.1f}" class="wick {k}"/>'
                 f'<rect x="{x(i) - 5:.1f}" y="{y(a):.1f}" width="10" height="{max(1.5, y(b) - y(a)):.1f}" class="body {k}"/>')
    for points, price, word, dy in ((known.lows, known.l, "mínimo", 18), (known.highs, known.h, "máximo", -9)):
        for i in points[-2:]:
            e.append(f'<text x="{x(i):.1f}" y="{y(price[i]) + dy:.1f}" text-anchor="middle" class="strong">{word} {num(price[i])}</text>')
    end = x(last) + step / 2 + 10
    e.append(f'<text x="{end:.1f}" y="{y(daily.c[last]) + 5:.1f}" class="strong">Última vela diaria cerrada</text>')
    w = int(end + 200)
    return (f'<svg viewBox="0 0 {w} 236" role="img" style="max-width:{w}px;min-width:640px">'
            f'<title>Velas diarias sintéticas ya cerradas</title>{"".join(e)}</svg>')


def together(s, z):
    published = s.d.timestamp[SIGNAL] + CANDLE
    daily = synthetic_daily(s)
    now = daily_context(daily, published)
    closed = daily.d.timestamp[now["last"]] + DAY
    signal = f"señal {now['signal']}" if now["signal"] else "sin señal nueva"
    verdict = {"coinciden": "Coinciden", "se contradicen": "Se contradicen",
               "sin dirección diaria": "La diaria no da dirección"}[agreement(z["side"], now)]
    return f"""<section><h2>Cómo leer 4 horas y 1 día juntos</h2>
<dl><dt>1 día</dt><dd>{STATE[now['state']].capitalize()}, {signal}</dd>
<dt>4 horas</dt><dd>Señal {z['side']}: rebote en soporte confirmado por volumen</dd>
<dt>Lectura</dt><dd class="status">{verdict}</dd></dl>
<p>Son los mismos precios del ejemplo alcista, vistos en velas diarias. Los dos últimos máximos y mínimos suben.
La señal de 4 horas salió el {when(published)}; la última vela diaria cerrada terminó el {when(closed)}. La del día en curso no se usa.
La diaria no confirma ni bloquea la señal: solo muestra si van en la misma dirección.</p>
<div class="scroll">{daily_chart(daily, now['last'])}</div></section>"""


def broken():
    """The break and the recovery, drawn from the states the rule computes."""
    s = break_series("4h", False)
    states = structure(s, CORRECTED)
    hit = states[BREAK]["pending"]
    first, last = 164, 195
    step, left, top, bottom = 26, 16, 44, 300
    seen = range(first, last + 1)
    high, low = max(s.h[i] for i in seen), min(s.l[i] for i in seen)
    y = lambda p: top + (high - p) / (high - low) * (bottom - top)
    x = lambda i: left + (i - first) * step + step / 2
    end = x(last) + step / 2
    e = [f'<line x1="{left}" y1="{y(hit["level"]):.1f}" x2="{end:.1f}" y2="{y(hit["level"]):.1f}" class="stop"/>',
         f'<text x="{end + 10:.1f}" y="{y(hit["level"]) + 5:.1f}" class="strong">Último mínimo {num(hit["level"])}</text>']
    for i in seen:
        k = "up" if s.c[i] >= s.o[i] else "down"
        a, b = max(s.o[i], s.c[i]), min(s.o[i], s.c[i])
        e.append(f'<line x1="{x(i):.1f}" y1="{y(s.h[i]):.1f}" x2="{x(i):.1f}" y2="{y(a):.1f}" class="wick {k}"/>'
                 f'<line x1="{x(i):.1f}" y1="{y(b):.1f}" x2="{x(i):.1f}" y2="{y(s.l[i]):.1f}" class="wick {k}"/>'
                 f'<rect x="{x(i) - 7:.1f}" y="{y(a):.1f}" width="14" height="{max(1.5, y(b) - y(a)):.1f}" class="body {k}"/>')
    e.append(f'<rect x="{x(BREAK) - 11:.1f}" y="{y(s.h[BREAK]) - 5:.1f}" width="22" height="{y(s.l[BREAK]) - y(s.h[BREAK]) + 10:.1f}" class="ring"/>')
    e.append(f'<text x="{x(BREAK) - 18:.1f}" y="{y(s.c[BREAK]) + 5:.1f}" text-anchor="end" class="strong">1. Cierra en {num(s.c[BREAK])}, por debajo</text>')
    new_low = min(i for i in s.lows if i + CONFIRM > hit["at"])
    new_high = min(i for i in s.highs if i + CONFIRM > hit["at"])
    e.append(f'<text x="{x(new_low):.1f}" y="{y(s.l[new_low]) + 22:.1f}" text-anchor="middle" class="strong">2. Nuevo mínimo {num(s.l[new_low])}</text>')
    e.append(f'<text x="{x(new_high):.1f}" y="{y(s.h[new_high]) - 10:.1f}" text-anchor="middle" class="strong">3. Nuevo máximo {num(s.h[new_high])}</text>')
    start = first
    for i in range(first, last + 2):               # band of states under the chart
        if i > last or states[i]["state"] != states[start]["state"]:
            name = states[start]["state"]
            a, b = x(start) - step / 2, x(i - 1) + step / 2
            e.append(f'<rect x="{a + 1:.1f}" y="346" width="{b - a - 2:.1f}" height="30" class="state {name}"/>'
                     f'<text x="{(a + b) / 2:.1f}" y="366" text-anchor="middle" class="strong">{STATE[name].capitalize()}</text>')
            start = i
    ready = max(new_low, new_high) + CONFIRM
    w = int(end + 190)
    svg = (f'<svg viewBox="0 0 {w} 388" role="img" style="max-width:{w}px"><title>Tendencia rota y recuperación, velas sintéticas de 4 horas</title>{"".join(e)}</svg>')
    at = lambda i: when(s.d.timestamp[i] + CANDLE)
    back = STATE[states[ready + 1]["state"]]
    return f"""<section><h2>4 horas: cuándo una tendencia deja de ser válida</h2>
<p class="status none">Sin señal confirmada mientras la estructura esté indeterminada</p>
<ol><li>El {at(BREAK)} la vela cierra por debajo del último mínimo confirmado. En ese mismo cierre el estado pasa a <b>indeterminado</b> y la señal alcista que habría salido no se publica.</li>
<li>Las velas siguientes vuelven a cerrar por encima, pero eso no basta. El nuevo mínimo se confirma el {at(new_low + CONFIRM)}: todavía falta un máximo.</li>
<li>El nuevo máximo se confirma el {at(new_high + CONFIRM)}. Desde ese cierre se puede clasificar otra vez. Aquí queda <b>{back}</b>, porque el máximo y el mínimo nuevos son más bajos que los anteriores.</li></ol>
<div class="scroll">{svg}</div></section>"""


def panel(s, z, title):
    time = s.d.timestamp
    highs = [i for i in s.highs if i + CONFIRM < SIGNAL][-2:]
    lows = [i for i in s.lows if i + CONFIRM < SIGNAL][-2:]
    label, at = outcome(s, z)
    issued = time[SIGNAL] + timedelta(hours=4)
    side = "por encima" if z["side"] == "alcista" else "por debajo"
    return f"""<section><h2>{title}</h2>
<p class="status">Señal {z['side']}, publicada al cierre: {when(issued)}</p>
<p>Mercado <b>lateral</b>: los dos últimos máximos ({num(s.h[highs[0]])} y {num(s.h[highs[1]])}) y los dos últimos mínimos ({num(s.l[lows[0]])} y {num(s.l[lows[1]])}) casi no cambian.
La vela tocó la zona {num(z['lo'])}–{num(z['hi'])} y cerró {side}, con volumen alto.</p>
<div class="scroll">{chart(s, z, FIRST)}</div>
<p class="later">{label}. Cierre: {when(time[at] + timedelta(hours=4))}. Plazo máximo: {when(issued + timedelta(hours=4 * WINDOW))}.</p></section>"""


def write(data, found):
    bull, bear, plain = (found[k] for k in ("bull", "bear", "plain"))
    page = f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>SULTAN D2: cómo se ve una señal</title><style>
:root{{color-scheme:light dark;--bg:#f6f7f5;--fg:#19231f;--mut:#56635e;--line:#c9d1cd;--up:#1d7354;--down:#b3412b;--zone:#e3a02e;--key:#4c5fc4}}
@media(prefers-color-scheme:dark){{:root{{--bg:#131a18;--fg:#e6ece9;--mut:#a2afaa;--line:#38443f;--up:#5cc09a;--down:#f0856e;--zone:#d99a35;--key:#93a3f5}}}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 -apple-system,"Segoe UI",system-ui,sans-serif}}
main{{max-width:1240px;margin:auto;padding:32px 24px 64px}}h1{{font-size:28px;line-height:1.2;margin:0 0 8px}}h2{{font-size:21px;margin:0}}p{{margin:4px 0;max-width:80ch}}
section{{margin-top:44px}}.status{{font-weight:600;color:var(--key)}}.none{{color:var(--mut)}}.ask{{font-size:18px;margin-top:12px}}
button{{font:inherit;font-weight:600;padding:8px 16px;margin-top:12px;border:1px solid var(--fg);border-radius:6px;background:transparent;color:var(--fg);cursor:pointer}}button:focus-visible{{outline:3px solid var(--key);outline-offset:2px}}
.scroll{{overflow-x:auto}}dl{{display:grid;grid-template-columns:max-content 1fr;gap:4px 20px;margin:12px 0;font-size:18px}}ol{{max-width:80ch;margin:8px 0;padding-left:22px}}li{{margin:4px 0}}.state{{fill:none;stroke:var(--line);stroke-width:1.5}}.state.alza{{stroke:var(--up)}}.state.baja{{stroke:var(--down)}}.state.indeterminada{{fill:var(--zone);opacity:.35;stroke:none}}dt{{color:var(--mut)}}dd{{margin:0;font-weight:600}}svg{{display:block;width:100%;min-width:860px}}text{{font-size:13px;fill:var(--mut)}}text.strong{{fill:var(--fg);font-weight:600}}text.zonetext{{fill:var(--fg)}}
.zone{{fill:var(--zone);opacity:.3}}.wick{{stroke-width:1.3}}.wick.up,.body.up{{stroke:var(--up)}}.wick.down,.body.down{{stroke:var(--down)}}.body.up{{fill:var(--bg)}}.body.down{{fill:var(--down)}}.body{{stroke-width:1.3}}
.vol{{fill:var(--mut);opacity:.45}}.vol.key{{fill:var(--key);opacity:1}}.ring{{fill:none;stroke:var(--key);stroke-width:2.5;rx:4}}.mark{{fill:none;stroke:var(--fg);stroke-width:2}}
.target{{stroke:var(--up);stroke-width:2;stroke-dasharray:8 4}}.stop{{stroke:var(--down);stroke-width:2;stroke-dasharray:3 3}}.close{{stroke:var(--key);stroke-width:1.2}}.lead{{stroke:var(--mut);stroke-dasharray:2 3}}.cut{{stroke:var(--fg);stroke-width:1.2;stroke-dasharray:6 4}}.mean{{stroke:var(--fg);stroke-width:1.5}}.need{{stroke:var(--bg);stroke-width:2.5}}.need.missed{{stroke:var(--down)}}
body:not(.show) .later{{visibility:hidden}}
</style></head><body><main>
<h1>¿Habrías reconocido esta zona y entendido la señal en ese momento?</h1>
<p>Todas las velas son <b>sintéticas</b>, no son datos de mercado. Todos los gráficos son de 4 horas, salvo el último, de 1 día. Horas en UTC. Vela vacía: sube. Vela llena: baja. El recuadro marca la vela de señal. En cada ejemplo de señal solo una zona calificaba; sus límites se calculan al cierre de la vela anterior.</p>
<p class="ask">El lado derecho está oculto. Respondé primero y después mostralo.</p>
<button type="button" aria-pressed="false" onclick="const on=document.body.classList.toggle('show');this.setAttribute('aria-pressed',on);this.textContent=on?'Ocultar lo que pasó después':'Mostrar lo que pasó después'">Mostrar lo que pasó después</button>
{panel(data['bull'], bull, '4 horas, alcista: rebote en soporte')}
{panel(data['bear'], bear, '4 horas, bajista: rechazo en resistencia')}
<section><h2>4 horas, contraejemplo: el mismo rebote, con volumen normal</h2>
<p class="status none">Sin señal confirmada</p>
<p>Los precios son idénticos a los del ejemplo alcista. Solo cambia el volumen de la última vela: {plain['ratio']:.1f}× la media, y se exige 1.5×. El caso se guarda para comparar.</p>
<div class="scroll">{chart(data['plain'], plain, SIGNAL - 22, later=False, compact=True)}</div></section>
{broken()}
{together(data['bull'], bull)}
</main></body></html>
"""
    OUT.write_text(page, encoding="utf-8")
    print("Wrote", OUT.name)
