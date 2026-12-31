"""Puts the two designs in one page that opens with a double click. INVENTED DATA. No server, no internet, no database."""
import base64
import json
import re
from pathlib import Path

import build

OUT = build.HERE.parents[1] / "99 History/WEB_STEPS/02_DESIGN/OPEN_ME.html"


def page(text):
    text = re.sub(r"url\('file:[^']*/([^/']+)'\)", r"url('@@\1@@')", text)
    text = re.sub(r"@media\(prefers-color-scheme:dark\)\{:root\{([^}]*)\}\}", r":root.dark{\1}", text)
    text = text.replace("<h2>BTC<small>", '<h2><a href="#" onclick="parent.go(\'asset\');return false">BTC</a><small>')
    text = text.replace("BTC, alcista en 4 horas", '<a href="#" onclick="parent.go(\'asset\');return false">BTC, alcista en 4 horas</a>')
    text = text.replace("<b>Mercado</b>", '<b><a href="#" onclick="parent.go(\'market\');return false" style="text-decoration:none">Mercado</a></b>')
    return text.replace("</style>", "a:focus-visible{outline:3px solid var(--ink);outline-offset:2px}</style>")


def main():
    pages = {k: page(f()) for k, f in {"A_market": build.a_market, "A_asset": build.a_asset, "B_market": build.b_market, "B_asset": build.b_asset}.items()}
    assert all("file:" not in x and ":root.dark" in x and "parent.go" in x for x in pages.values())
    fonts = {f.name: "data:font/woff2;base64," + base64.b64encode(f.read_bytes()).decode() for f in (build.HERE / "fonts").glob("*.woff2")}
    data = json.dumps({"pages": pages, "fonts": fonts}).replace("</", "<\\/")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(SHELL.replace("@DATA@", data), encoding="utf-8")
    print(OUT.name, round(OUT.stat().st_size / 1024), "KB")


SHELL = """<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Sultan, diseños A y B (datos inventados)</title><style>
*{box-sizing:border-box}html,body{height:100%;margin:0}body{display:flex;flex-direction:column;background:#6f7a80;font:15px/1.3 system-ui,sans-serif}
form{display:flex;flex-wrap:wrap;gap:8px 26px;padding:10px 16px;background:#fff;color:#111;border-bottom:1px solid #999}fieldset{border:0;margin:0;padding:0;display:flex;align-items:center;gap:12px}legend{float:left;font-weight:700;padding:0}label{display:flex;gap:5px;align-items:center;cursor:pointer;min-height:28px}
iframe{flex:1;width:100%;border:0;background:#fff;margin:0 auto}iframe.phone{width:390px;max-width:100%}</style></head><body>
<form><fieldset><legend>Diseño</legend><label><input type="radio" name="d" value="A" checked>A, tablero</label><label><input type="radio" name="d" value="B">B, lectura</label></fieldset>
<fieldset><legend>Página</legend><label><input type="radio" name="p" value="market" checked>Mercado</label><label><input type="radio" name="p" value="asset">Activo (BTC)</label></fieldset>
<fieldset><legend>Vista</legend><label><input type="checkbox" name="dark">Oscuro</label><label><input type="checkbox" name="phone">Teléfono</label></fieldset></form>
<iframe title="Diseño con datos inventados"></iframe><script type="application/json" id="x">@DATA@</script><script>
const x=JSON.parse(document.getElementById('x').textContent),f=document.forms[0],i=document.querySelector('iframe');
function draw(){let t=x.pages[f.d.value+'_'+f.p.value].replace(/@@(.+?)@@/g,(_,n)=>x.fonts[n]);if(f.dark.checked)t=t.replace('<html','<html class="dark"');i.className=f.phone.checked?'phone':'';i.srcdoc=t}
function go(p){f.p.value=p;draw()}f.addEventListener('change',draw);draw()</script></body></html>"""

if __name__ == "__main__":
    main()
