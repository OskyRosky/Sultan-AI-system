"""The five sections in a real browser (Playwright, Chromium), against the platform running. INVENTED DATA.

  python3 browser_check.py      SULTAN_URL to ask another address. Exit code 1 if anything fails.
"""
import datetime
import sys
from playwright.sync_api import sync_playwright
import os
U=os.environ.get("SULTAN_URL","http://127.0.0.1:3001"); R=[]
def ok(n,c): R.append((n,bool(c))); print("ok  " if c else "FAIL",n)
with sync_playwright() as p:
    b=p.chromium.launch(); c=b.new_context(viewport=dict(width=1440,height=900)); g=c.new_page(); bad=[]
    g.on("console",lambda m:bad.append(m.text[:200]) if m.type in("error","warning") else None); g.on("pageerror",lambda e:bad.append(str(e)[:200])); g.on("request",lambda r:bad.append(r.url) if r.url.startswith("http") and not r.url.startswith(U) else None)
    g.goto(U); ok("opens on General, in the demonstration", g.inner_text("h1")=="General" and "DATOS SINTÉTICOS" in g.inner_text("[role=note]"))
    for n in ("Precios históricos","Señales y motores","Salud del sistema","Metodología","General"):
        g.click(f"nav >> text={n}"); g.wait_for_timeout(700); ok(f"menu: {n}", g.inner_text("h1")==n and g.get_attribute("nav a[aria-current=page]","href") is not None)
    g.wait_for_selector("a[href^='/precios?activo=']"); ok("29 tiles in the market", g.locator("li > a[href^='/precios?activo=']").count()==29)
    ok("positions, P&L and Fear & Greed not available", g.locator("text=No disponible").count()>=5)
    g.locator("a[href='/precios?activo=XRPUSDT&marco=4h']").click(); g.wait_for_selector("canvas"); ok("a tile opens its asset","XRP" in g.inner_text("button[aria-haspopup=dialog]"))
    g.click("button[aria-haspopup=dialog]"); ok("the picker has the 29", g.locator("[role=dialog] li").count()==29); g.keyboard.type("sol"); g.keyboard.press("Enter"); g.wait_for_timeout(700); ok("search and Enter choose the asset","activo=SOLUSDT" in g.url)
    g.click("text=1 día"); g.wait_for_timeout(700); ok("the timeframe changes and stays in the address","marco=1d" in g.url)
    ok("a series without a definitive reading says so","Sin lectura definitiva" in g.inner_text("main"))
    g.goto(U+"/precios?activo=BTCUSDT&marco=4h"); g.wait_for_timeout(900); k=g.locator("canvas").first.bounding_box(); a=g.screenshot(clip=k)
    g.mouse.move(k["x"]+300,k["y"]+150); g.wait_for_timeout(300); ok("the box of a candle has its values", all(x in g.inner_text("main") for x in("Apertura","Contra su media","UTC")))
    g.mouse.wheel(0,-500); g.wait_for_timeout(300); g.mouse.move(5,5); g.wait_for_timeout(200); z=g.screenshot(clip=k); ok("the wheel zooms", a!=z)
    g.click("button:text-is('Todo')"); g.wait_for_timeout(400); g.mouse.move(5,5); ok("the range changes the chart", z!=g.screenshot(clip=k))
    g.goto(U+"/senales?activo=BTCUSDT&marco=4h"); g.wait_for_timeout(900); w="section[aria-live]"; first=g.inner_text(w); g.locator("tbody button").nth(2).click(); g.wait_for_timeout(400); ok("another signal changes its explanation", first!=g.inner_text(w)); ok("state and verification, always two labels", g.locator("tbody tr").count()*2==g.locator("tbody .tag").count())
    none=b.new_page(); none.goto(U+"/senales?activo=ETCUSDT&marco=4h"); none.wait_for_timeout(900); ok("no signal in force is told as a state, and no old one is opened", "Sin señal confirmada nueva" in none.inner_text("main") and none.locator("section[aria-live]").count()==0)
    ok("the probability is not estimated","Aún no estimada" in g.inner_text(w)); g.click("button:text-is('Zonas')"); ok("a layer can be hidden", g.get_attribute("button:text-is('Zonas')","aria-pressed")=="false")
    # 1. moving through the charts, in both pages
    seen=lambda x=None:(x or g).inner_text("[data-period]"); view=lambda:g.locator(".chart").bounding_box(); days=lambda t:(lambda q:(D(q[1])-D(q[0])).days)(t.split(" a "))
    def D(x): d,m,y=x.split(); return datetime.date(int(y),"ene feb mar abr may jun jul ago sep oct nov dic".split().index(m[:3])+1,int(d))
    def drag(x0,x1,y=.4,hold=None):
        k=view(); h=k["y"]+k["height"]*y
        if hold: g.keyboard.down(hold)
        g.mouse.move(k["x"]+k["width"]*x0,h); g.mouse.down(); g.mouse.move(k["x"]+k["width"]*x1,h,steps=10); mid=g.get_attribute(".chart","data-drag"); g.mouse.up()
        if hold: g.keyboard.up(hold)
        g.wait_for_timeout(250); return mid
    for u in ("/precios","/senales"):
        g.goto(U+u+"?activo=BTCUSDT&marco=4h"); g.wait_for_timeout(900); at0=seen(); chosen=g.locator("tbody [aria-pressed=true]").count()
        ok(f"{u}: Restablecer waits until something changes", g.is_disabled("text=Restablecer"))
        mid=drag(.3,.6); at1=seen(); ok(f"{u}: dragging selects a period: {at0} -> {at1}", mid=="select" and 0<days(at1)<days(at0)*.5 and D(at0.split(" a ")[0])<D(at1.split(" a ")[0]))
        ok(f"{u}: dragging does not choose a signal", g.locator("tbody [aria-pressed=true]").count()==chosen)
        if u=="/senales": g.click("button:text-is('Volumen')"); g.wait_for_timeout(300); ok("the period stays when a layer is hidden", seen()==at1); g.click("button:text-is('Volumen')")
        g.click("text=Restablecer"); g.wait_for_timeout(250); ok(f"{u}: Restablecer returns to the start", seen()==at0)
        g.click("[aria-label='Arrastrar para moverse']"); mid=drag(.3,.6); at2=seen(); ok(f"{u}: with the hand, dragging moves and keeps the width: {at2}", mid=="pan" and D(at2.split(" a ")[0])<D(at0.split(" a ")[0]) and D(at2.split(" a ")[1])<D(at0.split(" a ")[1]))
        mid=drag(.4,.6,hold="Shift"); ok(f"{u}: Shift changes the mode for once", mid=="select" and days(seen())<days(at2))
        k=view(); g.locator(".chart").dblclick(position=dict(x=k["width"]*.5,y=30)); g.wait_for_timeout(250); ok(f"{u}: double click returns to the start", seen()==at0)
        g.mouse.move(k["x"]+k["width"]*.5,k["y"]+k["height"]*.4); g.mouse.wheel(0,-300); g.wait_for_timeout(250); at3=seen(); ok(f"{u}: the wheel zooms: {at3}", days(at3)<days(at0))
        g.mouse.wheel(-200,0); g.wait_for_timeout(250); at4=seen(); ok(f"{u}: two fingers sideways on the trackpad move: {at4}", abs(days(at4)-days(at3))<=1 and D(at4.split(" a ")[0])<D(at3.split(" a ")[0]))
        g.keyboard.down("Control"); g.mouse.wheel(0,-40); g.keyboard.up("Control"); g.wait_for_timeout(250); ok(f"{u}: pinching on the trackpad zooms", days(seen())<days(at4))
        g.focus(".chart"); g.keyboard.press("0"); g.wait_for_timeout(250); x=[seen()==at0]; g.keyboard.press("+"); g.wait_for_timeout(250); at5=seen(); x.append(days(at5)<days(at0)); g.keyboard.press("ArrowLeft"); g.wait_for_timeout(250); x.append(seen()!=at5); ok(f"{u}: the keyboard does the same", all(x))
        for _ in range(12): g.click("[aria-label='Acercar']",force=True)
        g.wait_for_timeout(250); ok(f"{u}: it never shows fewer than 20 candles", g.is_disabled("[aria-label='Acercar']") and days(seen())>=2)
        g.click("button:text-is('Todo')"); g.wait_for_timeout(300); g.mouse.move(k["x"]+k["width"]*.5,k["y"]+k["height"]*.4); g.evaluate("scrollTo(0,0)"); g.mouse.wheel(0,200); g.wait_for_timeout(300); ok(f"{u}: with everything seen, the wheel goes on down the page", g.evaluate("scrollY")>0); g.evaluate("scrollTo(0,0)")
    # a signal is still chosen by its mark: found with the mouse, before and after a zoom
    def mark():
        k=view()
        for i in range(8,int(k["width"])-90,8):
            for j in range(20,int(k["height"]*.58),8):
                g.mouse.move(k["x"]+i,k["y"]+j)
                if g.get_attribute(".chart","data-hot"): return i,j
        return None
    g.goto(U+"/senales?activo=BTCUSDT&marco=4h"); g.wait_for_timeout(900)
    for name,do in (("without a zoom",lambda:None),("after selecting a period",lambda:drag(.45,.85))):
        g.goto(U+"/senales?activo=BTCUSDT&marco=4h"); g.wait_for_timeout(900); do(); q0=g.inner_text(w); found=mark(); g.mouse.down(); g.mouse.up(); g.wait_for_timeout(400); ok(f"{name}, a click on a mark chooses its signal", found and (g.inner_text(w)!=q0));
    for u in ("/precios","/senales"):
        g.goto(U+u); g.wait_for_timeout(900); n0=g.evaluate("""()=>new Promise(r=>{let n=0;const o=CanvasRenderingContext2D.prototype,f=o.clearRect;o.clearRect=function(...a){n++;return f.apply(this,a)};setTimeout(()=>{o.clearRect=f;r(n)},800)})"""); ok(f"{u}: at rest the chart does not draw again", n0==0)
    # 2. the reserve: on_chart false draws neither the mark nor the levels
    def picture(change,pair):
        x=c.new_page(); x.set_viewport_size(dict(width=1440,height=900))
        def give(r):
            a=r.fetch(); j=a.json(); j["data"]["signals"]=change(j["data"]["signals"]); r.fulfill(response=a,json=j)
        x.route("**/api/v1/series**",give); x.goto(f"{U}/senales?activo={pair}&marco=4h"); x.wait_for_timeout(1100); s_=x.locator("canvas").first.screenshot(); t_=x.inner_text("main"); x.close(); return s_,t_
    for pair in ("SOLUSDT","ADAUSDT"):
        same,told=picture(lambda s:s,pair); without,_=picture(lambda s:[y for y in s if y["on_chart"]],pair); drawn,_=picture(lambda s:[{**y,"on_chart":True} for y in s],pair)
        ok(f"{pair}: with on_chart false the chart is, point by point, the one without that signal", same==without); ok(f"{pair}: and if it were true it would be drawn", same!=drawn); ok(f"{pair}: it is said in words","No se dibuja en el gráfico" in told and "fuera del gráfico" in told)
    # 3. the health of each asset
    g.goto(U+"/salud"); g.wait_for_selector("[data-asset]"); cells=g.locator("button[data-cell]") if g.locator("button[data-cell]").count() else g.locator("section button[aria-pressed]"); ok("the matrix has 58 places to choose", cells.count()==58)
    names=set()
    for i in range(29):
        cells.nth(i).click(); g.wait_for_timeout(120); g.wait_for_selector("[data-asset]"); names.add(g.get_attribute("[data-asset]","data-asset"))
        if g.locator("[data-stage]").count()!=12: names.add(f"incomplete {i}")
    ok("each of the 29 opens its detail, with six states in two timeframes", len(names)==29 and not any("incomplete" in x for x in names))
    stage=lambda k:g.inner_text(f"[data-stage='{k}']")
    g.goto(U+"/salud?activo=ETHUSDT"); g.wait_for_selector("[data-stage]"); ok("download, availability, verification and processing are apart: ETH 4h arrived, complete, and is not confirmed", "Al día" in stage("4h-download") and "Completa" in stage("4h-availability") and "1 vela sin confirmar" in stage("4h-verification") and "hoy no válido" in stage("4h-indicators") and "hoy no verificable" in stage("4h-signals") and "Confirmadas" in stage("1d-verification"))
    ok("last downloaded and last confirmed are two dates", "18:00 (00:00 UTC)" in stage("4h-download") and "14:00 (20:00 UTC)" in stage("4h-verification"))
    g.click("section[aria-label='Detalle del activo'] button[aria-haspopup=dialog]"); g.keyboard.type("btc"); g.keyboard.press("Enter"); g.wait_for_timeout(600); m=g.inner_text("section[aria-label='Detalle del activo']"); ok("the picker chooses too, and the address keeps it", "activo=BTCUSDT" in g.url and "3,465" in m and "3 velas de 4 horas" in m); ok("a gap without a documented reason says so","Motivo: sin documentar" in m)
    def page(change):
        x=c.new_page()
        def give(r): a=r.fetch(); j=a.json(); change(j["data"]); r.fulfill(response=a,json=j)
        x.route("**/api/v1/asset**",give); x.goto(U+"/salud?activo=BTCUSDT"); x.wait_for_selector("[data-stage]"); t_=x.inner_text("section[aria-label='Detalle del activo']"); x.close(); return t_
    def why(d): d["sides"]["4h"]["gaps"][0]["why"]=dict(text="Mantenimiento de prueba",source="DOCUMENT.md")
    def bare(d):
        d["jobs"]["signals"]=None
        for s_ in d["sides"].values():
            s_["lastConfirmed"]=None
            for y in s_["stages"]: y.update(state="none",word="Sin evidencia",detail="Su productor no dejó registro de esta serie.")
    t_=page(why); ok("a documented reason is shown with its source","Mantenimiento de prueba" in t_ and "DOCUMENT.md" in t_ and "sin documentar" not in t_)
    t_=page(bare); ok("without evidence of the producer nothing is inferred", t_.count("Sin evidencia")==12 and "Corrida de señales: sin evidencia" in t_ and "Calculado" not in t_ and "Procesada" not in t_)
    # 4. the methodology
    topics="proposito arquitectura flujo motores reglas inventario componentes evaluaciones senal".split(); t=[]
    for x in topics: g.goto(U+"/metodologia?tema="+x); g.wait_for_selector(f"[data-topic={x}]"); t.append(g.inner_text(f"[data-topic={x}]"))
    ok("the nine topics of the methodology", len(set(t))==9 and all(len(x)>300 for x in t)); ok("each explanation tells its document, and none has changed", all("Fuente:" in x for i,x in enumerate(t) if topics[i]!="inventario") and not any("cambió" in x for x in t))
    g.goto(U+"/metodologia"); g.wait_for_selector("[data-topic=proposito]"); [ (g.locator("article > div:last-child button").last.click(), g.wait_for_timeout(150)) for _ in range(8)]; ok("it can be read in order", "tema=senal" in g.url)
    g.goto(U+"/metodologia?tema=arquitectura"); g.wait_for_selector("[data-topic]"); boxes=g.locator("[data-topic] button[aria-pressed]"); d=set()
    for i in range(boxes.count()): boxes.nth(i).click(); d.add(g.inner_text("[data-topic]"))
    ok(f"the diagram of the architecture explains its {boxes.count()} parts", boxes.count()>=9 and len(d)==boxes.count())
    g.goto(U+"/metodologia?tema=inventario"); g.wait_for_selector("[data-topic] tbody"); g.fill("[aria-label='Buscar en el inventario']","structure"); ok("the inventory is searched","structure.py" in g.inner_text("[data-topic]") and "Blueprint" not in g.inner_text("[data-topic] table") and "No se encontr" not in g.inner_text("[data-topic]"))
    ok("the evaluations have no result", t[7].count("Aún no evaluado")==4)
    g.goto(U+"/metodologia?tema=senal"); g.wait_for_selector("[role=tab]"); t=[]
    for i in range(6): g.locator("[role=tab]").nth(i).click(); t.append(g.inner_text("[role=tabpanel]"))
    ok("the six steps of a signal, with the pivot first", len(set(t))==6 and "tres velas anteriores ni de las tres siguientes" in t[0] and "la última vela nunca puede ser un pivote" in t[0]); g.click("button:text-is('Bajista')"); g.locator("[role=tab]").nth(3).click(); ok("the bearish side is its mirror","Esta sube hasta tocarla y cierra por debajo" in g.inner_text("[role=tabpanel]"))
    g.locator("[role=tab]").nth(1).click(); ok("the condition marks its four pivots", g.locator("[role=tabpanel] svg circle").count()==4)
    # 5. the cut of the data, and the clock
    band=g.inner_text("[role=note]"); ok("the cut of the data and the clock are two dates", "Corte: 30 dic 2026, 18:20" in band and "Ahora:" in band and band.split("Ahora:")[1].split("Costa Rica")[0].strip() not in band.split("Ahora:")[0])
    g.click("text=Modo claro"); ok("light mode", g.evaluate("document.documentElement.className")=="light"); g.reload(); ok("and it stays after reloading", g.evaluate("document.documentElement.className")=="light")
    g.goto(U); g.wait_for_selector("text=Series al día"); g.click("text=Operacional"); g.wait_for_timeout(600)
    for u in ("/","/precios","/senales","/salud","/salud?activo=ETHUSDT"):
        g.goto(U+u); g.wait_for_timeout(700); m=g.inner_text("main"); ok(f"operational {u}: no synthetic value","No disponible" in m and "60,000" not in m and "Verificada" not in m and "DATOS SINTÉTICOS" not in g.inner_text("body") and "Corte:" not in g.inner_text("body") and g.locator("canvas").count()==0)
    g.route("**/api/v1/**",lambda r:r.abort()); n=len(bad); g.goto(U+"/salud"); g.wait_for_timeout(700); ok("without the backend it says that there is no connection","Sin conexión" in g.inner_text("main")); del bad[n:]
    ok("no error in the console and no request to another site", not bad); print(bad[:5])
    q=b.new_page(viewport=dict(width=390,height=844)); q.goto(U); q.click("[aria-label='Abrir menú']"); q.click("nav >> text=Salud del sistema"); q.wait_for_timeout(700); ok("phone: the menu opens, goes and closes", q.inner_text("h1")=="Salud del sistema" and not q.is_visible("nav >> text=General"))
    x=b.new_context(viewport=dict(width=390,height=844),has_touch=True,is_mobile=True); q=x.new_page(); q.goto(U+"/precios?activo=BTCUSDT&marco=4h"); q.wait_for_timeout(900); q.locator(".chart").scroll_into_view_if_needed(); k=q.locator(".chart").bounding_box(); h=k["y"]+k["height"]*.35; cdp=x.new_cdp_session(q); at0=seen(q)
    def touch(kind,*xs): cdp.send("Input.dispatchTouchEvent",dict(type=kind,touchPoints=[dict(x=k["x"]+v,y=h,id=i) for i,v in enumerate(xs)]))
    touch("touchStart",80); [touch("touchMove",80+10*i) for i in range(1,13)]; touch("touchEnd"); q.wait_for_timeout(300); at1=seen(q); ok(f"phone: one finger moves: {at0} -> {at1}", D(at1.split(" a ")[0])<D(at0.split(" a ")[0]))
    touch("touchStart",120,180); [touch("touchMove",120-7*i,180+7*i) for i in range(1,11)]; touch("touchEnd"); q.wait_for_timeout(300); ok(f"phone: two fingers zoom: {seen(q)}", days(seen(q))<days(at1)*.7)
    for th in("dark","light"):
        g=b.new_page(); g.context.add_cookies([dict(name="theme",value=th,url=U)]); g.goto(U)
        low=g.evaluate("""()=>{const s=getComputedStyle(document.documentElement),h=n=>s.getPropertyValue('--'+n).trim(),L=x=>{const a=[1,3,5].map(i=>parseInt(x.length==4?x[(i+1)/2]+x[(i+1)/2]:x.slice(i,i+2),16)/255).map(v=>v<=.03928?v/12.92:((v+.055)/1.055)**2.4);return .2126*a[0]+.7152*a[1]+.0722*a[2]},C=(a,b)=>{const[x,y]=[L(a),L(b)].sort((p,q)=>q-p);return(x+.05)/(y+.05)};let m=[99];for(const f of['ink','soft','mut','accent','up','down','side','warn'])for(const b of['bg','panel'])m.push(+C(h(f),h(b)).toFixed(2));m.push(C(h('synth'),h('synth-bg')));return Math.min(...m)}""")
        ok(f"contrast, {th}: the lowest of the text colours is {low}:1", low>=4.5)
    for w in (360,768,1024,1512,2560):
        g=b.new_page(viewport=dict(width=w,height=900)); wide=[]
        for u in ("/","/precios","/senales","/salud",*(f"/metodologia?tema={x}" for x in topics)):
            g.goto(U+u); g.wait_for_timeout(450)
            if g.evaluate("document.documentElement.scrollWidth")>w: wide.append(u)
        ok(f"nothing is wider than a screen of {w}", not wide); g.close()
    print(sum(x for _,x in R),"of",len(R)); sys.exit(any(not x for _,x in R))
