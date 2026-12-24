"""Backtest der Tagesroutine auf 1h-Kerzen (TradingView-Export, format=columns), laengere Historie.
Regeln wie backtest_intraday.py, aber Signal am 1h-Schluss (09/10 bzw. 16/17 Uhr MEZ/MESZ), Einstieg naechste Kerze.
Aufruf: python3 -I backtest_1h.py TOKEN=datei.json ... (BTC ist Pflicht)."""
import json,sys,statistics as st
from datetime import datetime,timezone
from zoneinfo import ZoneInfo
TZ=ZoneInfo("Europe/Berlin");FEE=0.0010
def ema(a,n):
    k=2/(n+1);o=[a[0]]
    for x in a[1:]:o.append(o[-1]+k*(x-o[-1]))
    return o
def prep(b):
    n=len(b['t']);d=dict(b);C=b['c'];H=b['h'];L=b['l']
    a=[H[0]-L[0]]
    for i in range(1,n):a.append((a[-1]*13+max(H[i],C[i-1])-min(L[i],C[i-1]))/14)
    d['atr']=a;d['e20']=ema(C,20);d['e50']=ema(C,50)
    ks=[];C4=[]
    for i,t in enumerate(b['t']):
        if not ks or ks[-1]!=t//14400:ks.append(t//14400);C4.append(C[i])
        else:C4[-1]=C[i]
    e4=ema(C4,50);pos={k:j for j,k in enumerate(ks)};d['up4']=[]
    for t in b['t']:
        j=pos[t//14400]-(0 if (t+3600)%14400==0 else 1);j=max(j,0);d['up4'].append(C4[j]>e4[j])
    d['vwap']=[];d['dh']=[];d['dl']=[];day=None
    for i in range(n):
        k=b['t'][i]//86400
        if k!=day:day=k;pv=v=0;hi=-1e18;lo=1e18
        d['dh'].append(hi);d['dl'].append(lo);pv+=(H[i]+L[i]+C[i])/3*b['v'][i];v+=b['v'][i]
        hi=max(hi,H[i]);lo=min(lo,L[i]);d['vwap'].append(pv/v if v else C[i])
    d['rv']=[b['v'][i]/(sum(b['v'][i-20:i])/20 or 1) if i>=20 else 0 for i in range(n)]
    d['loc']=[datetime.fromtimestamp(t,timezone.utc).astimezone(TZ) for t in b['t']]
    return d
def trade(d,i,s,R,tps,ex):
    E=d['o'][i];sl=E-s*R;p=0;q=1;j=i;day=d['loc'][i].date();hit=False
    while j<len(d['t']) and d['loc'][j].date()==day and d['loc'][j].hour<ex:
        a,f=(d['l'][j],d['h'][j]) if s>0 else (d['h'][j],d['l'][j])
        if (a-sl)*s<=0:return E,p+q*(sl-E)*s,hit
        if q==1 and (f-E)*s>=tps[0]*R:p+=.5*tps[0]*R;q=.5;sl=E;hit=True
        if q==.5 and (f-E)*s>=tps[1]*R:return E,p+.5*tps[1]*R,hit
        j+=1
    return E,p+q*(d['c'][j-1]-E)*s,hit
def run(D,setup,closes,ex,k=1.25,tps=(1.5,3)):
    B=D['BTC'];ix={t:i for i,t in enumerate(B['t'])};out=[]
    for tok,d in D.items():
        done=set()
        for i in range(250,len(d['t'])-7):
            lt=d['loc'][i]
            if lt.weekday()>4 or lt.date() in done or lt.hour+1 not in closes:continue
            bi=ix.get(d['t'][i])
            if bi is None:continue
            s=1 if B['up4'][bi] else -1;c=d['c'][i]
            if (B['c'][bi]-B['vwap'][bi])*s<=0:continue
            if setup=='breakout':ok=d['rv'][i]>=1.5 and (c>d['dh'][i] if s>0 else c<d['dl'][i])
            else:
                e=d['e20'][i];x=d['l'][i] if s>0 else d['h'][i]
                ok=(e-d['e50'][i])*s>0 and (x-e)*s<=0 and (c-e)*s>0
            if not ok:continue
            done.add(lt.date());R=k*d['atr'][i];E,p,h=trade(d,i+1,s,R,tps,ex)
            out.append((d['t'][i],tok,s,p/R,(p-FEE*E)/R,h))
    return sorted(out)
if __name__=='__main__':
    D={}
    for a in sys.argv[1:]:
        n,f=a.split('=',1);D[n]=prep(json.load(open(f))['bars'])
        print(n,len(D[n]['t']),D[n]['loc'][0],D[n]['loc'][-1])
    for name,w,ex in (('Morgen 9/10->16',(9,10),16),('US 16/17->22',(16,17),22)):
        for s in ('breakout','pullback'):
            for k in (1.25,):
                r=run(D,s,w,ex,k);n=[x[4] for x in r];m=st.mean(n)
                g={}
                for x in r:g.setdefault(x[0]//86400,[]).append(x[4]-m)
                se=sum(sum(v)**2 for v in g.values())**.5/len(n)
                q=[n[len(n)*a//4:len(n)*(a+1)//4] for a in range(4)]
                print(f"{name} {s} n={len(n)} Tage={len(g)} Treffer={sum(x>0 for x in n)/len(n):.0%} TP1={sum(x[5] for x in r)/len(n):.0%} brutto={st.mean(x[3] for x in r):+.3f} netto={m:+.3f} SE={se:.3f} Viertel={[round(st.mean(x),2) for x in q]} L={sum(x[2]>0 for x in r)} netL={st.mean([x[4] for x in r if x[2]>0] or [0]):+.2f} netS={st.mean([x[4] for x in r if x[2]<0] or [0]):+.2f}")
