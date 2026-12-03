"""15차: 실제로 봇에 넣은 안전장치(하루 2종목·그룹 금지·계좌 -8% 중지)와 재무 필터 대용지표(배당) 백테스트"""
import numpy as np, pandas as pd
from improve import R, CUR, run, pr
G = R[CUR].copy()
# ── 재무 대용: 직전 사업연도 배당 (bt-data-dart dart_dps: 3개년 DPS). 1~3월 공시는 전전년도, 이후는 전년도 기준(미래 정보 차단)
dps = pd.read_csv('/tmp/bt/dart_dps.csv.gz', dtype={'code': str}); dps['code'] = dps.code.str.zfill(6)
for c in ['dps_y', 'dps_y1', 'dps_y2']: dps[c] = pd.to_numeric(dps[c].astype(str).str.replace(',', ''), errors='coerce')
M = {}
for _, r in dps.iterrows():
    y = int(r.year)
    for off, v in ((0, r.dps_y), (1, r.dps_y1), (2, r.dps_y2)):
        M.setdefault(r.code, {})[y - off] = v
def get(code, fy): return M.get(code, {}).get(fy, np.nan)
fy = np.where(G.dt.dt.month <= 3, G.dt.dt.year - 2, G.dt.dt.year - 1)
G['d0'] = [get(c, y) for c, y in zip(G.code, fy)]; G['d1'] = [get(c, y - 1) for c, y in zip(G.code, fy)]; G['d2'] = [get(c, y - 2) for c, y in zip(G.code, fy)]
print('배당 자료 있는 비율', G.d0.notna().mean().round(2))
def s(x):
    x = x.dropna(); n = len(x); return f"{x.mean():+.2%} 승{(x > 0).mean():.0%} t{x.mean() / x.std() * np.sqrt(n):.1f} n{n}" if n > 2 else f"n{n}"
IS = G.dt <= '2020-12-31'
print('\n== 재무 대용(배당) — 지금 규칙 통과 공시의 10일 초과수익')
for nm, m in [('전체(지금 규칙)', G.x10.notna()), ('직전 연도 배당 지급(흑자 대용)', G.d0 > 0), ('배당 안 함/자료 없음', ~(G.d0 > 0)),
              ('배당 지급 & 전년보다 같거나 증가', (G.d0 > 0) & (G.d0 >= G.d1)), ('배당 3년 연속 증가', (G.d0 > G.d1) & (G.d1 > G.d2)), ('위 조건 밖', ~((G.d0 > 0) & (G.d0 >= G.d1)))]:
    g = G[m]; print(f"{nm:30s} 전체 {s(g.x10):28s} | ~2020 {s(g[g.dt <= '2020-12-31'].x10):26s} | 2021~ {s(g[g.dt > '2020-12-31'].x10)}")
print('\n== 포트폴리오 (5종목·20%·10일+손절 -10%)')
for nm, m in [('지금 규칙', G.x10.notna()), ('+ 배당 지급만', G.d0 > 0), ('+ 배당 지급 & 전년 이상', (G.d0 > 0) & (G.d0 >= G.d1)), ('+ 배당 3년 연속 증가', (G.d0 > G.d1) & (G.d1 > G.d2))]:
    x, _ = run(G[m]); pr(f"{nm} (공시 {int(m.sum())})", x)
print('\n== 실제로 넣은 안전장치 (하루 2종목 + 같은 그룹 금지 + 계좌 -8% 시 10거래일 신규 중지)')
x, _ = run(G); pr('지금 규칙(안전장치 없음)', x)
x, _ = run(G, maxnew=2, grpcap=True, halt=.08); pr('안전장치 3종 적용', x)
x, T = run(G, maxnew=2, grpcap=True, halt=.08, slip=.005); pr('안전장치 + 진입·청산 각 0.5% 불리', x)
x, T = run(G, maxnew=2, grpcap=True, halt=.08, slip=.01); pr('안전장치 + 진입·청산 각 1% 불리', x)
for nm, m in [('안전장치 + 배당 지급만', G.d0 > 0), ('안전장치 + 배당 지급&전년 이상', (G.d0 > 0) & (G.d0 >= G.d1))]:
    x, _ = run(G[m], maxnew=2, grpcap=True, halt=.08); pr(nm, x)
