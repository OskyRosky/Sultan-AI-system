"""Count how often the proposed D2 signal rule triggers on BTC and ETH 4h.

Diagnostic, read-only. It never computes what happened after a trigger and stops
before 2026-01-01. Needs pandas and pyarrow.
Usage: python3 diagnostic_d2_case_count.py
"""
from pathlib import Path
import glob,os,math,pandas as pd,numpy as np
R=Path(__file__).resolve().parents[2]/"data/curated/ohlcv"
END=pd.Timestamp("2026-01-01",tz="UTC")
def load(s,tf):
    d=pd.concat([pd.read_parquet(f,columns=["timestamp","open","high","low","close","volume"]) for f in glob.glob(f"{R}/{s}/{tf}/*.parquet")])
    d=d.drop_duplicates("timestamp",keep="last").sort_values("timestamp"); return d[d.timestamp<END].reset_index(drop=True)
def count(d,K=3,LB=120,W=30):
    h,l,c,v=[d[x].astype(float).values for x in("high","low","close","volume")]; n=len(d)
    pc=np.r_[np.nan,c[:-1]]; tr=np.nanmax([h-l,abs(h-pc),abs(l-pc)],axis=0); atr=pd.Series(tr).rolling(14).mean().values
    vm=pd.Series(v).shift(1).rolling(20).mean().values
    ph=[i for i in range(K,n-K) if h[i]==h[i-K:i+K+1].max()]; pl=[i for i in range(K,n-K) if l[i]==l[i-K:i+K+1].min()]
    out=[]; last={"alcista":-10**9,"bajista":-10**9}; st={"alza":0,"baja":0,"rango":0}; a=b=0
    for t in range(150,n):
        while a<len(ph) and ph[a]+K<t: a+=1
        while b<len(pl) and pl[b]+K<t: b+=1
        H,L=ph[:a],pl[:b]
        if len(H)<2 or len(L)<2 or not atr[t-1]>0: continue
        s="alza" if h[H[-1]]>h[H[-2]] and l[L[-1]]>l[L[-2]] else "baja" if h[H[-1]]<h[H[-2]] and l[L[-1]]<l[L[-2]] else "rango"
        st[s]+=1; w=.5*atr[t-1]
        for side,P,x in(("alcista",L,l),("bajista",H,h)):
            if (side=="alcista" and s=="baja") or (side=="bajista" and s=="alza") or t-last[side]<W: continue
            piv=[x[i] for i in P[-60:] if i>=t-LB]
            for z in reversed(piv):
                g=[p for p in piv if abs(p-z)<=w/2]
                if len(g)<2: continue
                lo,hi=min(g),max(g)
                if hi-lo<w: m=(hi+lo)/2; lo,hi=m-w/2,m+w/2
                ok=(l[t]<=hi and c[t]>hi and c[t-1]>=lo) if side=="alcista" else (h[t]>=lo and c[t]<lo and c[t-1]<=hi)
                if ok: out.append((side,v[t]>=1.5*vm[t])); last[side]=t; break
    return n,out,st
for s in("BTCUSDT","ETHUSDT"):
    d=load(s,"4h"); n,o,st=count(d); f=lambda a,b:sum(x==(a,b) for x in o)
    print(s,n,d.timestamp.iloc[0].date(),d.timestamp.iloc[-1],"alcista alto/normal",f("alcista",True),f("alcista",False),"bajista",f("bajista",True),f("bajista",False),st)
z=1.96+.8416
for p,q in((.5,.6),(.5,.65),(.5,.55)): print(p,q,"n por grupo",math.ceil(z*z*(p*(1-p)+q*(1-q))/(p-q)**2))
z=2.2414+.8416
for p,q in((.5,.6),(.5,.65)): print("alfa .025",p,q,math.ceil(z*z*(p*(1-p)+q*(1-q))/(p-q)**2))
