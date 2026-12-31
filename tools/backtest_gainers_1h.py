"""24h-Gewinner um 09:00 (Europe/Berlin) kaufen, Exit 16:00, auf 1h-Kerzen (TradingView-Export, format=columns).
Aufruf: python3 backtest_gainers_1h.py TOKEN=datei.json ..."""
import json,sys,statistics as st
from backtest_1h import prep,trade
def bt(Q,thr=.08,s=1,fee=.001,tps=(1.5,3),k=1.25):
    out=[]
    for tok,d in Q.items():
        for i in range(250,len(d['t'])-8):
            l=d['loc'][i]
            if l.weekday()>4 or l.hour!=8 or d['c'][i]/d['c'][i-24]-1<thr:continue
            R=k*d['atr'][i];E,p,_=trade(d,i+1,s,R,tps,16);out.append((d['t'][i],tok,(p-fee*E)/R))
    return sorted(out)
def rep(n,r):
    x=[a[2] for a in r];m=st.mean(x);g={}
    for a in r:g.setdefault(a[0]//86400,[]).append(a[2]-m)
    se=sum(sum(v)**2 for v in g.values())**.5/len(x);h=len(x)//2
    print(f"{n}: n={len(x)} Treffer={sum(y>0 for y in x)/len(x):.0%} netto={m:+.3f} SE={se:.3f} H1={st.mean(x[:h]):+.2f} H2={st.mean(x[h:]):+.2f}")
if __name__=='__main__':
    Q={n:prep(json.load(open(f))['bars']) for n,f in (a.split('=',1) for a in sys.argv[1:])}
    rep('>=8% Long',bt(Q));rep('>=8% Long + Slippage',bt(Q,fee=.002));rep('>=8% Short',bt(Q,s=-1));rep('jeden Tag Long',bt(Q,-9))
