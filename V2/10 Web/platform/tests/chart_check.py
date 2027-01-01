"""The chart of candles, in a real browser (Playwright, Chromium), against the platform running: history, date, line of figures, keyboard, measure, scale and full screen. INVENTED DATA.

  python3 chart_check.py      SULTAN_URL to ask another address. Exit code 1 if anything fails.
"""
import json, os, re, sys, time, urllib.request
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from playwright.sync_api import sync_playwright
U=os.environ.get("SULTAN_URL","http://127.0.0.1:3001"); R=[]; UTC=timezone.utc; M="ene feb mar abr may jun jul ago sept oct nov dic".split(); STEP={"4h":14400,"1d":86400}
def ok(n,c): R.append((n,bool(c))); print("ok  " if c else "FAIL",n,flush=True)
api=lambda r:json.load(urllib.request.urlopen(f"{U}/api/v1/{r}&view=demo"))["data"]
def whole(pair,tf):
    out=api(f"candles?pair={pair}&timeframe={tf}")
    while out["earlier"]:
        p=api(f"candles?pair={pair}&timeframe={tf}&before={out['t'][0]}"); out={k:(p[k]+out[k] if isinstance(out[k],list) else out[k]) for k in out}|{"earlier":p["earlier"]}
    return out
T=lambda x:int(datetime.fromisoformat(x).replace(tzinfo=UTC).timestamp()); num=lambda x:Decimal(x.replace(",","").replace("−","-").replace("+",""))
def when(t): d=datetime.fromtimestamp(t,UTC)-timedelta(hours=6); return f"{d.day:02d} {M[d.month-1]} {d.year}, {d:%H:%M}"
BTC=whole("BTCUSDT","4h"); at={t:i for i,t in enumerate(BTC["t"])}
with sync_playwright() as p:
    b=p.chromium.launch(); c=b.new_context(viewport=dict(width=1512,height=950)); g=c.new_page(); bad=[]
    g.on("console",lambda m:bad.append(m.text[:200]) if m.type in("error","warning") else None); g.on("pageerror",lambda e:bad.append(str(e)[:200])); g.on("request",lambda r:bad.append(r.url) if r.url.startswith("http") and not r.url.startswith(U) else None)
    def go(u,q=None): q=q or g; q.goto(U+u); q.wait_for_selector(".chart canvas"); q.wait_for_timeout(500)
    S=lambda x:f"[data-side='{x}'] " if x else ""
    held=lambda:int(g.inner_text("[data-held]").split(" velas")[0].split()[-1].replace(",","")); period=lambda x="",q=None:(q or g).inner_text(S(x)+"[data-period]"); said=lambda x="":" ".join(g.locator(S(x)+"[data-said]").all_inner_texts())
    opened=lambda x="",q=None:(lambda v:int(v) if v else None)((q or g).get_attribute(S(x)+"[data-ohlcv]","data-open")); line=lambda x="":g.inner_text(S(x)+"[data-ohlcv]").replace("\n"," ")
    def figures(x="",q=None): return [e.get_attribute("title").split(": ")[1] for e in (q or g).locator(S(x)+"[data-ohlcv] span[title]").all() if ": " in e.get_attribute("title")]
    def date_(d,x=""):
        if not g.locator(S(x)+"[data-goto]").count(): g.click(S(x)+"[aria-label='Ir a una fecha']")
        g.fill(S(x)+"[name=day]",d); g.click(S(x)+"[data-goto] button"); g.wait_for_timeout(200); g.wait_for_selector(S(x)+"[data-over=cursor]",timeout=20000); g.wait_for_timeout(200)
    of=lambda s,i:[str(s["trades"][i]),*(s[k][i] for k in("o","h","l","c","base","usdt"))]
    box=lambda x="",q=None:(q or g).locator(S(x)+".chart").bounding_box()
    # 1. the whole history
    go("/precios?activo=BTCUSDT&marco=4h"); ok("it opens with the last 1,000, and says that there are more", held()==1000 and "vienen al retroceder" in g.inner_text("[data-held]"))
    k=box(); g.mouse.move(k["x"]+400,k["y"]+120); seen=[]
    g.evaluate("""()=>{const e=document.querySelector('[data-period]');window.told=[e.textContent];new MutationObserver(()=>{if(told.at(-1)!==e.textContent)told.push(e.textContent)}).observe(e,{characterData:true,subtree:true,childList:true})}""")      # each text that the period has had, also for an instant
    for _ in range(14): g.mouse.wheel(-260,0); g.wait_for_timeout(160); seen.append((period(),held()))
    firsts=[re.sub(r"^(\d+ \w+) a .* (\d{4})$",r"\1 \2",x[0]) if len(x[0].split(" a ")[0].split())==2 else x[0].split(" a ")[0] for x in seen]; D=lambda x:datetime(int(x.split()[2]),M.index(x.split()[1])+1,int(x.split()[0])); ds=[D(x) for x in firsts]; jumps=[(a-z).days for a,z in zip(ds,ds[1:])]
    ok(f"going back brings the earlier pages, {seen[0][1]:,} to {seen[-1][1]:,}, and what is seen never jumps", seen[-1][1]>=2000 and all(0<=j<=max(40,2*sorted(jumps)[len(jumps)//2]) for j in jumps) and ds[-1]<ds[0])
    first=lambda t:(lambda h,z:D(" ".join([*h[:2],(h+[z[-1]])[2]])))(t.split(" a ")[0].split(),t.split(" a ")[1].split()); every=[first(t) for t in g.evaluate("told") if t]; ok(f"nor for an instant, when a page arrives: {len(every)} texts of the period",len(every)>=14 and all(abs((a-z).days)<=60 for a,z in zip(every,every[1:])))
    t0=time.time(); g.click("button:text-is('Todo')"); g.wait_for_selector("[data-held]:has-text('completa')",timeout=40000); took=time.time()-t0; g.wait_for_timeout(300); ok(f"Todo: from the first to the last one, 20,520 candles, in {took:.1f} s", held()==20520==len(BTC["t"]) and period()=="16 ago 2017 a 30 dic 2026" and took<8)
    good=[]
    for a,tf in(("BTCUSDT","1d"),("TAOUSDT","4h"),("PEPEUSDT","1d"),("XMRUSDT","4h"),("TWTUSDT","4h")):
        n=api(f"price?pair={a}&timeframe={tf}")["coverage"]["candles"]; go(f"/precios?activo={a}&marco={tf}"); g.click("button:text-is('Todo')"); g.wait_for_selector("[data-held]:has-text('completa')",timeout=40000); good.append(held()==n)
    ok("and in other assets, in 4h and 1D", all(good))
    # 2. a date
    go("/precios?activo=BTCUSDT&marco=4h"); date_("2020-03-15"); i=at[T("2020-03-15T08:00")]; ok("a date of years ago: its first candle in Costa Rica, in the middle and pointed at", opened()==BTC["t"][i] and when(BTC["t"][i]) in line() and figures()==of(BTC,i) and held()>10000 and D(period().split(" a ")[0]+(" 2020" if len(period().split(" a ")[0].split())==2 else ""))<datetime(2020,3,15))
    date_("2018-02-08"); ok("a date that is a gap: it says so, with no figure", "no hay vela en los datos" in said() and "No se rellena" in line() and opened() is None and figures()==[])
    w0=g.get_attribute("[name=day]","min"); g.evaluate("document.querySelector('[name=day]').removeAttribute('min');document.querySelector('[name=day]').removeAttribute('max')"); date_("2010-01-01"); ok("before the first one", "La historia empieza el 16 ago 2017, 22:00" in said() and opened()==BTC["t"][0] and "Primera vela" in line())
    date_("2030-01-01"); ok("after the last one", "La última vela es del 30 dic 2026, 14:00" in said() and opened()==BTC["t"][-1])
    go("/precios?activo=BTCUSDT&marco=1d"); date_("2019-07-04"); ok("in 1D, the candle of that UTC day", opened()==T("2019-07-04T00:00") and "00:00 UTC" in line())
    # 3. the line: under the pointer, as it is in the source; and the box
    go("/precios?activo=SHIBUSDT&marco=4h"); SH=whole("SHIBUSDT","4h"); si={t:i for i,t in enumerate(SH["t"])}; k=box(); same=True; tried=set()
    for x in range(20,int(k["width"]-120),37):
        g.mouse.move(k["x"]+x,k["y"]+130); g.wait_for_timeout(60); t=opened(); tried.add(t); i=si[t]; f=of(SH,i); tip=g.inner_text(".chart"); vals=[num(x_) for x_ in g.locator("[data-ohlcv] [data-value]").all_inner_texts() if "%" not in x_]
        same&=figures()==f and vals==[Decimal(v) for v in f] and when(t) in line() and when(t) in tip and all(f"{Decimal(v):,f}".rstrip("0").rstrip(".") in tip.replace(" ","") or Decimal(v) in [num(z) for z in re.findall(r"[\d,]+\.?\d*",tip)] for v in f)
    ok(f"under the pointer, {len(tried)} candles: line, box and source say the same, digit by digit", same and len(tried)>15)
    ok("two volumes, each with its unit", re.search(r"Volumen ?[\d,.]+ ?SHIB ?[\d,.]+ ?USDT",line().replace("\n"," ")) and "Volumen, SHIB" in g.inner_text(".chart") and "Volumen, USDT" in g.inner_text(".chart") and "Volumen en SHIB" in g.inner_text("main"))
    g.click("[aria-label='Recuadro con los valores de la vela']"); g.mouse.move(k["x"]+300,k["y"]+130); g.wait_for_timeout(150); t=opened(); ok("the box can be taken away, and the line stays", "Contra su media" not in g.inner_text(".chart") and t in si)
    g.mouse.move(600,5); g.wait_for_timeout(150); ok("with nothing pointed at, the last candle", opened()==SH["t"][-1] and "Última vela" in line()); hs=set()
    for a in("BTCUSDT","PEPEUSDT"):
        go(f"/precios?activo={a}&marco=4h"); k=box()
        for x in(100,500,760): g.mouse.move(k["x"]+x,k["y"]+120); g.wait_for_timeout(80); hs.add((a,box()["y"]))
    ok("the chart does not move while the figures change", len(hs)==2)
    # 4. candle by candle
    go("/precios?activo=BTCUSDT&marco=4h"); n=len(BTC["t"]); g.focus(".chart"); g.keyboard.press("ArrowLeft"); g.wait_for_timeout(60); a=[opened()]
    for _ in range(40): g.keyboard.press("ArrowLeft"); g.wait_for_timeout(12); a.append(opened())
    ok("the keyboard goes candle by candle, over a gap of 3 and without leaving any", a==[BTC["t"][n-1-j] for j in range(41)] and g.locator("[data-over=cursor]").count()==1 and "Apertura" in g.locator("[aria-live=polite].sr-only").last.inner_text()); g.keyboard.press("ArrowRight"); g.wait_for_timeout(60); ok("and forwards", opened()==a[-2])
    edge=BTC["t"][n-1000]; d0=(datetime.fromtimestamp(edge,UTC)+timedelta(days=1)).strftime("%Y-%m-%d"); date_(d0); g.focus(".chart"); x0=opened(); a=[]
    for _ in range(20): g.keyboard.press("ArrowLeft"); g.wait_for_timeout(120); a.append(opened())
    ok("also from one page to the one before", a==[BTC["t"][at[x0]-j-1] for j in range(20)] and a[-1]<edge)
    g.keyboard.press("Home"); g.wait_for_selector("[data-held]:has-text('completa')",timeout=40000); g.wait_for_timeout(400); x1=opened(); g.keyboard.press("End"); g.wait_for_timeout(400); ok("Inicio and Fin: the first one and the last one", x1==BTC["t"][0] and opened()==BTC["t"][-1]); g.keyboard.press("Escape"); g.wait_for_timeout(80); ok("Escape leaves the candle", g.locator("[data-over=cursor]").count()==0)
    # 5. measure
    def told(x="",q=None): return (q or g).inner_text(S(x)+"[data-measure]").replace("\n"," ")
    def right(text,i,j):
        i,j=min(i,j),max(i,j); d=Decimal(BTC["c"][j])-Decimal(BTC["c"][i]); q=(Decimal(BTC["c"][j])/Decimal(BTC["c"][i])-1)*100; miss=sum(BTC["missing"][i+1:j+1])
        nums=re.search(r"([+−]?[\d.]+)% .*?([+−]?[\d,.]+) USDT ([\d,]+) velas?",text); return bool(nums) and abs(num(nums[1])-q)<Decimal("0.0051") and num(nums[2])==d and num(nums[3])==j-i and when(BTC["t"][i]) in text and when(BTC["t"][j]) in text and ((f"Faltan {miss} velas" in text) if miss else "Faltan" not in text)
    go("/precios?activo=BTCUSDT&marco=4h"); g.click("[aria-label='Medir entre dos velas']"); k=box(); g.mouse.move(k["x"]+200,k["y"]+120); g.wait_for_timeout(80); i=at[opened()]; g.mouse.click(k["x"]+200,k["y"]+120); g.wait_for_timeout(80); half="Elige la segunda vela" in told(); g.mouse.move(k["x"]+500,k["y"]+150); g.wait_for_timeout(100); j=at[opened()]; live=right(told(),i,j); g.mouse.click(k["x"]+500,k["y"]+150); g.mouse.move(k["x"]+300,k["y"]+150); g.wait_for_timeout(100)
    ok("two clicks: change, difference, candles and time, equal to another calculation", half and live and right(told(),i,j) and "De cierre a cierre" in told() and g.locator("[data-over=measure]").count()==1)
    p0=period(); g.mouse.move(k["x"]+420,k["y"]+120); g.wait_for_timeout(80); g.mouse.down(); g.mouse.move(k["x"]+640,k["y"]+140,steps=8); g.wait_for_timeout(80); g.mouse.up(); g.wait_for_timeout(120); z=g.locator("[data-over=measure]").bounding_box(); ok("dragging measures too, without moving the chart", period()==p0 and abs(z["x"]-k["x"]-420)<4 and abs(z["x"]+z["width"]-k["x"]-640)<4 and "De cierre a cierre" in told())
    g.click("[aria-label='Quitar la medida']"); g.wait_for_timeout(80); ok("and it is taken away", g.locator("[data-measure],[data-over=measure]").count()==0 and g.get_attribute(".chart","data-mode")=="select")
    date_("2018-02-07"); g.focus(".chart"); i=at[opened()]; g.keyboard.press("m"); [g.keyboard.press("ArrowRight") for _ in range(12)]; g.keyboard.press("m"); g.wait_for_timeout(150); ok("with the keyboard, over a gap of 7: it says how many are missing", right(told(),i,i+12) and "Faltan 7 velas" in told())
    w=box(); g.keyboard.press("Escape"); date_("2018-02-08"); g.click("[aria-label='Medir entre dos velas']"); z=g.locator("[data-over=cursor]").bounding_box(); g.mouse.click(z["x"]+z["width"]/2,box()["y"]+100); g.wait_for_timeout(120); ok("nothing is measured from a gap", "no se mide desde un hueco" in said() and "Elige la primera vela" in told())
    # 6. scale
    go("/precios?activo=BTCUSDT&marco=4h"); g.click("button:text-is('Todo')"); g.wait_for_selector("[data-held]:has-text('completa')",timeout=40000); g.wait_for_timeout(300); p0=period(); k=box(); g.mouse.move(k["x"]+300,k["y"]+120); g.wait_for_timeout(500); f0=figures(); q0=g.locator(".chart").screenshot(); g.click("button:text-is('Log')"); k=box(); g.mouse.move(k["x"]+300,k["y"]+120); g.wait_for_timeout(300); ok("the logarithmic scale changes the drawing, and neither the period nor the figures", g.get_attribute("button:text-is('Log')","aria-pressed")=="true" and period()==p0 and figures()==f0 and g.locator(".chart").screenshot()!=q0)
    g.click("button:text-is('Log')"); k=box(); g.mouse.move(k["x"]+300,k["y"]+120); g.wait_for_timeout(300); ok("and back to the linear one, the same drawing as before", g.locator(".chart").screenshot()==q0)
    # 7. full screen
    go("/senales?activo=BTCUSDT&marco=4h"); p0=period(); g.click("[aria-label='Pantalla completa']"); g.wait_for_timeout(500); f=g.locator("[data-full]").bounding_box(); ok("full screen: the whole of it, with its asset and DATOS SINTÉTICOS in sight", f["width"]>=1500 and f["height"]>=900 and "BTC/USDT" in g.inner_text("[data-full]") and "DATOS SINTÉTICOS" in g.inner_text("[data-full]") and period()==p0)
    g.focus(".chart"); g.keyboard.press("ArrowLeft"); g.wait_for_timeout(100); inside=opened() is not None; g.click("[aria-label='Salir de pantalla completa']"); g.wait_for_timeout(400); ok("everything works inside, and it goes back", inside and g.locator("[data-full]").count()==0 and g.evaluate("document.fullscreenElement")is None); g.focus(".chart"); g.keyboard.press("f"); g.wait_for_timeout(300); z=g.locator("[data-full]").count(); g.keyboard.press("f"); g.wait_for_timeout(300); ok("with the F key too", z==1 and g.locator("[data-full]").count()==0)
    # in the other two pages
    go("/senales?activo=NEARUSDT&marco=4h"); marks0=g.locator("tbody tr").count(); date_("2022-05-10"); ok("Señales: a date from before its signals has its candle, and the list does not change", opened()==T("2022-05-10T08:00") and g.locator("tbody tr").count()==marks0)
    g.goto(U+"/activo?activo=NEARUSDT"); g.wait_for_selector("[data-group]"); g.wait_for_timeout(700); date_("2023-08-14","4h"); t=opened("4h"); z=g.locator("[data-side='1d'] [data-mark=closed]").count(); s1=g.inner_text("[data-days]")
    g.click("[data-side='1d'] button:text-is('Todo')"); g.wait_for_timeout(1500); m={e.get_attribute("data-mark"):int(e.get_attribute("data-from")) for e in g.locator("[data-side='1d'] [data-mark]").all()}; g.focus("[data-side='4h'] .chart"); g.keyboard.press("ArrowRight"); g.wait_for_timeout(150); m2={e.get_attribute("data-mark"):int(e.get_attribute("data-from")) for e in g.locator("[data-side='1d'] [data-mark]").all()}; day=lambda t:((t+14400)//86400*86400-86400,t//86400*86400)
    ok("the asset: in old candles too, and with the keyboard, the day that had closed and its own one", t==T("2023-08-14T08:00") and (m.get("closed"),m.get("open"))==day(t) and (m2.get("closed"),m2.get("open",m2.get("closed")))==day(t+14400) and when(t+14400)[:6] in s1)
    # 8. what fails
    q=c.new_page(); fail=[True]; q.route("**/api/v1/candles?*before=*",lambda r:r.fulfill(status=503,body="{}") if fail[0] else r.continue_()); q.goto(U+"/precios?activo=BTCUSDT&marco=4h"); q.wait_for_selector(".chart canvas"); q.wait_for_timeout(400); f0=opened("",q); q.click("button:text-is('Todo')"); q.wait_for_timeout(700); m=q.inner_text("[data-said]"); stays="1,000 velas" in q.inner_text("[data-held]") and opened("",q)==f0; fail[0]=False; q.click("text=Reintentar"); q.wait_for_timeout(1200); ok("if the earlier ones do not come: it says so, what there was stays, and it can be tried again", "No se pudo traer la historia anterior" in m and stays and "1,000 velas" not in q.inner_text("[data-held]")); q.close()
    q=c.new_page()
    def lose(r): a=r.fetch(); j=a.json(); d=j["data"]; [d.__setitem__(x,d[x][:-1]) for x in d if isinstance(d[x],list) or x=="state"]; r.fulfill(response=a,json=j)
    q.route("**/api/v1/candles?*before=*",lose); q.goto(U+"/precios?activo=BTCUSDT&marco=4h"); q.wait_for_selector(".chart canvas"); q.wait_for_timeout(400); q.click("button:text-is('Todo')"); q.wait_for_timeout(700); ok("a page that lacks one candle is not joined", "No se pudo traer" in q.inner_text("[data-said]") and "1,000 velas" in q.inner_text("[data-held]")); q.close()
    # 9. state of the price, without the signals
    say=lambda a,tf:(go(f"/precios?activo={a}&marco={tf}"),g.inner_text("[data-price-state]"),g.get_attribute("[data-last-close]","title"))[1:]
    x=say("BTCUSDT","4h"); y=say("ETHUSDT","4h"); z=say("SUSHIUSDT","4h"); E=whole("ETHUSDT","4h"); ok("a candle that is not confirmed is never the price", "Al día" in x[0] and "inventado" not in x[0] and "Falta confirmar" in y[0] and y[1]==E["c"][-2] and E["state"][-1]=="p")
    g.goto(U+"/precios?activo=ETHUSDT&marco=4h"); g.wait_for_selector(".chart canvas"); g.wait_for_timeout(300); ok("and it has its label in the line", "Sin confirmar" in line())
    g.goto(U+"/precios?activo=SUSHIUSDT&marco=4h"); g.wait_for_selector(".chart canvas"); g.click("button:text-is('Todo')"); g.wait_for_selector("[data-held]:has-text('completa')",timeout=40000); ok("SUSHI: its whole history stays, dimmed, and it says that its state is invented", "Atrasado: faltan 42 velas. No es el precio de ahora" in z[0] and "inventado para la demostración: no dice nada de SUSHI" in z[0] and held()>13000 and g.locator("[data-last-close]").evaluate("e=>getComputedStyle(e).color")==g.evaluate("(()=>{const e=document.createElement('i');e.style.color='var(--mut)';document.body.append(e);const c=getComputedStyle(e).color;e.remove();return c})()"))
    # the price of now: what grows old, and what fails after a good one
    q=c.new_page(); way=[None]
    def live(r):
        if way[0]=="fail": r.fulfill(status=503,body="{}"); return
        a=r.fetch(); j=a.json()
        if way[0]: [j["data"][k].__setitem__("age",way[0]) for k in("price","candle")]
        r.fulfill(response=a,json=j)
    q.route("**/api/v1/live?**",live); q.goto(U+"/precios?activo=BTCUSDT&marco=4h"); q.wait_for_selector("[data-live=on]"); firm=q.get_attribute("[data-last-close]","title"); again=lambda:(q.evaluate("dispatchEvent(new Event('focus'))"),q.wait_for_timeout(500)); got=[]
    for w in(31000,59000,61000,None,"fail",None): way[0]=w; again(); got.append(q.get_attribute("[data-live]","data-live"))
    ok("the price of now: dimmed from 30 seconds on, gone after 60, gone at once if the question fails, and back with the next one. The closed one does not change", got==["dim","dim","off","on","off","on"] and q.get_attribute("[data-last-close]","title")==firm); print(got) if got!=["dim","dim","off","on","off","on"] else None; q.close()
    # 10. speed, with everything
    JS="""async()=>{const el=document.querySelector('.chart'),r=el.getBoundingClientRect(),f=(o)=>el.dispatchEvent(new WheelEvent('wheel',{bubbles:true,cancelable:true,clientX:r.x+r.width*.5,clientY:r.y+80,...o})),go=async(o,n)=>{const t=[];for(let i=0;i<n;i++){const a=performance.now();f(o);await new Promise(q=>requestAnimationFrame(()=>setTimeout(q)));t.push(performance.now()-a)}t.sort((a,b)=>a-b);return t[n>>1]};return [await go({deltaY:-30},25),await go({deltaX:60},25),await go({deltaY:60},25)].map(Math.round)}"""
    go("/precios?activo=BTCUSDT&marco=4h"); g.click("button:text-is('Todo')"); g.wait_for_selector("[data-held]:has-text('completa')",timeout=40000); g.wait_for_timeout(500); v=g.evaluate(JS); ok(f"with 20,520 candles, each step of zoom in, moving and zoom out: {v[0]}, {v[1]} and {v[2]} ms", max(v)<120)
    ok("no error in the console and no request to another site", not bad); print(bad[:4]) if bad else None
    # 11. sizes, finger and operational
    t=b.new_context(viewport=dict(width=390,height=844),has_touch=True,is_mobile=True).new_page(); go("/precios?activo=BTCUSDT&marco=4h",t); t.locator(".chart").scroll_into_view_if_needed(); k=t.locator(".chart").bounding_box(); last=opened("",t); t.touchscreen.tap(k["x"]+120,k["y"]+120); t.wait_for_timeout(250); a=opened("",t); t.click("[aria-label='Medir entre dos velas']"); t.wait_for_timeout(200); t.locator(".chart").scroll_into_view_if_needed(); k=t.locator(".chart").bounding_box(); t.touchscreen.tap(k["x"]+80,k["y"]+100); t.wait_for_timeout(200); t.touchscreen.tap(k["x"]+200,k["y"]+100); t.wait_for_timeout(250)
    ok("phone: a finger points at a candle and measures, and nothing is wider than the screen", a!=last and "De cierre a cierre" in told("",t) and t.evaluate("document.documentElement.scrollWidth")<=390)
    wide=True
    for w in(360,768,1024,1440,1920,2560):
        g.set_viewport_size(dict(width=w,height=950))
        for u in("/precios?activo=PEPEUSDT&marco=4h","/senales?activo=BTCUSDT&marco=4h","/activo?activo=SHIBUSDT"): g.goto(U+u); g.wait_for_selector(".chart canvas"); g.wait_for_timeout(250); wide&=g.evaluate("document.documentElement.scrollWidth")<=w or print(w,u)
    ok("six widths, three pages: nothing is wider than the screen", wide); g.set_viewport_size(dict(width=1512,height=950))
    c.add_cookies([dict(name="view",value="operational",url=U)]); g.goto(U+"/precios?activo=BTCUSDT"); g.wait_for_timeout(600); m=g.inner_text("main"); ok("operational: not connected, without any figure", "Sin conexión con los precios reales" in m and g.locator("canvas,[data-ohlcv]").count()==0 and not re.search(r"\d,\d{3}",m))
    print(sum(x for _,x in R),"of",len(R)); sys.exit(any(not x for _,x in R))
