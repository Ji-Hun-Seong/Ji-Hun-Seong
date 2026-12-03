"""지금 봇 규칙(12차)의 '손실이 이익보다 크다 / 체결 현실성 / 실전 안전장치' 점검 — 14차
데이터·사전 처리는 chatgpt_ae.py 와 동일 (/tmp/bt, /tmp/work/events_feat.csv)
"""
import numpy as np, pandas as pd, sys
D = '/tmp/bt/'
d = pd.read_csv(D + 'kospi_all.csv.gz', dtype={'code': str}, parse_dates=['Date']); d['code'] = d.code.str.zfill(6)
C = d.pivot(index='Date', columns='code', values='Close'); O = d.pivot(index='Date', columns='code', values='Open')
if 'KPI200' in C: C.pop('KPI200'); O.pop('KPI200')
keep = [c for c in C.columns if c.isdigit() and c.endswith('0')]; C, O = C[keep], O[keep]
dates = C.index; Ci = C.values; Oi = O.values; col = {c: i for i, c in enumerate(C.columns)}
# 시장(유니버스 동일가중) 지수와 상태
ret = C.pct_change().clip(-.3, .3); EW = (1 + ret.mean(axis=1).fillna(0)).cumprod()
MK60 = EW.rolling(60).mean(); MKhi = EW.rolling(60).max()
R = pd.read_csv('/tmp/work/events_feat.csv', parse_dates=['dt'], dtype={'code': str})
R['i'] = dates.searchsorted(R['dt'], side='right')
R['mk_dd'] = [EW.iat[i - 1] / MKhi.iat[i - 1] - 1 for i in R.i]               # 신호 직전 시장 60일 고점 대비
R['mk_below60'] = [EW.iat[i - 1] < MK60.iat[i - 1] for i in R.i]
R['mk_ret20'] = [EW.iat[i - 1] / EW.iat[i - 21] - 1 for i in R.i]
R['grp'] = R.name.str.extract(r'^(한화|SNT|현대|삼성|SK|LG|롯데|GS|CJ|두산|DB|KG|HD|포스코|대한|동원|코오롱|효성|한진|HL)')[0].fillna(R.code)
CUR = (R.rep | (R.dd <= -.3)) & ~(R.mcap >= 5e12) & ~(R.amt < 0.01)
FB, FS = 0.00015, 0.00015 + 0.0018

def run(ev, size=0.2, maxpos=5, hold=10, stop=0.10, slip=0.0, entry='open', maxnew=None, grpcap=False, halt=None, halt_days=10, gapmax=0.05, start='2015-01-01'):
    ev = ev.sort_values('dt'); byday = {k: g for k, g in ev.groupby('i')}
    cash = 1.0; pos = {}; eq = []; trades = []; peak = 1.0; haltuntil = -1
    for t in range(len(dates)):
        for c in list(pos):
            p = pos[c]; j = col[c]
            if p['exit']:
                px = (Oi[t, j] if np.isfinite(Oi[t, j]) else Ci[t - 1, j]) * (1 - slip)
                cash += p['q'] * px * (1 - FS); trades.append(dict(dt=p['dt'], name=p['name'], r=px / p['px'] - 1, n=p['n'], why=p['why'])); del pos[c]
        val = cash + sum(p['q'] * (Ci[t - 1, col[k]] if np.isfinite(Ci[t - 1, col[k]]) else p['px']) for k, p in pos.items())
        peak = max(peak, val)
        if halt and val / peak - 1 <= -halt and haltuntil < t: haltuntil = t + halt_days; peak = val
        new = 0
        for _, e in (byday[t].iterrows() if t in byday else []):
            c = e.code; j = col.get(c)
            if t <= haltuntil or j is None or c in pos or len(pos) >= maxpos or not np.isfinite(Oi[t, j]) or Oi[t, j] <= 0: continue
            if maxnew and new >= maxnew: continue
            if grpcap and any(p['grp'] == e.grp for p in pos.values()): continue
            if Oi[t, j] > Ci[t - 1, j] * (1 + gapmax): continue
            base = Oi[t, j] if entry == 'open' else Ci[t - 1, j]
            px = base * (1 + slip)
            amt = min(val * size, cash)
            if amt < val * size * 0.3: continue
            q = amt / (px * (1 + FB)); cash -= amt; new += 1
            pos[c] = {'q': q, 'px': px, 'n': 0, 'exit': False, 'dt': e['dt'], 'name': e['name'], 'grp': e.grp, 'why': ''}
        for c, p in pos.items():
            j = col[c]; p['n'] += 1; cl = Ci[t, j]
            if not np.isfinite(cl): continue
            r = cl / p['px'] - 1
            if p['n'] >= hold: p['exit'] = True; p['why'] = '10일'
            if stop and r <= -stop: p['exit'] = True; p['why'] = '손절'
        eq.append(cash + sum(p['q'] * (Ci[t, col[k]] if np.isfinite(Ci[t, col[k]]) else p['px']) for k, p in pos.items()))
    e = pd.Series(eq, index=dates); e = e[e.index >= start]; e = e / e.iloc[0]; r = e.pct_change().dropna()
    cagr = lambda x: (x.iloc[-1] / x.iloc[0]) ** (365.25 / (x.index[-1] - x.index[0]).days) - 1
    yr = e.resample('YE').last().pct_change(); yr.iloc[0] = e.resample('YE').last().iloc[0] - 1
    T = pd.DataFrame(trades); T = T[T.dt >= start] if len(T) else T
    w, l = T.r[T.r > 0], T.r[T.r <= 0]
    # 월별 최악
    m = e.resample('ME').last().pct_change().dropna()
    return dict(연=cagr(e), IS=cagr(e[:'2020-12-31']), OOS=cagr(e['2021-01-01':]), MDD=(e / e.cummax() - 1).min(), Sh=r.mean() / r.std() * np.sqrt(252),
                n=len(T), 승=(T.r > 0).mean(), 평균이익=w.mean(), 평균손실=l.mean(), 손익비=-w.mean() / l.mean(), PF=w.sum() / -l.sum(), 최악거래=T.r.min(),
                손절건=(T.why == '손절').sum(), 최악월=m.min(), 최악연=yr.min()), T
def pr(nm, x):
    print(f"{nm:30s} 연 {x['연']:5.1%} IS {x['IS']:5.1%} OOS {x['OOS']:5.1%} MDD {x['MDD']:4.0%} Sh {x['Sh']:.2f} | n{x['n']:4d} 승 {x['승']:.0%} 평균이익 {x['평균이익']:+.1%} 평균손실 {x['평균손실']:+.1%} 손익비 {x['손익비']:.2f} PF {x['PF']:.2f} 최악거래 {x['최악거래']:+.0%} 최악월 {x['최악월']:+.1%}")

if __name__ == '__main__':
    G = R[CUR]
    print('== [1] 지금 규칙: 이익/손실 구조'); x, T = run(G); pr('지금 (10일+손절-10%)', x)
    print('  손실 분포(거래):', T.r[T.r <= 0].describe(percentiles=[.5, .9, .95]).round(3).to_dict())
    print('  손절로 나간 거래 평균', round(T.r[T.why == '손절'].mean(), 3), '(손절선 -10%인데 다음 날 시가 청산 → 갭으로 더 깊어짐)')
    print('  이익 거래 분위', T.r[T.r > 0].quantile([.25, .5, .75, .9]).round(3).to_dict())
    print('\n== [2] 큰 손실(거래 -8% 이하)은 어떤 공시였나 (이벤트 r10 기준, 지금 규칙 통과분)')
    G = G.assign(big=G.r10 <= -.08)
    for nm, m in [('시총 <3천억', G.mcap < 3e11), ('3천억~1조', G.mcap.between(3e11, 1e12)), ('1~3조', G.mcap.between(1e12, 3e12)), ('3~5조', G.mcap.between(3e12, 5e12)),
                  ('시장 60일선 아래', G.mk_below60), ('시장 60일선 위', ~G.mk_below60), ('시장 60일고점比 -10%↓', G.mk_dd <= -.10), ('시장 20일 -8%↓', G.mk_ret20 <= -.08),
                  ('갭 +3%↑', G.gap >= .03), ('갭 +3% 미만', G.gap < .03), ('거래대금 <10억', G.tv < 1e9), ('거래대금 10억↑', G.tv >= 1e9), ('RSI<35', G.rsi_s < 35), ('RSI 35↑', G.rsi_s >= 35),
                  ('신탁', G.trust), ('직접취득', ~G.trust)]:
        g = G[m]; print(f"  {nm:20s} n{len(g):4d} 큰손실비율 {g.big.mean():.0%} 평균r10 {g.r10.mean():+.2%} 중앙 {g.r10.median():+.2%} 최악10% {g.r10.quantile(.1):+.1%}")
    print('  같은 날 여러 공시: ', G.groupby('dt').size().value_counts().sort_index().to_dict())
    print('\n== [3] 체결 현실성 (신호 다음 날 시가 기준 백테스트에 추가 비용을 얹으면?)')
    for nm, kw in [('기준(다음 날 시가)', {}), ('진입 +0.5% 불리', dict(slip=.005)), ('진입·청산 각 +1% 불리', dict(slip=.01)), ('진입·청산 각 +2% 불리', dict(slip=.02)),
                   ('공시일 종가 진입(상한)', dict(entry='prevclose'))]:
        x, _ = run(G, **kw); pr(nm, x)
    print('\n== [4] 실전 안전장치/구조 개선 후보')
    for nm, kw in [('지금', {}), ('하루 신규 최대 2종목', dict(maxnew=2)), ('같은 그룹 중복 금지', dict(grpcap=True)), ('손절 -7%', dict(stop=.07)), ('갭 상한 +3%', dict(gapmax=.03)),
                   ('한 종목 15% (5종목)', dict(size=.15)), ('한 종목 10% (10종목)', dict(size=.10, maxpos=10)), ('계좌 -8% 시 10일 중지', dict(halt=.08)), ('계좌 -6% 시 10일 중지', dict(halt=.06)),
                   ('계좌 -8% 중지 + 하루 2종목 + 그룹금지', dict(halt=.08, maxnew=2, grpcap=True))]:
        x, _ = run(G, **kw); pr(nm, x)
    print('\n== [5] 시장 상태 필터 (진입 시점에 아는 정보만)')
    for nm, m in [('지금', pd.Series(True, index=G.index)), ('시장 60일선 위만', ~G.mk_below60), ('시장 20일 -8%↓면 제외', G.mk_ret20 > -.08), ('시장 60일고점比 -15%↓면 제외', G.mk_dd > -.15)]:
        g = G[m]; x, _ = run(g); pr(nm + f' (공시 {len(g)})', x)
        print(f"      이벤트 평균 초과 ~2020 {g[g.dt <= '2020-12-31'].x10.mean():+.2%} / 2021~ {g[g.dt > '2020-12-31'].x10.mean():+.2%}; 제외된 쪽 {G[~m].x10.mean():+.2%} (n{(~m).sum()})")
