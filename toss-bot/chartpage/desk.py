"""운용사 화면의 숫자 — 가상 매매 장부(ledger)를 펀드처럼 다시 계산. 읽기만 하고 주문·장부는 건드리지 않음
  수익률 팀: 시장과 비교, 번 까닭·잃은 까닭, 고칠 점 / 백오피스: 기준가 1,000원 환산, 거래 분개, 비용"""
from __future__ import annotations
import datetime as dt

COST_SELL = 0.0020                                           # 증권거래세(농어촌특별세 포함) 2026


def _mdd(v):
    top, worst = 0, 0
    for x in v:
        top = max(top, x); worst = min(worst, x / top - 1)
    return worst


def view(kr: dict, idx: list) -> dict:
    """kr = data()['kr'], idx = [(날짜 'YYYY-MM-DD', 코스피 종가)] 오래된 것부터"""
    cv = [(d, float(v)) for d, v in kr["curve"]]; cap = float(kr["capital"]); eq = float(kr["equity"]); C = kr["closed"]; P = kr["positions"]
    K = dict(idx); ds = sorted(K); base = next((K[d] for d in reversed(ds) if cv and d < cv[0][0]), None) or (K[ds[0]] if ds else None)
    nav, k0 = [], base
    for d, v in cv:
        k = K.get(d) or next((K[x] for x in reversed(ds) if x <= d), None); nav.append([d, round(v / cap * 1000, 2), round(k / k0 * 1000, 2) if k and k0 else None])
    ret, kret = eq / cap - 1, (nav[-1][2] / 1000 - 1) if nav and nav[-1][2] else None
    win, los = [c for c in C if c["pnl"] > 0], [c for c in C if c["pnl"] <= 0]; aw = sum(c["ret"] for c in win) / len(win) if win else None; al = sum(c["ret"] for c in los) / len(los) if los else None
    unreal = sum(p["value"] - p["qty"] * p["entry"] for p in P); real = sum(c["pnl"] for c in C); wt = sorted([(p["value"] / eq, p["name"]) for p in P], reverse=True); cash = max(0, 1 - sum(x[0] for x in wt))
    park = kr.get("park"); parked = float((park or {}).get("value") or 0) / eq if park else 0
    say = []
    if len(C) < 30: say.append(["wait", f"끝난 거래가 {len(C)}번뿐입니다", "서른 번은 넘어야 실력과 운을 나눌 수 있습니다. 지금 숫자로 규칙을 바꾸지 않는 편이 낫습니다."])
    if C:
        T = sorted(C, key=lambda c: -c["pnl"]); s = sum(c["pnl"] for c in T); b = T[0]
        if s > 0 and b["pnl"] / s > .5: say.append(["warn", f"번 돈의 {b['pnl'] / s * 100:.0f}%가 {b['name']} 한 종목에서 나왔습니다", "이 거래를 빼도 남는지 꼭 같이 보세요. " + (f"빼면 {s - b['pnl']:+,.0f}원입니다.")])
    if wt and wt[0][0] > .3: say.append(["warn", f"{wt[0][1]} 비중이 {wt[0][0] * 100:.0f}%입니다", "한 종목이 30%를 넘으면 하루에 하한가 한 번으로 전체의 9% 넘게 잃습니다."])
    if cash - parked > .4: say.append(["info", f"쉬는 돈이 {(cash - parked) * 100:.0f}%입니다", "신호가 없을 때 돈이 놉니다. 노는 돈의 절반을 나스닥100 ETF에 두는 규칙이 가상 모드에 들어가 있습니다."])
    if aw and al and len(los) >= 3: say.append(["good" if aw > -al else "warn", f"이길 때 {aw * 100:+.1f}%, 질 때 {al * 100:+.1f}%", f"지금 손익비로는 {-al / (aw - al) * 100:.0f}% 넘게 이기면 돈이 늘어납니다. 실제로는 {len(win) / len(C) * 100:.0f}% 이겼습니다."])
    J = []                                                   # 분개 (금액은 장부에 있는 값으로만)
    for c in C[:8]:
        if c["ret"] in (None, -1): continue
        buy = round(c["pnl"] / c["ret"]) if abs(c["ret"]) > .003 else None
        if buy: g = round(c["pnl"]); J.append({"d": c["out"], "t": f"{c['name']} 매도", "why": c["why"], "dr": [["매도 미수금", buy + g]] + ([["처분손실", -g]] if g < 0 else []), "cr": [["주식", buy]] + ([["처분이익", g]] if g > 0 else [])})
    return {"nav": nav, "ret": ret, "kret": kret, "mdd": _mdd([x[1] for x in nav]) if nav else 0, "kmdd": _mdd([x[2] for x in nav if x[2]]) if nav else 0, "days": len(nav), "eq": eq, "cap": cap, "real": real, "unreal": unreal, "n": len(C), "win": len(win), "aw": aw, "al": al,
            "wt": [[n, round(w, 4)] for w, n in wt], "cash": round(cash, 4), "parked": round(parked, 4), "say": say, "best": sorted(C, key=lambda c: -c["pnl"])[:3], "worst": sorted([c for c in C if c["pnl"] < 0], key=lambda c: c["pnl"])[:3], "journal": J, "sell_cost": round(sum(p["value"] for p in P) * COST_SELL),
            "pos": [{k: p.get(k) for k in ("code", "name", "qty", "entry", "last", "rate", "value", "days", "date", "how", "sell")} for p in P]}
