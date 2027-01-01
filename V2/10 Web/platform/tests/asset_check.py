"""The page of an asset in a real browser (Playwright, Chromium), against the platform running. INVENTED DATA.

  python3 asset_check.py      SULTAN_URL to ask another address. Exit code 1 if anything fails.
"""
import json, os, re, sys, urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from playwright.sync_api import sync_playwright
U=os.environ.get("SULTAN_URL","http://127.0.0.1:3001"); R=[]; DATA=Path(__file__).parent.parent/"src/server/demo/data"; CR=timezone(timedelta(hours=-6)); M="ene feb mar abr may jun jul ago sept oct nov dic".split()
def ok(n,c): R.append((n,bool(c))); print("ok  " if c else "FAIL",n)
api=lambda r:json.load(urllib.request.urlopen(f"{U}/api/v1/{r}{'&' if '?' in r else '?'}view=demo"))["data"]
T=lambda x:int(datetime.fromisoformat(x.replace("Z","+00:00")).timestamp())
def when(t): d=datetime.fromtimestamp(t,CR); return f"{d.day:02d} {M[d.month-1]}, {d:%H:%M}"
def price(x):
    if x is None: return "—"
    if abs(x)>=1000: return f"{x:,.2f}"
    import math; return f"{x:.{min(12,max(0,4-math.floor(math.log10(abs(x)))))}f}"
def percent(m):
    if m["value"] is None: return {None:"—","gap":"Sin referencia","history":"Sin historia"}[m["why"]]
    t=f"{abs(m['value']):.1f}"; return ("" if float(t)==0 else "+" if m["value"]>0 else "−")+t+"%"
CLAIM=re.compile(r"conocía|disponible|consta verificad|ya cerrado",re.I); COND=dict(rising="Al alza",falling="A la baja",ranging="Lateral",indeterminate="Indeterminada"); STATE={"current":"Al día","waiting":"Espera lectura","old":"Atrasada","old, only its date":"Vieja","no definitive reading":"Sin lectura definitiva"}
board=api("overview"); assets={a["pair"]:a for a in board["market"]}; pairs=sorted(assets); raw={p:json.loads((DATA/f"{p}.json").read_text()) for p in pairs}
with sync_playwright() as p:
    b=p.chromium.launch(); c=b.new_context(viewport=dict(width=1440,height=1000)); g=c.new_page(); bad=[]
    g.on("console",lambda m:bad.append(m.text[:200]) if m.type in("error","warning") else None); g.on("pageerror",lambda e:bad.append(str(e)[:200])); g.on("request",lambda r:bad.append(r.url) if r.url.startswith("http") and not r.url.startswith(U) else None)
    side=lambda t,x="",q=None:(q or g).inner_text(f"[data-side='{t}'] {x}".strip()); strip=lambda:g.inner_text("[data-days]")
    def go(u,q=None): q=q or g; q.goto(U+u); q.wait_for_selector("[data-asset]"); q.wait_for_selector("[data-group]"); q.wait_for_timeout(250)
    # 1 and 2. the 29, by their address, with the figures of the backend, each timeframe with its own
    wrong=[]; lists=[]; shut=0
    for x in pairs:
        go(f"/activo?activo={x}"); t0=g.inner_text("h1")
        if t0!=x.replace("USDT","")+"/USDT": wrong.append((x,t0))
        for t in("4h","1d"):
            s=assets[x]["sides"][t]
            if STATE[s["state"]] not in side(t,"[data-fresh]") or when(T(s["closedAt"])) not in side(t,"[data-fresh]"): wrong.append((x,t,"state"))
            if s["state"]=="old, only its date":
                shut+=1
                if side(t,"[data-close]")!="—" or any(side(t,f"[data-fact='{k}']").split("\n")[1]!="—" for k in("Soporte","Resistencia","Volumen")) or g.locator(f"[data-side='{t}'] canvas").count()==0 or "Su historia se conserva" not in side(t,"[data-fresh]") or "inventado" not in side(t,"[data-fresh]"): wrong.append((x,t,"old"))
                continue
            want=[price(s["close"]),COND.get(s["condition"],""),*(percent(s["moves"][k]) for k in("d1","d7","d30"))]
            got=[side(t,"[data-close]"),side(t,"[data-condition]"),*(side(t,f"[data-move='{k}'] dd") for k in("24 h","7 días","30 días"))]
            if want!=got: wrong.append((x,t,want,got))
            for k,z in(("Soporte",s["support"]),("Resistencia",s["resistance"])):
                say="—" if s["close"] is None else "Sin zona cerca" if z is None else price(z["low"])
                if say not in side(t,f"[data-fact='{k}']") or z and price(z["high"]) not in side(t,f"[data-fact='{k}']"): wrong.append((x,t,k))
            v=s["volumeRatio"]; vt=side(t,"[data-fact='Volumen']")
            if (v is None and "—" not in vt) or (v is not None and (f"{int(v*100+1e-9)/100:.2f}×" not in vt or ("alto" in vt)!=(s["state"]=="current" and s["volumeHigh"]))): wrong.append((x,t,"volume",vt))
        # 5. the signals: those that can be shown inside the chart, and no other
        d=raw[x]; mine=[s for s in d["signals"] if s["can_be_shown"] and T(s["candle"])>=d["series"][s["timeframe"]]["t"][0]]
        rows=[r.split("\n") for r in g.locator("[data-group] li").all_inner_texts()]; seen=sorted((r[0],r[1],r[2]) for r in rows); want=sorted((dict([("4h","4 horas"),("1d","1 día")])[s["timeframe"]],"Alcista" if s["side"]=="bullish" else "Bajista",when(T(s["published_at"]))) for s in mine)
        if seen!=want: lists.append((x,seen,want))
    ok(f"each of the 29 opens by its address, with the figures of the backend in 4h and in 1D: {len(wrong)} differences", not wrong); print(*wrong[:4],sep="\n") if wrong else None
    ok("the signals of the 29 are those that can be shown, inside of the chart, and no other", not lists); print(lists[:2]) if lists else None
    ok("a series of 120 hours or more has its state, its date and its history, and no figure of now", shut==2)
    # 2. the same as the other sections
    same=True
    for x,t in(("BTCUSDT","4h"),("NEARUSDT","1d"),("LTCUSDT","4h"),("PEPEUSDT","4h")):
        go(f"/activo?activo={x}"); mine=side(t,"[data-close]"); table=g.inner_text("[data-asset]"); n=g.locator("[data-group] li",has_text="4 horas" if t=="4h" else "1 día").count(); why=g.locator("section[aria-live]").first.inner_text() if g.locator("section[aria-live]").count() else ""
        g.locator(f"[data-side='{t}'] a:text-is('Precios')").click(); g.wait_for_selector("text=Cobertura"); same&=abs(float(mine.replace(",",""))/float(g.get_attribute("[data-last-close]","title"))-1)<1e-4 and f"activo={x}" in g.url and f"marco={t}" in g.url and g.inner_text("h1")=="Precios históricos"; g.go_back(); g.wait_for_selector("[data-asset]")
        g.locator(f"[data-side='{t}'] a:text-is('Señales')").click(); g.wait_for_selector("text=Señales de este gráfico"); same&=g.locator("tbody tr").count()==n and f"marco={t}" in g.url
        if x=="BTCUSDT": same&=g.inner_text("section[aria-live]").replace("Publicada","En 4 horas. Publicada")==why
        g.goto(f"{U}/salud?activo={x}"); g.wait_for_selector("[data-asset]"); same&=g.inner_text("[data-asset]")==table
    ok("the same as Precios, Señales and Salud say", same)
    # 3. side by side, stacked, and the daily candle of each 4h one
    go("/activo?activo=NEARUSDT"); q1,q2=(g.locator(f"[data-side='{t}']").bounding_box() for t in("4h","1d")); ok("4h and 1D are side by side, and as high", q1["y"]==q2["y"] and q2["x"]>q1["x"]+q1["width"] and abs(q1["height"]-q2["height"])<1)
    ch=lambda t:g.locator(f"[data-side='{t}'] .chart").bounding_box(); marks=lambda t:{e.get_attribute("data-mark"):(int(e.get_attribute("data-from")),int(e.get_attribute("data-to"))) for e in g.locator(f"[data-side='{t}'] [data-mark]").all()}
    k=ch("4h"); tried=edge=0; good=True; both=True
    for i in range(12,int((k["width"]-84)*.83),3):
        g.mouse.move(k["x"]+i,k["y"]+k["height"]*.3); g.wait_for_timeout(110); tip=re.search(r"(\d\d) (\w+) (\d{4}), (\d\d):(\d\d)",g.inner_text("[data-side='4h'] .chart"))
        if not tip: continue
        d,m,y,h,mi=tip.groups(); at=int(datetime(int(y),M.index(m)+1,int(d),int(h),int(mi),tzinfo=CR).timestamp())+14400; z=marks("1d"); day=at//86400*86400-86400; own=(at-14400)//86400*86400; tried+=1
        good&=z.get("closed")==(day,day) and day+86400<=at and f"cerró el {when(at)}" in strip()
        if own==day: edge+=1; good&="open" not in z and "Vela diaria cerrada en ese momento: la de su propio día." in strip()
        else: good&=z.get("open")==(own,own) and own+86400>at and "Vela diaria cerrada en ese momento: la que cerró el" in strip() and "aún estaba abierto" in strip() and when(day+86400) in strip()
        if len(z)==2: r1,r2=(g.locator(f"[data-side='1d'] [data-mark={n_}]").bounding_box() for n_ in("closed","open")); both&=r1["x"]+r1["width"]<=r2["x"]+1.6
    ok("over a candle without a signal, it only says that the day had closed", "Cerrada no quiere decir verificada" in strip() and not CLAIM.search(strip()))
    ok(f"over {tried} candles of 4h: the day that had closed and the day that it belongs to are the right ones, and are told apart; {edge} close at 00:00 UTC", good and tried>60 and edge>8); ok("the two marks are never one over the other", both)
    k=ch("1d"); g.mouse.move(k["x"]+k["width"]*.62,k["y"]+k["height"]*.3); g.wait_for_timeout(200); far=marks("4h"); g.mouse.move(k["x"]+(k["width"]-84)*.82,k["y"]+k["height"]*.3); g.wait_for_timeout(200); z=marks("4h"); ok("over a day, its six candles of 4h are marked, and it says that the day was open until then", z["open"][1]-z["open"][0]==72000 and z["open"][0]%86400==0 and "Hasta ese momento estaba abierta" in strip() and "Sus 6 velas" in strip())
    g.mouse.move(600,20); g.wait_for_timeout(200); good=True; told={}; L=dict(agree="de acuerdo",disagree="en desacuerdo"); L["no daily direction"]="sin dirección diaria"
    def evidence(s):
        t=g.inner_text("[data-context]"); label=[e for e in g.locator("[data-side='1d'] [data-mark=closed]").all_inner_texts()]
        if s["daily_context"]=="unavailable": told["not available"]=told.get("not available",0)+1; return "no da ese contexto por disponible" in t and "consta verificado" not in t and label==["Vela diaria cerrada"]
        k="verified" if s["verification"]=="verified" else "not verified"; told[k]=told.get(k,0)+1
        return f"Contexto según el motor: {L[s['daily_context']]}." in t and ("Hoy consta verificado" if k=="verified" else "Hoy no consta verificado") in t and label==["Vela diaria de su contexto"]
    for x in("NEARUSDT","BTCUSDT","ETHUSDT","DOGEUSDT"):
        go(f"/activo?activo={x}"); by={(s["side"],when(T(s["published_at"]))):s for s in raw[x]["signals"] if s["timeframe"]=="4h" and s["can_be_shown"]}
        for i in range(g.locator("[data-group] li button").count()):
            e=g.locator("[data-group] li button").nth(i); r=e.inner_text().split("\n")
            if r[0]!="4 horas": continue
            e.click(); g.mouse.move(600,20); g.wait_for_timeout(120); s=by[("bullish" if r[1]=="Alcista" else "bearish",r[2])]; z=marks("1d"); dc=T(s["daily_candle"])
            good&=z.get("closed")==(dc,dc) and "Vela diaria cerrada en ese momento: la que cerró el "+when(dc+86400) in strip() and evidence(s) and dc+86400<=T(s["published_at"]) and ("open" in z)==(T(s["candle"])//86400*86400!=dc)
    ok(f"and it calls the context available or verified only if the producer does: {dict(sorted(told.items()))}", len(told)==2 and min(told.values())>0)
    n=c.new_page()   # in the demonstration none that is drawn has its context unavailable: the answer is changed for it
    def give(r): a=r.fetch(); j=a.json(); j["data"]["signals"]=[{**x,"daily_context":"unavailable","daily_reason":"daily candle not confirmed"} if x["current"] else x for x in j["data"]["signals"]]; r.fulfill(response=a,json=j)
    n.route("**/api/v1/series**",give); go("/activo?activo=BTCUSDT",n); n.wait_for_timeout(300); t=n.inner_text("[data-days]")
    ok("a context that the engine did not have: the day had closed, and it was not available, with the reason", "Vela diaria cerrada en ese momento" in t and "El motor no da ese contexto por disponible: esa vela diaria no estaba confirmada." in t and "consta verificado" not in t and n.locator("[data-side='1d'] [data-mark=closed]").inner_text()=="Vela diaria cerrada"); n.close()
    ok("a signal that is chosen marks the day that the engine recorded, which had already closed", good)
    # 5. on_chart
    def shot(change,x="SOLUSDT"):
        n=c.new_page()
        def give(r): a=r.fetch(); j=a.json(); j["data"]["signals"]=change(j["data"]["signals"]); r.fulfill(response=a,json=j)
        n.route("**/api/v1/series**",give); go(f"/activo?activo={x}",n); n.wait_for_timeout(500); out=[n.locator(f"[data-side='{t}'] .chart").screenshot() for t in("4h","1d")],n.inner_text("[data-days]"),n.locator("[data-mark]").count(); n.close(); return out
    A=shot(lambda s:s); B=shot(lambda s:[x for x in s if x["on_chart"]]); C=shot(lambda s:[{**x,"on_chart":True} for x in s])
    ok("with on_chart false neither chart nor the line of the days changes with the signal or without it", A==B); ok("and the test sees it if it is drawn", A[0][0]!=C[0][0] and A[1]!=C[1])
    go("/activo?activo=SOLUSDT"); m=g.inner_text("main"); ok("SOL: in words, in force, verified in part, with the part that is missing", "fuera del gráfico" in g.inner_text("[data-group=Vigentes]") and "Sin verificar: el contexto de 1 día" in g.inner_text("[data-group=Vigentes]") and "No se dibuja en el gráfico." in m and "La señal sigue emitida" in m)
    ok("SOL: its day had closed, and it claims neither that it was available nor verified", "Vela diaria cerrada en ese momento: la de su propio día." in strip() and "Hoy la serie de 1 día está así: sin lectura definitiva" in strip() and not CLAIM.search(strip()) and g.locator("[data-side='1d'] [data-mark=closed]").inner_text()=="Vela diaria cerrada" and "El motor" not in strip())
    # 4. each part with its own state
    go("/activo?activo=ETHUSDT"); ok("ETH: its 4h has no figure, and its 1D has all of them", side("4h","[data-close]")=="—" and side("1d","[data-close]")=="3,000.00" and side("4h","[data-condition]")=="" and side("1d","[data-condition]")=="Al alza" and "Sin lectura definitiva: hay velas sin confirmar" in side("4h") and "Al día" in side("1d"))
    ok("ETH: two that are recorded, apart, and none in force", g.locator("[data-group^=Registradas] li").count()==2 and "Sin señal confirmada nueva" in g.inner_text("[data-group=Vigentes]") and "No es una señal vigente" in g.inner_text("[data-notice]"))
    go("/activo?activo=WOOUSDT"); ok("WOO: former figures, dimmed, with the hour of the one that is missing", "Espera lectura. Falta la del 30 dic, 18:00" in side("4h","[data-fresh]") and g.locator("[data-side='4h'] [data-close]").evaluate("e=>getComputedStyle(e).color")==g.evaluate("(()=>{const e=document.createElement('i');e.style.color='var(--mut)';document.body.append(e);const c=getComputedStyle(e).color;e.remove();return c})()"))
    go("/activo?activo=SUSHIUSDT"); ok("SUSHI: two charts with its history, and the day of its last candle", g.locator(".chart canvas").count()>=2 and "Vela diaria cerrada en ese momento" in strip())
    m=" ".join(g.inner_text("main").lower() for _ in [0]); ok("nothing tells how a signal ended, nor recommends", not any(w in m for w in("acierto","ganad","perdid","rentab","comprar","vender","oportunidad","probabilidad de")))
    # going from one to another, and back
    g.goto(U+"/?vista=tabla&marco=1d&orden=cambio30&dir=desc&condicion=alza"); g.wait_for_selector("[data-row]"); rows=[e.get_attribute("data-row") for e in g.locator("[data-row]").all()]; home=g.url; g.locator("[data-row] th a").nth(1).click(); g.wait_for_selector("[data-asset]"); names=lambda:g.inner_text("h1").replace("/USDT","USDT")
    ok("from the table: the second one, and its place with the filters", names()==rows[1] and f"2 de {len(rows)} con tus filtros"==g.inner_text("[data-place]") and g.get_attribute("nav a[href='/']","aria-current")=="true" and g.locator("nav[aria-label=Secciones] a").count()==5)
    went=[names()]
    while g.locator("[aria-label^='Activo siguiente']").count(): g.click("[aria-label^='Activo siguiente']"); g.wait_for_timeout(120); went.append(names())
    ok("next goes through all of them in the order of Market, and stops at the last", went==rows[1:] and "Último" in g.inner_text("nav[aria-label='Otros activos']")); g.locator("[aria-label^='Activo anterior']").focus(); g.keyboard.press("Enter"); g.wait_for_timeout(200); ok("before, with the keyboard", names()==rows[-2])
    g.click("[data-back]"); g.wait_for_selector("[data-row]"); ok("Volver al mercado: the same view, filters and order", g.url==home and [e.get_attribute("data-row") for e in g.locator("[data-row]").all()]==rows)
    g.locator("[data-row] th a").nth(1).click(); g.wait_for_selector("[data-asset]"); g.click("[aria-label^='Activo siguiente']"); g.wait_for_timeout(200); g.go_back(); g.wait_for_selector("[data-row]"); ok("and so does the button of the browser, from any of them", g.url==home)
    g.locator("[data-row] th a").first.click(); g.wait_for_selector("[data-asset]"); out=next(x for x in pairs if x not in rows and x=="DASHUSDT"); g.click("button:has-text('Buscar activo')"); g.keyboard.type("dash"); g.wait_for_timeout(150); g.keyboard.press("Enter"); g.wait_for_timeout(300); ok("search, and one that is out of the filters says so", names()==out and "Fuera de tus filtros" in g.inner_text("[data-place]") and "de 29" in g.inner_text("[data-place]"))
    g.click("button:has-text('Buscar activo')"); g.keyboard.type("bitcoin c"); g.wait_for_timeout(150); g.keyboard.press("Enter"); g.wait_for_timeout(300); ok("search by the common name", names()=="BCHUSDT")
    g.locator("[data-side='1d'] a:text-is('Precios')").click(); g.wait_for_selector("text=Cobertura"); g.click("text=Ver el activo completo"); g.wait_for_selector("[data-asset]"); g.click("[data-back]"); g.wait_for_selector("[data-row]"); ok("through Precios and back, Market is still the same", g.url==home)
    g.goto(U+"/?color=volumen&marco=1d"); g.wait_for_selector("[data-tile]"); tiles=[e.get_attribute("data-tile") for e in g.locator("[data-tile]").all()]; g.locator("[data-tile] a").first.click(); g.wait_for_selector("[data-asset]"); g.click("[aria-label^='Activo siguiente']"); g.wait_for_timeout(200); ok("from the map, the order of the map", names()==tiles[1] and g.inner_text("[data-place]")=="2 de 29")
    n0=len(bad); good=True
    for u in("/activo?activo=NADAUSDT","/activo?activo=<script>alert(1)</script>","/activo?activo=btcusdt"): g.goto(U+u); g.wait_for_timeout(700); good&="Ese activo no está entre los 29" in g.inner_text("main") and g.locator("canvas").count()==0
    ok("an asset that is not one of the 29 says so", good); g.goto(U+"/activo?activo=BTCUSDT&m=//evil.com%3Fa%3D1%26vista%3D<b>%26marco%3D9"); g.wait_for_selector("[data-back]"); ok("the way back only takes what Market knows", g.get_attribute("[data-back]","href")=="/")
    ok("no error in the console and no request to another site", not bad); print(bad[:4]) if bad else None
    # 6. sizes
    q=b.new_context(viewport=dict(width=390,height=844),has_touch=True,is_mobile=True).new_page(); go("/activo?activo=BTCUSDT",q); q1,q2=(q.locator(f"[data-side='{t}']").bounding_box() for t in("4h","1d")); ok("phone: one chart under the other, and nothing wider than the screen", q2["y"]>q1["y"]+q1["height"] and q.evaluate("document.documentElement.scrollWidth")<=390)
    line=True
    for w in(1440,1512,1728,2400):
        g.set_viewport_size(dict(width=w,height=1000))
        for x in("BTCUSDT","ETHUSDT","PEPEUSDT","FILUSDT"): go(f"/activo?activo={x}"); y=[g.locator(f"[data-side='{t}'] .chart").bounding_box()["y"] for t in("4h","1d")]; line&=y[0]==y[1]; line or print(w,x,y)
    ok("the two charts begin at the same height, in four widths", line)
    # 7. operational
    c.add_cookies([dict(name="view",value="operational",url=U)]); g.goto(U+"/activo?activo=BTCUSDT"); g.wait_for_timeout(700); m=g.inner_text("main"); ok("operational, without real prices: it says so, and no figure", "Sin conexión con los precios reales" in m and "60,000" not in m and g.locator("canvas, [data-side], [data-group]").count()==0 and not re.search(r"\d%|Al día|Verificada",m))
    print(sum(x for _,x in R),"of",len(R)); sys.exit(any(not x for _,x in R))
