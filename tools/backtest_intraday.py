"""Backtest der Tagesroutine auf 15m-Kerzen (TradingView-Export, format=columns).
Aufruf: python3 -I backtest_intraday.py TOKEN=datei.json ... (BTC ist Pflicht)."""
import json, sys, statistics as st
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
TZ = ZoneInfo("Europe/Berlin"); FEE = 0.0010  # OKX Taker 0,05 % je Seite

def ema(a, n):
    k = 2 / (n + 1); o = [a[0]]
    for x in a[1:]: o.append(o[-1] + k * (x - o[-1]))
    return o

def agg(b, sec):
    """Hoehere Zeitebene; je 15m-Kerze Index der letzten ABGESCHLOSSENEN Kerze (kein Lookahead)."""
    keys, H, L, C = [], [], [], []
    for i, t in enumerate(b['t']):
        k = t // sec
        if not keys or keys[-1] != k: keys.append(k); H.append(b['h'][i]); L.append(b['l'][i]); C.append(b['c'][i])
        else: H[-1] = max(H[-1], b['h'][i]); L[-1] = min(L[-1], b['l'][i]); C[-1] = b['c'][i]
    pos = {k: j for j, k in enumerate(keys)}
    last = [pos[t // sec] if (t + 900) % sec == 0 else pos[t // sec] - 1 for t in b['t']]
    return H, L, C, last

def prep(b):
    H, L, C, l1 = agg(b, 3600); _, _, C4, l4 = agg(b, 14400)
    tr = [H[0] - L[0]] + [max(H[i], C[i-1]) - min(L[i], C[i-1]) for i in range(1, len(C))]
    a = [tr[0]]
    for x in tr[1:]: a.append((a[-1] * 13 + x) / 14)
    e20, e50, e4 = ema(C, 20), ema(C, 50), ema(C4, 50)
    n = len(b['t']); d = dict(b)
    d['atr'] = [a[max(j, 0)] for j in l1]; d['e20'] = [e20[max(j, 0)] for j in l1]; d['e50'] = [e50[max(j, 0)] for j in l1]
    d['up4'] = [C4[max(j, 0)] > e4[max(j, 0)] for j in l4]
    vw, dh, dl = [], [], []; day = None
    for i in range(n):
        k = b['t'][i] // 86400
        if k != day: day = k; pv = v = 0; hi = -1e18; lo = 1e18
        dh.append(hi); dl.append(lo)  # Tageshoch/-tief VOR dieser Kerze
        p = (b['h'][i] + b['l'][i] + b['c'][i]) / 3; pv += p * b['v'][i]; v += b['v'][i]
        hi = max(hi, b['h'][i]); lo = min(lo, b['l'][i]); vw.append(pv / v if v else b['c'][i])
    d.update(vwap=vw, dh=dh, dl=dl)
    d['rv'] = [b['v'][i] / (sum(b['v'][i-20:i]) / 20 or 1) if i >= 20 else 0 for i in range(n)]
    d['loc'] = [datetime.fromtimestamp(t, timezone.utc).astimezone(TZ) for t in b['t']]
    return d

def manage(d, i, s, E, R, tp1, tp2, exit_min):
    """Stop zuerst; 50 % an TP1, dann Einstand; harter Ausstieg. Ergebnis in Preiseinheiten je Stueck."""
    sl = E - s * R; pnl = 0; q = 1; day = d['loc'][i].date(); mae = mfe = 0; j = i
    while j < len(d['t']) and d['loc'][j].date() == day and d['loc'][j].hour * 60 + d['loc'][j].minute < exit_min:
        adv, fav = (d['l'][j], d['h'][j]) if s > 0 else (d['h'][j], d['l'][j])
        mae = min(mae, (adv - E) * s); mfe = max(mfe, (fav - E) * s)
        if (adv - sl) * s <= 0: return pnl + q * (sl - E) * s, mae, mfe
        if q == 1 and (fav - E) * s >= tp1: pnl += .5 * tp1; q = .5; sl = E
        if q == .5 and (fav - E) * s >= tp2: return pnl + .5 * tp2, mae, mfe
        j += 1
    return pnl + q * (d['c'][j-1] - E) * s, mae, mfe

def run(D, setup, win, exit_min, k=1.25, tps=(1.5, 3)):
    btc = D['BTC']; ix = {t: i for i, t in enumerate(btc['t'])}; out = []
    for tok, d in D.items():
        done = set()
        for i in range(1000, len(d['t']) - 1):
            lt = d['loc'][i]; m = lt.hour * 60 + lt.minute + 15  # Kerzenschluss
            if lt.weekday() > 4 or lt.date() in done or not win[0] < m <= win[1]: continue
            bi = ix.get(d['t'][i])
            if bi is None: continue
            s = 1 if btc['up4'][bi] else -1; c = d['c'][i]
            if (btc['c'][bi] - btc['vwap'][bi]) * s <= 0: continue
            if setup == 'breakout': ok = d['rv'][i] >= 1.5 and (c > d['dh'][i] if s > 0 else c < d['dl'][i])
            else:
                e = d['e20'][i]; ext = d['l'][i] if s > 0 else d['h'][i]
                ok = (e - d['e50'][i]) * s > 0 and (ext - e) * s <= 0 and (c - e) * s > 0
            if not ok: continue
            done.add(lt.date()); E = d['o'][i+1]; R = k * d['atr'][i]
            p, mae, mfe = manage(d, i + 1, s, E, R, tps[0] * R, tps[1] * R, exit_min)
            out.append((d['t'][i], tok, s, p / R, (p - FEE * E) / R))
    return sorted(out)

def load(args):
    D = {}
    for a in args:
        n, f = a.split('=', 1); D[n] = prep(json.load(open(f))['bars'])
    return D

if __name__ == '__main__':
    D = load(sys.argv[1:]); b = D['BTC']; print('Zeitraum', b['loc'][1000], b['loc'][-1])
    for name, win, ex in (('09:00-10:30, Exit 16', (540, 630), 960), ('15:30-17:00, Exit 22', (930, 1020), 1320)):
        for s in ('breakout', 'pullback'):
            for k in (1.25, 2.0):
                r = run(D, s, win, ex, k)
                if not r: continue
                n = [x[4] for x in r]; h = len(n) // 2
                print(f"{name} {s:8} SL{k} n={len(n):3} Treffer={sum(x > 0 for x in n)/len(n):.0%} brutto={st.mean(x[3] for x in r):+.2f}R netto={st.mean(n):+.2f}R H1={st.mean(n[:h]):+.2f} H2={st.mean(n[h:]):+.2f} SE={st.stdev(n)/len(n)**.5:.2f} Tage={len({x[0]//86400 for x in r})}")
