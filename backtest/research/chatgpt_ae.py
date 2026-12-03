"""ChatGPT 제안(2026-12-04) 자사주 전략 A~E 비교 백테스트 — 13차
데이터: /tmp/bt (bt-data-kr, bt-data-dart, bt-data-bb, bt-data-fr) 와 /tmp/work/events.csv (bb12_bb_stock.py 결과)
진입: 공시 다음 거래일 시가(갭 +5% 초과는 안 삼) / 비용 반영 / 코스피 보통주 / 2015~2026-10
평가: (1) 거래별 10일 초과수익(코스피 동일가중 대비) IS(~2020)·OOS(2021~)  (2) 포트폴리오(5종목, 한 종목 20%)
ChatGPT가 준 조건은 사전에 고정(파라미터 튜닝 없음). 점수표 가중치/구간 해석은 아래 score() 주석 참조.
"""
import sys, numpy as np, pandas as pd

D = '/tmp/bt/'
d = pd.read_csv(D + 'kospi_all.csv.gz', dtype={'code': str}, parse_dates=['Date'])
d['code'] = d.code.str.zfill(6)
C = d.pivot(index='Date', columns='code', values='Close'); O = d.pivot(index='Date', columns='code', values='Open'); V = d.pivot(index='Date', columns='code', values='Volume')
if 'KPI200' in C: C.pop('KPI200'); O.pop('KPI200'); V.pop('KPI200')
keep = [c for c in C.columns if c.isdigit() and c.endswith('0')]
C, O, V = C[keep], O[keep], V[keep]
dates = C.index
dU = C.diff(); up = dU.clip(lower=0).ewm(alpha=1/14, adjust=False, min_periods=14).mean(); dn = (-dU.clip(upper=0)).ewm(alpha=1/14, adjust=False, min_periods=14).mean()
RSI = 100 - 100 / (1 + up / dn.replace(0, np.nan))
MA20 = C.rolling(20).mean(); MA60 = C.rolling(60).mean(); SD20 = C.rolling(20).std()
PB = (C - (MA20 - 2 * SD20)) / (4 * SD20)            # 볼린저(20,2) %b
VR = V.rolling(5).mean() / V.rolling(20).mean().shift(5)  # 직전 5일 거래량 / 그 전 20일 평균

fr = pd.read_csv(D + 'kospi_foreign.csv.gz', dtype={'code': str}); fr['code'] = fr.code.str.zfill(6)
fr['Date'] = pd.to_datetime(fr.Date.astype(str)); FR = fr.pivot(index='Date', columns='code', values='FR').reindex(dates).ffill()

R = pd.read_csv('/tmp/work/events.csv', parse_dates=['dt'], dtype={'code': str})
# 1년 안 재매입(공시 전 원공시)
f = pd.read_csv(D + 'dart_filings.csv.gz', dtype={'code': str, 'rcept_dt': str, 'rcept_no': str})
f['code'] = f.code.str.zfill(6); f['nm'] = f.report_nm.str.replace(r'\s+', '', regex=True)
f = f[~f.nm.str.startswith('[')]; f['dt'] = pd.to_datetime(f.rcept_dt)
bbf = f[f.nm.str.contains(r'자기주식취득신탁계약체결결정|^(?:주요사항보고서\()?자기주식취득결정')].drop_duplicates(['code', 'rcept_dt'])
last = {c: g.dt.sort_values().values for c, g in bbf.groupby('code')}
def rep(r):
    a = last.get(r.code, []); a = a[a < np.datetime64(r['dt'])]
    return len(a) > 0 and (np.datetime64(r['dt']) - a[-1]) <= np.timedelta64(365, 'D')
R['rep'] = R.apply(rep, axis=1)
# 시점 정보
feat = []
for _, r in R.iterrows():
    i = dates.searchsorted(r['dt'], side='right') - 1     # 공시일(또는 직전 거래일) 인덱스 = 신호 시점
    c = r.code
    pr5 = C[c].iat[i] / C[c].iat[i - 5] - 1
    fr20 = FR[c].iat[i - 1] - FR[c].iat[i - 21] if c in FR else np.nan   # 하루 늦춰 사용
    feat.append(dict(pb=PB[c].iat[i], rsi_s=RSI[c].iat[i], ma20_up=C[c].iat[i] > MA20[c].iat[i], ma60_dn=MA60[c].iat[i] < MA60[c].iat[i - 10],
                     vr=VR[c].iat[i], fr20=fr20, ret5=pr5))
R = pd.concat([R, pd.DataFrame(feat)], axis=1)
IS = R.dt <= '2020-12-31'

# ---------- 전략 정의 (ChatGPT 조건을 그대로) ----------
mc = R.mcap; small05 = R.amt < 0.005; small1 = R.amt < 0.01
A = pd.Series(True, index=R.index)
B = A & ~(mc < 1e11) & ~(mc > 3e12) & ~small05 & (R.tv >= 1e9)          # 시총 1,000억~3조, 규모 0.5%↑(금액 모르면 통과), 거래대금 10억↑
# 재무(C): 데이터에 영업이익·현금흐름·부채가 없어 '자본 양수(자본잠식 아님)'와 PBR<=1.5(ChatGPT: 1배 이하 우대)로만 근사
C_ = B & (R.pbr.isna() | ((R.pbr > 0) & (R.pbr <= 1.5)))
D_ = C_ & R.rsi_s.between(35, 60) & ~(R.pb > 0.9) & ~(R.ma60_dn & ~R.ma20_up)   # RSI 35~60, 볼린저 상단 과열 제외, 60일선 하락 중이면서 20일선 아래 제외
# 점수표(100): 규모/방식 30 · 재무 20 · 기술 20 · 거래량·수급 20 · 과거정책 10 — 세부 환산은 사전에 고정한 해석
def score(r):
    s = 0
    s += 0 if (r.amt != r.amt) else (30 if r.amt >= .02 else 24 if r.amt >= .01 else 15 if r.amt >= .005 else 0)
    s += 10 if r.amt != r.amt else 0
    s += 10 if (r.pbr == r.pbr and 0 < r.pbr <= 1) else 6 if (r.pbr == r.pbr and 0 < r.pbr <= 1.5) else 4 if r.pbr != r.pbr else 0
    s += 10 if (r.pbr == r.pbr and r.pbr > 0) else 5         # 재무 나머지 10점: 자본 양수면 10, 모르면 5
    s += (10 if 35 <= r.rsi_s <= 60 else 4 if r.rsi_s < 35 else 0) + (6 if r.ma20_up else 0) + (0 if (r.ma60_dn) else 4)
    s += (8 if r.vr == r.vr and r.vr >= 1.5 else 4 if r.vr == r.vr and r.vr >= 1 else 0) + (8 if (r.fr20 == r.fr20 and r.fr20 > 0) else 0) + (4 if r.ret20 < 0.2 else 0)
    s += 10 if r.rep else 5
    return s
R['score'] = R.apply(score, axis=1)
E = D_ & (R.score >= 70) & (R.ret20 < 0.20)
CUR = (R.rep | (R.dd <= -.3)) & ~(mc >= 5e12) & ~small1                      # 지금 봇(12차) 규칙
STRATS = [('A 공시만', A), ('B 시총·규모·거래대금', B), ('C B+재무(근사)', C_), ('D C+RSI·볼린저·추세', D_), ('E D+수급·점수≥70', E), ('(참고) 지금 봇 규칙', CUR)]

def s(x):
    x = x.dropna(); n = len(x)
    return (f"{x.mean():+.2%} 승{(x > 0).mean():.0%} t{x.mean()/x.std()*np.sqrt(n):.1f} n{n}" if n > 2 else f"n{n}")
print('== 거래별 10일 초과수익 (다음 날 시가 → 10거래일, 코스피 동일가중 대비)')
rows = []
for nm, m in STRATS:
    g = R[m]
    print(f"{nm:22s} 전체 {s(g.x10):28s} | ~2020 {s(g[g.dt <= '2020-12-31'].x10):28s} | 2021~ {s(g[g.dt > '2020-12-31'].x10)}")
    rows.append(dict(strategy=nm, n=len(g), mean_all=g.x10.mean(), mean_is=g[g.dt <= '2020-12-31'].x10.mean(), mean_oos=g[g.dt > '2020-12-31'].x10.mean(), win=(g.x10 > 0).mean(), n_per_year=len(g) / 11.7))
print('\n== 제외된 쪽(해당 전략에서 걸러진 공시)의 평균 초과수익 — 필터가 나쁜 공시를 걸러냈는지')
for nm, m in STRATS[1:]:
    g = R[~m]; print(f"{nm:22s} 제외군 {s(g.x10):28s} | ~2020 {s(g[g.dt <= '2020-12-31'].x10):28s} | 2021~ {s(g[g.dt > '2020-12-31'].x10)}")

# ---------- 포트폴리오 ----------
Ci = C.values; Oi = O.values; col = {c: i for i, c in enumerate(C.columns)}; Ri = RSI.values
FB, FS = 0.00015, 0.00015 + 0.0018
def run(ev, size=0.2, maxpos=5, hold=10, stop=None, tp=None, start='2015-01-01'):
    ev = ev.copy(); ev['i'] = dates.searchsorted(ev['dt'], side='right')
    byday = ev.groupby('i').code.apply(list).to_dict()
    cash = 1.0; pos = {}; eq = []; trades = []; npos = []
    for t in range(len(dates)):
        for c in list(pos):
            p = pos[c]; j = col[c]
            if p['exit']:
                px = Oi[t, j] if np.isfinite(Oi[t, j]) else Ci[t - 1, j]
                cash += p['q'] * px * (1 - FS); trades.append(px / p['px'] - 1); del pos[c]
        val = cash + sum(p['q'] * (Ci[t - 1, col[k]] if np.isfinite(Ci[t - 1, col[k]]) else p['px']) for k, p in pos.items())
        for c in byday.get(t, []):
            j = col.get(c)
            if j is None or c in pos or len(pos) >= maxpos or not np.isfinite(Oi[t, j]) or Oi[t, j] <= 0: continue
            if Oi[t, j] > Ci[t - 1, j] * 1.05: continue
            amt = min(val * size, cash)
            if amt < val * size * 0.3: continue
            q = amt / (Oi[t, j] * (1 + FB)); cash -= amt
            pos[c] = {'q': q, 'px': Oi[t, j], 'n': 0, 'exit': False}
        for c, p in pos.items():
            j = col[c]; p['n'] += 1; cl = Ci[t, j]
            if not np.isfinite(cl): continue
            r = cl / p['px'] - 1
            if p['n'] >= hold: p['exit'] = True
            if stop and r <= -stop: p['exit'] = True
            if tp and r >= tp: p['exit'] = True
        npos.append(len(pos))
        eq.append(cash + sum(p['q'] * (Ci[t, col[k]] if np.isfinite(Ci[t, col[k]]) else p['px']) for k, p in pos.items()))
    e = pd.Series(eq, index=dates); e = e[e.index >= start]; e = e / e.iloc[0]; r = e.pct_change().dropna()
    cagr = lambda x: (x.iloc[-1] / x.iloc[0]) ** (365.25 / (x.index[-1] - x.index[0]).days) - 1
    yr = e.resample('YE').last().pct_change(); yr.iloc[0] = e.resample('YE').last().iloc[0] - 1
    tr = np.array(trades); npos = np.array(npos[-len(e):])
    return dict(연=cagr(e), IS=cagr(e[:'2020-12-31']), OOS=cagr(e['2021-01-01':]), MDD=(e / e.cummax() - 1).min(), Sharpe=r.mean() / r.std() * np.sqrt(252),
                거래=len(tr), 승률=(tr > 0).mean(), 평균=tr.mean(), 최악연=yr.min(), 평균보유=npos.mean())
def pr(nm, x):
    print(f"{nm:34s} 연 {x['연']:5.1%} | ~20 {x['IS']:5.1%} | 21~ {x['OOS']:5.1%} | MDD {x['MDD']:4.0%} | Sh {x['Sharpe']:.2f} | 거래 {x['거래']:4d} 승 {x['승률']:.0%} 평균 {x['평균']:+.2%} | 최악연 {x['최악연']:+.1%} | 평균보유 {x['평균보유']:.1f}")
EX = {'10일+손절-10% (지금)': dict(stop=.10), 'ChatGPT: 손절-6%·익절+8%·10일': dict(stop=.06, tp=.08)}
out = []
for xn, kw in EX.items():
    print(f'\n== 포트폴리오 5종목·한 종목 20% · 매도: {xn}')
    for nm, m in STRATS:
        x = run(R[m], **kw); pr(nm, x); out.append(dict(exit=xn, strategy=nm, **x))
print('\n== 같은 규칙(지금 봇 필터) 매도만 바꿔 비교')
for nm, kw in [('10일만', {}), ('10일+손절-6%', dict(stop=.06)), ('10일+손절-8%', dict(stop=.08)), ('10일+손절-10%', dict(stop=.10)), ('10일+손절-6%+익절+8%', dict(stop=.06, tp=.08)), ('10일+익절+8%', dict(tp=.08)), ('10일+익절+12%', dict(tp=.12))]:
    pr(nm, run(R[CUR], **kw))
pd.DataFrame(out).to_csv('/tmp/work/ae_portfolio.csv', index=False); pd.DataFrame(rows).to_csv('/tmp/work/ae_events.csv', index=False)
R.to_csv('/tmp/work/events_feat.csv', index=False)
